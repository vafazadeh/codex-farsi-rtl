import {__webpack_modules__} from './native-diagram-renderer.js';
const module={exports:{}};
function req(id){throw Error('Unexpected diagram dependency '+id);}
req.d=(target,getters={},values={})=>{for(const[name,get]of Object.entries(getters))Object.defineProperty(target,name,{enumerable:true,get});for(const[name,value]of Object.entries(values))Object.defineProperty(target,name,{enumerable:true,value});};
__webpack_modules__.yKuv(module,module.exports,req);
const render=module.exports.XX;
const source=`sequenceDiagram
  participant S as سیستم تو
  participant G as GitHub
  S->>G: آغاز اتصال SSH و تبادل کلید
  G-->>S: کلید عمومی سرور و امضای تبادل
  Note over S: بررسی هویت سرور
  S->>G: کلید عمومی تو و امضای درخواست احراز هویت
  Note over G: بررسی امضا و تشخیص حساب
  S->>G: درخواست خواندن یا نوشتن روی مخزن
  Note over G: بررسی مجوز عملیات`;
function svg(text=source){return render(text).svg;}
function mount(id,text=source,patched=true){const el=document.getElementById(id);el.innerHTML=svg(text);const root=el.querySelector('svg');if(patched)__codexFarsiRtlSvg.apply(root);return root;}
function geometry(root){return [...root.querySelectorAll('path,line,rect,polyline,polygon,ellipse,circle,marker')].map(el=>[el.localName,[...el.attributes].map(a=>[a.name,a.value])]);}
function box(el){const b=el.getBBox();return{x:b.x,y:b.y,width:b.width,height:b.height};}
function textGeometry(root){return [...root.querySelectorAll('text')].map(el=>({text:el.textContent,x:el.getAttribute('x'),y:el.getAttribute('y'),transform:el.getAttribute('transform'),box:box(el)}));}
function label(root,text){return [...root.querySelectorAll('text')].find(el=>el.textContent===text);}
function characterX(el,index){return el.getExtentOfChar(index).x;}
function synthetic(markup){document.getElementById('scratch').innerHTML=markup;return document.getElementById('scratch').querySelector('svg');}
const before=mount('before',source,false),after=mount('after',source,true);
window.diagramFixture={render,source,svg,mount,geometry,textGeometry,label,characterX,synthetic,before,after,box};
window.diagramFixtureReady=true;
