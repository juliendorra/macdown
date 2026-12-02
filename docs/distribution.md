# Distribution

## Direct download

The public fork is https://github.com/juliendorra/macdown. The current prepared
version is 0.8.1 (1112). The existing draft is an ad hoc signed development app;
it must not be described as notarized until Apple has accepted the signed app
and the stapled download passes Gatekeeper.

The direct-download release uses Developer ID Application signing, hardened
runtime, Apple's notarization service, and a stapled ticket. Users of supported
macOS versions can download it without joining TestFlight or registering devices.
Their organization's security policy can still restrict software installation.

The workflow uses these Apple API credentials:
`ASC_API_KEY_ID`, `ASC_API_ISSUER_ID`, `ASC_API_PRIVATE_KEY`, and `APPLE_TEAM_ID`.
App Store cloud signing does not establish Developer ID signing access.

MacDown instead needs a Developer ID Application certificate and its matching
private key in `DEVELOPER_ID_CERTIFICATE` and `DEVELOPER_ID_PRIVATE_KEY`, alongside
those four API credentials. Import them only into a temporary runner keychain.
The Account Holder can issue a certificate from a CSR without local Xcode.
Keep the private key out of Git, logs, release assets, and chat.

The manual release workflow performs portable tests and Apple credential checks
on Linux before allocating a Mac. It builds and tests once, then signs every
embedded native executable from the inside out with a timestamp and hardened
runtime. It submits without waiting on the Mac. Linux polls Apple's Notary API;
a small final Mac job staples the ticket and checks the signature, Gatekeeper,
and normal app startup. Publishing is separate and does not cancel an in-flight
release. A queue retry reuses the recorded submission and signed app instead of
rebuilding or submitting a duplicate.

The credentials are not yet configured in this repository. No signing or
notarization result is claimed by this document.

## Licensing before publication

Keep the original MacDown MIT notice and identify this as a maintained fork.
Credit the original contributors and preserve third-party notices inside the
app as well as in the repository. Do not assume the MacDown MIT license covers
every bundled dependency or asset.

JJPluralForm 2.1 is MPL 2.0. Viz.js 1.3.0 has a BSD license and incorporates
Graphviz under EPL 1.0. A release must provide the relevant source code and tell
recipients how to obtain it. Attach the checked source-materials archive to the
release, including the matching sources and build recipe for Viz.js/Graphviz.
Keep the MPL and EPL rights intact in any distribution terms.

Themes and CSS recorded only as “used under permission,” along with the older
Solarized CSS, are excluded from the stock resources. The defaults use the
documented MIT Solarized editor theme and generated Primer/GitHub stylesheet.
Custom themes and styles remain supported. Restoring excluded assets requires
checking their permission terms; preserving a credit alone is insufficient.

## Mac App Store

A store version is possible in principle: MIT permits modified redistribution
and commercial distribution with its notices. This does not guarantee App
Review acceptance or settle third-party asset and source obligations.

The current app is a direct-download build, not a store-ready package. A separate
store target needs:

- An available app name and bundle identifier registered to this developer team,
  with clear fork attribution and no suggestion of upstream endorsement.
- App Sandbox and user-selected document/folder permissions. Replace the preview's
  read-access request for `/` with properly scoped access, including relative
  images, custom themes, styles, reopening files, and saved bookmarks.
- A build without Sparkle's external update mechanism or its updater services.
  Mac App Store updates must come through the store.
- A review of the command-line helper, shared preferences, Apple events, exports,
  and filesystem writes under sandbox rules. Keep any external CLI installer in
  the direct-download distribution.
- A review of MathJax's CDN loading and offline behavior. Bundle required code
  where practical and avoid downloading code that changes app functionality.
- Completed dependency/asset licensing, source availability, privacy disclosures,
  screenshots, support information, App Store signing, and sandboxed tests.

Do not upload the current unsandboxed ZIP as a store submission. A future
TestFlight/App Store release must increment both the marketing version and build
number before CI, using the project's release versioning rules.

Sources: [Apple review guidelines, including 2.4.5](https://developer.apple.com/app-store/review/guidelines/),
[Apple notarization requirements](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution),
[Developer ID certificates](https://developer.apple.com/help/account/certificates/create-developer-id-certificates),
[Notary API](https://developer.apple.com/documentation/notaryapi),
[Mozilla MPL FAQ](https://www.mozilla.org/en-US/MPL/2.0/FAQ/), and
[Eclipse EPL FAQ](https://www.eclipse.org/legal/epl/faq/).
