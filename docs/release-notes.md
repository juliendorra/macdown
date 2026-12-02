MacDown 0.8.1 (1112) is a maintained fork for macOS 13 or later, built for
Apple Silicon and Intel.

I like MacDown and wanted to keep it useful for me and others. This version
contains my fixes and work to make it faster and lighter, developed through
repeated optimization and testing.

- WKWebView preview with page reuse and background rendering.
- Direct preview editing and matching selection in the Markdown source.
- Existing editor, document, preferences, undo and save features.
- Reusable tests for editing, rendering, memory, latency, packaging and secrets.

This release is signed with Developer ID, accepted by Apple's notarization
service, stapled and checked with Gatekeeper. The release workflow publishes
this text only after those checks succeed.

Download the Mac app ZIP and move MacDown.app to Applications. `SHA256SUMS`
contains the download hashes. `MacDown-third-party-sources.zip` contains source
materials for the covered third-party components. Copyright notices and
licenses are included inside the app and in this repository.

MacDown was created by Tzu-ping Chung and its contributors. This is the
modernized fork maintained at https://github.com/juliendorra/macdown.
