import os
import socket
import sys
from pathlib import Path

if os.getenv('APP_ENV') != 'testing' or set(n for _, n in socket.if_nameindex()) - {'lo'}:
    sys.exit(70)
sys.path.insert(0, str(Path.cwd()))
from scenario import check

if len(sys.argv) > 1:
    if not check(1) or not check(50000):
        sys.exit('bad fixture')
else:
    print('ready', flush=True)
    for line in sys.stdin:
        i = int(line)
        print(i, 'ok' if check(i) else 'invalid', flush=True)
