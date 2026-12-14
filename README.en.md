# Codex Farsi RTL 0.3.1

Unofficial Windows x64 patch for mixed Persian/English text, math and Mermaid labels. Builds a separate per-user copy of the locally installed official Codex app.

Install and open official Codex once, keep this folder under your own Windows profile, then run `Install-RTL.cmd`. Python 3.11+ is required; the bundled Codex Python is preferred automatically. Quit Codex fully and use the **Codex RTL** desktop shortcut. Keep the folder in place. Rename an older unrelated shortcut first.

Every launch checks the newest installed official app for the current Windows user. It validates the OpenAI signature, x64 architecture, signed ASAR header references and asset integrity, discovers supported renderer contracts, builds a new generation and runs syntax, archive and isolated native-rendering checks. Only a passing generation becomes active. An unsupported or failed update leaves the last verified generation active. No running user process is terminated.

Official downloads and installation remain the responsibility of Microsoft Store/the official installer. Enable Store automatic updates. This launcher follows **installed builds**, never downloads arbitrary app binaries. Unknown future renderer rewrites may require patch changes; automatic compatibility is not guaranteed. Latest validated package: `26.1209.5187.0`, internal version `26.1209.41427`, React `19.2.8`.

Commands: `Check-Version.cmd`, `Install-RTL.cmd`, `Start-RTL.cmd`, `Verify-RTL.cmd`, `Update-RTL.cmd` (explicit retry), `Rollback-RTL.cmd` (previous generation, holds the rejected one), `Diagnose-Processes.cmd` (read-only PID/session/path diagnostics). A newer source generation can update after rollback; explicit Update retries the held generation. First installation has no previous automatic generation. Generations occupy full app copies and are retained; they are not automatically deleted.

0.3.1 fixes false desktop detection from npm/standalone CLI processes and Chromium children. Desktop identity is checked from app metadata. Another Windows user's processes are excluded; your own desktop main process in a different RDP session still protects the shared user profile. The launcher never automatically terminates a process. For an in-place 0.3.0 upgrade, copy the files **inside** the new source ZIP folder over the existing kit and preserve `local/`. Then use the existing shortcut. If blocked, the error and Diagnose command identify the exact PID/session/path without logging full command lines or private chat text.

After cloning, run `Install-RTL.cmd`. To update patch source, run `git pull` while no install/update is running, then launch again. Old generations verify their own files independently of current source. Failed or interrupted stages remain for diagnosis. Local generated data belongs in ignored `local/` and must never be published.

Each Windows/RDP user installs under their own profile. Ownership and data paths are checked. Existing chats/login for that user are reused; the repository transfers no account or chats. A shared OpenAI account does not separate people's chats.

The official app and chat profile are not modified. ASAR integrity remains enabled in the copy; changing its expected archive hashes invalidates that copy's vendor Authenticode signature. MIT covers this patch source only, not Codex/runtime/vendor assets. This project is not affiliated with OpenAI.

The hidden test uses an isolated profile, local fixtures and loopback only. It never loads production app startup/account/IPC. Real React and Markdown/SVG renderers are exercised with application/media services stubbed; passing smoke tests do not prove every app feature or future compatibility.
