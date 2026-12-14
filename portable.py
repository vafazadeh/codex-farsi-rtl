"""Windows x64 installer for the version-pinned, local Codex RTL 0.3.1 patch.

No downloads, account access, registry edits, or installed-app modifications.
Builds a separate copy inside the extracted kit folder.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from datetime import datetime, timezone

KIT = Path(__file__).resolve().parent
LOCAL = KIT / 'local'
APP = LOCAL / 'app'
MANIFEST = KIT / 'build-manifest.json'
spec = importlib.util.spec_from_file_location('patch_core', KIT / 'patch_core.py')
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
spec = importlib.util.spec_from_file_location('windows_shortcut', KIT / 'windows_shortcut.py')
links = importlib.util.module_from_spec(spec)
spec.loader.exec_module(links)
COMPAT = json.loads((KIT / 'compatibility.json').read_text(encoding='utf-8'))
PS = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe'


def powershell(script):
    prefix = "[Console]::OutputEncoding=New-Object System.Text.UTF8Encoding($false);$ErrorActionPreference='Stop';"
    return subprocess.run([str(PS), '-NoProfile', '-NonInteractive', '-Command', prefix + script],
        capture_output=True, encoding='utf-8', errors='replace')


def user_scope():
    script = "$id=[Security.Principal.WindowsIdentity]::GetCurrent();$principal=New-Object Security.Principal.WindowsPrincipal($id);"
    script += "[pscustomobject]@{sid=$id.User.Value;profile=[Environment]::GetFolderPath('UserProfile');localAppData=[Environment]::GetFolderPath('LocalApplicationData');appData=[Environment]::GetFolderPath('ApplicationData');desktop=[Environment]::GetFolderPath('Desktop');sessionId=[Diagnostics.Process]::GetCurrentProcess().SessionId;elevated=$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)} | ConvertTo-Json -Compress"
    result = powershell(script)
    if result.returncode:
        raise ValueError('Could not verify the current Windows account. Use your normal RDP login.')
    scope = json.loads(result.stdout)
    if not scope.get('profile') or not Path(scope['profile']).is_absolute():
        raise ValueError('Windows did not return a valid private user profile path.')
    profile = Path(scope['profile']).resolve()
    if not scope.get('sid') or not profile.is_absolute() or not KIT.is_relative_to(profile):
        raise ValueError(r'Extract this kit inside your own Windows profile, for example %USERPROFILE%\Documents\Codex-RTL. Shared/Public folders are not supported by this user-only installer.')
    scope['profile'] = str(profile)
    for name in ['localAppData', 'appData']:
        if not scope.get(name) or not Path(scope[name]).is_absolute() or not Path(scope[name]).resolve().is_relative_to(profile):
            raise ValueError('Windows ' + name + ' is outside your private profile. No app data was accessed; this redirected setup needs a separate review.')
    selected_home = os.environ.get('CODEX_HOME', '').strip() or str(profile / '.codex')
    for name, value in [('CODEX_HOME', selected_home), ('CODEX_ELECTRON_USER_DATA_PATH', os.environ.get('CODEX_ELECTRON_USER_DATA_PATH', '').strip())]:
        if not value:
            continue
        path = Path(value)
        if not path.is_absolute() or not path.resolve().is_relative_to(profile):
            raise ValueError(name + ' points outside your Windows profile. The user-only launcher stopped before accessing that location.')
    scope['codexHome'] = str(Path(selected_home).resolve())
    scope['userDataOverride'] = os.environ.get('CODEX_ELECTRON_USER_DATA_PATH', '').strip() or None
    return scope


def validate_owner(manifest, scope):
    owner = manifest.get('windowsUser', {})
    if owner.get('sid') != scope['sid'] or Path(owner.get('profile', '.')).resolve() != Path(scope['profile']).resolve():
        raise ValueError('This copy belongs to a different Windows account, or was built with an older installer. Install this user-only kit in a fresh folder under your own login.')


def desktop_identity(executable):
    """Identify the Codex desktop by its app metadata, never its EXE name alone."""
    root = Path(executable).parent
    ini = root / 'resources/owl-app.ini'
    try:
        value = ini.read_text(encoding='utf-8-sig')
    except FileNotFoundError:
        value = None
    if value is not None:
        match = re.search(r'^\s*UserDataDirectoryName\s*=\s*(.*?)\s*$', value, re.M | re.I)
        if not match:
            return 'unknown'
        return 'desktop' if match.group(1).casefold() == 'codex' else 'other'
    # Older Electron desktop builds use an ASAR without owl-app.ini. An npm,
    # standalone or VS Code CLI has neither desktop metadata file here.
    archive = root / 'resources/app.asar'
    if archive.is_file():
        try:
            package = json.loads(core.Asar(archive).read('package.json'))
            names = [str(package.get(k, '')).casefold() for k in ['name', 'productName']]
            return 'desktop' if any(n in {'codex', 'codex-desktop', '@openai/codex', '@openai/codex-desktop'} for n in names) else 'unknown'
        except (OSError, ValueError, KeyError):
            return 'unknown'
    return 'other'


def own_app_processes(scope):
    # Read only identity/role information. Full command lines (which may contain
    # private text) are never returned or logged. Other users are excluded first.
    script = '$sid=' + quote_ps(scope['sid']) + ';$session=' + str(int(scope['sessionId'])) + ';$rows=@();'
    script += '$items=@(Get-CimInstance Win32_Process -Filter "Name=\'ChatGPT.exe\' OR Name=\'Codex.exe\'" -ErrorAction Stop);'
    script += "foreach($item in $items){$owner=Invoke-CimMethod -InputObject $item -MethodName GetOwnerSid -ErrorAction SilentlyContinue;$known=($null -ne $owner -and $owner.ReturnValue -eq 0);if($known){if($owner.Sid -ne $sid){continue}}elseif($item.SessionId -ne $session){continue};"
    script += "$helper=([string]$item.CommandLine -match '(?i)(?:^|\\s)\"?--type(?:=|\\s)' -or [string]$item.CommandLine -match '(?i)(?:^|\\s)\"?--crashpad-handler(?:\\s|$)');"
    script += '$rows += [pscustomobject]@{pid=[int]$item.ProcessId;sessionId=[int]$item.SessionId;path=[string]$item.ExecutablePath;name=[string]$item.Name;ownerKnown=$known;helper=$helper}};'
    script += '[pscustomobject]@{processes=@($rows)} | ConvertTo-Json -Depth 4 -Compress'
    result = powershell(script)
    if result.returncode:
        raise ValueError('Could not check Codex processes for your Windows account. Nothing was started or stopped.')
    rows = json.loads(result.stdout)['processes']
    identities = {}
    for row in rows:
        path = row['path']
        if row['helper']:
            row.update(kind='helper', reason='Chromium child; not a desktop main process')
        elif path and re.search(r'[\\/]resources[\\/]codex\.exe$', path, re.I):
            row.update(kind='cli', reason='Bundled Codex command-line process')
        else:
            try:
                if path not in identities:
                    identities[path] = desktop_identity(path) if path else 'unknown'
                identity = identities[path]
            except (OSError, UnicodeError):
                identity = 'unknown'
            if identity == 'desktop' and row['ownerKnown']:
                row.update(kind='desktop', reason='Your Codex desktop main process; it may be hidden or in another RDP session')
            elif identity == 'unknown' or (identity == 'desktop' and not row['ownerKnown']):
                row.update(kind='unknown', reason='Desktop identity or process owner could not be verified')
            else:
                row.update(kind='other', reason='CLI, another app, or an isolated diagnostic; not your Codex desktop')
    return rows


def process_details(rows):
    return '\n'.join(f"PID {r['pid']} | Windows session {r['sessionId']} | {r['path'] or '(path unavailable)'}" for r in rows)


def running_own_apps(scope):
    rows = own_app_processes(scope)
    unknown = [row for row in rows if row['kind'] == 'unknown']
    if unknown:
        raise ValueError('Could not verify a desktop-like process or its owner:\n' + process_details(unknown) + '\nRun Diagnose-Processes.cmd. Nothing was started or stopped.')
    return sum(row['kind'] == 'desktop' for row in rows)


def require_closed_desktop(scope):
    rows = own_app_processes(scope)
    blocking = [row for row in rows if row['kind'] in {'desktop', 'unknown'}]
    if blocking:
        raise ValueError('Codex desktop may still be running in the background or another RDP session:\n' + process_details(blocking) + '\nRun Diagnose-Processes.cmd for details. Nothing was stopped; CLI and Chromium helpers do not block launch.')


def diagnose_processes(scope):
    rows = own_app_processes(scope)
    for row in rows:
        print(f"[{row['kind']}] " + process_details([row]) + '\n  ' + row['reason'])
    count = sum(row['kind'] in {'desktop', 'unknown'} for row in rows)
    print(f'{count} blocking desktop/unknown process(es). This diagnostic does not stop any process.')


def launch_environment(scope, runtime):
    env = os.environ.copy()
    env.update(USERPROFILE=scope['profile'], HOME=scope['profile'], LOCALAPPDATA=scope['localAppData'], APPDATA=scope['appData'],
        CODEX_HOME=scope['codexHome'], CODEX_PRIMARY_RUNTIME_ROOT=runtime['root'], CODEX_PRIMARY_RUNTIME_BUNDLE_VERSION=runtime['bundleVersion'],
        CODEX_PRIMARY_RUNTIME_NODE=runtime['node'], CODEX_PRIMARY_RUNTIME_NODE_MODULES=runtime['nodeModules'], CODEX_PRIMARY_RUNTIME_PYTHON=runtime['python'])
    if scope['userDataOverride']:
        env['CODEX_ELECTRON_USER_DATA_PATH'] = scope['userDataOverride']
    else:
        env.pop('CODEX_ELECTRON_USER_DATA_PATH', None)
    return env


def packages():
    result = powershell("Get-AppxPackage -Name '*Codex*' | Select-Object Name,Version,InstallLocation,Architecture | ConvertTo-Json -Compress")
    if result.returncode or not result.stdout.strip():
        return []
    value = json.loads(result.stdout)
    return value if isinstance(value, list) else [value]


def app_candidates(items):
    candidates = []
    for item in items:
        if item.get('Name') == 'OpenAI.Codex' and item.get('InstallLocation'):
            candidates.append(Path(item['InstallLocation']) / 'app')
    base = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / 'AppData/Local')))
    candidates += [base / 'Programs/ChatGPT', base / 'Programs/Codex']
    return list(dict.fromkeys(candidates))


def machine_type(executable):
    with Path(executable).open('rb') as stream:
        if stream.read(2) != b'MZ':
            raise ValueError('The selected app is not a Windows executable.')
        stream.seek(0x3c)
        offset = struct.unpack('<I', stream.read(4))[0]
        stream.seek(offset)
        if stream.read(4) != b'PE\0\0':
            raise ValueError('Invalid executable header.')
        return struct.unpack('<H', stream.read(2))[0]


def validate_source(source, compatibility=None):
    cfg = compatibility or COMPAT
    source = Path(source).resolve()
    if source.is_relative_to(KIT) or KIT.is_relative_to(source):
        raise ValueError('Keep this kit outside the official app folder and choose the official installed app as the source.')
    archive = core.Asar(source / 'resources/app.asar')
    version = json.loads(archive.read('package.json')).get('version')
    if version != cfg['appVersion']:
        raise ValueError(f"Unsupported app version: {version}. This kit supports {cfg['appVersion']}. No app files were changed.")
    if machine_type(source / 'ChatGPT.exe') != 0x8664:
        raise ValueError('This kit supports the Windows x64 build only.')
    baseline = {name: core.sha(source / name) for name in cfg['originalSHA256']}
    if baseline != cfg['originalSHA256']:
        raise ValueError('The installed build differs from the tested official build, or was already patched. Nothing was changed.')
    # Check renderer signatures before creating any copy or changing any file.
    webview = core.Asar(source / 'resources/webview.asar')
    web_changes, hooks = core.plan_changes(webview)
    archives = {'resources/app.asar': archive, 'resources/webview.asar': webview}
    changes = {'resources/app.asar': core.plan_runtime_changes(archive), 'resources/webview.asar': web_changes}
    return source, archives, baseline, changes, hooks


def find_source(items, explicit=None):
    if explicit:
        return validate_source(explicit)
    errors = []
    for candidate in app_candidates(items):
        if not (candidate / 'resources/app.asar').is_file():
            continue
        try:
            return validate_source(candidate)
        except (OSError, ValueError) as error:
            errors.append(str(error))
    raise ValueError('\n'.join(errors) if errors else 'Official Codex/ChatGPT app was not found. Install and open it once, then retry; or use --app-dir.')


def runtime_info(root):
    root = Path(root).resolve()
    metadata = json.loads((root / 'runtime.json').read_text(encoding='utf-8'))
    if metadata.get('targetPlatform') != 'win32' or metadata.get('targetArch') != 'x64':
        raise ValueError('Bundled runtime must target Windows x64.')
    files = {
        'node': 'dependencies/node/bin/node.exe',
        'nodeModules': 'dependencies/node/node_modules',
        'python': 'dependencies/python/python.exe',
        'powershell': 'dependencies/native/powershell/pwsh.exe',
    }
    for name, relative in files.items():
        if not (root / relative).exists():
            raise ValueError(f'Bundled runtime is incomplete: {relative}')
    if not metadata.get('bundleVersion'):
        raise ValueError('Bundled runtime version was not found.')
    return {'root': str(root), 'bundleVersion': metadata['bundleVersion'],
        **{name: str(root / relative) for name, relative in files.items()}}


def version_key(item):
    try:
        return tuple(int(v) for v in str(item.get('Version', '')).split('.'))
    except ValueError:
        return ()


def find_runtime(items, explicit=None):
    if explicit:
        return runtime_info(explicit)
    candidates = [Path(item['InstallLocation']) for item in sorted(items, key=version_key, reverse=True)
        if str(item.get('Name', '')).startswith('OpenAI.CodexPrimaryRuntime') and item.get('InstallLocation')]
    candidates.append(Path.home() / '.cache/codex-runtimes/codex-primary-runtime')
    for candidate in candidates:
        try:
            return runtime_info(candidate)
        except (OSError, ValueError):
            continue
    raise ValueError('A complete installed Codex primary runtime was not found. Open the official app and let its components finish installing, or use --runtime-dir.')


def quote_ps(value):
    return "'" + str(value).replace("'", "''") + "'"


def copy_path(value):
    # Windows can reject deep bundled node_modules when LongPathsEnabled is 0.
    # Extended-length paths handle the copy without changing system policy.
    value = str(Path(value).resolve())
    if value.startswith('\\\\?\\'):
        return value
    if value.startswith('\\\\'):
        return '\\\\?\\UNC\\' + value[2:]
    return '\\\\?\\' + value


def shortcut(scope=None):
    target = KIT / 'Start-RTL.cmd'
    scope = scope or user_scope()
    desktop = Path(scope['desktop']).resolve()
    if not desktop.is_relative_to(Path(scope['profile']).resolve()):
        raise ValueError('Desktop is outside your private Windows profile. Use Start-RTL.cmd; no shortcut was written.')
    destination = desktop / 'Codex RTL.lnk'
    links.write_shortcut(destination, target, KIT, APP / 'Codex.exe')
    print('Desktop shortcut: ' + str(destination))


def verify(scope=None):
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    if Path(manifest['copy']).resolve() != APP.resolve():
        raise ValueError('This installed kit was moved. Put the folder back in its original location before launching.')
    validate_owner(manifest, scope or user_scope())
    # This is an independent, verified copy. Windows Store updates may remove
    # the original source directory; it is required only while building.
    for name, expected in manifest['copyFilesSHA256'].items():
        if core.sha(APP / name) != expected:
            raise ValueError('The local copy changed: ' + name + '; launch was cancelled.')
    for name, expected in manifest['patchFilesSHA256'].items():
        if core.sha(KIT / name) != expected:
            raise ValueError('Patch files differ from the installed kit. Use a fresh extracted folder.')
    try:
        runtime = runtime_info(manifest['runtime']['root'])
    except (OSError, ValueError):
        runtime = find_runtime(packages())
    return manifest, runtime


def install(source_details, runtime, no_shortcut=False, scope=None):
    source, archives, baseline, changes, hooks = source_details
    if MANIFEST.exists():
        verify(scope)
        print('This extracted kit is already installed and verified.')
        if not no_shortcut:
            shortcut(scope)
        return
    stage = LOCAL / 'staging'
    for path in [stage, APP]:
        if not path.resolve().is_relative_to(KIT) or path.exists():
            raise ValueError(f'Destination exists or is outside this kit: {path}. Use a fresh extracted folder; nothing was deleted.')
    scope = scope or user_scope()
    LOCAL.mkdir(exist_ok=True)
    print('Copying the official app into this kit. The original is not modified...', flush=True)
    shutil.copytree(copy_path(source), copy_path(stage))
    executable = (source / 'ChatGPT.exe').read_bytes()
    for relative, archive in archives.items():
        pending = stage / (relative + '.pending')
        archive.write_copy(pending, changes[relative])
        rebuilt = core.Asar(pending)
        for name, data in changes[relative].items():
            if rebuilt.read(name) != data:
                raise RuntimeError('Archive verification failed: ' + name)
        executable = core.synchronized_executable(executable, archive.header_hash(), rebuilt.header_hash())
        pending.replace(stage / relative)
    (stage / 'ChatGPT.exe').write_bytes(executable)
    core.verify_original(source, baseline)
    if core.sha(stage / 'Codex.exe') != baseline['Codex.exe']:
        raise RuntimeError('Unexpected change to the copied launcher.')
    stage.rename(APP)
    manifest = {'patchVersion': COMPAT['patchVersion'], 'appVersion': COMPAT['appVersion'],
        'installerRevision': 4, 'windowsUser': {'sid': scope['sid'], 'profile': scope['profile']},
        'createdAt': datetime.now(timezone.utc).isoformat(), 'source': str(source), 'copy': str(APP),
        'originalSHA256': baseline, 'patchedArchiveSHA256': core.sha(APP / 'resources/webview.asar'),
        'patchedAppArchiveSHA256': core.sha(APP / 'resources/app.asar'),
        'copyExecutableSHA256': core.sha(APP / 'ChatGPT.exe'),
        'copyFilesSHA256': {name: core.sha(APP / name) for name in baseline},
        'patchedAssets': list(changes['resources/webview.asar']),
        'patchedNativeAssets': list(changes['resources/app.asar']), 'hooks': hooks,
        'originalVerifiedUnchanged': True, 'integrityEnforced': True, 'copyVendorSignatureValid': False,
        'primaryRuntime': runtime['root'], 'runtime': runtime,
        'patchFilesSHA256': {name: core.sha(KIT / name) for name in ['rtl-engine.js', 'rtl-svg.js', 'rtl-runtime.js', 'patch_core.py', 'portable.py', 'windows_shortcut.py', 'compatibility.json', 'Install-RTL.cmd', 'Start-RTL.cmd', 'Check-Version.cmd', 'Verify-RTL.cmd']}}
    MANIFEST.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    verify(scope)
    print('Installed and verified. Original app unchanged.')
    if not no_shortcut:
        shortcut(scope)
    print('Close the desktop app fully, then use Start-RTL.cmd or the Desktop shortcut.')


def launch(scope=None):
    scope = scope or user_scope()
    manifest, runtime = verify(scope)
    require_closed_desktop(scope)
    env = launch_environment(scope, runtime)
    subprocess.Popen([str(APP / 'ChatGPT.exe'), '--disk-cache-dir=' + str(LOCAL / 'browser-cache')], cwd=str(APP), env=env,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    print('Started Codex RTL 0.3.1.')


def main():
    for stream in [sys.stdout, sys.stderr]:
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['check', 'install', 'launch', 'verify', 'update', 'rollback', 'processes'])
    parser.add_argument('--app-dir', type=Path)
    parser.add_argument('--runtime-dir', type=Path)
    parser.add_argument('--no-shortcut', action='store_true')
    args = parser.parse_args()
    if os.name != 'nt' or sys.version_info < (3, 11):
        parser.error('Windows and Python 3.11+ are required (the Codex bundled Python is supported).')
    try:
        scope = user_scope()
        import auto_update
        auto_update.Manager(sys.modules[__name__], scope).main(args)
        return 0
        if args.action == 'launch':
            launch(scope)
        elif args.action == 'verify':
            verify(scope); print('Verified: your independent copy matches its build and belongs to your Windows account.')
        else:
            items = packages()
            source = find_source(items, args.app_dir)
            runtime = find_runtime(items, args.runtime_dir)
            if args.action == 'check':
                print(json.dumps({'supported': True, 'scope': 'current Windows account only', 'profile': scope['profile'], 'codexHome': scope['codexHome'], 'elevated': scope['elevated'], 'appVersion': COMPAT['appVersion'], 'appDirectory': str(source[0]), 'runtime': runtime}, indent=2))
            else:
                install(source, runtime, args.no_shortcut, scope)
    except Exception as error:
        print('ERROR: ' + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
