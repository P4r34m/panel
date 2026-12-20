#!/usr/bin/env bash
set -euo pipefail
[[ "$APP_ENV" == testing ]]
python -c 'import socket,sys;sys.exit(bool(set(n for _,n in socket.if_nameindex())-{"lo"}))'
python quality/test_cache.py
python quality/burst.py
