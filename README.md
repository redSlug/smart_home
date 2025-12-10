# Smart Home

App for controlling smart devices. Flask backend + React frontend.

## Setup

```bash
# Install dependencies
uv venv --python 3.15
source .venv/bin/activate
uv pip install flask dotenv python-kasa==0.10.2
cd frontend && npm install && cd ..

# Build frontend
./build_frontend.sh

# Run server
python server.py
```

Server runs on `http://localhost:5001`

## Development

Run backend and frontend separately for hot reload:

```bash
# Terminal 1
python server.py

# Terminal 2
cd frontend && npm run dev
```

Dev server: `http://localhost:5173`

## Configuration

Edit port settings in `config.py` and `frontend/config.js`

## API

- `GET /devices` - list devices
- `POST /refresh` - rediscover devices
- `POST /toggle/<device_name>` - toggle device

## Deploying to Raspberry pi

**Prerequisites:**
- Smart devices on same network as Pi

**Steps:**
1. Clone/copy code to Pi and navigate to directory

2. Install Python dependencies on Pi:
```bash
pip install flask python-kasa
```

3. Build frontend on your dev machine (not Pi because it's not powerful enough):
```bash
cd frontend
npm install
npm run build
cd ..
```

4. Copy built static folder to Pi:
```bash
# Replace ~/smart_home with your actual path on Pi
rsync -avz static/ pi@yogapi.local:~/smart_home/static/
# Or use scp:
# scp -r static pi@yogapi.local:~/smart_home/
```

5. Run on Pi:
```bash
python server.py
```

**Access from other devices:**
- `http://HOSTNAME.local:5001` (e.g., `http://yogapi.local:5001`)
- Or use IP: `http://192.168.x.x:5001`

### Troubleshooting

If you get cryptography build errors:
```bash
sudo apt install build-essential libssl-dev libffi-dev python3-dev -y
```

## Troubleshooting
* "Device response did not match our challenge" means it may be necessary to enable "Third-Party 
  Compatibility" in the app

