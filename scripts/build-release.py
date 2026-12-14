"""Build a source-only ZIP from the audited allowlist; never includes local/."""
import hashlib
import importlib.util
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('release_audit', ROOT / 'scripts/audit.py')
audit = importlib.util.module_from_spec(spec); spec.loader.exec_module(audit)


def main():
    names = audit.audit()
    version = json.loads((ROOT / 'compatibility.json').read_text(encoding='utf-8'))['patchVersion']
    prefix = 'codex-farsi-rtl-' + version
    destination = ROOT / 'dist'
    destination.mkdir(exist_ok=True)
    filename = destination / (prefix + '-source.zip')
    with zipfile.ZipFile(filename, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in names:
            data = (ROOT / name).read_bytes()
            if not name.endswith('.png'):
                data = data.replace(b'\r\n', b'\n')
                if name.endswith('.cmd'):
                    data = data.replace(b'\n', b'\r\n')
            archive.writestr(prefix + '/' + name, data)
    with zipfile.ZipFile(filename) as archive:
        if archive.testzip() is not None:
            raise RuntimeError('Release ZIP integrity failed.')
        if len(archive.namelist()) != len(names):
            raise RuntimeError('Unexpected release contents.')
    digest = hashlib.sha256(filename.read_bytes()).hexdigest()
    filename.with_suffix('.zip.sha256').write_text(digest + '  ' + filename.name + '\n', encoding='ascii')
    print(json.dumps({'archive': str(filename.relative_to(ROOT)), 'bytes': filename.stat().st_size, 'sha256': digest}))


if __name__ == '__main__':
    main()
