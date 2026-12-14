/* Diagram labels only. Preserve source text, nodes, SVG paths and coordinates. */
(function (host) {
  'use strict';
  if(typeof document==='undefined') return;
  const VERSION='0.3.1';
  if(host.__codexFarsiRtlSvg?.version===VERSION) return;
  host.__codexFarsiRtlSvg?.dispose();
  const SVG='http://www.w3.org/2000/svg';
  const records=new Map();
  const roots=new Map();
  const stats={roots:0,labels:0};
  const blocked='defs,marker,symbol,clipPath,mask,pattern,textPath';
  function snapshot(el,svgText) {
    const computed=el.ownerDocument.defaultView.getComputedStyle(el);
    const originalDirection=computed.direction==='rtl'?'rtl':'ltr';
    const anchor=computed.textAnchor||el.getAttribute('text-anchor')||'start';
    const physicalAnchor=anchor==='middle'?'middle':
      (anchor==='end'?(originalDirection==='rtl'?'left':'right'):(originalDirection==='rtl'?'right':'left'));
    const properties={};
    for(const key of ['direction','unicode-bidi',...(svgText?['text-anchor']:[])])
      properties[key]={value:el.style.getPropertyValue(key),priority:el.style.getPropertyPriority(key)};
    return {properties,physicalAnchor,explicitDirection:el.style.direction,marker:el.getAttribute('data-codex-fa-svg-label'),svgText};
  }
  function property(el,name,value) {
    if(el.style.getPropertyValue(name)!==value || el.style.getPropertyPriority(name)!=='important')
      el.style.setProperty(name,value,'important');
  }
  function label(el,svgText) {
    const value=el.textContent||'';
    if(!value.trim() || el.closest(blocked) || el.querySelector('textPath')) return;
    if(!records.has(el)) records.set(el,snapshot(el,svgText));
    const record=records.get(el);
    const explicit=record.explicitDirection||el.getAttribute('direction')||el.getAttribute('dir');
    const dir=/^(rtl|ltr)$/.test(explicit||'')?explicit:host.__codexFarsiRtl.direction(value);
    property(el,'direction',dir);
    property(el,'unicode-bidi','isolate');
    if(svgText) {
      // SVG start/end anchors depend on direction. Retain the original
      // physical edge when changing the text's reading direction.
      const anchor=record.physicalAnchor==='middle'?'middle':
        (record.physicalAnchor==='left'?(dir==='rtl'?'end':'start'):(dir==='rtl'?'start':'end'));
      property(el,'text-anchor',anchor);
    }
    if(!el.hasAttribute('data-codex-fa-svg-label')) el.setAttribute('data-codex-fa-svg-label','');
    stats.labels++;
  }
  function apply(root) {
    if(!host.__codexFarsiRtl || !root || root.namespaceURI!==SVG || root.localName!=='svg' || !root.isConnected) return;
    if(!roots.has(root)) roots.set(root,root.getAttribute('data-codex-fa-diagram'));
    if(!root.hasAttribute('data-codex-fa-diagram')) root.setAttribute('data-codex-fa-diagram','');
    for(const el of root.querySelectorAll('text')) if(el.ownerSVGElement===root) label(el,true);
    for(const fo of root.querySelectorAll('foreignObject'))
      for(const el of fo.children) if(!el.matches('svg,math,script,style')) label(el,false);
    stats.roots++;
  }
  function refresh() {
    // App-rendered Mermaid only; leave icons, MathJax, plots and arbitrary SVGs alone.
    for(const root of document.querySelectorAll('[data-mermaid-render-status="ready"] svg, .mermaid > svg, [data-mermaid] > svg'))
      if(!root.parentElement?.closest('svg')) apply(root);
    for(const [el] of records) if(!el.isConnected) records.delete(el);
    for(const [root] of roots) if(!root.isConnected) roots.delete(root);
  }
  function dispose() {
    for(const [el,record] of records) {
      for(const [name,old] of Object.entries(record.properties))
        if(old.value) el.style.setProperty(name,old.value,old.priority); else el.style.removeProperty(name);
      if(record.marker===null) el.removeAttribute('data-codex-fa-svg-label'); else el.setAttribute('data-codex-fa-svg-label',record.marker);
    }
    for(const [root,marker] of roots)
      if(marker===null) root.removeAttribute('data-codex-fa-diagram'); else root.setAttribute('data-codex-fa-diagram',marker);
    records.clear(); roots.clear();
  }
  host.__codexFarsiRtlSvg={version:VERSION,apply,refresh,dispose,stats};
})(globalThis);
