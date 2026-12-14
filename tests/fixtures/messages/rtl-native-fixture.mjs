const paths=['./test-assets/304136.1a418abd10.js','./test-assets/992878.a005cf454b.js','./test-assets/99339.0212d8aa58.js'];
const sharedChunks=await Promise.all(paths.map(p=>import(p)));
const [original,patched]=await Promise.all([import('./native-preload.js'),import('./test-assets/current-preload-patched.js')]);
const React=fixture.React;
function loader(primary){
 const registry=Object.assign({},...sharedChunks.map(m=>m.__webpack_modules__),primary.__webpack_modules__);
 const cache={};
 const cx=(...args)=>args.flat(Infinity).filter(Boolean).map(x=>typeof x==='object'?Object.keys(x).filter(k=>x[k]).join(' '):x).join(' ');
 const stubs={
  'ABep':fixture.req('ABep'),'zd8w':React,'QosV':fixture.req('QosV'),
  'on57':{A:cx},
  'lVCP':{s:(...refs)=>node=>{for(const ref of refs){if(typeof ref==='function')ref(node);else if(ref)ref.current=node;}}},
  'xCr9':(items,predicate)=>items.findLast(predicate),
  'SqqO':{sJ:()=>null,EL:()=>null},
  'Bbed':{_:load=>React.lazy(()=>load().then(value=>({default:value})))},
  'XNvh':{$P:()=>false},'RQgn':{C:value=>value},'hIDn':{a:value=>value},'mZuD':{I:()=>false},
  'zSQm':{av:value=>value,ex:value=>value},
  'SCxD':{Z:({content})=>React.createElement('pre',null,React.createElement('code',null,content))},
  'NSiS':{S:props=>React.createElement('input',{type:'checkbox',checked:props.checked,readOnly:true})},
  'Sezd':{S:props=>React.createElement('input',{type:'checkbox',checked:props.checked,readOnly:true})},
  'rn0J':{C:()=>null},
  'D2CQ':{i:props=>React.createElement(req('rCiO').jh,props)}
 };
 function req(id){if(Object.hasOwn(stubs,id))return stubs[id];if(cache[id])return cache[id].exports;if(!registry[id])throw Error('Missing native fixture dependency '+id);const m={exports:{}};cache[id]=m;registry[id](m,m.exports,req);return m.exports;}
 req.d=(target,getters={},values={})=>{
  for(const [name,get]of Object.entries(getters))if(!Object.hasOwn(target,name))Object.defineProperty(target,name,{enumerable:true,get});
  for(const [name,value]of Object.entries(values))if(!Object.hasOwn(target,name))Object.defineProperty(target,name,{enumerable:true,value});
 };req.o=fixture.req.o;req.n=fixture.req.n;req.r=fixture.req.r;req.g=globalThis;req.j='348410';req.t=value=>value;
 req.e=()=>Promise.reject(Error('No account/media/lazy-app imports are allowed in the fixture'));
 const lexer=req('lsky').lu,renderer=req('JcEh').l;
 const components={...req('NvEJ').K({allowWideBlocks:false,direction:'auto',mediaComponent:()=>null}),code:'code',a:'a'};
 return {
  req,
  render(source){return renderer(lexer(source,{gfm:true}),{components,directives:{},allowBasicHtml:false,animateMarkdown:false,isUserMessage:false});}
 };
}
const before=loader(original),after=loader(patched);
const sample='ZIP بدون خطا استخراج شده. **Bash فعلاً مسیر دستور `codex` را نمی‌شناسد.** از نسخهٔ همراه برنامهٔ دسکتاپ استفاده می‌کنیم.\n\nاین بلوک را کامل در **Git Bash سرور** اجرا کن. فرمان اول، مسیر برنامهٔ نصب‌شده را از ویندوز می‌گیرد:';
async function show(source=sample){await fixture.renderReact('before',before.render(source));await fixture.renderReact('after',after.render(source));}
async function probeSlot(kind='single'){
 const Slot=after.req('Bs4i').DX,Slottable=after.req('Bs4i').Dc('Regression');
 let caught=null,clicks=0,refNode=null;
 const target=React.createElement('button',{id:'slot-target',onClick:()=>clicks++,ref:n=>refNode=n},'Copy API فارسی');
 let original;
 if(kind==='slottable') original=React.createElement(Slot,{'data-slot-case':kind},React.createElement('span',null,'['),React.createElement(Slottable,null,target),React.createElement('span',null,']'));
 else if(kind==='renderprop'){
  function RenderProp({children}){if(typeof children!=='function')throw Error('render prop contract changed');return children();}
  original=React.createElement(RenderProp,null,()=>target);
 }else if(kind==='context'){
  const Context=React.createContext('value');original=React.createElement(Context.Consumer,null,()=>target);
 }else if(kind==='memo'){
  const Component=React.memo(React.forwardRef(({children},ref)=>{if(!React.isValidElement(children))throw Error('memo child contract changed');return children;}));original=React.createElement(Component,null,target);
 }else if(kind==='fragment') original=React.createElement(React.Fragment,null,target);
 else original=React.createElement(Slot,{'data-slot-case':kind},target);
 class Boundary extends React.Component{
  state={error:null};static getDerivedStateFromError(error){return{error};}
  componentDidCatch(error){caught=error.message;}
  render(){return this.state.error?React.createElement('div',{'data-slot-error':''},this.state.error.message):this.props.children;}
 }
 const processed=React.createElement('div',__codexFarsiRtl.elementProps('div',{children:original},React));
 await fixture.renderReact('scratch',React.createElement(Boundary,{key:'slot-'+kind+'-'+Math.random()},processed));
 const button=document.getElementById('slot-target');if(button)button.click();
 return{error:caught,buttonRendered:!!button,clicked:clicks,refPreserved:!!button&&refNode===button,originalChildrenUnchanged:original.props.children=== (Array.isArray(processed.props.children)?processed.props.children[0]:processed.props.children)?.props?.children};
}
window.nativeFixture={before,after,sample,show,probeSlot};
await show();
