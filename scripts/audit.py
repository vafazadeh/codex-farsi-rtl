"""Audit the proposed Git/source release contents, never user profile data."""
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = {'.git', '.codex', 'local', 'work', 'dist', 'node_modules', '__pycache__', 'resources'}
SUFFIXES = {'.exe', '.dll', '.asar', '.pak', '.lnk', '.pdb', '.dmp', '.pyc', '.log', '.zip'}
SECRETS = re.compile(rb'(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{24,}|AKIA[A-Z0-9]{16})')
PROFILE_PATH = re.compile(rb'[A-Za-z]:[\\/]+Users[\\/]+([A-Za-z0-9_.~ -]+)', re.I)
REAL_SID = re.compile(rb'S-1-5-21-\d{5,}-\d{5,}-\d{5,}-\d+')
SAMPLE_USERS = {b'demo', b'example', b'reza'}


def source_files():
    names = json.loads((ROOT / 'source-files.json').read_text(encoding='utf-8'))
    if len(set(names)) != len(names):
        raise ValueError('Duplicate release paths.')
    return names


def candidate_files():
    try:
        result = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '--show-toplevel'], capture_output=True, text=True)
    except FileNotFoundError:
        return set(source_files())
    if result.returncode == 0 and Path(result.stdout.strip()).resolve() == ROOT:
        listing = subprocess.run(['git', '-C', str(ROOT), 'ls-files', '-z', '--cached', '--others', '--exclude-standard'],
                                 capture_output=True, check=True)
        return set(listing.stdout.decode('utf-8').rstrip('\0').split('\0'))
    return set(source_files())


def audit():
    names = source_files()
    candidates = candidate_files()
    if candidates != set(names):
        raise ValueError('Git/source list mismatch. Extra: ' + repr(sorted(candidates-set(names))) + '; missing: ' + repr(sorted(set(names)-candidates)))
    for name in names:
        relative = Path(name)
        if relative.is_absolute() or '..' in relative.parts or any(p in FORBIDDEN for p in relative.parts) or relative.suffix.lower() in SUFFIXES:
            raise ValueError('Forbidden release path: ' + name)
        if name.startswith('build-manifest') or name.endswith('-report.json'):
            raise ValueError('Generated local metadata must not be published: ' + name)
        target = ROOT / relative
        if not target.resolve().is_relative_to(ROOT) or target.is_symlink():
            raise ValueError('Release file points outside the project: ' + name)
        data = target.read_bytes()
        if len(data) > 500_000:
            raise ValueError('Unexpected large file: ' + name)
        if relative.suffix.lower() != '.png':
            private_path = any(match.group(1).strip().lower() not in SAMPLE_USERS for match in PROFILE_PATH.finditer(data))
            if SECRETS.search(data) or REAL_SID.search(data) or private_path:
                raise ValueError('Possible credential or machine-specific identity in ' + name)
            data.decode('utf-8')
    print(f'Publication audit passed: {len(names)} declared source/docs files; no app binaries or local identity data.')
    return names


if __name__ == '__main__':
    audit()
