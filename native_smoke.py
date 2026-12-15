"""Hidden, isolated OWL fixture. Production bootstrap/account never run."""
import functools
import hashlib
import http.server
import json
from pathlib import Path
import re
import subprocess
import threading
import time
from urllib.parse import unquote, urlsplit


def run(p,app,meta,folder,kit):
    app=Path(app);folder=Path(folder);kit=Path(kit)
    web=p.core.Asar(app/'resources/webview.asar')
    runtime=p.find_runtime(p.packages());registered={}
    parser={'process':None,'log':None};parser_lock=threading.Lock()
    def inspect_source(value):
        # One isolated registration worker avoids starting Node for every chunk.
        # Sources are integrity-checked above; module factories are not invoked.
        with parser_lock:
            if parser['process'] is None:
                parser['log']=(folder/'fixture-parser.log').open('w',encoding='utf-8')
                parser['process']=subprocess.Popen([runtime['node'],'--experimental-vm-modules',str(kit/'smoke/inspect-chunk.cjs'),'--stream'],
                    stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=parser['log'],text=True,encoding='utf-8',
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            worker=parser['process'];worker.stdin.write(json.dumps({'source':value.decode('utf-8')})+'\n');worker.stdin.flush()
            line=worker.stdout.readline()
            if not line:raise ValueError('Fixture module worker exited; see fixture-parser.log')
            result=json.loads(line)
            if not result.get('ok'):raise ValueError(result.get('error','Fixture registration failed'))
            return json.dumps(result['factories']).encode()
    renderer_count=sum(row['id']=='JcEh' for row in meta['native'])
    timeout_ms=max(45000,min(180000,20000+renderer_count*8000))
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            path=unquote(urlsplit(self.path).path)
            try:
                if path=='/':value=(kit/'smoke/index.html').read_bytes();mime='text/html'
                elif path=='/check.mjs':value=(kit/'smoke/check.mjs').read_bytes();mime='text/javascript'
                elif path=='/meta.json':value=json.dumps(meta).encode();mime='application/json'
                elif path=='/progress':
                    with (folder/'smoke-progress.log').open('a',encoding='utf-8') as trace:trace.write(urlsplit(self.path).query[:500]+'\n')
                    value=b'ok';mime='text/plain'
                elif path in ['/rtl-engine.js','/rtl-svg.js','/rtl-runtime.js']:value=(kit/path[1:]).read_bytes();mime='text/javascript'
                elif path.startswith(('/original/','/patched/')):
                    mode,asset=path[1:].split('/',1)
                    if not asset.startswith('webview/assets/') or not asset.endswith('.js'):raise ValueError('Asset refused')
                    if mode=='original' and asset in meta['originalWebEntries']:
                        entry=meta['originalWebEntries'][asset]
                        with web.path.open('rb') as stream:stream.seek(web.start+int(entry['offset']));value=stream.read(entry['size'])
                        if hashlib.sha256(value).hexdigest()!=entry['integrity']['hash']:raise ValueError('Original fixture integrity failed')
                    else:
                        value=web.read(asset)
                        if hashlib.sha256(value).hexdigest()!=web.entry(asset).get('integrity',{}).get('hash'):raise ValueError('Fixture asset integrity failed')
                    cache_key=(mode,asset)
                    if cache_key not in registered:
                        registered[cache_key]=inspect_source(value)
                    value=registered[cache_key];mime='application/json'
                else:raise ValueError('Unknown fixture path')
                self.send_response(200);self.send_header('Content-Type',mime+'; charset=utf-8');self.send_header('Content-Length',str(len(value)));self.end_headers();self.wfile.write(value)
            except (OSError,ValueError,KeyError):self.send_error(404)
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    origin=f'http://127.0.0.1:{server.server_address[1]}'
    archive=app/'resources/app.asar';backup=app/'resources/app.production.asar';probe=app/'resources/app.probe.asar'
    ini=app/'resources/owl-app.ini';exe=app/'ChatGPT.exe';report=folder/'smoke-report.json';profile=folder/'smoke-profile'
    if backup.exists():raise ValueError('A diagnostic backup already exists.')
    if report.exists():report.unlink()
    original_ini=ini.read_bytes();original_exe=exe.read_bytes();original_archive=p.core.sha(archive)
    bootstrap=r'''
const fs=require('fs'),{app,BrowserWindow,session}=require('electron');
const report=__REPORT__,origin=__ORIGIN__;
const save=value=>fs.writeFileSync(report,JSON.stringify(value,null,2));
app.setPath('userData',__PROFILE__);app.setName('Codex RTL Isolated Smoke');
let timedOut=false;
const timeout=setTimeout(()=>{timedOut=true;save({passed:false,error:'Native fixture timeout; see smoke-progress.log'});app.exit(2)},__TIMEOUT__);
app.whenReady().then(async()=>{
 session.defaultSession.webRequest.onBeforeRequest((details,done)=>done({cancel:!details.url.startsWith(origin+'/')&&!details.url.startsWith('data:')}));
 const win=new BrowserWindow({show:false,width:1100,height:850,webPreferences:{contextIsolation:true,nodeIntegration:false,sandbox:true,backgroundThrottling:false}});
 await win.loadURL(origin+'/');
 const result=await win.webContents.executeJavaScript(`(async()=>{
  for(let i=0;i<__POLL_COUNT__&&!window.smokeResult;i++)await new Promise(r=>setTimeout(r,100));
  if(!window.smokeResult)throw Error('Fixture did not finish');return window.smokeResult;
 })()`);
 save({...result,userAgent:win.webContents.getUserAgent(),scope:'Isolated hidden fixture; no production app bootstrap, account, profile, updater or IPC.'});
 clearTimeout(timeout);win.destroy();app.quit();
}).catch(error=>{if(!timedOut)save({passed:false,error:String(error.stack||error)});app.exit(2)});
'''.replace('__REPORT__',json.dumps(str(report))).replace('__PROFILE__',json.dumps(str(profile))).replace('__ORIGIN__',json.dumps(origin)).replace('__TIMEOUT__',str(timeout_ms)).replace('__POLL_COUNT__',str(timeout_ms//100))
    a=p.core.Asar(archive);a.write_copy(probe,{'.vite/build/early-bootstrap.js':bootstrap.encode()})
    probe_exe=p.core.synchronized_executable(original_exe,a.header_hash(),p.core.Asar(probe).header_hash())
    process=None
    try:
        archive.rename(backup);probe.rename(archive);exe.write_bytes(probe_exe)
        altered,n=re.subn(rb'UserDataDirectoryName=[^\r\n]+',b'UserDataDirectoryName=CodexRTLIsolatedSmoke',original_ini)
        if n!=1:raise ValueError('Isolated OWL profile contract changed.')
        ini.write_bytes(altered)
        with (folder/'smoke.log').open('w',encoding='utf-8') as log:
            process=subprocess.Popen([str(exe),'--user-data-dir='+str(profile),'--no-first-run','--no-default-browser-check','--disable-gpu'],cwd=str(app),stdout=log,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            deadline=time.monotonic()+timeout_ms/1000+10
            while time.monotonic()<deadline and process.poll() is None and not report.exists():time.sleep(.2)
            if process.poll() is None:
                try:process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);process.wait(timeout=5)
        return json.loads(report.read_text()) if report.exists() else {'passed':False,'error':'Native test did not return a report.'}
    finally:
        if process is not None and process.poll() is None:
            subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);process.wait(timeout=5)
        if backup.exists():
            if archive.exists():archive.replace(probe)
            backup.rename(archive)
        ini.write_bytes(original_ini)
        for attempt in range(40):
            try:exe.write_bytes(original_exe);break
            except PermissionError:
                if attempt==39:raise
                time.sleep(.25)
        worker=parser['process']
        if worker is not None:
            worker.stdin.close()
            try:worker.wait(timeout=5)
            except subprocess.TimeoutExpired:worker.terminate();worker.wait(timeout=5)
            worker.stdout.close();parser['log'].close()
        server.shutdown();server.server_close()
        if p.core.sha(archive)!=original_archive or ini.read_bytes()!=original_ini or exe.read_bytes()!=original_exe:raise ValueError('Candidate restoration failed. Candidate will not be activated.')
