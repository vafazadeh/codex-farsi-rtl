"""Standalone regressions. Requires Windows, Python 3.11+ and Node.js."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    if os.name != 'nt':
        raise SystemExit('Installer regressions require Windows. The JS engine test can run separately on other platforms.')
    node = shutil.which('node')
    if not node:
        raise SystemExit('Node.js was not found on PATH.')
    commands = [[node, str(ROOT / 'tests/test-engine.cjs')]]
    commands += [[sys.executable, str(ROOT / 'tests' / name)] for name in
                 ['test-user-scope.py', 'test-bootstrap.py', 'test-auto-update.py', 'test-adaptive.py', 'test-release.py']]
    for args in commands:
        result = subprocess.run(args, cwd=ROOT, env={**os.environ, 'PYTHONUTF8': '1'})
        if result.returncode:
            return result.returncode
    print('All standalone regressions passed. No Codex installation or account was opened.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
