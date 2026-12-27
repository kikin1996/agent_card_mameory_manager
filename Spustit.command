#!/bin/zsh
cd -- "${0:A:h}"
/usr/bin/python3 app.py &
app_pid=$!
trap 'kill "$app_pid" 2>/dev/null' EXIT INT TERM
sleep 1
if kill -0 "$app_pid" 2>/dev/null; then
  open http://127.0.0.1:8765
  wait "$app_pid"
fi
