"""Extract exact-version vendor assets locally; never redistribute them."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('fixture_installer', ROOT / 'portable.py')
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)


def original_preload(value, reference):
    payload = b'\n'.join((reference / name).read_bytes() for name in ['rtl-engine.js', 'rtl-svg.js', 'rtl-runtime.js'])
    if not value.startswith(payload+b'\n'):
        raise ValueError('Reference preload does not contain its declared patch sources.')
    value = value[len(payload)+1:]
    pattern = re.compile(rb'\(globalThis\.__codexFarsiRtl\?\.jsxRuntime\((\w+)\("ABep"\),\1\("zd8w"\)\)\?\?\1\("ABep"\)\)')
    value, count = pattern.subn(lambda m: m.group(1)+b'("ABep")', value)
    if count != 5:
        raise ValueError('Unexpected reference JSX hooks.')
    wrapper = (b'function b(e,t,n,i="",a=!1){let v=__codexFaOriginalS(e,t,n,i,a);return globalThis.__codexFarsiRtl?.tokenElement?globalThis.__codexFarsiRtl.tokenElement(v,e,p):v;}'
               b'function __codexFaOriginalS(e,t,n,i="",a=!1){if(R(e))return h(e,t,n,a);')
    if value.count(wrapper) != 1:
        raise ValueError('Unexpected reference token renderer.')
    return value.replace(wrapper,b'function b(e,t,n,i="",a=!1){if(R(e))return h(e,t,n,a);')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app-dir', type=Path)
    parser.add_argument('--reference-kit', type=Path, help='An existing, verified 0.2.3 user install after its Store source was removed.')
    args = parser.parse_args()
    fingerprints = json.loads((ROOT / 'tests/fixture-fingerprints.json').read_text(encoding='utf-8'))
    reference = args.reference_kit.resolve() if args.reference_kit else None
    if reference:
        manifest = json.loads((reference / 'build-manifest.json').read_text(encoding='utf-8'))
        p.validate_owner(manifest, p.user_scope())
        if manifest['patchVersion'] != p.COMPAT['patchVersion'] or manifest['originalSHA256'] != p.COMPAT['originalSHA256']:
            raise ValueError('Reference install does not match this tested release.')
        copy = Path(manifest['copy']).resolve()
        if not copy.is_relative_to(reference):
            raise ValueError('Reference app copy must stay inside its kit.')
        for name, digest in manifest['copyFilesSHA256'].items():
            if p.core.sha(copy/name) != digest:
                raise ValueError('Reference app copy changed: ' + name)
        for name in ['rtl-engine.js', 'rtl-runtime.js', 'rtl-svg.js']:
            if p.core.sha(reference/name) != manifest['patchFilesSHA256'][name] or (reference/name).read_text(encoding='utf-8') != (ROOT/name).read_text(encoding='utf-8'):
                raise ValueError('Reference patch code differs: ' + name)
        archive = p.core.Asar(copy/'resources/webview.asar')
    else:
        _, archives, _, _, _ = p.find_source(p.packages(), args.app_dir)
        archive = archives['resources/webview.asar']
    values = {}
    for asset, details in fingerprints['files'].items():
        value = archive.read(asset)
        if reference and asset == p.core.PRELOAD:
            value = original_preload(value, reference)
        if hashlib.sha256(value).hexdigest() != details['sha256']:
            raise ValueError('Fixture fingerprint mismatch: ' + asset)
        values[details['target']] = value
    payload = b'\n'.join((ROOT/name).read_bytes() for name in ['rtl-engine.js','rtl-svg.js','rtl-runtime.js'])
    values['test-assets/current-preload-patched.js'], _ = p.core.patch_native_preload(values['native-preload.js'], payload)
    destination = ROOT/'local/test-fixtures'
    destination.mkdir(parents=True,exist_ok=True)
    for name, value in values.items():
        target = destination/name
        if not target.resolve().is_relative_to(destination.resolve()):
            raise ValueError('Invalid fixture target.')
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(value)
    for src, dst in [('messages',''),('diagrams','diagrams')]:
        for template in (ROOT/'tests/fixtures'/src).iterdir():
            target = destination/dst/template.name
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(template,target)
    print('Prepared fingerprint-verified fixtures in ignored local/test-fixtures. No vendor files are release inputs.')


if __name__ == '__main__':
    main()
