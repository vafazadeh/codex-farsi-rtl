"""Synthetic renderer discovery and asset-integrity refusal tests."""
import hashlib
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import adaptive_patch as a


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


if __name__=='__main__':unittest.main()
