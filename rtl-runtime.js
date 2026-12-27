/* Composer adapter: attributes only. Never changes editor text, children,
 * selection, keyboard bindings, clipboard data, or application settings. */
(function () {
  'use strict';
  if(typeof document==='undefined') return;
  const VERSION=globalThis.__codexFarsiRtl?.version || '0.3.4';
  if(globalThis.__codexFarsiRtlRuntime?.version===VERSION) return;
  globalThis.__codexFarsiRtlRuntime?.dispose();
  const EDITOR='[data-lexical-editor="true"], [contenteditable="true"][role="textbox"], [contenteditable="plaintext-only"][role="textbox"], textarea';
  const EXCLUDE='aside,nav,[role="navigation"],[role="toolbar"],[role="dialog"],.monaco-editor,.cm-editor,pre,code';
  const PROSE='.MarkdownRoot-rZKhxa,[data-markdown-text-style],.MarkdownContent-uNt27s,[data-markdown-file-preview]';
  const WATCHED=PROSE+','+EDITOR+', [data-mermaid-render-status], .mermaid, [data-mermaid]';
  const originals=new Map();
  const fallbackElements=new WeakSet();
  let scheduled=false,disposed=false,passes=0;
  const composing=new WeakSet();
  function apply(el,dir) {
    if(!originals.has(el)) originals.set(el,{dir:el.getAttribute('dir'),align:el.style.textAlign,bidi:el.style.unicodeBidi});
    if(el.getAttribute('dir')!==dir) el.setAttribute('dir',dir);
    if(el.style.textAlign!=='start') el.style.textAlign='start';
    if(el.style.unicodeBidi!=='isolate') el.style.unicodeBidi='isolate';
  }
  function isComposer(el) {
    if(el.closest(EXCLUDE)) return false;
    // Require the app's composer or Lexical marker; arbitrary search boxes and
    // editable documents are outside this adapter's scope.
    return el.matches('[data-lexical-editor="true"]') || !!el.closest('[data-composer-surface-variant],[data-thread-composer],[data-testid*="composer"],.chat-composer');
  }
  function refresh() {
    scheduled=false;
    if(disposed) return;
    passes++;
    globalThis.__codexFarsiRtlSvg?.refresh();
    const status=document.getElementById('codex-fa-status');
    if(status) {
      const count=document.querySelectorAll('[data-codex-fa-block],[data-codex-fa-plain]').length;
      const fallbackCount=document.querySelectorAll('[data-codex-fa-fallback]').length;
      const label=count?'RTL 0.3.4 ✓':fallbackCount?'RTL 0.3.4 F':'RTL 0.3.4 …';
      if(status.textContent!==label) status.textContent=label;
      const title=count?`اصلاح نمایش فارسی فعال است؛ ${count} بند پردازش شده است.`:fallbackCount?'فقط اصلاح جهت نمایش فعال است؛ مسیر کامل رندر پیام شناسایی نشده است.':'موتور بارگذاری شده؛ هنوز پیام اصلاح‌شده‌ای پیدا نشده است.';
      if(status.title!==title)status.title=title;
      status.style.color=count?'#96e6bf':'#f1cd7a';
    }
    for(const el of document.querySelectorAll(EDITOR)) {
      if(!isComposer(el) || composing.has(el)) continue;
      apply(el,globalThis.__codexFarsiRtl.direction(el.value ?? el.textContent));
      if(el.tagName!=='TEXTAREA') for(const child of el.children) {
        if(child.matches('p,div') && !child.querySelector('[contenteditable]')) apply(child,globalThis.__codexFarsiRtl.direction(child.textContent));
      }
    }
    // Conservative backup for an additional/cached renderer: change only
    // presentation attributes, never split or replace React-owned text nodes.
    const proseRoots=document.querySelectorAll(PROSE);
    const protectedText='pre,code,math,mjx-container,.katex,[data-math-source],.monaco-editor,.cm-editor';
    function proseText(node) {
      if(node.nodeType===3) return node.nodeValue;
      if(node.nodeType!==1 || node.matches(protectedText)) return '';
      return Array.from(node.childNodes,proseText).join('');
    }
    for(const root of proseRoots) {
      if(root.parentElement?.closest(PROSE) || root.closest(EDITOR) || root.closest(EXCLUDE)) continue;
      for(const el of root.querySelectorAll('p,h1,h2,h3,h4,h5,h6,li,blockquote,td,th,ul,ol')) {
        if(el.hasAttribute('data-codex-fa-block') || el.hasAttribute('data-codex-fa-list') || el.closest(EDITOR) || el.closest(EXCLUDE) || el.closest(protectedText)) continue;
        apply(el,globalThis.__codexFarsiRtl.direction(proseText(el)));
        if(!el.hasAttribute('data-codex-fa-fallback')) {el.setAttribute('data-codex-fa-fallback','');schedule();}
        fallbackElements.add(el);
      }
      for(const el of root.querySelectorAll('pre,code,math,mjx-container,.katex,[data-math-source]')) {
        if(!el.closest(EDITOR) && !el.closest('.cm-editor,.monaco-editor')) apply(el,'ltr');
      }
    }
    // Do not retain detached editor elements after navigation.
    for(const el of originals.keys()) if(!el.isConnected) originals.delete(el);
  }
  function schedule() { if(!scheduled && !disposed) { scheduled=true; requestAnimationFrame(refresh); } }
  function startComposition(event) { const el=event.target.closest?.(EDITOR); if(el) composing.add(el); }
  function endComposition(event) { const el=event.target.closest?.(EDITOR); if(el) composing.delete(el); schedule(); }
  const observer=new MutationObserver(records=>{
    for(const record of records) {
      const target=record.target.nodeType===1?record.target:record.target.parentElement;
      if(target?.closest('.cm-editor,.monaco-editor,#codex-fa-status'))continue;
      if(target?.closest(WATCHED)) {schedule();return;}
      for(const node of [...record.addedNodes,...record.removedNodes]) {
        if(node.nodeType===1&&(node.matches(WATCHED)||node.querySelector(WATCHED))) {schedule();return;}
      }
    }
  });
  function start() {
    const style=document.createElement('style');
    style.id='codex-farsi-rtl-styles';
    style.textContent=`
      [data-codex-fa-block][dir="rtl"], [data-codex-fa-list][dir="rtl"], [data-codex-fa-plain][dir="rtl"] { direction:rtl !important; }
      [data-codex-fa-block][dir="ltr"], [data-codex-fa-list][dir="ltr"], [data-codex-fa-plain][dir="ltr"] { direction:ltr !important; }
      [data-codex-fa-block], [data-codex-fa-plain] { unicode-bidi:isolate !important; }
      [data-codex-fa-plain] { text-align:start; }
      [data-codex-fa-isolate] { unicode-bidi:isolate !important; }
      [data-codex-fa-code] { direction:ltr !important; unicode-bidi:isolate !important; }
    `;
    document.head.appendChild(style);
    const status=document.createElement('div');
    status.id='codex-fa-status';status.textContent='RTL 0.3.4 …';
    status.style.cssText='position:fixed;bottom:8px;left:8px;z-index:2147483000;font:11px/1.5 Segoe UI,sans-serif;background:#20242dee;color:#f1cd7a;border:1px solid #62708066;border-radius:5px;padding:2px 6px;direction:ltr;user-select:none;';
    document.body.appendChild(status);
    observer.observe(document.body,{subtree:true,childList:true,characterData:true});
    document.addEventListener('input',schedule,true);
    document.addEventListener('compositionstart',startComposition,true);
    document.addEventListener('compositionend',endComposition,true);
    schedule();
  }
  globalThis.__codexFarsiRtlRuntime={
    version:VERSION,refresh,schedule,get passes(){return passes;},
    dispose(){
      disposed=true; observer.disconnect();
      globalThis.__codexFarsiRtlSvg?.dispose();
      document.removeEventListener('input',schedule,true);
      document.removeEventListener('compositionstart',startComposition,true);
      document.removeEventListener('compositionend',endComposition,true);
      for(const [el,p] of originals) {
        if(p.dir===null) el.removeAttribute('dir'); else el.setAttribute('dir',p.dir);
        el.style.textAlign=p.align; el.style.unicodeBidi=p.bidi;
        if(fallbackElements.has(el)) el.removeAttribute('data-codex-fa-fallback');
      }
      originals.clear();
      document.getElementById('codex-farsi-rtl-styles')?.remove();
      document.getElementById('codex-fa-status')?.remove();
    }
  };
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',start,{once:true}); else start();
})();
