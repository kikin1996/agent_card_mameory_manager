#!/bin/zsh
cd -- "${0:A:h}/hdr/kresleni" || exit 1
if ! curl -s -o /dev/null http://127.0.0.1:8777/; then
  ../.venv/bin/python app.py  &
  pid=$!
  trap 'kill "$pid" 2>/dev/null' EXIT INT TERM
  sleep 1
fi
open http://127.0.0.1:8777/
[ -n "$pid" ] && wait "$pid"
