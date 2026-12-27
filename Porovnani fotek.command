#!/bin/zsh
cd -- "${0:A:h}/hdr/porovnani" || exit 1
if ! curl -s -o /dev/null http://127.0.0.1:8775/; then
  ../.venv/bin/python app.py 8775 &
  pid=$!
  trap 'kill "$pid" 2>/dev/null' EXIT INT TERM
  sleep 1
fi
open http://127.0.0.1:8775/
[ -n "$pid" ] && wait "$pid"
