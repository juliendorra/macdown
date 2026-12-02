#!/usr/bin/env python3
import plistlib
from pathlib import Path
import sys
root = Path(__file__).resolve().parent.parent
app = Path(sys.argv[1])
with (app / 'Contents/Info.plist').open('rb') as stream:
    info = plistlib.load(stream)
assert info['CFBundleShortVersionString'] == (root / 'Tools/version.txt').read_text().strip(), info
assert info['CFBundleVersion'] == (root / 'Tools/build-number.txt').read_text().strip(), info
assert info['LSMinimumSystemVersion'] == '13.0', info
for resource in ['Base.lproj/MPDocument.nib', 'Prism/components/prism-core.min.js', 'Styles/GitHub-2020.css', 'Extensions/preview-update.js', 'Extensions/preview-edit.js']:
    assert (app / 'Contents/Resources' / resource).exists(), resource
assert (app / 'Contents/SharedSupport/bin/macdown').is_file()
assert not (app / 'Contents/PlugIns/MacDownTests.xctest').exists(), 'Embedded test bundle'
assert not any(app.rglob('*.dSYM')), 'Embedded debug symbols'
for notice in ('LICENSE.md', 'CREDITS.md', 'THIRD_PARTY_NOTICES.md', 'mpl-2.0.txt', 'graphviz.txt',
               'MacDown-CocoaPods-notices.md', 'macdown-cmd-CocoaPods-notices.md'):
    assert (app / 'Contents/Resources/Licenses' / notice).is_file(), 'Missing license notice: ' + notice
for item in (app / 'Contents/Frameworks').iterdir():
    assert not item.name.startswith(('XCT', 'XCUnit', 'XCUIAutomation', 'Testing.', '_Testing_', 'libXCTest')), item
print(f"Verified MacDown {info['CFBundleShortVersionString']} ({info['CFBundleVersion']}).")
