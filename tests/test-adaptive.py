"""Synthetic renderer discovery and asset-integrity refusal tests."""
import hashlib
from pathlib import Path
import sys
import unittest
import time
import json
import shutil
import subprocess
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import adaptive_patch as a
import patch_core as core


class Discovery(unittest.TestCase):
    def record(self):
        return {'id':'JcEh','args':['e','t','n'],'source':'function(e,t,n){n.d(t,{lX:()=>Q});var r=n("JSX1"),h=n("REA1");function A(e,t,n,l="",a=!1){if(R(e))return p(e,t,n,a);switch(e.type){case"paragraph":case"heading":case"list":case"table":case"code":return r.jsx(h.Fragment,{children:e.text})}}function Q(){}}'}
    def test_native_token_wrapper_preserves_original_once(self):
        value,meta=a.native_module(self.record(),b'REA1')
        self.assertEqual(value.count(b'let __cfrtlValue=__codexFaOriginalToken(e,t,n,l,a)'),1)
        self.assertEqual(value.count(b'function __codexFaOriginalToken('),1)
        self.assertEqual(meta['rendererExport'],'lX');self.assertEqual(meta['jsxId'],'JSX1')
    def test_unknown_token_signature_refused(self):
        r=self.record();r['source']=r['source'].replace('a=!1','a=true')
        with self.assertRaisesRegex(ValueError,'contract changed'):a.native_module(r,b'REA1')
    def test_native_token_wrapper_preserves_hoisted_local_declarations(self):
        r=self.record();r['source']=r['source'].replace('{if(R(e))','{var i,o,d,f,h,$;if(R(e))')
        value,_=a.native_module(r,b'REA1')
        self.assertIn(b'function __codexFaOriginalToken(e,t,n,l="",a=!1){var i,o,d,f,h,$;if(R(e))',value)
        self.assertEqual(value.count(b'var i,o,d,f,h,$;'),1)
    def test_renderer_export_supports_dollar_named_function(self):
        r=self.record();r['source']=r['source'].replace('lX:()=>Q','lX:()=>$').replace('function Q()','function $()')
        _,meta=a.native_module(r,b'REA1');self.assertEqual(meta['rendererExport'],'lX')
    def test_file_direction_extension_only_runs_for_markdown(self):
        source='function(e,t,n){let c=n("mRGf"),l=n("grsw");const marker="cm-markdown-list-marker";return ["markdown"===r?c.q.of(t$):[],c.L.lineWrapping]}'
        record={'args':['e','t','n'],'source':source}
        patched=a.patch_markdown_editor(record)
        addition=b'"markdown"===r?(globalThis.__codexFarsiRtl?.markdownEditor(c.L,c.Z,c.N,l.N)??[]):[],'
        self.assertIn(addition,patched)
        self.assertEqual(patched.replace(addition,b''),source.encode())
        record['source']=source.replace('c.q.of(t$)','d.q.of(t$)')
        with self.assertRaisesRegex(ValueError,'editor extension contract'):a.patch_markdown_editor(record)
    def test_missing_table_contract_refused(self):
        r=self.record();r['source']=r['source'].replace('case"table":','')
        with self.assertRaisesRegex(ValueError,'contract changed'):a.native_module(r,b'REA1')
    def test_ambiguous_jsx_binding_refused(self):
        r=self.record();r['source']=r['source'].replace('function Q(){}','function Q(){var j=n("JSX2");j.jsx("p",{})}')
        with self.assertRaisesRegex(ValueError,'Ambiguous JSX'):a.native_module(r,b'REA1')
    def test_original_asset_hash_required(self):
        data=b'original';entry={'integrity':{'algorithm':'SHA256','hash':hashlib.sha256(data).hexdigest()}}
        archive=SimpleNamespace(read=lambda _:data,entry=lambda _:entry)
        self.assertEqual(a.verified_read(archive,'fixture'),data)
        archive.read=lambda _:b'tampered'
        with self.assertRaisesRegex(ValueError,'integrity failed'):a.verified_read(archive,'fixture')
    def test_both_supported_factory_syntaxes(self):
        for value in [b'{ABcd:(function(e,t,n){',b'{ABcd(e,t,n){']:
            self.assertEqual(a.FACTORY.search(value).group(1),b'ABcd')
    def test_runtime_contract_detects_identifiers(self):
        value=b'function fresh(x){return null==x&&null!=cache?cache:path().join(x??path().join(os().homedir(),".cache","codex-runtimes"),bundle)}'
        self.assertEqual(a.RESOLVER.search(value).group(1),b'fresh')
    def test_hast_converter_handles_direct_member_and_local_calls(self):
        options=b'(tree,{Fragment:r.Fragment,components:c,ignoreInvalidStyle:!0,jsx:r.jsx,jsxs:r.jsxs,passKeys:!0,passNode:!0})'
        for converter in [b'(0,y.H)',b'y.H',b'EP']:
            value,count=core.HAST_HOOK.subn(core.replacement_hast,converter+options)
            self.assertEqual(count,1);self.assertEqual(value.replace(b'(globalThis.__codexFarsiRtl?.hast(tree)??tree)',b'tree'),converter+options)
    def test_changed_hast_options_are_not_silently_accepted(self):
        value=b'EP(tree,{Fragment:r.Fragment,components:c,ignoreInvalidStyle:!0,jsx:r.jsx,jsxs:r.jsxs,passKeys:!1,passNode:!0})'
        self.assertIsNone(core.HAST_HOOK.search(value))
    def test_plain_prose_handles_direct_and_unbound_jsx_calls(self):
        props=b'("div",{ref:node,className:"text-size-chat whitespace-pre-wrap",dir:"auto",children:text})'
        for factory in [b'(0,r.jsx)',b'r.jsx']:
            value,count=core.PLAIN_HOOK.subn(core.replacement_plain,factory+props)
            self.assertEqual(count,1);self.assertIn(b'ref:node',value);self.assertIn(b'reactText(text,r.jsx)',value)
    def test_long_embedded_identifiers_do_not_cause_repeated_suffix_scans(self):
        value=b'const embedded="'+b'a'*100000+b'";'
        started=time.monotonic()
        self.assertIsNone(core.HAST_HOOK.search(value));self.assertIsNone(core.PLAIN_HOOK.search(value))
        self.assertLess(time.monotonic()-started,2)
    def test_batch_syntax_check_parses_esm_without_executing_it(self):
        node=shutil.which('node')
        if not node:self.skipTest('Node is not available on PATH')
        script=Path(__file__).resolve().parents[1]/'inspect-modules.cjs'
        result=subprocess.run([node,'--experimental-vm-modules',str(script)],input=json.dumps({'syntaxOnly':True,'files':[
            {'file':'valid.mjs','source':'export const value = import.meta.url;'},
            {'file':'no-evaluation.mjs','source':'throw Error("must not execute"); export const value = 1;'}]}),capture_output=True,encoding='utf-8')
        self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(json.loads(result.stdout)['checked'],2)
    def test_batch_syntax_check_rejects_invalid_javascript(self):
        node=shutil.which('node')
        if not node:self.skipTest('Node is not available on PATH')
        script=Path(__file__).resolve().parents[1]/'inspect-modules.cjs'
        result=subprocess.run([node,'--experimental-vm-modules',str(script)],input=json.dumps({'syntaxOnly':True,'files':[
            {'file':'broken.mjs','source':'export const value = ;'}]}),capture_output=True,encoding='utf-8')
        self.assertNotEqual(result.returncode,0)
    def test_fixture_worker_accepts_multiple_verified_registrations(self):
        node=shutil.which('node')
        if not node:self.skipTest('Node is not available on PATH')
        script=Path(__file__).resolve().parents[1]/'smoke/inspect-chunk.cjs'
        inputs=[{'source':'export const __webpack_modules__={Demo(e){throw Error("factory must not run")}};'},
                {'source':'export const __webpack_modules__={Next(e){e.exports=import.meta.url}};'}]
        result=subprocess.run([node,'--experimental-vm-modules',str(script),'--stream'],input=''.join(json.dumps(value)+'\n' for value in inputs),capture_output=True,encoding='utf-8',timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        replies=[json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(len(replies),2);self.assertTrue(all(row['ok'] for row in replies))
        self.assertIn('Demo',replies[0]['factories']);self.assertIn('Next',replies[1]['factories'])


if __name__=='__main__':unittest.main()
