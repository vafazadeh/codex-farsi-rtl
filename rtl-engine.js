/* Codex Farsi RTL 0.3.4 — local presentation only, no network or storage. */
(function (host) {
  'use strict';
  const VERSION = '0.3.4';
  if(host.__codexFarsiRtl?.version===VERSION) return;
  const stats={hastCalls:0,propsCalls:0,tokenCalls:0};
  const RTL_LETTER = /(?=\p{Letter})[\p{Script=Arabic}\p{Script=Hebrew}]/u;
  const LTR_LETTER = /[\p{Script=Latin}\p{Script=Greek}\p{Script=Cyrillic}]/u;
  const NUMBER = /\p{Number}/u;
  const RTL_PUNCTUATION = /[،؛؟]/u;
  const BLOCKS = new Set(['p','li','h1','h2','h3','h4','h5','h6','blockquote','td','th','dt','dd','figcaption','summary']);
  const BLOCK_LEVEL = new Set([...BLOCKS,'pre','ul','ol','table','thead','tbody','tr','div','section','article','hr','figure']);
  const INLINE = new Set(['a','strong','em','del','s','span','small','sub','sup','mark','abbr','cite','q']);
  const SKIP = new Set(['pre','code','math','svg','script','style','textarea','input','button','select','option','kbd','samp']);
  const SPACE = /^[\s\u200c\u200d]*$/u;
  const cache = new WeakMap();
  const componentTags = new WeakMap();

  function text(node, skipProtected = false) {
    if (!node) return '';
    if (node.type === 'text') return node.value || '';
    if (skipProtected && protectedNode(node)) return '';
    return (node.children || []).map(n => text(n, skipProtected)).join('');
  }
  function protectedNode(node) {
    const p = node.properties || {};
    const classes = Array.isArray(p.className) ? p.className.join(' ') : (p.className || '');
    return SKIP.has(node.tagName) || /(?:^|\s)(?:katex(?:-display)?|MathJax|math-inline|math-display)(?:\s|$)/.test(classes)
      || node.tagName === 'mjx-container';
  }
  function direction(value) {
    value = String(value ?? '');
    if (!RTL_LETTER.test(value)) return RTL_PUNCTUATION.test(value) ? 'rtl' : 'ltr';
    // The preferred prose language is Persian. An English-leading technical
    // name does not change that. A full English sentence with one quoted RTL
    // word stays LTR. Explicit lang/dir on an AST block always takes priority.
    const rtl = value.match(/(?=\p{Letter})[\p{Script=Arabic}\p{Script=Hebrew}]/gu) || [];
    const latinWords = value.match(/[A-Za-z]+(?:['’-][A-Za-z]+)*/g) || [];
    const rtlWords = value.match(/[\p{Script=Arabic}\p{Script=Hebrew}\u200c]+/gu) || [];
    const first = [...value].find(c => RTL_LETTER.test(c) || LTR_LETTER.test(c));
    if (first && LTR_LETTER.test(first) && latinWords.length >= 4 && rtlWords.length === 1
        && rtl.length < latinWords.join('').length / 3) return 'ltr';
    return 'rtl';
  }
  function textNode(value) { return {type:'text', value}; }
  function element(tagName, properties, children) { return {type:'element', tagName, properties, children}; }
  function isolate(nodes, dir) {
    return element('bdi', {dir, 'data-codex-fa-isolate':'', style:'unicode-bidi:isolate'}, nodes);
  }
  function styled(properties, addition) {
    const p = {...(properties || {})};
    // HAST uses CSS strings. Existing declarations (including column alignment)
    // retain their order; our bidi declaration is last and narrowly scoped.
    p.style = (p.style ? String(p.style).replace(/;?$/, ';') : '') + addition;
    return p;
  }
  function explicitDirection(p) {
    if (p.dir === 'rtl' || p.dir === 'ltr') return p.dir;
    if (/^(?:fa|ar|he|ur|ps|ku-Arab)(?:-|$)/i.test(p.lang || '')) return 'rtl';
    if (/^(?:en|fr|de|es)(?:-|$)/i.test(p.lang || '')) return 'ltr';
    return null;
  }
  function significant(c) { return RTL_LETTER.test(c) || LTR_LETTER.test(c) || NUMBER.test(c); }
  function segment(value, base) {
    // Boundary indexes are Unicode code-point safe. Neutral punctuation stays
    // with its phrase; no Unicode control characters are inserted into text.
    const points = [...value];
    const out = [];
    let i = 0;
    while (i < points.length) {
      const c = points[i];
      if (c === '\n' || c === '\r') { out.push({kind:'neutral', value:c}); i++; continue; }
      if (!significant(c)) {
        let j=i+1;
        while(j<points.length && !significant(points[j]) && !/[\r\n]/.test(points[j])) j++;
        out.push({kind:'neutral', value:points.slice(i,j).join('')}); i=j; continue;
      }
      const kind = RTL_LETTER.test(c) ? 'rtl' : 'ltr';
      let j = i+1;
      while(j<points.length && !/[\r\n]/.test(points[j])) {
        // Persian prose punctuation separates technical names. Keeping e.g.
        // "QtyLUT، Gross" inside one LTR island reverses the intended list.
        // Arabic numeric decimal/thousands marks are deliberately excluded.
        if(kind==='ltr' && RTL_PUNCTUATION.test(points[j])) break;
        if(significant(points[j]) && (RTL_LETTER.test(points[j]) ? 'rtl' : 'ltr') !== kind) break;
        j++;
      }
      let end=j;
      // Space between languages belongs outside the isolate. A sentence's
      // terminal punctuation belongs to its paragraph rather than the token.
      while(end>i && /\s/.test(points[end-1])) end--;
      if(kind==='ltr') {
        while(end>i && /[.,;:!?،؛؟]/.test(points[end-1])) end--;
        while(end>i && /\s/.test(points[end-1])) end--;
      }
      if(end===i) end=j;
      out.push({kind, value:points.slice(i,end).join('')});
      if(end<j) out.push({kind:'neutral', value:points.slice(end,j).join('')});
      i=j;
    }
    return out;
  }
  function classify(node) {
    if (node.type === 'text') return SPACE.test(node.value || '') ? 'space' : 'neutral';
    if(node.__opaqueComponent && node.tagName==='cfrtl-opaque') return 'block';
    if (BLOCK_LEVEL.has(node.tagName) || node.properties?.display==='block'
        || [].concat(node.properties?.className || []).includes('katex-display')) return 'block';
    if (protectedNode(node) || node.tagName === 'bdi') return (node.properties || {}).dir === 'rtl' ? 'rtl' : 'ltr';
    const value = text(node);
    if (RTL_LETTER.test(value) || RTL_PUNCTUATION.test(value)) return 'rtl';
    if ([...value].some(c => LTR_LETTER.test(c) || NUMBER.test(c))) return 'ltr';
    return SPACE.test(value) ? 'space' : 'neutral';
  }
  function inlineChildren(children, base) {
    const atoms=[];
    for(const child of children || []) {
      if(child.type==='text') {
        for(const s of segment(child.value || '',base)) atoms.push({kind:s.kind,node:textNode(s.value)});
      } else {
        const node = visit(child,base);
        atoms.push({kind:classify(node),node});
      }
    }
    const out=[];
    for(let i=0;i<atoms.length;) {
      const a=atoms[i];
      const opposite=(base==='rtl' && a.kind==='ltr') || (base==='ltr' && a.kind==='rtl');
      if(!opposite) { out.push(a.node); i++; continue; }
      let j=i+1,last=i;
      while(j<atoms.length) {
        if(atoms[j].kind===a.kind) { last=j; j++; continue; }
        if(['neutral','space'].includes(atoms[j].kind) && !/[\r\n،؛؟]/.test(text(atoms[j].node))) { j++; continue; }
        break;
      }
      const group=atoms.slice(i,last+1).map(x=>x.node);
      // Parentheses must be inside the isolate only when they enclose the LTR
      // phrase. In "(پارامتر x)" the closing parenthesis belongs to the Persian
      // sentence; in "(API)" both delimiters belong to the English phrase.
      const previous=out[out.length-1];
      if(previous?.type==='text') {
        let end=previous.value.length;
        while(end>0 && /[ \t]/.test(previous.value[end-1])) end--;
        let start=end;
        while(start>0 && '([{«“‘"$\\-−+±'.includes(previous.value[start-1])) start--;
        if(start<end) {
          const prefix=previous.value.slice(start);
          if(start===0) out.pop(); else out[out.length-1]=textNode(previous.value.slice(0,start));
          group.unshift(textNode(prefix));
        }
      }
      const closers={')':'(',']':'[','}':'{','»':'«','”':'“','’':'‘'};
      // Scan a delimiter run once. Large streamed cells can contain long
      // unmatched tails, so repeatedly rebuilding the group is expensive.
      const tail=group[group.length-1];
      const tailValue=tail?.type==='text'?tail.value:'';
      const following=atoms[last+1];
      const nextValue=following?.kind==='neutral'&&following.node.type==='text'?following.node.value:'';
      let suffix='';
      if(/^[ \t]*[)\]}»”’"]/.test(nextValue)||/[)\]}»”’"]$/.test(tailValue)) {
        const counts=new Map();
        const count=c=>counts.get(c)||0;
        const update=(c,delta)=>counts.set(c,count(c)+delta);
        for(const node of group)for(const c of text(node))if(c in closers||'([{«“‘"'.includes(c))update(c,1);
        const closes=(c)=>c==='"'?count(c)%2===1:count(closers[c])>count(c);
        const tokens=/[ \t]*([)\]}»”’"])/uy;
        let consumed=0,match;
        while((match=tokens.exec(nextValue))&&closes(match[1])) {
          consumed=tokens.lastIndex;
          update(match[1],1);
        }
        if(consumed) {
          group.push(textNode(nextValue.slice(0,consumed)));
          atoms[last+1]={kind:'neutral',node:textNode(nextValue.slice(consumed))};
        } else {
          let end=tailValue.length;
          while(end>0) {
            const c=tailValue[end-1];
            if(!(c==='"'?count(c)%2===1:c in closers&&count(c)>count(closers[c]))) break;
            update(c,-1);
            end--;
          }
          if(end<tailValue.length) {
            suffix=tailValue.slice(end);
            if(end) group[group.length-1]=textNode(tailValue.slice(0,end));
            else group.pop();
          }
        }
      }
      // Keep the entire opposite-direction phrase together across <strong>,
      // links and code spans, rather than reversing independently wrapped words.
      out.push(isolate(group,a.kind));
      if(suffix) out.push(textNode(suffix));
      i=last+1;
    }
    return out;
  }
  function visit(node, inherited='ltr') {
    if (!node || node.type === 'text' || !node.children) return node;
    if(node.type==='root') return {...node,children:node.children.map(n=>visit(n,inherited))};
    if(node.properties?.['data-codex-fa-block'] !== undefined || node.properties?.['data-codex-fa-isolate'] !== undefined) return node;
    if(protectedNode(node)) {
      return {...node,properties:{...styled(node.properties,'unicode-bidi:isolate;'),dir:'ltr','data-codex-fa-code':''}};
    }
    if(node.tagName==='table') {
      // Mirror columns only for a majority-RTL header. Numeric/English tables
      // retain their original column order. DOM/source order never changes.
      const section=node.children.find(n=>n.tagName==='thead'||n.tagName==='tbody');
      const row=(section?.children||node.children).find(n=>n.tagName==='tr');
      const cells=(row?.children || []).filter(n=>['td','th'].includes(n.tagName));
      const rtl=cells.filter(n=>direction(text(n,true))==='rtl').length;
      const dir=cells.length && rtl>cells.length/2 ? 'rtl' : 'ltr';
      return {...node,properties:{...node.properties,dir,'data-codex-fa-table':''},children:node.children.map(n=>visit(n,dir))};
    }
    if(BLOCKS.has(node.tagName)) {
      const base=explicitDirection(node.properties || {}) || direction(text(node,true) || text(node));
      const p=styled(node.properties,'unicode-bidi:isolate;');
      if(!p.align && !/text-align\s*:/.test(p.style)) p.style+='text-align:start;';
      p.dir=base; p['data-codex-fa-block']='';
      return {...node,properties:p,children:inlineChildren(node.children,base)};
    }
    if(['ul','ol'].includes(node.tagName)) {
      const base=explicitDirection(node.properties || {}) || direction(text(node,true) || text(node));
      return {...node,properties:{...node.properties,dir:base,'data-codex-fa-list':''},children:node.children.map(n=>visit(n,base))};
    }
    if(INLINE.has(node.tagName)) {
      const dir=explicitDirection(node.properties || {}) || inherited;
      return {...node,children:inlineChildren(node.children,dir)};
    }
    return {...node,children:node.children.map(n=>visit(n,inherited))};
  }
  function hast(tree) {
    if(!tree || typeof tree!=='object') return tree;
    if(cache.has(tree)) return cache.get(tree);
    try { stats.hastCalls++; const result=visit(tree); cache.set(tree,result); cache.set(result,result); return result; }
    catch(error) { console.warn('[Codex Farsi RTL] kept original render:',error); return tree; }
  }
  function reactText(value, jsx) {
    if(typeof value!=='string' || typeof jsx!=='function') return value;
    const nodes=inlineChildren([textNode(value)],direction(value));
    function render(node,key) {
      if(node.type==='text') return node.value;
      return jsx(node.tagName,{...node.properties,style:node.properties?.style ? {unicodeBidi:'isolate'}:undefined,
        children:(node.children||[]).map((n,i)=>render(n,`${key}.${i}`))},key);
    }
    return nodes.map((n,i)=>render(n,`fa-${i}`));
  }
  function elementProps(tag, props, React) {
    if(!props || !React?.isValidElement || props['data-codex-fa-block']!==undefined
       || props['data-codex-fa-table']!==undefined || props['data-codex-fa-list']!==undefined) return props;
    try {
      stats.propsCalls++;
      function readOnlyText(value,depth=0) {
        if(depth>64 || value===null || value===undefined || typeof value==='boolean') return '';
        if(typeof value==='string' || typeof value==='number') return String(value);
        if(Array.isArray(value)) return value.map(v=>readOnlyText(v,depth+1)).join('');
        return React.isValidElement(value)?readOnlyText(value.props?.children,depth+1):'';
      }
      function childShape(original,children) {
        if(Array.isArray(original)) return children;
        if(children.length===0) return original===null || original===undefined || typeof original==='boolean' || original==='' ? original : null;
        return children.length===1?children[0]:children;
      }
      function semantic(node) {
        if(typeof node.type==='string') return node.type;
        return componentTags.get(node)||node.props?.['data-codex-fa-token']||'cfrtl-opaque';
      }
      function childrenOf(value) {
        if(Array.isArray(value)) return value.flatMap(childrenOf);
        if(value===null || value===undefined || typeof value==='boolean') return [];
        if(typeof value==='string' || typeof value==='number') return [{type:'text',value:String(value),__originalPrimitive:value}];
        if(!React.isValidElement(value)) return [{type:'element',tagName:'span',properties:{},children:[],__opaque:value}];
        const p=value.props||{},name=semantic(value);
        if(typeof value.type!=='string') {
          // Custom components (including Slot, Slottable, memo, forwardRef and
          // fragments) own the contract of their children. They are atoms:
          // inspect text for direction, but retain the exact element and props.
          const label=readOnlyText(p.children);
          return [{type:'element',tagName:name,properties:propertiesOf(p),children:label?[textNode(label)]:[],__opaque:value,__opaqueComponent:true}];
        }
        return [{type:'element',tagName:name,properties:propertiesOf(p),children:childrenOf(p.children),__react:value,__hadChildren:Object.hasOwn(p,'children')}];
      }
      function propertiesOf(p) {
        const properties={};
        for(const key of ['dir','lang','className','align','display']) if(p[key]!==undefined) properties[key]=p[key];
        for(const key of Object.keys(p)) if(key.startsWith('data-codex-fa-')) properties[key]=p[key];
        if(p.style?.textAlign) properties.style=`text-align:${p.style.textAlign};`;
        return properties;
      }
      function changedProperties(node,original={}) {
        const p={};
        for(const [key,value] of Object.entries(node.properties||{})) {
          if(key==='style') {
            const style={...(original.style||{})};
            for(const part of String(value).split(';')) {
              const index=part.indexOf(':'); if(index<0) continue;
              const key=part.slice(0,index).trim().replace(/-([a-z])/g,(_,c)=>c.toUpperCase());
              style[key]=part.slice(index+1).trim();
            }
            p.style=style;
          } else if(key==='dir' || key.startsWith('data-codex-fa-')) p[key]=value;
        }
        return p;
      }
      function restore(node,key) {
        if(node.type==='text') return node.__originalPrimitive!==undefined && String(node.__originalPrimitive)===node.value ? node.__originalPrimitive : node.value;
        if(node.__opaque!==undefined) return node.__opaque;
        const children=(node.children||[]).map((n,i)=>restore(n,`${key}.${i}`));
        if(node.__react) {
          const original=node.__react;
          const changed=changedProperties(node,original.props);
          if(node.__hadChildren || children.length) changed.children=childShape(original.props.children,children);
          return React.cloneElement(original,changed);
        }
        return React.createElement(node.tagName,{...changedProperties(node),key},...children);
      }
      if(tag==='table' || tag==='ul' || tag==='ol') {
        let dir=explicitDirection(props);
        if(tag==='table' && !dir) {
          const headers=[];
          function collect(value,depth=0) {
            if(depth>64 || !value) return;
            if(Array.isArray(value)){value.forEach(v=>collect(v,depth+1));return;}
            if(!React.isValidElement(value))return;
            if(['tbody','tfoot'].includes(semantic(value)))return;
            if(value.type==='th' || /^header-\d+$/.test(String(value.key??'').replace(/^.*\$/,'')))headers.push(readOnlyText(value.props.children));
            else collect(value.props.children,depth+1);
          }
          collect(props.children);
          dir=headers.length?(headers.filter(v=>direction(v)==='rtl').length>headers.length/2?'rtl':'ltr'):(props.dir||'auto');
        }
        dir=dir||direction(readOnlyText(props.children));
        // Structural containers keep their original children by identity.
        return {...props,dir,[tag==='table'?'data-codex-fa-table':'data-codex-fa-list']:'',style:{...props.style,unicodeBidi:'isolate'}};
      }
      const input={type:'element',tagName:tag,properties:propertiesOf(props),children:childrenOf(props.children)};
      if(INLINE.has(tag)) {
        input.properties.dir=explicitDirection(props)||direction(readOnlyText(props.children));
        input.properties.style=(input.properties.style||'')+'unicode-bidi:isolate;';
        input.properties['data-codex-fa-inline']='';
      }
      const output=hast(input);
      const result={...props,...changedProperties(output,props)};
      if(Object.hasOwn(props,'children') || output.children.length) result.children=childShape(props.children,output.children.map((n,i)=>restore(n,`cfrtl-${i}`)));
      return result;
    } catch(error) { console.warn('[Codex Farsi RTL] preserved original component:',error); return props; }
  }
  const runtimeCache=new WeakMap();
  function jsxRuntime(original,React) {
    if(runtimeCache.has(original)) return runtimeCache.get(original);
    const tags=new Set([...BLOCKS,'ul','ol','table','pre','code','math','mjx-container','strong','em','del','s','a','sub','sup','mark','abbr','cite','q']);
    const wrap=fn=>(type,props,key)=>fn(type,typeof type==='string'&&tags.has(type)?elementProps(type,props,React):props,key);
    const result={...original,jsx:wrap(original.jsx),jsxs:wrap(original.jsxs)};
    runtimeCache.set(original,result);return result;
  }
  function tokenElement(value,token,React) {
    if(!React?.isValidElement(value)) return value;
    const tag=({paragraph:'p',heading:`h${token.depth||1}`,list:token.ordered?'ol':'ul',list_item:'li',blockquote:'blockquote',table:'table',code:'pre',codespan:'code',math:'math',strong:'strong',em:'em',del:'del',link:'a'})[token.type];
    if(!tag) return value;
    stats.tokenCalls++;
    componentTags.set(value,tag);
    if(typeof value.type!=='string') return value;
    return React.cloneElement(value,elementProps(tag,value.props,React));
  }
  function markdownEditor(EditorView, ViewPlugin, Decoration, syntaxTree) {
    function decorate(view) {
      const tree=syntaxTree(view.state);
      const lines=[];
      let previous=-1;
      for(const {from,to} of view.visibleRanges) {
        for(let line=view.state.doc.lineAt(from);line.from<=to;) {
          if(line.from>previous) {
            previous=line.from;
            let node=tree.resolveInner(line.from,1);
            while(node&&!['FencedCode','CodeBlock','HTMLBlock'].includes(node.name))node=node.parent;
            if(!node&&direction(line.text)==='rtl')
              lines.push(Decoration.line({attributes:{dir:'rtl','data-codex-fa-editor-line':''}}).range(line.from));
          }
          if(line.to>=to)break;
          line=view.state.doc.lineAt(line.to+1);
        }
      }
      return Decoration.set(lines);
    }
    return [EditorView.perLineTextDirection.of(true),ViewPlugin.fromClass(class {
      constructor(view){this.decorations=decorate(view);}
      update(update) {
        if(update.docChanged||update.viewportChanged||syntaxTree(update.startState)!==syntaxTree(update.state))
          this.decorations=decorate(update.view);
      }
    },{decorations:plugin=>plugin.decorations})];
  }
  const api=Object.freeze({version:VERSION,hast,direction,reactText,text,segment,elementProps,jsxRuntime,tokenElement,markdownEditor,stats});
  host.__codexFarsiRtl=api;
  if(typeof module!=='undefined' && module.exports) module.exports=api;
})(globalThis);
