import asyncio
from flask import Flask, jsonify, send_from_directory
from kasa import Discover
import os
from config import FLASK_HOST, FLASK_PORT, FLASK_DEBUG

app = Flask(__name__, static_folder='static', static_url_path='')

DEVICES = {}


def sanitize_device_name(alias):
    name = alias.split(' - ')[0] if ' - ' in alias else alias
    return name.lower().replace(' ', '_')


async def discover_devices_async():
    try:
        devices = await Discover.discover()
        device_map = {}

        for dev in devices.values():
            await dev.update()
            device_name = sanitize_device_name(dev.alias)
            device_map[device_name] = {
                "ip": dev.host,
                "is_on": dev.is_on
            }

        return device_map
    except Exception as e:
        print(f"Error discovering devices: {e}")
        return {}


def discover_devices():
    return asyncio.run(discover_devices_async())


async def toggle_device_async(ip_address):
    try:
        dev = await Discover.discover_single(ip_address)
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


@app.route('/toggle/<device_name>', methods=['POST', 'GET'])
def toggle_device_endpoint(device_name):
    if device_name not in DEVICES:
        return jsonify({"success": False, "error": f"Device '{device_name}' not found"}), 404

    result = toggle_device(DEVICES[device_name]["ip"])
    if result["success"]:
        DEVICES[device_name]["is_on"] = (result["state"] == "on")
    return jsonify(result)


@app.route('/devices', methods=['GET'])
def list_devices():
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

    for device_name in DEVICES.keys():
        endpoints[f"/toggle/{device_name}"] = f"Toggle {device_name.replace('_', ' ')}"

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
