# Development and verification

On Windows, with Python 3.11+ and Node.js 22+ on PATH:

```powershell
python scripts/audit.py
python scripts/check.py
python scripts/build-release.py
```

Standalone checks cover 58 engine cases including 1,000 generated text-preservation samples, 29 Windows user/process-scope cases, all seven CMD wrappers/Python discovery, 20 automatic-update/launch cases, 16 adaptive-contract/integrity/performance cases, and ten release-state cases. They use synthetic inputs and do not install/open Codex or access GitHub. GitHub Actions runs this app-free suite on Windows.

## Native rendering and installation

`Install-RTL.cmd` and every newly discovered generation run the hidden native test automatically before activation. It uses that copied app's real OWL/Chromium, React, lexer, Markdown renderers, JSX modules and SVG renderer. Account/media/application services are stubbed. All discovered native token variants are exercised. Mixed prose, code, tables, checkboxes, opaque children, MathML, editor selection/IME and diagram glyph order/geometry are checked. The production bootstrap/account/IPC are never loaded. Only loopback requests are allowed. A sandbox that prevents Chromium child-process IPC will fail the candidate safely; run installation normally as your own Windows user.

Once installed and while the source Store directory is still available, run:

```powershell
node tests/test-package-auto.cjs
```

This separate Node archive reader compares both complete original payloads, unchanged metadata, changed-entry integrity blocks, the two executable hash substitutions, HTML injection, dynamic renderer/runtime/diagram hooks and the completed native report. It is not run in app-free CI. Source-directory removal does not prevent normal verified launch; this comparison test specifically needs the original files.

## Update invariants

`auto_update.py` is the production installer/launcher. `adaptive_patch.py` discovers compatible contracts from the signed installed app; it must refuse unknown or ambiguous layouts. Do not remove signature, asset-integrity, structural or smoke checks to accept a new build. Never modify official installed files, user chat data, or another user's processes.

Generations live under ignored `local/versions/`; activation uses an atomic pointer and an exclusive per-kit Windows lock. Failed builds cannot replace the active pointer. Rollback holds the rejected source generation until explicit retry; a newer generation remains eligible. Older completed copies verify their own files independently of edited patch source. Source changes during a build reject that candidate. Interrupted stages and previous generations are retained, not recursively removed.

Some pinned 0.2.3 helper functions remain in `portable.py`/`patch_core.py`; they are not called by the automatic production route. Historical hashes in `compatibility.json` belong to those helpers. `latestValidated` records current integration evidence; it does not bypass validation. Historical fixture-only browser scripts have been replaced by the native fixture for current builds.

Passing fixtures do not establish all-feature or future-build compatibility. Review renderer changes and run actual candidate tests before claiming another build works. Keep test failures visible and keep the last verified copy.

## Source releases

`source-files.json` is the complete release allowlist. Add intentional new files there. The audit rejects undeclared Git candidates, binaries, local manifests, extracted vendor fixtures, machine-specific paths/SIDs and common token patterns. ZIPs contain only that list; a SHA-256 file is emitted separately. Do not publish `local/`, app binaries/archives, profiles, credentials, logs or private screenshots. MIT does not relicense vendor code.

Use LF for source/docs and CRLF for CMD files. Keep the cloned folder in place. `git pull` followed by launch builds a new source generation when needed, while retaining older verified copies.

For a release, update `compatibility.json` and the runtime version markers, add a matching `CHANGELOG.md` section, then commit and `git push`. The default-branch workflow tests the source before its separate publishing job builds and uploads the ZIP and SHA-256 file with `gh`. Existing releases are skipped; a mismatched existing tag is rejected. Publication errors fail the workflow rather than silently replacing assets. Forks and pull requests do not receive release permission. Local release tests use a fake CLI runner and perform no network writes.
