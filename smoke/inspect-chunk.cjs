/* Test-only: evaluate standalone ESM registration, never invoke factories. */
const vm=require('node:vm');
async function inspect(source){
 const chunk=new vm.SourceTextModule(source,{context:vm.createContext({}),initializeImportMeta:m=>{m.url='file:///isolated-fixture.js'}});
 await chunk.link(()=>{throw Error('Application entry imports are excluded from smoke registration')});
 await chunk.evaluate({timeout:5000});
 return Object.fromEntries(Object.entries(chunk.namespace.__webpack_modules__).map(([id,f])=>[id,Function.prototype.toString.call(f)]));
}
if(process.argv.includes('--stream')){
 let queue=Promise.resolve();
 require('node:readline').createInterface({input:process.stdin,crlfDelay:Infinity}).on('line',line=>{
  queue=queue.then(async()=>{try{const {source}=JSON.parse(line);process.stdout.write(JSON.stringify({ok:true,factories:await inspect(source)})+'\n')}
   catch(error){process.stdout.write(JSON.stringify({ok:false,error:String(error.stack||error)})+'\n')}});
 });
}else{
 let source='';process.stdin.setEncoding('utf8');process.stdin.on('data',v=>source+=v);
 process.stdin.on('end',async()=>{try{process.stdout.write(JSON.stringify(await inspect(source)))}
  catch(error){process.stderr.write(String(error.stack||error));process.exitCode=1}});
}
