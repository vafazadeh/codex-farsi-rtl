# Changelog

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
