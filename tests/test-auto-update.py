"""State transitions and failure isolation without a real app/account."""
import hashlib
import json
from pathlib import Path
import shutil
import uuid
from types import SimpleNamespace
import sys
import unittest
import subprocess
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from auto_update import Manager, atomic_json, COPY_FILES


class Updates(unittest.TestCase):
    def setUp(self):
        self.test_parent=Path(__file__).resolve().parents[1]/'local/test-temp';self.test_parent.mkdir(parents=True,exist_ok=True)
        self.root=self.test_parent/uuid.uuid4().hex;self.root.mkdir()
        self.scope={'sid':'synthetic-owner','profile':str(self.root)}
        def owner(value,scope):
            if value.get('windowsUser')!=scope:raise ValueError('Wrong owner')
        self.p=SimpleNamespace(KIT=self.root,validate_owner=owner,core=SimpleNamespace(sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()),find_runtime=lambda *_:{})
        self.m=Manager(self.p,self.scope)
        self.old='a'*24;self.new='b'*24;self.third='c'*24
        self.ready(self.old);self.m.activate(self.old,{})
        self.m.source=lambda *_:(self.root,{}, {},self.new,'new')
        self.m.build=lambda *args:self.ready(args[3])
    def tearDown(self):
        assert self.root.resolve().is_relative_to(self.test_parent.resolve())
        shutil.rmtree(self.root)
    def ready(self,key):
        folder=self.m.generation(key);(folder/'app').mkdir(parents=True,exist_ok=True)
        hashes={}
        for name in COPY_FILES:
            f=folder/'app'/name;f.parent.mkdir(exist_ok=True,parents=True);f.write_text(key);hashes[name]=self.p.core.sha(f)
        atomic_json(folder/'manifest.json',{'state':'ready','key':key,'appVersion':'synthetic','windowsUser':self.scope,'smoke':{'passed':True},'copyFilesSHA256':hashes})
    def test_success_switches_and_retains_previous(self):
        self.assertEqual(self.m.update([]),self.new);self.assertEqual(self.m.state()['previous'],self.old);self.m.verify(self.old)
    def test_failed_build_keeps_active(self):
        def fail(*_):raise ValueError('smoke failed')
        self.m.build=fail;self.assertEqual(self.m.update([]),self.old);self.assertEqual(self.m.state()['active'],self.old)
    def test_explicit_update_reports_failure(self):
        self.m.build=lambda *_:(_ for _ in ()).throw(ValueError('smoke failed'))
        with self.assertRaisesRegex(ValueError,'smoke failed'):self.m.update([],retry=True)
        self.assertEqual(self.m.state()['active'],self.old)
    def test_failure_cached_and_explicit_retry(self):
        atomic_json(self.m.failures,{self.new:'incompatible'})
        self.assertEqual(self.m.update([]),self.old);self.assertEqual(self.m.update([],retry=True),self.new)
    def test_source_disappears_keeps_verified_copy(self):
        self.m.source=lambda *_:(_ for _ in ()).throw(ValueError('source removed'))
        self.assertEqual(self.m.update([]),self.old)
    def test_rollback_holds_rejected_generation(self):
        self.m.update([]);self.m.rollback();self.assertEqual(self.m.update([]),self.old);self.assertEqual(self.m.state()['held'],self.new)
    def test_newer_generation_after_rollback_allowed(self):
        self.m.update([]);self.m.rollback();self.m.source=lambda *_:(self.root,{}, {},self.third,'newer')
        self.assertEqual(self.m.update([]),self.third)
    def test_explicit_update_can_retry_held_generation(self):
        self.m.update([]);self.m.rollback();self.assertEqual(self.m.update([],retry=True),self.new)
    def test_tampered_copy_rejected(self):
        (self.m.generation(self.old)/'app/ChatGPT.exe').write_text('changed')
        with self.assertRaisesRegex(ValueError,'changed'):self.m.verify(self.old)
    def test_unready_candidate_rejected(self):
        self.ready(self.new);f=self.m.generation(self.new)/'manifest.json';v=json.loads(f.read_text());v['smoke']['passed']=False;atomic_json(f,v)
        with self.assertRaisesRegex(ValueError,'verification'):self.m.activate(self.new,self.m.state())
        self.assertEqual(self.m.state()['active'],self.old)
    def test_other_owner_rejected(self):
        f=self.m.generation(self.old)/'manifest.json';v=json.loads(f.read_text());v['windowsUser']['sid']='another-user';atomic_json(f,v)
        with self.assertRaisesRegex(ValueError,'owner'):self.m.verify(self.old)
    def test_path_traversal_rejected(self):
        for key in ['../active',None,'','A'*24,'a'*25]:
            with self.assertRaises(ValueError):self.m.generation(key)
    def test_lock_exclusive(self):
        with self.m.lock():
            with self.assertRaisesRegex(ValueError,'Another RTL update'):
                with self.m.lock():pass
        with self.m.lock():pass
    def test_no_rebuild_same_generation(self):
        self.m.source=lambda *_:(self.root,{}, {},self.old,'old')
        self.m.build=lambda *_:self.fail('Unexpected rebuild')
        self.assertEqual(self.m.update([]),self.old)
    def test_atomic_pointer_no_pending_file(self):
        self.assertFalse(self.m.pointer.with_suffix('.json.pending').exists());self.assertEqual(self.m.state()['active'],self.old)
    def prepare_launch(self):
        self.p.packages=lambda:[];self.p.launch_environment=lambda *_:{}
        self.m.update=lambda *_args,**_kwargs:self.old
        return SimpleNamespace(action='launch',app_dir=None,runtime_dir=None,no_shortcut=True)
    def test_launch_uses_new_desktop_guard(self):
        args=self.prepare_launch();seen=[];self.p.require_closed_desktop=lambda scope:seen.append(scope)
        with patch('auto_update.subprocess.Popen') as start:
            start.return_value.wait.side_effect=subprocess.TimeoutExpired('synthetic',3)
            self.m.main(args);start.assert_called_once()
        self.assertEqual(seen,[self.scope])
    def test_real_desktop_blocker_is_reported_before_start(self):
        args=self.prepare_launch()
        def blocked(_):raise ValueError('PID 101 | Windows session 8')
        self.p.require_closed_desktop=blocked
        with patch('auto_update.subprocess.Popen') as start:
            with self.assertRaisesRegex(ValueError,'PID 101'):self.m.main(args)
            start.assert_not_called()
    def test_fast_native_failure_is_not_reported_as_success(self):
        args=self.prepare_launch();self.p.require_closed_desktop=lambda scope:None
        with patch('auto_update.subprocess.Popen') as start:
            start.return_value.wait.return_value=7
            with self.assertRaisesRegex(ValueError,'exit code 7.*startup.log'):self.m.main(args)
        self.assertIn('Starting Codex synthetic',(self.m.local/'logs/startup.log').read_text())
    def test_clean_exit_without_desktop_is_reported(self):
        args=self.prepare_launch();self.p.require_closed_desktop=lambda scope:None;self.p.own_app_processes=lambda scope:[]
        with patch('auto_update.subprocess.Popen') as start:
            start.return_value.wait.return_value=0
            with self.assertRaisesRegex(ValueError,'exit code 0'):self.m.main(args)
    def test_same_copy_single_instance_handoff_is_accepted(self):
        args=self.prepare_launch();self.p.require_closed_desktop=lambda scope:None
        self.p.own_app_processes=lambda scope:[{'kind':'desktop','path':str(self.m.generation(self.old)/'app/ChatGPT.exe')}]
        with patch('auto_update.subprocess.Popen') as start:
            start.return_value.wait.return_value=0;self.m.main(args)


if __name__=='__main__':unittest.main()
