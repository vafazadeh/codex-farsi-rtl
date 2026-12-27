# Changelog

## 0.3.4

- Add per-line direction to Markdown file previews, including the editable CodeMirror preview. Keep fenced code left to right and use the editor's bidi support for cursor movement.
- Avoid repeated delimiter scans in long table cells and skip redundant preview traversal. Test incremental rendering of a mixed Persian and English table.
- Support the renderer and diagram mount in Codex package 26.1218.6710.0.

## 0.3.3

- Support direct/member/local HAST converter calls and hoisted token-renderer declarations used by the December Codex update, while retaining structural and integrity checks.
- Bound identifier matching to avoid repeatedly scanning suffixes of long embedded strings.
- Detect native processes that exit during startup instead of reporting a successful launch. Keep startup output in ignored `local/logs/startup.log` and identify the log in the error message.
- Preserve a successful single-instance handoff only when the same verified desktop executable is running.
- Batch JavaScript syntax parsing and use one isolated fixture registration worker instead of starting Node for every chunk. Adapt fixture interop and minified exports to React 19.3.1.
- Validate Windows package `26.1212.2500.0`, internal build `26.1212.21740`, with 869 native checks across 15 renderer variants.

## 0.3.2

- Keep Persian commas, semicolons and question marks outside Latin text islands, preserving technical-name order across plain and formatted prose. Preserve Arabic numeric separators and logical source text.
- Verify punctuation positions and spacing with all four native token renderers at regular and narrow widths.
- Make the primary README English, retain Persian documentation, and document clone/pull installation and Git-based publishing.
- Add default-branch CI publication of audited source ZIPs and SHA-256 files after successful checks. Published releases and existing tag targets are never overwritten.
- Remove obsolete fixture-only files left by manual browser uploads and prepare a normal fast-forward Git publishing path.

## 0.3.1

- Fix false launch blocking from npm/standalone Codex CLI processes and Chromium renderer/GPU/utility/crashpad children.
- Identify real desktop main processes from OWL/legacy desktop metadata, preserve current-user ownership and cross-RDP profile protection, and ignore isolated fixture/other-app profiles.
- Show exact blocking PIDs, Windows sessions and executable paths. Add read-only `Diagnose-Processes.cmd`; never log full command lines or terminate processes automatically.
- Add process-detection regressions and cover all seven CMD entry points.

## 0.3.0

- Follow the latest signed installed Codex x64 build at launch; the official Store/installer remains responsible for downloading updates.
- Discover split native Markdown chunks, JSX/React bindings, diagram mounts and runtime resolution dynamically. Validate module integrity and refuse unknown contracts.
- Build separate generations, run isolated native rendering tests before activation, retain the previous generation and keep it active on failure.
- Add atomic activation, exclusive update locking, failure caching, explicit retry and rollback with a hold on the rejected generation.
- Validate package `26.1209.5187.0`, internal build `26.1209.41427`, React `19.2.8`, all four native token-renderer variants, MathML and Persian/SSH diagram glyph order.
- Replace historical fixture preparation/browser scripts with automatic native fixtures and an independent active-generation archive comparison test. Keep source releases free of vendor binaries and user data.

## 0.2.3

- Correct Persian/English labels in the app's Mermaid SVG renderer, including physical start/end anchors, formatted text and foreignObject labels.
- Apply the scoped adapter after the diagram is mounted, with a fallback for diagram replacements.
- Preserve diagram geometry, logical source text, selection, explicit directions and unrelated SVGs.

## 0.2.2

- Support the split app/webview ASAR layout in Windows package `26.1123.13983.0`.
- Verify an installed copy independently of its original Store install directory.
- Rediscover an installed runtime if the previously selected runtime is removed.

## 0.2.1

- Preserve opaque React components, Slot, Slottable, render props, fragments and child cardinality.
- Add per-user ownership, process checks and multi-Python bootstrap fixes in installer revisions.

## Repository preparation

- Source-only publication, inherited MIT license, Persian and English documentation, reproducible local fixture preparation and standalone Windows CI.
- App binaries, generated manifests, account data, extracted vendor fixtures and local reports are excluded from Git and release archives.
