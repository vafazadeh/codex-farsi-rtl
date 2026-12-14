/* Test-only: evaluate standalone ESM registration, never invoke factories. */
const vm=require('node:vm');
let source='';process.stdin.setEncoding('utf8');process.stdin.on('data',v=>source+=v);
process.stdin.on('end',async()=>{try{
 const chunk=new vm.SourceTextModule(source,{context:vm.createContext({}),initializeImportMeta:m=>{m.url='file:///isolated-fixture.js'}});
 await chunk.link(()=>{throw Error('Application entry imports are excluded from smoke registration')});
 await chunk.evaluate({timeout:5000});
 const factories=Object.fromEntries(Object.entries(chunk.namespace.__webpack_modules__).map(([id,f])=>[id,Function.prototype.toString.call(f)]));
 process.stdout.write(JSON.stringify(factories));
}catch(error){process.stderr.write(String(error.stack||error));process.exitCode=1}});
