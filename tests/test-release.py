"""Release state tests with a fake gh runner; never access GitHub."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import unittest
import uuid
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('publish_release', ROOT / 'scripts/publish-release.py')
release = importlib.util.module_from_spec(spec); spec.loader.exec_module(release)


class Releases(unittest.TestCase):
    def setUp(self):
        self.parent = ROOT / 'local/release-tests'; self.parent.mkdir(parents=True, exist_ok=True)
        self.root = self.parent / uuid.uuid4().hex; self.root.mkdir(); (self.root / 'dist').mkdir()
        self.env = dict(GITHUB_ACTIONS='true', GITHUB_EVENT_NAME='push', DEFAULT_BRANCH='master',
                        GITHUB_REF='refs/heads/master', GITHUB_REPOSITORY='example/codex-rtl',
                        GITHUB_SHA='a' * 40, GH_TOKEN='synthetic-test-value')
        (self.root / 'compatibility.json').write_text('{"patchVersion":"0.3.2"}')
        (self.root / 'CHANGELOG.md').write_text('# Changelog\n\n## 0.3.2\n\n- Fix punctuation.\n\n## 0.3.1\n\n- Older.\n')
        (self.root / 'source-files.json').write_text('["compatibility.json","CHANGELOG.md","source-files.json"]')
        self.archive = self.root / 'dist/codex-farsi-rtl-0.3.2-source.zip'
        with zipfile.ZipFile(self.archive, 'w') as archive:
            for name in ['compatibility.json', 'CHANGELOG.md', 'source-files.json']:
                archive.write(self.root / name, 'codex-farsi-rtl-0.3.2/' + name)
        self.checksum = self.archive.with_suffix('.zip.sha256')
        self.checksum.write_text(hashlib.sha256(self.archive.read_bytes()).hexdigest() + '  ' + self.archive.name + '\n')
        self.calls = []
    def tearDown(self):
        assert self.root.resolve().is_relative_to(self.parent.resolve()); shutil.rmtree(self.root)
    def run_with(self, responses):
        def fake(args, **kwargs):
            self.calls.append(args)
            code, value = responses.pop(0)
            return subprocess.CompletedProcess(args, code, json.dumps(value) if not code else '', value if code else '')
        result = release.publish(self.root, self.env, fake)
        self.assertFalse(responses)
        return result
    def test_create_new_release_at_tested_commit(self):
        self.assertEqual(self.run_with([(1,'HTTP 404'),(1,'HTTP 404'),(0,'created')]), 'created')
        command = self.calls[-1]; self.assertEqual(command[1:4], ['release','create','v0.3.2'])
        self.assertEqual(command[command.index('--target')+1], self.env['GITHUB_SHA'])
        self.assertIn(str(self.archive), command); self.assertIn(str(self.checksum), command)
        self.assertNotIn('Older', Path(command[command.index('--notes-file')+1]).read_text())
    def test_existing_release_is_immutable(self):
        self.assertEqual(self.run_with([(0,{'tag_name':'v0.3.2'})]), 'existing'); self.assertEqual(len(self.calls),1)
    def test_permission_error_does_not_attempt_publication(self):
        with self.assertRaisesRegex(RuntimeError,'HTTP 403'): self.run_with([(1,'HTTP 403')])
        self.assertEqual(len(self.calls),1)
    def test_existing_tag_must_match_tested_commit(self):
        with self.assertRaisesRegex(ValueError,'another commit'):
            self.run_with([(1,'HTTP 404'),(0,{'object':{'type':'commit','sha':'b'*40}})])
        self.assertEqual(len(self.calls),2)
    def test_matching_annotated_tag_is_accepted(self):
        self.assertEqual(self.run_with([(1,'HTTP 404'),(0,{'object':{'type':'tag','sha':'b'*40}}),
            (0,{'object':{'type':'commit','sha':self.env['GITHUB_SHA']}}),(0,'created')]),'created')
    def test_pull_request_cannot_publish(self):
        self.env['GITHUB_EVENT_NAME']='pull_request'
        with self.assertRaisesRegex(ValueError,'default-branch'): self.run_with([])
        self.assertFalse(self.calls)
    def test_other_branch_cannot_publish(self):
        self.env['GITHUB_REF']='refs/heads/topic'
        with self.assertRaisesRegex(ValueError,'default-branch'): self.run_with([])
    def test_checksum_mismatch_refused_before_network(self):
        self.checksum.write_text('wrong')
        with self.assertRaisesRegex(ValueError,'checksum'): self.run_with([])
        self.assertFalse(self.calls)
    def test_missing_release_notes_refused_before_network(self):
        (self.root/'CHANGELOG.md').write_text('# No release notes')
        with self.assertRaisesRegex(ValueError,'release notes'): self.run_with([])
    def test_network_failure_does_not_attempt_create(self):
        with self.assertRaisesRegex(RuntimeError,'connection failed'): self.run_with([(1,'connection failed')])


if __name__ == '__main__': unittest.main()
