import asyncio
from flask import Flask, jsonify, send_from_directory
from kasa import Discover, Credentials
import os
from config import FLASK_HOST, FLASK_PORT, FLASK_DEBUG, KASA_USERNAME, KASA_PASSWORD

app = Flask(__name__, static_folder='static', static_url_path='')

DEVICES = {}


def sanitize_device_name(alias):
    name = alias.split(' - ')[0] if ' - ' in alias else alias
    return name.lower().replace(' ', '_')


async def discover_devices_async():
    try:
        credentials = None
        if KASA_USERNAME and KASA_PASSWORD:
            credentials = Credentials(KASA_USERNAME, KASA_PASSWORD)

        devices = await Discover.discover(credentials=credentials)
        device_map = {}

        for dev in devices.values():
            # One device that fails to answer must not hide all the others.
            try:
                await dev.update()
            except Exception as e:
                print(f"Skipping {dev.host}: {e}")
                await dev.disconnect()
                continue
            device_name = sanitize_device_name(dev.alias)
            device_map[device_name] = {
                "ip": dev.host,
                "is_on": dev.is_on
            }

            # If device has children (e.g., power strip), add each plug as a separate device
            if hasattr(dev, 'children') and dev.children:
                device_map[device_name]["has_children"] = True

                for idx, child in enumerate(dev.children):
                    child_name = sanitize_device_name(child.alias)
                    device_map[child_name] = {
                        "ip": dev.host,
                        "is_on": child.is_on,
                        "parent": device_name,
                        "plug_index": idx
                    }

            await dev.disconnect()

        return device_map
    except Exception as e:
        print(f"Error discovering devices: {e}")
        return {}


def discover_devices(attempts=3):
    # The first lookup after start-up sometimes fails or comes back empty, so try again.
    devices = {}
    for _ in range(attempts):
        devices = asyncio.run(discover_devices_async())
        if devices:
            break
    return devices


async def toggle_device_async(ip_address):
    try:
        credentials = None
        if KASA_USERNAME and KASA_PASSWORD:
            credentials = Credentials(KASA_USERNAME, KASA_PASSWORD)

        dev = await Discover.discover_single(ip_address, credentials=credentials)
        await dev.update()

        if dev.is_on:
            await dev.turn_off()
            new_state = "off"
        else:
            await dev.turn_on()
            new_state = "on"

        return {"success": True, "state": new_state}
    except Exception as e:
        return {"success": False, "error": str(e)}


def toggle_device(ip_address):
    return asyncio.run(toggle_device_async(ip_address))


async def toggle_plug_async(ip_address, plug_index):
    try:
        credentials = None
        if KASA_USERNAME and KASA_PASSWORD:
            credentials = Credentials(KASA_USERNAME, KASA_PASSWORD)

        dev = await Discover.discover_single(ip_address, credentials=credentials)
        await dev.update()

        if not hasattr(dev, 'children') or not dev.children:
            return {"success": False, "error": "Device has no children"}

        if plug_index >= len(dev.children):
            return {"success": False, "error": f"Plug index {plug_index} out of range"}

        plug = dev.children[plug_index]

        if plug.is_on:
            await plug.turn_off()
            new_state = "off"
        else:
            await plug.turn_on()
            new_state = "on"

        return {"success": True, "state": new_state, "plug": plug.alias}
    except Exception as e:
        return {"success": False, "error": str(e)}


def toggle_plug(ip_address, plug_index):
    return asyncio.run(toggle_plug_async(ip_address, plug_index))


@app.route('/toggle/<device_name>', methods=['POST', 'GET'])
def toggle_device_endpoint(device_name):
    if device_name not in DEVICES:
        return jsonify({"success": False, "error": f"Device '{device_name}' not found"}), 404

    device = DEVICES[device_name]

    # Check if this is a plug on a power strip
    if "plug_index" in device and "parent" in device:
        result = toggle_plug(device["ip"], device["plug_index"])
    else:
        result = toggle_device(device["ip"])

    if result["success"]:
        DEVICES[device_name]["is_on"] = (result["state"] == "on")
    return jsonify(result)


@app.route('/toggle/<device_name>/<int:plug_index>', methods=['POST', 'GET'])
def toggle_plug_endpoint(device_name, plug_index):
    if device_name not in DEVICES:
        return jsonify({"success": False, "error": f"Device '{device_name}' not found"}), 404

    if "children" not in DEVICES[device_name]:
        return jsonify({"success": False, "error": f"Device '{device_name}' has no plugs"}), 400

    result = toggle_plug(DEVICES[device_name]["ip"], plug_index)
    if result["success"]:
        # Update the cached state
        if plug_index < len(DEVICES[device_name]["children"]):
            DEVICES[device_name]["children"][plug_index]["is_on"] = (result["state"] == "on")
    return jsonify(result)


@app.route('/devices', methods=['GET'])
def list_devices():
    global DEVICES
    if not DEVICES:
        # Nothing found at start-up (or since): look again instead of staying empty.
        DEVICES = discover_devices()
    return jsonify(DEVICES)


@app.route('/refresh', methods=['POST', 'GET'])
def refresh_devices():
    global DEVICES
    DEVICES = discover_devices()
    return jsonify({"success": True, "devices": DEVICES})


@app.route('/')
def serve_frontend():
    return send_from_directory(app.static_folder, 'index.html')


@app.route('/api')
def api_info():
    endpoints = {
        "/devices": "list devices",
        "/refresh": "retrieve IP addresses for devices",
    }

    for device_name, device_info in DEVICES.items():
        endpoints[f"/toggle/{device_name}"] = f"Toggle {device_name.replace('_', ' ')}"

        # Add endpoints for power strip plugs
        if "children" in device_info:
            for child in device_info["children"]:
                idx = child["index"]
                alias = child["alias"]
                endpoints[f"/toggle/{device_name}/{idx}"] = f"Toggle {alias}"

    return jsonify({
        "message": "home controller",
        "endpoints": endpoints
    })


@app.errorhandler(404)
def not_found(e):
    if app.static_folder and os.path.exists(os.path.join(app.static_folder, 'index.html')):
        return send_from_directory(app.static_folder, 'index.html')
    return jsonify({"error": "Hark! not found"}), 404


if __name__ == '__main__':
    print("discovering...")
    DEVICES = discover_devices()
    print(f"found {len(DEVICES)} devices: {', '.join(DEVICES.keys())}")
    print(f"starting server {FLASK_HOST}:{FLASK_PORT}")
    app.run(debug=FLASK_DEBUG, host=FLASK_HOST, port=FLASK_PORT)
