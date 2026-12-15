"""Follow signed, installed Codex builds; activate only verified generations."""
import contextlib
from datetime import datetime, timezone
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

import adaptive_patch
import native_smoke

SOURCE_FILES = ['portable.py','auto_update.py','adaptive_patch.py','native_smoke.py','inspect-modules.cjs',
    'patch_core.py','windows_shortcut.py','rtl-engine.js','rtl-runtime.js','rtl-svg.js','smoke/check.mjs','smoke/index.html','smoke/inspect-chunk.cjs']
COPY_FILES = ['ChatGPT.exe','Codex.exe','resources/app.asar','resources/webview.asar','resources/owl-app.ini']


def atomic_json(path, value):
    path=Path(path);pending=path.with_suffix(path.suffix+'.pending')
    with pending.open('w',encoding='utf-8') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2);stream.flush();os.fsync(stream.fileno())
    os.replace(pending,path)


class Manager:
    def __init__(self,p,scope):
        self.p=p;self.scope=scope;self.kit=p.KIT;self.local=self.kit/'local'
        self.local.mkdir(exist_ok=True);self.versions=self.local/'versions';self.versions.mkdir(exist_ok=True)
        self.pointer=self.local/'active.json';self.failures=self.local/'failures.json'

    @contextlib.contextmanager
    def lock(self):
        with (self.local/'update.lock').open('a+b') as stream:
            stream.seek(0,2)
            if stream.tell()==0:stream.write(b'0');stream.flush()
            stream.seek(0)
            try:msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:raise ValueError('Another RTL update is running. Wait for it to finish and retry.')
            try:yield
            finally:stream.seek(0);msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)

    def generation(self,key):
        if not isinstance(key,str) or not re.fullmatch(r'[0-9a-f]{24}',key):raise ValueError('Invalid generation key.')
        path=self.versions/key
        if not path.resolve().is_relative_to(self.versions.resolve()) or path.is_symlink():raise ValueError('Invalid generation path.')
        return path

    def state(self):
        if not self.pointer.exists():return {}
        value=json.loads(self.pointer.read_text(encoding='utf-8'));self.p.validate_owner(value,self.scope)
        return value

    def verify(self,key):
        folder=self.generation(key);manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        self.p.validate_owner(manifest,self.scope)
        if manifest.get('state')!='ready' or manifest.get('key')!=key or not manifest.get('smoke',{}).get('passed'):
            raise ValueError('Generation did not complete verification.')
        for name in COPY_FILES:
            if self.p.core.sha(folder/'app'/name)!=manifest['copyFilesSHA256'][name]:raise ValueError('Generation file changed: '+name)
        return manifest,folder/'app'

    def source(self,items,explicit=None):
        candidates=([Path(explicit)] if explicit else self.p.app_candidates(sorted(items,key=self.p.version_key,reverse=True)))
        root=next((x.resolve() for x in candidates if (x/'resources/app.asar').is_file()),None)
        if root is None:raise ValueError('Official Codex was not found. Open the installed app once and retry.')
        if root.is_relative_to(self.kit) or self.kit.is_relative_to(root):raise ValueError('Select the official installed app outside this kit.')
        if self.p.machine_type(root/'ChatGPT.exe')!=0x8664:raise ValueError('Only Windows x64 is supported.')
        quoted=self.p.quote_ps(str(root/'ChatGPT.exe'))
        result=self.p.powershell("Import-Module (Join-Path $PSHOME 'Modules/Microsoft.PowerShell.Security/Microsoft.PowerShell.Security.psd1');$s=Get-AuthenticodeSignature -LiteralPath "+quoted+';[pscustomobject]@{status=[string]$s.Status;subject=$s.SignerCertificate.Subject}|ConvertTo-Json -Compress')
        if result.returncode:raise ValueError('Windows could not verify the official signature: '+result.stderr[-500:])
        signature=json.loads(result.stdout) if result.returncode==0 and result.stdout.strip() else {}
        if signature.get('status')!='Valid' or not re.search(r'(?:^|, )O="?OpenAI OpCo, LLC"?(?:,|$)',signature.get('subject','')):
            raise ValueError('Official app signature is not valid for OpenAI. No copy was built.')
        archive=self.p.core.Asar(root/'resources/app.asar');web=self.p.core.Asar(root/'resources/webview.asar')
        exe=(root/'ChatGPT.exe').read_bytes()
        for a in [archive,web]:
            if exe.count(a.header_hash().encode())!=1:raise ValueError('Official ASAR integrity reference changed.')
        baseline={name:self.p.core.sha(root/name) for name in COPY_FILES}
        fingerprint={name:self.p.core.sha(self.kit/name) for name in SOURCE_FILES}
        key=hashlib.sha256(json.dumps([baseline,fingerprint],sort_keys=True).encode()).hexdigest()[:24]
        return root,baseline,fingerprint,key,json.loads(archive.read('package.json'))['version']

    def build(self,root,baseline,fingerprint,key,version,runtime):
        folder=self.generation(key)
        if folder.exists():
            self.verify(key);return
        # A failed/interrupted stage is retained for diagnosis. A fresh stage is
        # used on retry; neither the active generation nor source is overwritten.
        stage=self.versions/(key+'.building-'+str(time.time_ns()));stage.mkdir()
        archives,changes,hooks,meta=adaptive_patch.plan(self.p.core,root,runtime,self.kit,stage/'inspection')
        scripts=[{'file':asset,'source':data.decode('utf-8')} for edits in changes.values() for asset,data in edits.items() if asset.endswith('.js')]
        result=subprocess.run([runtime['node'],'--experimental-vm-modules',str(self.kit/'inspect-modules.cjs')],
            input=json.dumps({'syntaxOnly':True,'files':scripts}),capture_output=True,encoding='utf-8',timeout=90)
        if result.returncode or json.loads(result.stdout).get('checked')!=len(scripts):
            raise ValueError('Patched JavaScript syntax failed: '+result.stderr[-1000:])
        print('Building Codex '+version+' in a separate folder...',flush=True)
        app=stage/'app';shutil.copytree(self.p.copy_path(root),self.p.copy_path(app))
        executable=(root/'ChatGPT.exe').read_bytes()
        for relative,archive in archives.items():
            pending=app/(relative+'.pending');archive.write_copy(pending,changes[relative]);rebuilt=self.p.core.Asar(pending)
            for asset,data in changes[relative].items():
                if rebuilt.read(asset)!=data:raise ValueError('Archive read-back failed: '+asset)
            executable=self.p.core.synchronized_executable(executable,archive.header_hash(),rebuilt.header_hash())
            pending.replace(app/relative)
        (app/'ChatGPT.exe').write_bytes(executable)
        self.p.core.verify_original(root,baseline)
        smoke=native_smoke.run(self.p,app,meta,stage,self.kit)
        if not smoke.get('passed'):raise ValueError('Native smoke test failed: '+str(smoke))
        self.p.core.verify_original(root,baseline)
        if {name:self.p.core.sha(self.kit/name) for name in SOURCE_FILES}!=fingerprint:
            raise ValueError('Patch source changed during the build. Candidate was not activated.')
        manifest={'state':'ready','key':key,'appVersion':version,'patchVersion':'0.3.3','source':str(root),
            'windowsUser':{'sid':self.scope['sid'],'profile':self.scope['profile']},'runtime':runtime,
            'originalSHA256':baseline,'patchFilesSHA256':fingerprint,'copyFilesSHA256':{name:self.p.core.sha(app/name) for name in COPY_FILES},
            'smoke':smoke,'layout':meta,'integrityEnforced':True,'copyVendorSignatureValid':False}
        atomic_json(stage/'manifest.json',manifest);stage.rename(folder);self.verify(key)

    def activate(self,key,state):
        self.verify(key)
        atomic_json(self.pointer,{'active':key,'previous':state.get('active'),'windowsUser':{'sid':self.scope['sid'],'profile':self.scope['profile']}})

    def update(self,items,explicit=None,runtime_dir=None,retry=False):
        state=self.state();active=state.get('active')
        try:
            root,baseline,fingerprint,key,version=self.source(items,explicit)
            if active==key or (state.get('held')==key and not retry):
                self.verify(active);return active
            failures=json.loads(self.failures.read_text()) if self.failures.exists() else {}
            if key in failures and not retry:raise ValueError('This exact update previously failed: '+failures[key]+'. Run Update-RTL.cmd to retry.')
            runtime=self.p.find_runtime(items,runtime_dir)
            try:self.build(root,baseline,fingerprint,key,version,runtime)
            except Exception as error:
                failures[key]=str(error);atomic_json(self.failures,failures);raise
            self.activate(key,state);print('Activated verified Codex '+version+'. Previous copy retained.')
            return key
        except Exception as error:
            if not active:raise
            self.verify(active)
            print('Update was not activated: '+str(error)+'\nUsing the previous verified copy.',file=sys.stderr)
            if retry:raise
            return active

    def rollback(self):
        state=self.state();previous=state.get('previous')
        if not previous:raise ValueError('No previous automatic generation is available. The old 0.2.3 kit is also retained separately.')
        self.verify(previous)
        atomic_json(self.pointer,{'active':previous,'previous':state['active'],'held':state['active'],'windowsUser':state['windowsUser']})
        print('Rolled back. The rejected generation will not be automatically reapplied.')

    def shortcut(self,key):
        _,app=self.verify(key);desktop=Path(self.scope['desktop']).resolve()
        if not desktop.is_relative_to(Path(self.scope['profile']).resolve()):raise ValueError('Use Start-RTL.cmd; Desktop is outside your profile.')
        self.p.links.write_shortcut(desktop/'Codex RTL.lnk',self.kit/'Start-RTL.cmd',self.kit,app/'Codex.exe')

    def start_verified_app(self,manifest,app,runtime):
        env=self.p.launch_environment(self.scope,runtime)
        logs=self.local/'logs';logs.mkdir(exist_ok=True)
        log_path=logs/'startup.log'
        args=[str(app/'ChatGPT.exe'),'--disk-cache-dir='+str(self.local/'browser-cache')]
        with log_path.open('a',encoding='utf-8') as log:
            log.write('\n'+datetime.now(timezone.utc).isoformat()+' | Starting Codex '+manifest['appVersion']+'\n');log.flush()
            process=subprocess.Popen(args,cwd=str(app),env=env,stdout=log,stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            try:code=process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                print('Started verified Codex '+manifest['appVersion']);return
        if code==0:
            # A successful single-instance handoff/relaunch may replace the
            # original PID. Accept only the same verified desktop executable.
            expected=(app/'ChatGPT.exe').resolve()
            if any(row['kind']=='desktop' and row['path'] and Path(row['path']).resolve()==expected
                   for row in self.p.own_app_processes(self.scope)):
                print('Opened verified Codex '+manifest['appVersion']);return
        raise ValueError(f'Codex closed during startup (exit code {code}). Details: {log_path}. No other process was stopped.')

    def main(self,args):
        with self.lock():
            if args.action=='processes':self.p.diagnose_processes(self.scope);return
            if args.action=='rollback':self.rollback();return
            if args.action=='verify':
                m,_=self.verify(self.state()['active']);print('Verified Codex '+m['appVersion']);return
            items=self.p.packages()
            if args.action=='check':
                root,_,_,key,version=self.source(items,args.app_dir)
                print(json.dumps({'installedVersion':version,'source':str(root),'generation':key,'active':self.state().get('active'),'policy':'follow installed, signed, compatible builds; test before activation'},indent=2));return
            key=self.update(items,args.app_dir,args.runtime_dir,retry=args.action in ['update','install'])
            if args.action=='install' and not args.no_shortcut:self.shortcut(key)
            if args.action=='launch':
                manifest,app=self.verify(key)
                self.p.require_closed_desktop(self.scope)
                runtime=self.p.find_runtime(items,args.runtime_dir)
                self.start_verified_app(manifest,app,runtime)
