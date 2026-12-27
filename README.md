# Codex Farsi RTL

[![Test and release](https://github.com/vafazadeh/codex-farsi-rtl/actions/workflows/checks.yml/badge.svg)](https://github.com/vafazadeh/codex-farsi-rtl/actions/workflows/checks.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A community patch for mixed Persian and English text in the Codex desktop app on Windows. It builds and tests a separate copy of your installed app, leaving the official installation and chat data in place.

[فارسی](docs/README.fa.md) · [Releases](https://github.com/vafazadeh/codex-farsi-rtl/releases) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)

## Features

- Right-to-left prose in read-only and editable Markdown file previews, with per-line direction and fenced code kept left to right.

- Paragraph direction and isolated English phrases in Persian prose.
- Persian commas, semicolons and question marks between technical names, including formatted text.
- Code, MathML, tables and Mermaid labels with preserved logical text.
- Per-user installation and Windows/RDP process checks that distinguish the desktop app from the Codex CLI and Chromium helpers.
- Automatic rebuilding for compatible **installed** Codex updates, with isolated rendering tests before activation and a previous generation for rollback.

## Requirements

- Windows x64 and an official Codex installation.
- The Codex primary runtime: open the official app once and let its components install.
- Python 3.11 or newer. The launchers prefer Codex's bundled Python when available.
- A private folder inside your Windows user profile and space for full app copies.
- Git for clone/pull installation. Administrator access is not required.

The latest locally validated Codex package is `26.1218.6710.0` (internal build `26.1218.51550`, React `19.3.1`). Unknown future layouts are rejected; support for every future version is not guaranteed.

## Installation

Run PowerShell as your own Windows/RDP user:

```powershell
Set-Location (Join-Path $env:USERPROFILE 'Documents')
git clone https://github.com/vafazadeh/codex-farsi-rtl.git
Set-Location codex-farsi-rtl
.\Install-RTL.cmd
```

After installation succeeds, quit the desktop app fully and open **Codex RTL** from your desktop or run `Start-RTL.cmd`.

Keep the cloned folder in place: the shortcut depends on it. If an older `Codex RTL` shortcut points to another folder, rename that shortcut before installing. Each Windows user must install under their own profile.

Alternatively, extract a [source release](https://github.com/vafazadeh/codex-farsi-rtl/releases) under your profile and run `Install-RTL.cmd`. No Codex binaries, runtime, account or chats are included in source releases.

## Updating

There are two update paths:

| Component | How it updates |
| --- | --- |
| Official Codex app | Microsoft Store or the official installer. Keep Store automatic updates enabled. |
| This patch | Run the commands below in your clone. |

```powershell
git pull --ff-only
.\Start-RTL.cmd
```

At launch, the patch finds the newest official app installed for your Windows user. It validates the OpenAI signature, archive integrity and supported renderer contracts, then builds and tests a new generation if needed. A failing candidate leaves the previous verified generation active. An update does not close your running app.

The first launch after an update takes longer. Generations and interrupted stages remain in ignored `local/`; they are not automatically deleted. Older completed generations verify their own files independently of edited patch source.

For an existing ZIP installation, copy the files **inside** a new source release over the existing kit and preserve `local/`. To switch permanently to Git updates, clone once into a stable private folder and install from that clone.

## Commands

| Command | Purpose |
| --- | --- |
| `Install-RTL.cmd` | Build/test the current version and create the desktop shortcut. |
| `Start-RTL.cmd` | Check for a compatible installed update and launch the verified copy. |
| `Check-Version.cmd` | Show the installed official version and active generation. |
| `Verify-RTL.cmd` | Verify ownership and active-generation file hashes. |
| `Update-RTL.cmd` | Explicitly retry an update that was rejected or held. |
| `Rollback-RTL.cmd` | Activate the previous generation and hold the rejected one. |
| `Diagnose-Processes.cmd` | Show this user's relevant process PIDs, sessions and paths without stopping them. |

After rollback, newer generations remain eligible for automatic updates. `Update-RTL.cmd` retries the held generation. The first automatic installation has no previous generation.

## Troubleshooting

**The launcher says Codex is running.** Run `Diagnose-Processes.cmd`. CLI processes and Chromium children do not block launch. A desktop main process can remain in the background or in another RDP session under your same Windows account. The error identifies its PID, session and path; no process is terminated automatically. Another Windows user's processes are excluded.

**The app exits immediately.** The launcher checks for an early native-process exit and leaves an error in the console. Native startup output is retained in ignored `local/logs/startup.log`. Keep that log private and redact account data and paths before sharing it. A process that remains alive for the startup check is not a guarantee that every app feature is working.

**An official update is unsupported.** Keep using the previous verified generation and report the package version with a minimal synthetic example. Changing a version string does not establish compatibility.

**A rendering issue remains.** Include a copyable sentence or minimal Markdown/Mermaid example and a screenshot. Formatting, punctuation and spaces matter. Remove personal data before filing an [issue](https://github.com/vafazadeh/codex-farsi-rtl/issues).

## Development and publishing

See [CONTRIBUTING.md](CONTRIBUTING.md) for standalone tests, native fixtures and independent archive verification.

Publishing uses Git, not browser uploads. Prepare the version and changelog, then commit and push:

```powershell
git add -A
git commit -m "Release 0.3.3"
git push
```

On a push to the repository's default branch, GitHub Actions runs the checks, audits and builds the source ZIP, then creates the version tag and GitHub Release with a SHA-256 file. Only the release job receives `contents: write`; pull requests cannot publish. It uses the repository's `GITHUB_TOKEN`, with no personal token required.

`compatibility.json` defines the release version. Keep runtime version markers consistent and add a matching changelog entry. Existing releases are never replaced: publishing another source revision requires a new version. GitHub Actions must be enabled and permitted to create releases in the repository. This automation is first exercised remotely when the workflow is pushed.

## Scope and license

This is an unofficial project, not affiliated with or endorsed by OpenAI. Official downloads remain the responsibility of Microsoft Store/the official installer.

The original installation is not modified. ASAR integrity remains enabled in the patched copy, but changing its expected archive hashes invalidates that copy's vendor Authenticode signature. The hidden native test uses a separate profile and loopback fixtures, without loading production app startup, account or IPC. Passing fixtures does not establish compatibility with every app feature or future build.

The patch reuses the existing login and chats for the current Windows user. A shared OpenAI account does not separate people's chats. Do not publish `local/`, app binaries, profiles or logs.

The patch source is licensed under [MIT](LICENSE). That license does not cover Codex, its runtime or bundled third-party libraries.
