const assert=require('node:assert/strict');
const rtl=require('../rtl-engine.js');
const tests=[];
const t=value=>({type:'text',value});
const e=(tagName,children,properties={})=>({type:'element',tagName,properties,children:children.map(x=>typeof x==='string'?t(x):x)});
const root=(...children)=>({type:'root',children});
function test(name,fn){tests.push({name,fn});}
function nodes(tree,predicate,out=[]){if(predicate(tree))out.push(tree);for(const c of tree.children||[])nodes(c,predicate,out);return out;}
function bdis(tree){return nodes(tree,n=>n.tagName==='bdi');}
const cases=[
 ['فارسی ساده','سلام دنیا','rtl'],['شروع انگلیسی','VS Code برای توسعه مناسب است.','rtl'],
 ['تک واژه انگلیسی','React چیست؟','rtl'],['انگلیسی خالص','Hello world!','ltr'],
 ['انگلیسی با نقل فارسی','Please translate the word سلام to English.','ltr'],
 ['فارسی با نیم‌فاصله','از learning_rate استفاده می‌کنیم.','rtl'],['فقط عدد','۱۲۳۴۵','ltr'],
 ['متن عربی','هذا هو API الجديد.','rtl'],['متن عبری','זהו API חדש','rtl'],
 ['فرمول خالص','x = -2 + 3','ltr'],['متن خالی','','ltr'],['ایموجی','👩🏽‍💻 فارسی UTF-8','rtl']
];
for(const [name,value,expected]of cases)test(name,()=>assert.equal(rtl.direction(value),expected));
const examples=[
 'از (API) استفاده کن.', 'مقدار (پارامتر x) را تغییر بده.',
 'رابطه x = -2 + 3 است.', 'جمع 2 + 3 = 5 را بررسی کن.',
 'رابطه \\(x = \\frac{a}{b}\\) برقرار است.',
 'مقدار $x^2 + 1$ را حساب کن.', 'نسخه Python 3.13، مناسب است.',
 'از C:\\Users\\demo\\main.py استفاده کن.', 'لینک https://example.com/a?q=1&v=2 را باز کن.',
 'حافظه 12 GB و سرعت 3.5 GHz است.', 'قیمت $5.99 تا $10 است.',
 'تاریخ 2026-11-29 است.', 'ایمیل user@example.com است.',
 'فارسی 👩🏽‍💻 و English با نیم‌فاصلهٔ می‌شود.',
 'خط فارسی\nEnglish line\nخط فارسی بعدی', '<script>alert(1)</script> این فقط متن است.',
 'عدد −2.5 و بازه [1, 5] و درصد 20% است.', 'درصد ۲۰٪ و مقدار ۳ × ۲ = ۶ است.',
 'قانون α + β = γ برقرار است.', 'نشانی [::1]:8080 و پورت 9223 است.',
];
for(const value of examples)test('حفظ متن: '+value,()=>{
 const input=root(e('p',[value]));const original=JSON.stringify(input);const result=rtl.hast(input);
 assert.equal(rtl.text(result),value);assert.equal(JSON.stringify(input),original);
 assert.equal(rtl.hast(result),result);
});
test('فرمول کامل در یک محدوده LTR',()=>{
 const r=rtl.hast(root(e('p',['جمع 2 + 3 = 5 را بررسی کن.'])));
 assert(bdis(r).some(n=>rtl.text(n)==='2 + 3 = 5'));
});
test('پرانتز عبارت انگلیسی',()=>{
 const r=rtl.hast(root(e('p',['از (API) استفاده کن.'])));
 assert(bdis(r).some(n=>rtl.text(n)==='(API)'));
});
test('پرانتز جمله فارسی',()=>{
 const r=rtl.hast(root(e('p',['مقدار (پارامتر x) را تغییر بده.'])));
 assert(bdis(r).some(n=>rtl.text(n)==='x'));
});
test('ترتیب عبارت انگلیسی با قالب‌بندی تو در تو',()=>{
 const r=rtl.hast(root(e('p',['از ',e('strong',['Visual']),' Studio ',e('em',['Code']),' 2026 استفاده کن.'])));
 assert(bdis(r).some(n=>rtl.text(n)==='Visual Studio Code 2026'));
});
test('مقصد لینک و برچسب ترکیبی',()=>{
 const r=rtl.hast(root(e('p',['از ',e('a',[e('strong',['Atlas']),' Cloud، حافظه 12 GB'],{href:'https://example.com/?a=1&b=2'}),' استفاده کن.'])));
 assert.equal(nodes(r,n=>n.tagName==='a')[0].properties.href,'https://example.com/?a=1&b=2');
 assert.equal(rtl.text(r),'از Atlas Cloud، حافظه 12 GB استفاده کن.');
});
test('کد و MathML بدون تغییر ساختار فرزندان',()=>{
 const code=e('code',['const x = "سلام";']);const math=e('math',[e('mrow',[e('mi',['x']),e('mo',['=']),e('mn',['2'])])]);
 const r=rtl.hast(root(e('p',['نمونه ',code,' و ',math,' است.'])));
 assert.deepEqual(nodes(r,n=>n.tagName==='code')[0].children,code.children);
 assert.deepEqual(nodes(r,n=>n.tagName==='math')[0].children,math.children);
 assert.equal(nodes(r,n=>n.tagName==='math')[0].properties.dir,'ltr');
});
test('جهت زبان صریح اولویت دارد',()=>{
 assert.equal(rtl.hast(root(e('p',['React چیست؟'],{lang:'en'}))).children[0].properties.dir,'ltr');
});
test('جدول فارسی و حفظ ترتیب سلول‌ها',()=>{
 const table=e('table',[e('thead',[e('tr',[e('th',['نام']),e('th',['مقدار'])])]),e('tbody',[e('tr',[e('td',['حافظه']),e('td',['12 GB'])])])]);
 const r=rtl.hast(root(table));assert.equal(r.children[0].properties.dir,'rtl');
 assert.equal(rtl.text(r),rtl.text(table));
 assert.equal(nodes(r,n=>n.tagName==='td')[1].properties.dir,'ltr');
});
test('جدول انگلیسی بدون برعکس‌شدن ستون‌ها',()=>{
 const r=rtl.hast(root(e('table',[e('tr',[e('th',['Name']),e('th',['Value'])]),e('tr',[e('td',['فارسی']),e('td',['42'])])])));
 assert.equal(r.children[0].properties.dir,'ltr');
});
test('بدون تولید نویسه کنترلی نامرئی',()=>{
 const r=rtl.hast(root(e('p',['از API و عدد -23.5 استفاده کن.'])));
 assert(!/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/.test(rtl.text(r)));
});
test('ورودی React فقط برای رشته تبدیل می‌شود',()=>{
 const n={props:{children:'آزمایش'}};assert.equal(rtl.reactText(n,()=>{}),n);
});
test('فهرست تو در تو داخل bdi قرار نمی‌گیرد',()=>{
 const r=rtl.hast(root(e('li',['توضیح فارسی',e('ul',[e('li',['English only'])])])));
 assert(!bdis(r).some(n=>nodes(n,x=>['ul','ol','li','p','pre','table'].includes(x.tagName)).length));
});
test('نقل‌قول و کد چندخطی ساختار بلوک استاندارد دارند',()=>{
 const r=rtl.hast(root(e('blockquote',[e('p',['توضیح فارسی']),e('pre',[e('code',['x = 1;'])])])));
 assert(!bdis(r).some(n=>nodes(n,x=>['p','pre'].includes(x.tagName)).length));
});
test('پرانتز دور قالب‌بندی انگلیسی',()=>{
 const r=rtl.hast(root(e('p',['از (',e('strong',['API']),') استفاده کن.'])));
 assert(bdis(r).some(n=>rtl.text(n)==='(API)'));
});
test('جداسازی کامل LaTeX خام',()=>{
 const r=rtl.hast(root(e('p',['رابطه \\(x = \\frac{a}{b}\\) برقرار است.'])));
 assert(bdis(r).some(n=>rtl.text(n)==='\\(x = \\frac{a}{b}\\)'));
});
test('درصد و علامت منفی همراه عدد می‌مانند',()=>{
 const r=rtl.hast(root(e('p',['مقدار -23.5 و درصد 20% است.'])));
 assert(bdis(r).some(n=>rtl.text(n)==='-23.5'));
 assert(bdis(r).some(n=>rtl.text(n)==='20%'));
});
for(const mark of ['،','؛','؟'])for(const formatted of [false,true])test('Persian punctuation separates Latin names '+mark+' '+formatted,()=>{
 const children=formatted?['برای بورس ',e('strong',['QtyLUT']),mark+' ',e('strong',['Gross']),' معتبرند.']:['برای بورس QtyLUT'+mark+' Gross معتبرند.'];
 const input=root(e('p',children)),before=JSON.stringify(input),output=rtl.hast(input);
 assert.equal(rtl.text(output),rtl.text(input));assert.equal(JSON.stringify(input),before);
 assert(!bdis(output).some(n=>rtl.text(n).includes(mark)));
 assert(bdis(output).some(n=>rtl.text(n)==='QtyLUT'));assert(bdis(output).some(n=>rtl.text(n)==='Gross'));
});
test('Screenshot sentence preserves Persian comma before formatted name',()=>{
 const input=root(e('p',['اصلاحش کردم. برای کالای بورس، ',e('strong',['QtyLUT']),' و ',e('strong',['Gross']),' هر دو معتبرند.']));
 const out=rtl.hast(input);assert.equal(rtl.text(out),rtl.text(input));assert(!bdis(out).some(n=>rtl.text(n).includes('،')));
});
test('Persian comma inside one formatted phrase stays outside Latin islands',()=>{
 const input=root(e('p',['نام‌ها: ',e('strong',['QtyLUT، Gross']),' معتبرند.'])),out=rtl.hast(input);
 assert.equal(rtl.text(out),rtl.text(input));assert(!bdis(out).some(n=>rtl.text(n).includes('،')));
});
test('Arabic numeric separators stay with their number',()=>{
 const value='مقدار ۱۲٬۳۴۵٫۶۷ است.',out=rtl.hast(root(e('p',[value])));
 assert.equal(rtl.text(out),value);assert(bdis(out).some(n=>rtl.text(n)==='۱۲٬۳۴۵٫۶۷'));
});
test('Long delimiter tails in a Markdown table cell preserve text and finish promptly',()=>{
 const value='مقدار '+ '('.repeat(20000)+'API'+')'.repeat(40000)+' معتبر است.';
 const started=performance.now();
 const cell=rtl.hast(e('td',[value]));
 assert.equal(rtl.text(cell),value);
 assert(performance.now()-started<1200,'table cell exceeded the render budget');
});
test('حفظ متن در ۱۰۰۰ ترکیب تولیدشده',()=>{
 const tokens=['سلام','API','(',')','[',']','12 GB','-23.5',' x = 2 + 3 ','👩🏽‍💻','می‌شود','\n','،','\\alpha','https://a.test/q?a=1'];
 let seed=12573;
 for(let i=0;i<1000;i++){
  let value='';for(let j=0;j<12;j++){seed=(Math.imul(seed,1664525)+1013904223)>>>0;value+=tokens[seed%tokens.length]+' ';}
  assert.equal(rtl.text(rtl.hast(root(e('p',[value])))),value);
 }
});
let failed=0;
for(const {name,fn}of tests){try{fn();console.log('PASS '+name);}catch(error){failed++;console.error('FAIL '+name+'\n'+error.stack);}}
console.log(JSON.stringify({tests:tests.length,passed:tests.length-failed,failed}));
require('node:fs').writeFileSync(require('node:path').join(__dirname,'..','unit-test-report.json'),JSON.stringify({tests:tests.length,passed:tests.length-failed,failed,generatedTextPreservationCases:1000},null,2));
process.exitCode=failed?1:0;
