"""Account separation regressions. No chats read; no app started or stopped."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

KIT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('portable_user', KIT / 'portable.py')
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
RESULTS = []


class UserScopeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=KIT)
        self.root = Path(self.temp.name).resolve()
        self.profile = self.root / 'Alice'
        self.scope = {'sid': 'S-1-5-21-1001', 'profile': str(self.profile), 'localAppData': str(self.profile / 'AppData/Local'),
                      'appData': str(self.profile / 'AppData/Roaming'), 'desktop': str(self.profile / 'Desktop'),
                      'sessionId': 3, 'elevated': False, 'codexHome': str(self.profile / '.codex'), 'userDataOverride': None}
        self.desktop_app = self.root / 'CodexDesktop'
        (self.desktop_app / 'resources').mkdir(parents=True)
        (self.desktop_app / 'resources/owl-app.ini').write_text('[Owl]\nUserDataDirectoryName=Codex\n', encoding='utf-8')

    def tearDown(self):
        assert self.root.parent == KIT and self.root.name.startswith('tmp')
        self.temp.cleanup()

    def identity(self, kit=None, env=None):
        result = subprocess.CompletedProcess([], 0, json.dumps(self.scope), '')
        with patch.object(p, 'powershell', return_value=result), patch.object(p, 'KIT', kit or self.profile / 'Documents/RTL'), patch.dict(os.environ, env or {}, clear=True):
            return p.user_scope()

    def test_default_home_is_current_windows_profile(self):
        self.assertEqual(self.identity()['codexHome'], str(self.profile / '.codex'))

    def test_public_installation_location_rejected(self):
        with self.assertRaisesRegex(ValueError, 'own Windows profile'):
            self.identity(kit=self.root / 'Public/RTL')

    def test_other_users_profile_rejected(self):
        with self.assertRaises(ValueError):
            self.identity(kit=self.root / 'Bob/RTL')

    def test_shared_codex_home_rejected(self):
        with self.assertRaisesRegex(ValueError, 'CODEX_HOME'):
            self.identity(env={'CODEX_HOME': str(self.root / 'Shared/.codex')})

    def test_shared_ui_profile_rejected(self):
        with self.assertRaisesRegex(ValueError, 'CODEX_ELECTRON_USER_DATA_PATH'):
            self.identity(env={'CODEX_ELECTRON_USER_DATA_PATH': str(self.root / 'Shared/Codex')})

    def test_own_existing_custom_home_is_preserved(self):
        home = self.profile / 'private-existing-chats'
        self.assertEqual(self.identity(env={'CODEX_HOME': str(home)})['codexHome'], str(home))

    def test_copy_cannot_be_reused_by_different_sid(self):
        manifest = {'windowsUser': {'sid': 'S-1-5-21-2002', 'profile': self.scope['profile']}}
        with self.assertRaisesRegex(ValueError, 'different Windows account'):
            p.validate_owner(manifest, self.scope)

    def test_owner_sid_and_profile_match_required(self):
        manifest = {'windowsUser': {'sid': self.scope['sid'], 'profile': self.scope['profile']}}
        p.validate_owner(manifest, self.scope)
        manifest['windowsUser']['profile'] = str(self.root / 'Bob')
        with self.assertRaises(ValueError):
            p.validate_owner(manifest, self.scope)

    def test_elevation_does_not_change_account_binding(self):
        manifest = {'windowsUser': {'sid': self.scope['sid'], 'profile': self.scope['profile']}}
        elevated = {**self.scope, 'elevated': True}
        p.validate_owner(manifest, elevated)
        with self.assertRaises(ValueError):
            p.validate_owner(manifest, {**elevated, 'sid': 'S-1-5-21-2002'})

    def test_shared_windows_appdata_is_rejected(self):
        self.scope['appData'] = str(self.root / 'Shared/AppData')
        with self.assertRaisesRegex(ValueError, 'appData'):
            self.identity()

    def test_public_desktop_is_never_written(self):
        with patch.object(p.links, 'write_shortcut') as write:
            with self.assertRaisesRegex(ValueError, 'private Windows profile'):
                p.shortcut({**self.scope, 'desktop': str(self.root / 'Public/Desktop')})
            write.assert_not_called()

    def test_child_environment_is_user_scoped_and_parent_unchanged(self):
        runtime = dict(root='runtime', bundleVersion='test', node='node', nodeModules='modules', python='python')
        with patch.dict(os.environ, {'CODEX_HOME': 'shared', 'HOME': 'shared', 'CODEX_ELECTRON_USER_DATA_PATH': 'shared'}):
            before = dict(os.environ)
            child = p.launch_environment(self.scope, runtime)
            self.assertEqual(child['CODEX_HOME'], self.scope['codexHome'])
            self.assertEqual(child['HOME'], self.scope['profile'])
            self.assertNotIn('CODEX_ELECTRON_USER_DATA_PATH', child)
            self.assertEqual(dict(os.environ), before)

    def processes(self, items, expected, error=False):
        # Execute the actual shipped PowerShell filtering, with synthetic WMI
        # responses. No other users or running processes are queried here.
        rows = []
        for i, item in enumerate(items):
            sid, session, path, code = item[:4]
            command = item[4] if len(item)>4 else ''
            name = Path(path).name if path else 'Codex.exe'
            rows.append("[pscustomobject]@{ProcessId=" + str(i+101) + ";SessionId=" + str(session) + ';ExecutablePath=' + p.quote_ps(path) + ';Name=' + p.quote_ps(name) + ';CommandLine=' + p.quote_ps(command) + ';TestSid=' + p.quote_ps(sid) + ';TestCode=' + str(code) + '}')
        prefix = 'function Get-CimInstance { @(' + ','.join(rows) + ') }; '
        prefix += 'function Invoke-CimMethod {param($InputObject,$MethodName,$ErrorAction) [pscustomobject]@{ReturnValue=$InputObject.TestCode;Sid=$InputObject.TestSid}}; '
        real = p.powershell
        with patch.object(p, 'powershell', side_effect=lambda script: real(prefix + script)):
            if error:
                with self.assertRaisesRegex(ValueError, 'owner'):
                    p.running_own_apps(self.scope)
            else:
                self.assertEqual(p.running_own_apps(self.scope), expected)

    def test_other_users_running_apps_do_not_block(self):
        self.processes([('S-1-5-21-2002', 4, r'C:\Apps\ChatGPT.exe', 0)], 0)

    def test_same_user_other_rdp_session_still_protects_profile(self):
        self.processes([(self.scope['sid'], 8, str(self.desktop_app/'ChatGPT.exe'), 0)], 1)

    def test_cli_is_excluded_from_desktop_guard(self):
        self.processes([(self.scope['sid'], 3, r'C:\Apps\resources\codex.exe', 0)], 0)

    def test_other_users_unreadable_process_is_ignored(self):
        self.processes([('', 9, '', 2)], 0)

    def test_unknown_process_in_own_session_cancels_launch(self):
        self.processes([('', 3, '', 2)], 0, error=True)

    def test_npm_codex_cli_does_not_block(self):
        self.processes([(self.scope['sid'], 3, str(self.root/'npm/vendor/codex.exe'), 0)], 0)

    def test_standalone_codex_cli_does_not_block(self):
        self.processes([(self.scope['sid'], 3, str(self.root/'bin/Codex.exe'), 0)], 0)

    def test_renderer_gpu_utility_and_crashpad_are_ignored(self):
        for argument in ['--type=renderer', '--type=gpu-process', '--type=utility', '"--type=renderer"', '--type renderer', '--crashpad-handler']:
            self.processes([(self.scope['sid'], 3, str(self.desktop_app/'ChatGPT.exe'), 0, '"app.exe" '+argument)], 0)

    def test_unknown_owner_renderer_does_not_hold_desktop_lock(self):
        self.processes([('', 3, '', 2, '"app.exe" --type=renderer')], 0)

    def test_desktop_main_is_still_counted(self):
        self.processes([(self.scope['sid'], 3, str(self.desktop_app/'ChatGPT.exe'), 0)], 1)

    def test_desktop_launcher_is_recognized_from_metadata(self):
        self.processes([(self.scope['sid'], 3, str(self.desktop_app/'Codex.exe'), 0)], 1)

    def test_other_users_real_desktop_is_ignored(self):
        self.processes([('S-1-5-21-2002', 4, str(self.desktop_app/'ChatGPT.exe'), 0)], 0)

    def test_other_chatgpt_app_profile_is_ignored(self):
        (self.desktop_app/'resources/owl-app.ini').write_text('[Owl]\nUserDataDirectoryName=ChatGPT\n')
        self.processes([(self.scope['sid'], 3, str(self.desktop_app/'ChatGPT.exe'), 0)], 0)

    def test_isolated_native_fixture_is_ignored(self):
        (self.desktop_app/'resources/owl-app.ini').write_text('[Owl]\nUserDataDirectoryName=CodexRTLIsolatedSmoke\n')
        self.processes([(self.scope['sid'], 3, str(self.desktop_app/'ChatGPT.exe'), 0)], 0)

    def test_unknown_owner_of_real_desktop_still_refused(self):
        self.processes([('', 3, str(self.desktop_app/'ChatGPT.exe'), 2)], 0, error=True)

    def test_command_lines_are_not_exposed_in_diagnostics(self):
        fixture={'processes':[{'pid':101,'sessionId':3,'path':str(self.root/'bin/codex.exe'),'name':'codex.exe','ownerKnown':True,'helper':False}]}
        with patch.object(p,'powershell',return_value=subprocess.CompletedProcess([],0,json.dumps(fixture),'')):
            rows=p.own_app_processes(self.scope)
        self.assertNotIn('CommandLine',str(rows));self.assertNotIn('commandLine',str(rows))

    def test_blocker_error_identifies_exact_pid_and_session(self):
        fixture={'processes':[{'pid':101,'sessionId':8,'path':str(self.desktop_app/'ChatGPT.exe'),'name':'ChatGPT.exe','ownerKnown':True,'helper':False}]}
        with patch.object(p,'powershell',return_value=subprocess.CompletedProcess([],0,json.dumps(fixture),'')):
            with self.assertRaisesRegex(ValueError,'PID 101 \\| Windows session 8'):
                p.require_closed_desktop(self.scope)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(UserScopeTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {'installerRevision': 3, 'userScopeTests': result.testsRun, 'passed': result.wasSuccessful(),
              'scope': 'Synthetic accounts and process-owner responses; no real second Windows account was used. No chats read or app processes started/stopped.'}
    (KIT / 'user-scope-test-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    raise SystemExit(0 if result.wasSuccessful() else 1)
