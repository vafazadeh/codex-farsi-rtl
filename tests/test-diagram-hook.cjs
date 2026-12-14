const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const kit=path.resolve(__dirname,'..'),manifest=JSON.parse(fs.readFileSync(path.join(kit,'build-manifest.json'),'utf8'));
function read(filename,name){const fd=fs.openSync(filename,'r'),p=Buffer.alloc(16);fs.readSync(fd,p,0,16,0);const b=Buffer.alloc(p.readUInt32LE(12));fs.readSync(fd,b,0,b.length,16);let h=JSON.parse(b);for(const n of name.split('/'))h=h.files[n];const value=Buffer.alloc(h.size);fs.readSync(fd,value,0,value.length,8+p.readUInt32LE(4)+Number(h.offset));fs.closeSync(fd);return value.toString();}
const asset='webview/assets/async/5473.5d9a77a123.js';
const original=read(path.join(manifest.source,'resources/webview.asar'),asset),copy=read(path.join(manifest.copy,'resources/webview.asar'),asset);
const hook='globalThis.__codexFarsiRtlSvg?.apply(f);';
assert.equal(copy.split(hook).length-1,1);
assert.equal(copy.replace(hook,''),original);
const expression=/e\.replaceChildren\(f\);globalThis\.__codexFarsiRtlSvg\?\.apply\(f\);/.exec(copy)?.[0];assert(expression);
const calls=[],f={isConnected:false};
const context={f,e:{replaceChildren(node){assert.equal(node,f);node.isConnected=true;calls.push('mount');}},globalThis:{__codexFarsiRtlSvg:{apply(node){assert.equal(node,f);assert(node.isConnected);calls.push('labels');}}}};
vm.runInNewContext(expression,context);assert.deepEqual(calls,['mount','labels']);
vm.runInNewContext(expression,{f:{},e:{replaceChildren(){}},globalThis:{}});
const svg=fs.readFileSync(path.join(kit,'rtl-svg.js'),'utf8');
for(const name of ['webview/assets/codex-farsi-rtl.js','webview/assets/async/400187.2ef54b8a93.js'])assert(read(path.join(manifest.copy,'resources/webview.asar'),name).includes(svg));
fs.writeFileSync(path.join(kit,'diagram-hook-test-report.json'),JSON.stringify({passed:true,scope:'Exact copied app mount call executes after insertion; remainder of diagram component unchanged; same SVG adapter present in both entry payloads.'},null,2));
console.log('PASS Actual copied diagram mount invokes the scoped adapter after insertion; no other component code changed.');
