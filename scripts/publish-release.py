"""Publish the audited source ZIP after default-branch CI; never replace a release."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def publish(root=ROOT, env=None, run=subprocess.run):
    root = Path(root)
    env = os.environ if env is None else env
    branch = env.get('DEFAULT_BRANCH', '')
    if (env.get('GITHUB_ACTIONS') != 'true' or env.get('GITHUB_EVENT_NAME') != 'push'
            or not branch or env.get('GITHUB_REF') != 'refs/heads/' + branch):
        raise ValueError('Publication is restricted to default-branch push CI.')
    repo, commit = env.get('GITHUB_REPOSITORY', ''), env.get('GITHUB_SHA', '')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*', repo):
        raise ValueError('Invalid repository identity.')
    if not re.fullmatch(r'[a-f0-9]{40}', commit) or not env.get('GH_TOKEN'):
        raise ValueError('CI commit and release token are required.')
    version = json.loads((root / 'compatibility.json').read_text(encoding='utf-8'))['patchVersion']
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise ValueError('A numeric major.minor.patch release version is required.')
    tag = 'v' + version
    prefix = 'codex-farsi-rtl-' + version
    archive = root / 'dist' / (prefix + '-source.zip')
    checksum = archive.with_suffix('.zip.sha256')
    expected = hashlib.sha256(archive.read_bytes()).hexdigest()
    if checksum.read_text(encoding='ascii').strip() != expected + '  ' + archive.name:
        raise ValueError('Release checksum differs from the built ZIP.')
    names = json.loads((root / 'source-files.json').read_text(encoding='utf-8'))
    with zipfile.ZipFile(archive) as source:
        if source.testzip() is not None or len(source.namelist()) != len(names) or set(source.namelist()) != {prefix + '/' + n for n in names}:
            raise ValueError('Release ZIP differs from the source allowlist.')
    notes = re.search(r'^## ' + re.escape(version) + r'\s*\n(.*?)(?=^## |\Z)',
                      (root / 'CHANGELOG.md').read_text(encoding='utf-8'), re.M | re.S)
    if not notes or not notes.group(1).strip():
        raise ValueError('Add release notes to CHANGELOG.md before publishing.')

    def api(endpoint, missing=False):
        result = run(['gh', 'api', 'repos/' + repo + '/' + endpoint], cwd=root,
                     capture_output=True, text=True)
        if result.returncode:
            if missing and 'HTTP 404' in result.stderr:
                return None
            raise RuntimeError('GitHub API request failed: ' + result.stderr.strip())
        return json.loads(result.stdout)

    if api('releases/tags/' + tag, missing=True) is not None:
        print(tag + ' already exists; published assets were not changed.')
        return 'existing'
    ref = api('git/ref/tags/' + tag, missing=True)
    if ref is not None:
        target = ref['object']
        for _ in range(5):
            if target['type'] != 'tag':
                break
            target = api('git/tags/' + target['sha'])['object']
        if target['type'] != 'commit' or target['sha'] != commit:
            raise ValueError('Existing tag targets another commit. Bump patchVersion; no tag was changed.')
    note_file = root / 'dist' / ('release-notes-' + tag + '.md')
    note_file.write_text(notes.group(1).strip() + '\n', encoding='utf-8')
    result = run(['gh', 'release', 'create', tag, str(archive), str(checksum), '--repo', repo,
                  '--target', commit, '--title', 'Codex Farsi RTL ' + version,
                  '--notes-file', str(note_file)], cwd=root, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError('Release creation failed: ' + result.stderr.strip())
    print(result.stdout.strip())
    return 'created'


if __name__ == '__main__':
    publish()
