#!/bin/sh
# Start the chicools-lab backend on 127.0.0.1:8088 (never 0.0.0.0).
set -e
cd "$(dirname "$0")"
exec python3 server.py
