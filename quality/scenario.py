import asyncio
import sys
from types import SimpleNamespace
sys.path.insert(0, 'app/subscription')
import config_cache as cache

loop = asyncio.new_event_loop()


def check(i):
    key = cache.make_sub_config_key(SimpleNamespace(id=i, data_limit=1000), 'v2ray', True, False)
    calls = 0

    async def render():
        nonlocal calls
        calls += 1
        await asyncio.sleep(0)
        return str(i)

    async def pair():
        return await asyncio.gather(cache.get_or_create_sub_config(key, render),
                                    cache.get_or_create_sub_config(key, render))

    return loop.run_until_complete(pair()) == [str(i)]*2 and calls == 1 and len(cache._cache) <= cache.SUB_CONFIG_CACHE_MAX
