"""Discover supported render contracts; reject unknown layouts before copying."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

MODULES = ['NvEJ', 'pxwu', 'JcEh', 'rCiO', 'D2CQ']
MANDATORY = {'NvEJ', 'pxwu', 'JcEh', 'rCiO'}
MODULE_ALIASES = {'oIcQ':'NvEJ', 'fJGz':'pxwu', 'kskh':'JcEh', 'QFzV':'rCiO'}
EDITOR_MODULES = ['HrMF', 'lakR']
IDENTIFIER = rb'[A-Za-z_$][\w$]*'
EDITOR_EXTENSION = re.compile(rb'("markdown"===('+IDENTIFIER+rb')\?('+IDENTIFIER+rb')\.q\.of\(('+IDENTIFIER+rb')\):\[\]),')
FACTORY = re.compile(rb'(?<=[{,])"?([A-Za-z0-9_$]{4})"?(?::\(?function)?\((\w+),(\w+),(\w+)\)\{')
INDEX_FACTORY = re.compile(rb'(?<=[{,])"?([A-Za-z0-9_$]{4})"?(?::\(?function)?\((?:[\w$]+(?:,[\w$]+){0,2})?\)\{')
TOKEN = re.compile(rb'function ([\w$]+)\(([\w$]+),([\w$]+),([\w$]+),([\w$]+)="",([\w$]+)=!1\)\{(?:var [\w$]+(?:,[\w$]+)*;)?if\(([\w$]+)\(\2\)\)return ([\w$]+)\(\2,\3,\4,\6\);')
RESOLVER = re.compile(rb'function (\w+)\((\w+)\)\{return null==\2&&null!=(\w+)\?\3:(\w+)\(\).join\(\2\?\?\4\(\).join\((\w+)\(\).homedir\(\),".cache","codex-runtimes"\),(\w+)\)\}')


def verified_read(archive,name):
    value=archive.read(name);integrity=archive.entry(name).get('integrity',{})
    if integrity.get('algorithm')!='SHA256' or hashlib.sha256(value).hexdigest()!=integrity.get('hash'):
        raise ValueError('Signed archive asset integrity failed: '+name)
    return value


def native_module(record, react_id):
    value = record['source'].encode()
    require = record['args'][2].encode()
    imports = dict(re.findall(rb'(\w+)='+re.escape(require)+rb'\("([^\"]+)"\)',value))
    jsx_variables = set(re.findall(rb'\b(\w+)\.jsxs?\b',value))
    candidates = [(local,imports[local]) for local in jsx_variables if local in imports]
    if len(candidates) != 1:
        raise ValueError('Ambiguous JSX runtime in '+record['id'])
    jsx_local,jsx_id = candidates[0]
    needle = require+b'("'+jsx_id+b'")'
    if value.count(needle) != 1:
        raise ValueError('JSX import was not unique in '+record['id'])
    value = value.replace(needle,b'(globalThis.__codexFarsiRtl?.jsxRuntime('+needle+b','+require+b'("'+react_id+b'"))??'+needle+b')')
    role=MODULE_ALIASES.get(record['id'],record['id'])
    metadata = {'id':role,'moduleId':record['id'],'jsxId':jsx_id.decode(),'reactId':react_id.decode(),'args':record['args']}
    if role=='JcEh':
        matches = list(TOKEN.finditer(value))
        if len(matches)!=1 or not all(b'case"'+kind+b'"' in value for kind in [b'paragraph',b'heading',b'list',b'table',b'code']):
            raise ValueError('Native token render contract changed.')
        match = matches[0];name,token,key,context,previous,last,guard,directive = match.groups()
        react_locals = [local for local,identifier in imports.items() if identifier==react_id]
        if len(react_locals)!=1:
            raise ValueError('Ambiguous React object in token renderer.')
        args = b','.join([token,key,context,previous,last])
        header = b'function '+name+b'('+token+b','+key+b','+context+b','+previous+b'="",'+last+b'=!1){'
        wrapper = header+b'let __cfrtlValue=__codexFaOriginalToken('+args+b');return globalThis.__codexFarsiRtl?.tokenElement?globalThis.__codexFarsiRtl.tokenElement(__cfrtlValue,'+token+b','+react_locals[0]+b'):__cfrtlValue;}'
        replacement = wrapper+match.group(0).replace(b'function '+name+b'(',b'function __codexFaOriginalToken(',1)
        value=value[:match.start()]+replacement+value[match.end():]
        metadata['tokenFunction']=name.decode()
        exported = re.search(re.escape(require)+rb'\.d\('+re.escape(record['args'][1].encode())+rb',\{([\w$]+):\(\)=>[\w$]+\}',record['source'].encode())
        if not exported:raise ValueError('Native renderer export contract changed.')
        metadata['rendererExport']=exported.group(1).decode()
    return value,metadata


def patch_markdown_editor(record):
    source=record['source'].encode()
    require=re.escape(record['args'][2].encode())
    view=re.search(rb'('+IDENTIFIER+rb')='+require+rb'\("mRGf"\)',source)
    language=re.search(rb'('+IDENTIFIER+rb')='+require+rb'\("grsw"\)',source)
    matches=list(EDITOR_EXTENSION.finditer(source))
    if not view or not language or len(matches)!=1 or matches[0].group(3)!=view.group(1) or b'cm-markdown-list-marker' not in source:
        raise ValueError('Markdown file editor extension contract changed.')
    match=matches[0]
    cm=view.group(1)
    extension=(match.group(1)+b','+b'"markdown"==='+match.group(2)
        +b'?(globalThis.__codexFarsiRtl?.markdownEditor('+cm+b'.L,'+cm+b'.Z,'+cm+b'.N,'+language.group(1)+b'.N)??[]):[],')
    return source[:match.start()]+extension+source[match.end():]


def plan(core, root, runtime, kit, cache):
    root=Path(root);kit=Path(kit);cache=Path(cache)
    app=core.Asar(root/'resources/app.asar');web=core.Asar(root/'resources/webview.asar')
    version=json.loads(app.read('package.json'))['version']
    cache.mkdir(parents=True,exist_ok=True)
    changes={};hooks=[];index={};inputs=[];assets={};diagram_candidates=[];dom_ids=set();counts={'hast':0,'plain':0}
    inspected=MODULES+list(MODULE_ALIASES)+EDITOR_MODULES
    for name,item in web.entries():
        if not name.startswith('webview/assets/') or not name.endswith('.js') or item.get('unpacked'):continue
        data=verified_read(web,name)
        factories=list(INDEX_FACTORY.finditer(data))
        found={m.group(1).decode() for m in factories}
        for marker in re.finditer(rb'\b\w+\.createRoot=function\(',data):
            preceding=[m for m in FACTORY.finditer(data) if m.start()<marker.start()]
            if preceding and b'export const __webpack_modules__=' in data and b'react-dom' in data[max(0,marker.start()-2000):marker.start()]:dom_ids.add((len(data),preceding[-1].group(1).decode()))
        # Entry bundles contain startup/import code. The isolated fixture only
        # registers standalone exported chunk factories, never app startup.
        if b'export const __webpack_modules__=' in data:
            for key in found:index.setdefault(key,[]).append(name)
        if found.intersection(inspected):
            path=cache/(hashlib.sha256(name.encode()).hexdigest()[:20]+'.js');path.write_bytes(data)
            inputs.append({'file':name,'path':str(path)});assets[name]=data
        value,hast=core.HAST_HOOK.subn(core.replacement_hast,data)
        value,plain=core.PLAIN_HOOK.subn(core.replacement_plain,value)
        counts['hast']+=hast;counts['plain']+=plain
        if value!=data:
            changes[name]=value;hooks.append({'asset':name,'hast':hast,'plain':plain})
        if b'ownerDocument.importNode' in data and b'data-mermaid-render-status' in data:
            diagram_candidates.append((name,data))
    if not 1<=counts['hast']<=12 or not 1<=counts['plain']<=64:
        raise ValueError('Unsupported prose render contract: '+str(counts))
    for paths in index.values():paths.sort(key=lambda name:web.entry(name)['size'])
    result=subprocess.run([runtime['node'],str(kit/'inspect-modules.cjs')],input=json.dumps({'files':inputs,'ids':inspected}),capture_output=True,encoding='utf-8',timeout=90)
    if result.returncode:raise ValueError('Could not inspect native renderer: '+result.stderr[-700:])
    all_records=json.loads(result.stdout)
    records=[r for r in all_records if r['id'] not in EDITOR_MODULES]
    editor_records=[r for r in all_records if r['id'] in EDITOR_MODULES and 'cm-markdown-list-marker' in r['source']]
    active_ids={r['id'] for r in records}
    family=MODULE_ALIASES if 'kskh' in active_ids else {key:key for key in MODULES}
    records=[r for r in records if r['id'] in family]
    if not MANDATORY.issubset({family[r['id']] for r in records}):raise ValueError('Required native renderer modules changed.')
    native=[r for r in records if family[r['id']]=='JcEh']
    react_ids=set()
    for record in native:
        body=record['source'].encode();require=record['args'][2].encode()
        imports=dict(re.findall(rb'(\w+)='+re.escape(require)+rb'\("([^\"]+)"\)',body))
        jsx={name for name in re.findall(rb'\b(\w+)\.jsxs?\b',body)}
        candidates={imports[name] for name in re.findall(rb'\b(\w+)\.Fragment\b',body) if name in imports and name not in jsx}
        if len(candidates)!=1:raise ValueError('React binding changed in native renderer.')
        react_ids.update(candidates)
    if len(react_ids)!=1:raise ValueError('Multiple React versions in native renderer.')
    react_id=next(iter(react_ids));native_meta=[];native_files=set()
    for record in records:
        name=record['file'];old=record['source'].encode();value=changes.get(name,assets[name])
        if value.count(old)!=1:raise ValueError('Ambiguous module location: '+record['id'])
        replacement,metadata=native_module(record,react_id)
        changes[name]=value.replace(old,replacement);native_files.add(name)
        native_meta.append({'asset':name,**metadata})
    editor_meta=[]
    for record in editor_records:
        name=record['file'];old=record['source'].encode();value=changes.get(name,assets[name])
        if value.count(old)!=1:raise ValueError('Ambiguous Markdown file editor module.')
        changes[name]=value.replace(old,patch_markdown_editor(record));native_files.add(name)
        editor_meta.append({'asset':name,'moduleId':record['id']})
    if not editor_meta:raise ValueError('Markdown file editor module was not found.')
    diagram_hooks=[]
    for name,data in diagram_candidates:
        for match in re.finditer(rb'(?:let |[(,])('+IDENTIFIER+rb')=('+IDENTIFIER+rb')\.ownerDocument.importNode\(',data):
            svg,container=match.groups();needle=container+b'.replaceChildren('+svg+b')'
            pos=data.find(needle,match.end(),match.end()+2200)
            if pos<0:continue
            value=changes.get(name,data)
            if value.count(needle)!=1:raise ValueError('Ambiguous diagram mount.')
            changes[name]=value.replace(needle,needle+b',globalThis.__codexFarsiRtlSvg?.apply('+svg+b')')
            diagram_hooks.append(name)
    if len(diagram_hooks)!=1:raise ValueError('Diagram mounting contract changed.')
    payload=b'\n'.join((kit/name).read_bytes() for name in ['rtl-engine.js','rtl-svg.js','rtl-runtime.js'])
    for name in native_files.union(diagram_hooks):changes[name]=payload+b'\n'+changes[name]
    changes[core.ASSET]=payload
    for name in ['webview/index.html','webview/detached-window.html']:
        original=verified_read(web,name)
        if original.count(b'</head>')!=1:raise ValueError('HTML entry changed.')
        changes[name]=original.replace(b'</head>',b'<script src="/assets/codex-farsi-rtl.js"></script></head>')
    native_changes={};resolver_meta=[]
    for name,item in app.entries():
        if not name.startswith('.vite/build/early-bootstrap-') or not name.endswith('.js'):continue
        data=verified_read(app,name);matches=list(RESOLVER.finditer(data))
        if not matches:continue
        if len(matches)!=1:raise ValueError('Ambiguous runtime root resolver.')
        match=matches[0];argument=match.group(2)
        needle=b'{return';replacement=b'{if(null=='+argument+b'&&process.env.CODEX_PRIMARY_RUNTIME_ROOT)return process.env.CODEX_PRIMARY_RUNTIME_ROOT;return'
        value=match.group(0).replace(needle,replacement,1)
        native_changes[name]=data[:match.start()]+value+data[match.end():]
        resolver_meta.append({'asset':name,'function':match.group(1).decode()})
    if len(native_changes)!=1:raise ValueError('Runtime discovery contract changed.')
    entries={name:web.entry(name) for name in changes if name!=core.ASSET}
    if not dom_ids:raise ValueError('React DOM smoke contract changed.')
    metadata={'appVersion':version,'counts':counts,'native':native_meta,'editor':editor_meta,'diagramAssets':diagram_hooks,'runtime':resolver_meta,'moduleIndex':index,'originalWebEntries':entries,'reactDomId':min(dom_ids)[1]}
    return {'resources/app.asar':app,'resources/webview.asar':web},{'resources/app.asar':native_changes,'resources/webview.asar':changes},hooks,metadata
