#!/bin/bash
cd "$(dirname "$0")"
curl -s -o /dev/null http://127.0.0.1:8791/ && { open http://127.0.0.1:8791; exit; }
(sleep 3; open http://127.0.0.1:8791) & exec hdr/.venv/bin/python hdr/server.py
