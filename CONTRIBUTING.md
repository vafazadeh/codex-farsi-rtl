# Development and verification

Keep the installer version-pinned. Supporting a new Codex build requires inspecting that build's renderer, updating exact signatures and fingerprints, and running integration checks. Do not remove version/hash checks to make an unsupported build install.

## Standalone checks

On Windows, with Python 3.11+ and Node.js 22+ on PATH:

```powershell
python scripts/audit.py
python scripts/check.py
python scripts/build-release.py
```

The standalone suite covers the JS engine, installer refusal behavior, Windows user scope, Python discovery and source-directory removal. It uses synthetic files/process-owner responses and never starts the real app. GitHub Actions runs this suite on Windows. The engine includes 1,000 generated text-preservation samples.

## Browser integration fixtures

Original Codex/React/diagram assets are not committed. Prepare them from the exact supported official build:

```powershell
python scripts/prepare-fixtures.py
```

Use `--app-dir` for an explicit matching official install. If a previously verified 0.2.3 kit still exists but its original Store path was removed, `--reference-kit PATH` extracts and fingerprint-verifies the original fixture assets from that owned copy. It does not launch the app. Extracted code stays in ignored `local/test-fixtures/`.

Browser tests need Playwright and its Chromium browser. They can use the installed Codex runtime's Node/Playwright packages by setting `NODE_PATH` and using that runtime's `node.exe`, or a local developer installation:

```powershell
npm install --no-save --ignore-scripts --package-lock=false playwright@1.62.1
npx playwright install chromium
node tests/test-browser.cjs
node tests/test-diagrams.cjs
```

These tests serve local fixtures on loopback. Account/media/checkbox wrappers are stubbed. Mermaid diagram tests use the exact bundled diagram renderer. They check logical text, glyph order, physical anchors, geometry, selection, exported SVG, observers, editor behavior and React component contracts. They do not prove compatibility with untested app builds or replace a manual smoke test.

## Built-copy integration checks

After installing a matching build with `Install-RTL.cmd`, while the original matching Store files remain available:

```powershell
node tests/test-package.cjs
node tests/test-diagram-hook.cjs
```

These independently read the copied archives and compare them with the original build. They verify preserved payloads/metadata, integrity entries, executable hash resources, runtime resolution and diagram mount order. They require the generated local manifest and are not run on GitHub's app-free CI.

The actual native runtime was also checked in an isolated hidden fixture during development; that result is historical evidence for the tested build, not a CI claim that the real account app was launched.

## Source releases and updates

`source-files.json` is the release allowlist. Add intentional new source/docs files there. `scripts/audit.py` rejects undeclared Git candidates, binaries, local manifests, extracted vendor fixtures, machine-specific paths/SIDs and common token patterns. Release ZIPs contain only the audited list; an external SHA-256 checksum file is generated separately.

Do not commit `local/`, app archives/executables, generated manifests, crash data, auth files or private chat screenshots. The supplied screenshots use invented sample text.

Keep `.cmd` files as CRLF and source/docs as LF, as specified by `.gitattributes`. A fresh clone directory is the supported update path: existing installs pin the source hashes used for their build.

For an already installed, isolated Chromium binary, set `CODEX_RTL_CHROMIUM` to its executable path before running the browser tests. Tests still create their own temporary browser profile.
