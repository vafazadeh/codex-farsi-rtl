"""Build a separate, version-checked Codex copy. Python standard library only.

The installed app, security settings, and app data are never modified. The
workspace copy's expected ASAR checksum is updated (integrity remains enforced);
that copy no longer has a valid vendor Authenticode signature. No downloaded
script or package is executed by this installer.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from datetime import datetime, timezone

KIT = Path(__file__).resolve().parent
SUPPORTED = '26.1123.101703'
ASSET = 'webview/assets/codex-farsi-rtl.js'
PRELOAD = 'webview/assets/async/400187.2ef54b8a93.js'
RUNTIME_RESOLVER = '.vite/build/early-bootstrap-824-3543f66005fc0df6.js'
DIAGRAM_COMPONENT = 'webview/assets/async/5473.5d9a77a123.js'
HAST_HOOK = re.compile(rb'((?:\(0,[A-Za-z_$][\w$]*\.[A-Za-z_$][\w$]*\)|(?<![\w$.])[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)?))\(([a-zA-Z_$][\w$]*),\{Fragment:([a-zA-Z_$][\w$]*)\.Fragment,components:([a-zA-Z_$][\w$]*),ignoreInvalidStyle:!0,jsx:\3\.jsx,jsxs:\3\.jsxs,passKeys:!0,passNode:!0\}\)')
PLAIN_HOOK = re.compile(rb'(?:\(0,([a-zA-Z_$][\w$]*)\.jsx\)|(?<![\w$.])([a-zA-Z_$][\w$]*)\.jsx)\("div",\{ref:([a-zA-Z_$][\w$]*),className:"text-size-chat whitespace-pre-wrap",dir:"auto",children:([a-zA-Z_$][\w$]*)\}\)')

def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def child_of(path, parent):
    return Path(path).resolve().is_relative_to(Path(parent).resolve())

class Asar:
    def __init__(self, path):
        self.path = Path(path)
        with self.path.open('rb') as f:
            words = struct.unpack('<4I', f.read(16))
            if words[0] != 4 or words[3] > 64 * 1024 * 1024:
                raise ValueError('Unexpected ASAR header')
            self.header = json.loads(f.read(words[3]))
            self.start = 8 + words[1]

    def header_hash(self):
        with self.path.open('rb') as f:
            words=struct.unpack('<4I',f.read(16))
            return hashlib.sha256(f.read(words[3])).hexdigest()

    def entries(self, folder=None, prefix=''):
        for name, item in (folder or self.header)['files'].items():
            name = f'{prefix}/{name}' if prefix else name
            if 'files' in item:
                yield from self.entries(item, name)
            else:
                yield name, item

    def entry(self, name):
        item = self.header
        for part in name.strip('/').split('/'):
            item = item['files'][part]
        return item

    def read(self, name):
        item = self.entry(name)
        if item.get('unpacked'):
            return Path(str(self.path)+'.unpacked', name).read_bytes()
        with self.path.open('rb') as f:
            f.seek(self.start + int(item['offset']))
            value=f.read(item['size'])
        if len(value) != item['size']:
            raise ValueError(f'Truncated ASAR asset: {name}')
        return value

    def write_copy(self, target, changes):
        header=copy.deepcopy(self.header)
        offset=self.path.stat().st_size-self.start
        for name, data in changes.items():
            item=header
            parts=name.split('/')
            for part in parts[:-1]:
                item=item.setdefault('files',{}).setdefault(part,{'files':{}})
            original=item.setdefault('files',{}).get(parts[-1],{})
            updated={k:v for k,v in original.items() if k not in ('unpacked','link','integrity')}
            updated.update(size=len(data),offset=str(offset))
            block=original.get('integrity',{}).get('blockSize',4194304)
            updated['integrity']={'algorithm':'SHA256','hash':hashlib.sha256(data).hexdigest(),'blockSize':block,
                'blocks':[hashlib.sha256(data[i:i+block]).hexdigest() for i in range(0,len(data),block)]}
            item['files'][parts[-1]]=updated
            offset+=len(data)
        encoded=json.dumps(header,separators=(',',':'),ensure_ascii=False).encode('utf-8')
        padded=(len(encoded)+3)//4*4
        pickle_size=8+padded
        with Path(target).open('wb') as out, self.path.open('rb') as src:
            out.write(struct.pack('<4I',4,pickle_size,4+padded,len(encoded)))
            out.write(encoded)
            out.write(b'\0'*(padded-len(encoded)))
            src.seek(self.start)
            shutil.copyfileobj(src,out,8*1024*1024)
            for data in changes.values(): out.write(data)

def replacement_hast(match):
    whole=match.group(0)
    old=b'('+match.group(2)+b',{Fragment:'
    new=b'((globalThis.__codexFarsiRtl?.hast('+match.group(2)+b')??'+match.group(2)+b'),{Fragment:'
    if whole.count(old)!=1: raise ValueError('Ambiguous renderer hook')
    return whole.replace(old,new)

def replacement_plain(match):
    runtime,value=match.group(1) or match.group(2),match.group(4)
    return (b'(0,'+runtime+b'.jsx)("div",{ref:'+match.group(3)
        +b',className:"text-size-chat whitespace-pre-wrap","data-codex-fa-plain":"",dir:typeof '+value+b'==="string"?(globalThis.__codexFarsiRtl?.direction('
        +value+b')??"auto"):"auto",children:globalThis.__codexFarsiRtl?.reactText('+value+b','+runtime+b'.jsx)??'+value+b'})')

def patch_native_preload(preload, payload):
    native_hooks=[]
    for module in ['NvEJ','pxwu','JcEh','rCiO','D2CQ']:
        marker=re.search(rb'\b'+module.encode()+rb':\(function\((\w+),(\w+),(\w+)\)\{',preload)
        if not marker: raise ValueError(f'Native Markdown module missing: {module}')
        require=marker.group(3)
        needle=require+b'("ABep")'
        position=preload.find(needle,marker.end(),marker.end()+1200)
        if position<0: raise ValueError(f'JSX import missing in {module}')
        replacement=(b'(globalThis.__codexFarsiRtl?.jsxRuntime('+needle+b','+require+b'("zd8w"))??'+needle+b')')
        preload=preload[:position]+replacement+preload[position+len(needle):]
        native_hooks.append(module)
    signature=b'function b(e,t,n,i="",a=!1){if(R(e))return h(e,t,n,a);'
    if preload.count(signature)!=1: raise ValueError('Native token renderer signature is not unique')
    wrapper=(b'function b(e,t,n,i="",a=!1){let v=__codexFaOriginalS(e,t,n,i,a);return globalThis.__codexFarsiRtl?.tokenElement?globalThis.__codexFarsiRtl.tokenElement(v,e,p):v;}'
        +b'function __codexFaOriginalS(e,t,n,i="",a=!1){if(R(e))return h(e,t,n,a);')
    preload=preload.replace(signature,wrapper)
    return payload+b'\n'+preload,native_hooks


def plan_changes(archive):
    changes={}
    hooks=[]
    for name,item in archive.entries():
        if not name.startswith('webview/') or not name.endswith('.js') or item.get('unpacked'):
            continue
        original=archive.read(name)
        value,hast_count=HAST_HOOK.subn(replacement_hast,original)
        value,plain_count=PLAIN_HOOK.subn(replacement_plain,value)
        if value!=original:
            changes[name]=value
            hooks.append({'asset':name,'hast':hast_count,'plain':plain_count,'originalSHA256':hashlib.sha256(original).hexdigest()})
    hast_count=sum(x['hast'] for x in hooks)
    plain_count=sum(x['plain'] for x in hooks)
    if hast_count != 3 or plain_count != 15:
        raise ValueError(f'Unsupported renderer layout: HAST={hast_count}, plain={plain_count}; no application copy was changed.')
    script=b'<script src="/assets/codex-farsi-rtl.js"></script>'
    for name in ['webview/index.html','webview/detached-window.html']:
        value=archive.read(name)
        if value.count(b'</head>')!=1: raise ValueError(f'Unexpected HTML entry: {name}')
        changes[name]=value.replace(b'</head>',script+b'</head>')
    payload=(KIT/'rtl-engine.js').read_bytes()+b'\n'+(KIT/'rtl-svg.js').read_bytes()+b'\n'+(KIT/'rtl-runtime.js').read_bytes()
    changes[ASSET]=payload
    preload=archive.read(PRELOAD)
    patched_preload,native_hooks=patch_native_preload(preload,payload)
    changes[PRELOAD]=patched_preload
    hooks.append({'asset':PRELOAD,'hast':0,'plain':0,'nativeModules':native_hooks,'nativeTokenRenderer':True,
        'originalSHA256':hashlib.sha256(archive.read(PRELOAD)).hexdigest()})
    diagram=archive.read(DIAGRAM_COMPONENT)
    marker=b'e.replaceChildren(f);let d={themeVariables:L,isDarkMode:E,usePele:T};'
    if diagram.count(marker)!=1: raise ValueError('Diagram SVG mount signature was not unique')
    changes[DIAGRAM_COMPONENT]=diagram.replace(marker,b'e.replaceChildren(f);globalThis.__codexFarsiRtlSvg?.apply(f);let d={themeVariables:L,isDarkMode:E,usePele:T};')
    hooks.append({'asset':DIAGRAM_COMPONENT,'hast':0,'plain':0,'diagramLabels':True,
        'originalSHA256':hashlib.sha256(diagram).hexdigest()})
    return changes,hooks


def plan_runtime_changes(archive):
    resolver=archive.read(RUNTIME_RESOLVER)
    old=b'function e_(e){return null==e&&null!=C?C:d().join(e??d().join(u().homedir(),".cache","codex-runtimes"),E)}'
    new=b'function e_(e){if(null==e&&process.env.CODEX_PRIMARY_RUNTIME_ROOT)return process.env.CODEX_PRIMARY_RUNTIME_ROOT;return null==e&&null!=C?C:d().join(e??d().join(u().homedir(),".cache","codex-runtimes"),E)}'
    if resolver.count(old)!=1: raise ValueError('Bundled runtime resolver signature was not unique')
    return {RUNTIME_RESOLVER:resolver.replace(old,new)}

def verify_original(source, baseline):
    current={name:sha(source/name) for name in baseline}
    if current != baseline: raise RuntimeError('Installed app changed during build; stop and inspect before use.')
    return current

def synchronized_executable(source_exe, old_hash, new_hash):
    blob=source_exe if isinstance(source_exe,bytes) else Path(source_exe).read_bytes()
    old=old_hash.encode('ascii')
    if blob.count(old)!=1: raise RuntimeError('Expected exactly one embedded ASAR checksum; copy was not changed.')
    position=blob.index(old)
    if b'asar' not in blob[max(0,position-160):position].lower():
        raise RuntimeError('ASAR checksum resource context was not recognized.')
    # Equal-length resource replacement. This does not disable the integrity
    # check or edit its code. Vendor signing cannot survive a local rebuild.
    return blob.replace(old,new_hash.encode('ascii'))
