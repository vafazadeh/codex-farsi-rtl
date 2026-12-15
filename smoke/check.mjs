/* Real installed React, Markdown lexer/renderers, JSX modules and SVG renderer.
 * Account, media, app services and lazy application imports are excluded. */
try {
 const progress=stage=>fetch('/progress?stage='+encodeURIComponent(stage)).catch(()=>{});
 window.addEventListener('error',event=>{if(event.error)window.smokeResult={passed:false,error:String(event.error.stack||event.error)}});
 window.addEventListener('unhandledrejection',event=>{window.smokeResult={passed:false,error:String(event.reason?.stack||event.reason)}});
 const meta=await (await fetch('/meta.json')).json(),checks=[];
 progress('loading real React and native modules');
 const assert=(name,condition)=>{checks.push({name,passed:!!condition});if(!condition)throw Error(name)};
 const settle=()=>new Promise(r=>setTimeout(r,25));
 function loader(mode,preferred={}){
  const registry={},cache={},files=new Set();let stubs={};
  function file(path){if(files.has(path))return;files.add(path);const xhr=new XMLHttpRequest();xhr.open('GET','/'+mode+'/'+path,false);xhr.send();if(xhr.status!==200)throw Error('Fixture asset unavailable: '+path);for(const[id,source]of Object.entries(JSON.parse(xhr.responseText))){try{registry[id]=new Function(source.startsWith('function')?'return ('+source+');':'return Object.values({'+source+'})[0];')()}catch(error){throw Error(path+' module '+id+': '+error)}}}
  function req(id){if(Object.hasOwn(stubs,id))return stubs[id];if(cache[id])return cache[id].exports;if(preferred[id])file(preferred[id]);if(!registry[id])for(const path of meta.moduleIndex[id]||[]){file(path);if(registry[id])break;}if(!registry[id])throw Error('Missing fixture dependency '+id);const m={exports:{}};cache[id]=m;registry[id](m,m.exports,req);return m.exports;}
  req.d=(target,getters={},values={})=>{for(const[name,get]of Object.entries(getters))if(!Object.hasOwn(target,name))Object.defineProperty(target,name,{enumerable:true,get});for(const[name,value]of Object.entries(values))if(!Object.hasOwn(target,name))Object.defineProperty(target,name,{enumerable:true,value});};
  req.o=(o,k)=>Object.hasOwn(o,k);req.n=m=>{const f=m?.__esModule?()=>m.default:()=>m;req.d(f,{a:f});return f};req.r=o=>Object.defineProperty(o,'__esModule',{value:true});req.g=globalThis;req.j='348410';req.e=()=>Promise.reject(Error('Application lazy imports are excluded'));
  req.t=(value,mode)=>{if(mode&1)value=req(value);if(mode&8)return value;if(value&&typeof value==='object'&&((mode&4&&value.__esModule)||(mode&16&&typeof value.then==='function')))return value;const ns=Object.create(null),defs={default:()=>value};req.r(ns);if(mode&2&&value!=null&&['object','function'].includes(typeof value))for(const key of Object.getOwnPropertyNames(value))if(key!=='default'&&key!=='__esModule')defs[key]=()=>value[key];req.d(ns,defs);return ns;};
  return{req,setStubs:value=>Object.assign(stubs,value)};
 }
 const base=loader('original'),reactId=meta.native.find(x=>x.id==='JcEh').reactId,jsxId=meta.native.find(x=>x.id==='JcEh').jsxId;
 const React=base.req(reactId),DOM=base.req(meta.reactDomId),roots=new Map();
 async function render(id,value){if(!roots.has(id))roots.set(id,DOM.createRoot(document.getElementById(id)));roots.get(id).render(value);await settle();}
 const cx=(...args)=>args.flat(Infinity).filter(Boolean).map(x=>typeof x==='object'?Object.keys(x).filter(k=>x[k]).join(' '):x).join(' ');
 const basic={
  [reactId]:React,[jsxId]:base.req(jsxId),on57:{A:cx},xCr9:(items,fn)=>items.findLast(fn),
  SqqO:{sJ:()=>null,EL:()=>null},Bbed:{_:load=>React.lazy(()=>load().then(value=>({default:value})))},
  XNvh:{$P:()=>false,$:()=>false},RQgn:{C:x=>x},hIDn:{a:x=>x},mZuD:{I:()=>false},zSQm:{av:x=>x,ex:x=>x,a:x=>x,e:x=>x},
  SCxD:{Z:({content})=>React.createElement('pre',null,React.createElement('code',null,content))},
  NSiS:{S:props=>React.createElement('input',{type:'checkbox',checked:props.checked,readOnly:true})},
  Sezd:{S:props=>React.createElement('input',{type:'checkbox',checked:props.checked,readOnly:true})},
  NXhR:{S:props=>React.createElement('input',{type:'checkbox',checked:props.checked,readOnly:true})},rn0J:{C:()=>null},
  sDfK:{A:{}},lVCP:{s:(...refs)=>node=>refs.forEach(ref=>typeof ref==='function'?ref(node):ref&&(ref.current=node))}
 };
 function markdown(mode,record){const l=loader(mode,{JcEh:record.asset});l.setStubs(basic);const table=props=>{const components=l.req('rCiO');return React.createElement(components.jh??components.j,props)};l.setStubs({BX5f:{i:table},D2CQ:{i:table}});const lexical=l.req('lsky'),marked=Object.values(lexical).find(value=>typeof value==='function'&&typeof value.lexer==='function'),lexer=marked?.lexer??lexical.lu,renderer=l.req('JcEh')[record.rendererExport];if(typeof lexer!=='function')throw Error('Bundled Markdown lexer API changed');const components={...l.req('NvEJ').K({allowWideBlocks:false,direction:'auto',mediaComponent:()=>null}),a:'a',code:'code'};return source=>renderer(lexer(source,{gfm:true}),{components,directives:{},allowBasicHtml:false,animateMarkdown:false,isUserMessage:false});}
 const samples=[
  'ZIP بدون خطا استخراج شده. **Bash فعلاً مسیر دستور `codex` را نمی‌شناسد.** از نسخهٔ همراه برنامه استفاده می‌کنیم.',
  '# تنظیم VS Code\n\nاین مقدار API برابر 12 GB است و x = -2 + 3 صحیح است.\n\nEnglish paragraph with API.',
  '- فارسی API\n- Python 3.13 برای پردازش\n\n> نقل قول فارسی GitHub\n\n```js\nconst value = "سلام";\n```',
  '| پارامتر | مقدار |\n| --- | --- |\n| حافظه | 12 GB |\n| مسیر | `src/main.py` |',
  '- [x] انجام شد API\n- [ ] باقی مانده SSH\n\nمتن (API) و **Visual** Studio *Code* و [GitHub](https://github.com).'
 ];
 const records=meta.native.filter(x=>x.id==='JcEh');
 for(const [i,record]of records.entries()){
  progress('native renderer '+i);
  const before=markdown('original',record),after=markdown('patched',record);
  for(const [j,source]of samples.entries()){
   await render('before',before(source));await render('after',after(source));
   assert(`renderer ${i} sample ${j} text preserved`,document.getElementById('before').textContent===document.getElementById('after').textContent);
   const first=document.querySelector('#after p,#after h1,#after li,#after td');
   assert(`renderer ${i} sample ${j} RTL`,first&&getComputedStyle(first).direction==='rtl');
   for(const node of document.querySelectorAll('#after code,#after pre'))assert(`renderer ${i} sample ${j} code LTR`,getComputedStyle(node).direction==='ltr');
  }
 }
 assert('Native token hook executed',__codexFarsiRtl.stats.tokenCalls>0);
 progress('punctuation geometry matrix');
 const sentence='اصلاحش کردم. برای کالای بورس، QtyLUT و Gross هر دو از یک بازهٔ بازپخش و با احتساب مگاب می‌آیند.';
 const probes=[];
 function characterBox(root,index){const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);let node;while(node=walker.nextNode()){if(index<node.length){const range=document.createRange();range.setStart(node,index);range.setEnd(node,index+1);const b=range.getBoundingClientRect();return{x:b.x,right:b.right,width:b.width,y:b.y}}index-=node.length}throw Error('Missing character')}
 const punctuationCases=[sentence,sentence.replace('QtyLUT و Gross','**QtyLUT** و **Gross**'),'برای بورس، **QtyLUT**، **Gross** هر دو معتبرند.','برای بورس QtyLUT، Gross هر دو معتبرند.','برای بورس **QtyLUT، Gross** هر دو معتبرند.'];
 for(const [renderer,record]of records.entries())for(const width of [1000,350])for(const source of punctuationCases){
  const el=document.getElementById('after');el.style.width=width+'px';
  await render('after',markdown('patched',record)(source));const text=el.textContent,commas=[];
  assert(`Punctuation renderer ${renderer} width ${width} logical text`,text===source.replaceAll('**',''));
  for(let n=0;n<text.length;n++)if(text[n]==='،'){
   const before=characterBox(el,n-1),comma=characterBox(el,n),after=characterBox(el,n+1);
   assert(`Punctuation renderer ${renderer} width ${width} comma follows preceding word`,Math.abs(before.y-comma.y)<2&&comma.right<=before.x+1);
   if(after.width>0&&Math.abs(after.y-comma.y)<2)assert(`Punctuation renderer ${renderer} width ${width} space follows comma`,after.right<=comma.x+1);
   commas.push({index:n,before,comma,after});
  }
  const latin1=characterBox(el,text.indexOf('QtyLUT')),latin2=characterBox(el,text.indexOf('Gross'));
  assert(`Punctuation renderer ${renderer} width ${width} name order`,Math.abs(latin1.y-latin2.y)<2?latin1.x>latin2.x:latin1.y<latin2.y);
  probes.push({renderer,width,text,commas});
 }
 document.getElementById('after').style.width='';
 for(const kind of ['renderprop','consumer','memo','fragment','single']){
  let clicked=0,ref=null;const button=React.createElement('button',{onClick:()=>clicked++,ref:n=>ref=n},'Copy API فارسی');let input;
  if(kind==='renderprop'){function Render({children}){return children()}input=React.createElement(Render,null,()=>button)}
  else if(kind==='consumer'){const C=React.createContext(null);input=React.createElement(C.Consumer,null,()=>button)}
  else if(kind==='memo'){const C=React.memo(({children})=>React.Children.only(children));input=React.createElement(C,null,button)}
  else if(kind==='fragment')input=React.createElement(React.Fragment,null,button);else input=button;
  const original=input.props.children;await render('scratch',React.createElement('div',__codexFarsiRtl.elementProps('div',{children:input},React)));
  const result=document.querySelector('#scratch button');result?.click();assert('Opaque child '+kind,!!result&&clicked===1&&ref===result&&input.props.children===original);
 }
 const editor=document.getElementById('composer'),node=editor.firstElementChild.firstChild,text=editor.textContent;
 progress('editor, MathML and diagrams');
 __codexFarsiRtlRuntime.refresh();assert('Composer text and node preserved',editor.textContent===text&&editor.firstElementChild.firstChild===node&&getComputedStyle(editor).direction==='rtl');
 const selection=getSelection(),range=document.createRange();range.setStart(node,3);range.collapse(true);selection.removeAllRanges();selection.addRange(range);
 __codexFarsiRtlRuntime.refresh();assert('Composer selection preserved',selection.anchorNode===node&&selection.anchorOffset===3);
 editor.dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}));__codexFarsiRtlRuntime.refresh();assert('IME text preserved',editor.textContent===text&&selection.anchorNode===node);editor.dispatchEvent(new CompositionEvent('compositionend',{bubbles:true}));
 const jsx=__codexFarsiRtl.jsxRuntime(base.req(jsxId),React);
 const math=React.createElement('math',{xmlns:'http://www.w3.org/1998/Math/MathML'},React.createElement('mrow',null,React.createElement('mi',null,'x'),React.createElement('mo',null,'='),React.createElement('mn',null,'2')));
 await render('scratch',jsx.jsx('p',{children:['رابطهٔ ریاضی: ',math,' و مقدار 12 GB است.']}));
 assert('MathML stays LTR in Persian prose',getComputedStyle(document.querySelector('#scratch p')).direction==='rtl'&&getComputedStyle(document.querySelector('#scratch math')).direction==='ltr');
 const diagramModule=base.req('yKuv');
 const diagramRender=diagramModule.XX??diagramModule.X;
 if(typeof diagramRender!=='function')throw Error('Bundled diagram renderer API changed');
 const result=diagramRender('sequenceDiagram\nparticipant A as سیستم تو\nparticipant B as GitHub\nA->>B: آغاز اتصال SSH و تبادل کلید\nB-->>A: کلید عمومی سرور و امضای تبادل\nNote over A: بررسی هویت سرور');
 const svg=new DOMParser().parseFromString(result.svg,'image/svg+xml').documentElement;document.getElementById('diagram').appendChild(document.importNode(svg,true));
 const actual=document.querySelector('#diagram svg'),originalText=actual.textContent,geometry=()=>Array.from(actual.querySelectorAll('path,line,rect,polygon')).map(n=>n.outerHTML).join('');const oldGeometry=geometry();
 __codexFarsiRtlSvg.apply(actual);
 assert('Diagram text and geometry preserved',actual.textContent===originalText&&geometry()===oldGeometry);
 const label=Array.from(actual.querySelectorAll('text')).find(n=>n.textContent.includes('آغاز اتصال'));
 assert('Mixed Persian SSH diagram direction',label&&getComputedStyle(label).direction==='rtl');
 assert('Persian diagram glyph order',label.getExtentOfChar(0).x>label.getExtentOfChar(label.textContent.indexOf('کلید')).x);
 const latin=label.textContent.indexOf('SSH');assert('SSH diagram glyph order',label.getExtentOfChar(latin).x<label.getExtentOfChar(latin+2).x);
 if(!window.smokeResult)window.smokeResult={passed:true,react:React.version,rtlVersion:__codexFarsiRtl.version,checks,rendererVariants:records.length,punctuationProbe:probes};
}catch(error){window.smokeResult={passed:false,error:String(error.stack||error)}}
