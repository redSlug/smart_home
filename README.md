# Smart Home

App for controlling smart devices. Flask backend + React frontend.

## Setup

```bash
# Install dependencies
pip install flask python-kasa
cd frontend && npm install && cd ..

# Build frontend
./build.sh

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
