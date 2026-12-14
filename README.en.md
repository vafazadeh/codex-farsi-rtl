# Codex Farsi RTL

Unofficial, per-user Persian/English/math presentation patch for the Codex Windows desktop app. Patch version **0.2.3**. [راهنمای فارسی](README.md)

This repository contains the patch sources and installer. It does not contain Codex executables, app archives, runtime binaries, credentials, or chat history. The installer builds a separate copy of the official app already installed on the destination machine.

## Compatibility

| Component | Tested version |
|---|---|
| Platform | Windows x64 |
| Windows app package | `26.1123.13983.0` |
| Internal app version | `26.1123.101703` |
| Python | 3.11+; the installed Codex runtime is preferred |

**This is not a claim of support for the latest Codex release.** Builds and original file hashes must match [compatibility.json](compatibility.json). Unsupported builds stop before copying or patching. Editing fingerprints alone does not add support.

## Install

Install and open the official app once to provision its runtime. Run PowerShell in your own Windows/RDP account:

```powershell
Set-Location (Join-Path $env:USERPROFILE 'Documents')
git clone https://github.com/vafazadeh/codex-farsi-rtl.git
Set-Location codex-farsi-rtl
.\Check-Version.cmd
.\Install-RTL.cmd
```

Quit/Exit your own running Codex app completely, then use the **Codex RTL** Desktop shortcut or `Start-RTL.cmd`. The version badge should read `RTL 0.2.3`. Do not move or delete the cloned directory after installation. Enough space for a full app copy is required.

An existing shortcut pointing to a different patch directory is never overwritten; rename that old shortcut first if needed.

## Behavior

- Per-paragraph direction, LTR islands for English and arithmetic, protected code/math, and mixed-language tables.
- Mermaid/SVG text labels preserve logical text, node identity, physical anchors, actor order, paths, and coordinates.
- Custom React component contracts, Slot/Slottable, render props, selection, and IME behavior are preserved.
- Presentation only: stored message text is not rewritten and no invisible bidi controls are added.

![Synthetic diagram regression example](docs/images/diagram-before-after.png)

The installer is tied to the installing Windows SID and profile. It uses that user's existing app login and Codex data; cloning the repository does not transfer accounts or chats. Shared/out-of-profile data paths are rejected. Only the same Windows user's desktop processes are considered for the concurrent-launch guard; none are terminated. This does not separate multiple people's history inside a shared OpenAI account.

## Updates and removal

The built copy is checked against its own file hashes. Removing the original versioned Store install directory does not break a valid existing copy. The copy stays on the tested app build; it does not track official app updates automatically.

Use a **fresh clone directory** when upgrading the patch, check compatibility, build a new copy, and verify it before removing the old copy. `git pull` alone does not rebuild an installed copy; source hash changes may make the old install refuse to launch.

To return to the official app, quit the RTL copy and use the original shortcut. Removing the patch means removing only its cloned directory and dedicated shortcut, not `.codex` or the account profile.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for standalone tests and locally extracted integration fixtures. CI does not contain or launch Codex. Version support requires renderer inspection and regression tests.

## Integrity and license

The installed official app is not modified. The separate copy retains ASAR integrity enforcement with synchronized expected hashes. **The modified copy no longer has a valid vendor Authenticode signature.** Do not disable system security policies to run it.

The patch code is [MIT licensed](LICENSE). That license does not apply to Codex, its runtime, or third-party assets extracted locally for testing. This project is not affiliated with or endorsed by OpenAI.
