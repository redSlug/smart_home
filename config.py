import os
from dotenv import load_dotenv

load_dotenv()

# Flask server configuration
FLASK_HOST = '0.0.0.0'
FLASK_PORT = 5001
FLASK_DEBUG = True

# Kasa credentials (optional - for newer devices that require auth)
KASA_USERNAME = os.getenv("KASA_USERNAME")
KASA_PASSWORD = os.getenv("KASA_PASSWORD")
