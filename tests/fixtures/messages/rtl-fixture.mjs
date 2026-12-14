const chunks=await Promise.all([import('./test-assets/727403.b9dd20a8a9.js'),import('./test-assets/142457.040a30ed8d.js'),import('./test-assets/641071.fbb8d08bec.js')]);
const registry=Object.assign({},...chunks.map(c=>c.__webpack_modules__));
const modules={};
function req(id){if(modules[id])return modules[id].exports;if(!registry[id])throw Error('Missing test dependency '+id);const m={exports:{}};modules[id]=m;registry[id](m,m.exports,req);return m.exports;}
req.d=(object,...definitions)=>{for(const defs of definitions)for(const [name,get]of Object.entries(defs))if(!Object.hasOwn(object,name))Object.defineProperty(object,name,{enumerable:true,get});};
req.o=(object,key)=>Object.hasOwn(object,key);req.n=m=>{const fn=m?.__esModule?()=>m.default:()=>m;req.d(fn,{a:fn});return fn;};req.r=m=>{Object.defineProperty(m,'__esModule',{value:true});};req.g=globalThis;
const React=req('zd8w'),DOM=req('i5yi');
const roots=new Map();
const text=value=>({type:'text',value});
const el=(tagName,children,properties={})=>({type:'element',tagName,properties,children:children.map(c=>typeof c==='string'?text(c):c)});
const tree=(...children)=>({type:'root',children});
function propsOf(properties={}){
 const props={...properties};if(Array.isArray(props.className))props.className=props.className.join(' ');
 if(typeof props.style==='string')props.style=Object.fromEntries(props.style.split(';').filter(x=>x.includes(':')).map(x=>{const i=x.indexOf(':');return[x.slice(0,i).trim().replace(/-([a-z])/g,(_,c)=>c.toUpperCase()),x.slice(i+1).trim()];}));
 return props;
}
function convert(node,key='0'){
 if(node.type==='text')return node.value;
 const children=(node.children||[]).map((n,i)=>convert(n,`${key}.${i}`));
 return node.type==='root'?React.createElement(React.Fragment,{key},...children):React.createElement(node.tagName,{...propsOf(node.properties),key},...children);
}
const settle=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
async function render(id,hast,patched=true){const element=document.getElementById(id);if(!roots.has(id))roots.set(id,DOM.createRoot(element));roots.get(id).render(convert(patched?__codexFarsiRtl.hast(hast):hast));await settle();}
const samples=tree(
 el('h3',['VS Code برای توسعهٔ پروژه']),
 el('p',['برای تنظیم ',el('code',['learning_rate']),' مقدار 0.001 را قرار بده و فایل ',el('code',['src/main.py']),' را ذخیره کن.']),
 el('p',['از (API) و عبارت ',el('strong',['Visual']),' Studio ',el('em',['Code']),' استفاده می‌کنیم.']),
 el('p',['جمع 2 + 3 = 5 و رابطه x = -2 + 3 صحیح هستند.']),
 el('p',['رابطهٔ ریاضی: ',el('math',[el('mrow',[el('mi',['y']),el('mo',['=']),el('mfrac',[el('mrow',[el('msup',[el('mi',['x']),el('mn',['2'])]),el('mo',['+']),el('mn',['1'])]),el('mrow',[el('mn',['2']),el('mi',['x'])])])])],{xmlns:'http://www.w3.org/1998/Math/MathML'}),' و مقدار حافظه 12 GB است.']),
 el('ul',[el('li',['React برای رابط کاربری']),el('li',['Python 3.13 برای پردازش داده']),el('li',['مقدار (پارامتر x) را تغییر بده.'])]),
 el('table',[el('thead',[el('tr',[el('th',['پارامتر']),el('th',['مقدار'])])]),el('tbody',[el('tr',[el('td',['حافظه']),el('td',['12 GB'])]),el('tr',[el('td',['مسیر فایل']),el('td',[el('code',['C:\\demo\\main.py'])])])])]),
 el('pre',[el('code',['const value = "سلام";\nconsole.log(value, 2 + 3);'])]),
 el('p',['Please translate the word سلام to English.'])
);
async function renderReact(id,value){const element=document.getElementById(id);if(!roots.has(id))roots.set(id,DOM.createRoot(element));roots.get(id).render(value);await settle();}
window.fixture={React,DOM,req,el,tree,text,render,renderReact,convert,samples,settle,version:React.version};
await render('before',samples,false);await render('after',samples,true);
window.fixtureReady=true;
