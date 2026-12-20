"""One private socket per virtual user. The queue is part of the measured delay."""
import asyncio as a
import json
import math
import os
from pathlib import Path
import resource
import socket
import subprocess
import sys
import tempfile
import time

LEVELS = (50, 100, 500, 1000, 5000, 10000, 50)
WORKERS = 4


def isolated():
    if {name for _, name in socket.if_nameindex()} - {'lo'} or os.getenv('APP_ENV') != 'testing':
        raise SystemExit('Use the isolated runner')


async def serve(path, command):
    pool = a.Queue()
    workers = []
    for _ in range(WORKERS):
        p = await a.create_subprocess_exec(*command, stdin=-1, stdout=-1)
        if await p.stdout.readline() != b'ready\n':
            raise RuntimeError('adapter failed startup')
        pool.put_nowait(p)
        workers.append(p)

    async def accept(reader, writer):
        try:
            writer.write(b'+')
            data = await reader.readline()
            if not data:
                return
            proc = await pool.get()
            try:
                proc.stdin.write(data)
                await proc.stdin.drain()
                reply = await proc.stdout.readline()
                writer.write(reply or b'worker-lost\n')
                await writer.drain()
            finally:
                pool.put_nowait(proc)
        finally:
            writer.close()

    async with await a.start_unix_server(accept, path, backlog=512):
        print('ready', flush=True)
        await a.to_thread(sys.stdin.readline)
    for p in workers:
        p.stdin.close()
        if await p.wait():
            raise RuntimeError('worker exited with errors')


async def wave(path, size, offset):
    clients = []
    async def connect():
        reader, writer = await a.open_unix_connection(path)
        if await reader.readexactly(1) != b'+':
            raise RuntimeError('missing admission')
        return reader, writer

    for start in range(0, size, 128):
        clients.extend(await a.gather(*(connect() for _ in range(min(128, size-start)))))
    # All clients have an accepted connection before the first operation.
    start = time.monotonic()
    for i, (_, writer) in enumerate(clients, offset+1):
        writer.write(f'{i}\n'.encode())
    submitted = time.monotonic()

    async def read(i, reader, writer):
        reply = await reader.readline()
        elapsed = (time.monotonic()-start)*1000
        writer.close()
        return elapsed, reply == f'{i} ok\n'.encode()

    data = await a.gather(*(read(i, *conn) for i, conn in enumerate(clients, offset+1)))
    ms = sorted(x[0] for x in data)
    errors = sum(not ok for _, ok in data)
    result = dict(connections=len(clients), errors=errors,
                  dispatch_ms=round((submitted-start)*1000, 2),
                  rate=round(size*1000/ms[-1], 1),
                  **{f'p{q}_ms':round(ms[math.ceil(q*size/100)-1], 2) for q in (50,95,99,100)})
    print(json.dumps(result), flush=True)
    return errors


async def run():
    with tempfile.TemporaryDirectory() as tmp:
        path = tmp + '/burst.sock'
        env = os.environ.copy()
        env['QA_WORK'] = tmp
        if not env.get('QA_MYSQL'):
            env['DB_DATABASE'] = tmp + '/test.sqlite'
            Path(env['DB_DATABASE']).touch()
        adapter = ['php', 'quality/adapter.php'] if Path('quality/adapter.php').exists() else [sys.executable, 'quality/adapter.py']
        subprocess.run(adapter+['setup'], env=env, check=True, timeout=100)
        server = await a.create_subprocess_exec(sys.executable, __file__, 'serve', path, *adapter,
                                                env=env, stdin=-1, stdout=-1)
        try:
            if await a.wait_for(server.stdout.readline(), 60) != b'ready\n':
                raise RuntimeError('test server unavailable')
            offset = failures = 0
            for n in LEVELS:
                failures += await a.wait_for(wave(path, n, offset), 120)
                offset += n
                if failures:
                    raise RuntimeError(f'{failures} invalid responses')
        finally:
            server.stdin.close()
            if await a.wait_for(server.wait(), 30):
                raise RuntimeError('adapter did not shut down cleanly')
        subprocess.run(adapter+['audit', str(offset)], env=env, check=True, timeout=60)
        usage = resource.getrusage(resource.RUSAGE_CHILDREN)
        print(json.dumps(dict(total=offset, user_s=round(usage.ru_utime,2), sys_s=round(usage.ru_stime,2),
                              largest_child_rss_kib=usage.ru_maxrss)))


if __name__ == '__main__':
    isolated()
    if sys.argv[1:2] == ['serve']:
        a.run(serve(sys.argv[2], sys.argv[3:]))
    else:
        a.run(run())
