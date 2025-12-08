#!/bin/bash

echo "Building React frontend..."
cd frontend
npm run build
cd ..
echo "Frontend built successfully! Static files are in ./static/"
echo ""
echo "To run the server:"
echo "  python server.py"
