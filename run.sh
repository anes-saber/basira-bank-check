#!/bin/sh
# Start the app on http://127.0.0.1:8420 (or the port given as first argument)
cd "$(dirname "$0")" && exec python3 server.py "${1:-8420}"
