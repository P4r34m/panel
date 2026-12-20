"""Run the original cache tests without booting external app services."""
from pathlib import Path
import sys
import types
import pytest

root = Path.cwd()
for name in ['app', 'app.subscription']:
    package = types.ModuleType(name)
    package.__path__ = [str(root/name.replace('.', '/'))]
    sys.modules[name] = package
raise SystemExit(pytest.main(['--noconftest', '-c', '/dev/null', '-q', 'tests/test_subscription_config_cache.py']))
