/* Registers trusted installed-app module factories without invoking them. */
const fs=require('node:fs'),vm=require('node:vm');
let input='';process.stdin.setEncoding('utf8');process.stdin.on('data',v=>input+=v);process.stdin.on('end',()=>{
 try{
  const {files,ids,syntaxOnly}=JSON.parse(input),results=[];
  if(syntaxOnly){const context=vm.createContext({});for(const entry of files)new vm.SourceTextModule(entry.source,{context,identifier:entry.file});process.stdout.write(JSON.stringify({checked:files.length}));return;}
  for(const entry of files){
   const source=fs.readFileSync(entry.path,'utf8');
   const code=source.replace(/\bexport const (__rspack_esm_ids|__webpack_modules__)=/g,'var $1=');
   const registry=new vm.Script(code+'\n;__webpack_modules__',{filename:entry.file}).runInNewContext({},{timeout:5000});
   for(const id of ids){const fn=registry[id];if(typeof fn!=='function')continue;const text=Function.prototype.toString.call(fn),args=/^[^{]*?\(([^)]*)\)\s*\{/.exec(text)?.[1]?.split(',');if(!args||args.length!==3||!args.every(a=>/^[$\w]+$/.test(a)))throw Error('Unsupported factory arguments: '+id);results.push({file:entry.file,id,args,source:text});}
  }
  process.stdout.write(JSON.stringify(results));
 }catch(error){process.stderr.write(String(error.stack||error));process.exitCode=1;}
});
