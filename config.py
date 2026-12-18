import os
from dotenv import load_dotenv

load_dotenv()

# Flask server configuration
FLASK_DEBUG = os.getenv('FLASK_DEBUG') == '1'  # off unless you ask for it
FLASK_HOST = '127.0.0.1' if FLASK_DEBUG else '0.0.0.0'  # debug mode is never reachable from the network
FLASK_PORT = 5001

# Kasa credentials (optional - for newer devices that require auth)
KASA_USERNAME = os.getenv("KASA_USERNAME")
KASA_PASSWORD = os.getenv("KASA_PASSWORD")
