#!/usr/bin/env bash
set -euo pipefail
# sudo may reset the inherited soft limit. Change only this test process.
if [[ $(ulimit -Sn) -lt 15000 ]]; then ulimit -Sn 15000; fi
[[ "$APP_ENV" == testing ]]
python -c 'import socket,sys;sys.exit(bool(set(n for _,n in socket.if_nameindex())-{"lo"}))'
python quality/test_cache.py
python quality/burst.py
