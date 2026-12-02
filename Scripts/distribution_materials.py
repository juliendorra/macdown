#!/usr/bin/env python3
"""Check release notices, package them in the app, and collect pinned sources."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent.parent
def check(public=False):
    for name in ('LICENSE.md', 'CREDITS.md', 'THIRD_PARTY_NOTICES.md', 'ThirdPartySources.json'):
        if not (ROOT / name).is_file():
            raise ValueError('Missing distribution document: ' + name)
    for name in ('macdown', 'mpl-2.0', 'graphviz', 'viz-js', 'mermaid', 'mathjax', 'sparkle', 'handlebars-objc', 'primer-markdown'):
        if not (ROOT / 'LICENSE' / (name + '.txt')).is_file():
            raise ValueError('Missing license: ' + name)
    if (ROOT / 'LICENSE/mpl-2.0.txt').stat().st_size < 10000:
        raise ValueError('The full MPL 2.0 terms are required, not just its short notice')
    manifest = json.loads((ROOT / 'LICENSE/mermaid-dependencies.json').read_text())
    for path, digest in ((manifest['bundle'], manifest['bundle_sha256']),
                         ('LICENSE/mermaid-dependencies.txt', manifest['notice_sha256'])):
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != digest:
            raise ValueError('Mermaid bundle or dependency notices changed; repeat the license audit')
    if public:
        reviewed_themes = {'Solarized (Dark).style', 'Solarized (Light).style', 'Solarized (Dark)+.style', 'Solarized (Light)+.style'}
        unresolved = [path.name for path in (ROOT / 'MacDown/Resources/Themes').glob('*.style') if path.name not in reviewed_themes]
        unresolved += [path.name for path in (ROOT / 'MacDown/Resources/Styles').glob('*.css') if path.name != 'GitHub-2020.css']
        if unresolved:
            raise ValueError('Public release blocked: verify redistribution permission or remove these stock assets and select documented defaults: ' + ', '.join(sorted(unresolved)))


def bundle(app):
    check()
    destination = app / 'Contents/Resources/Licenses'
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(ROOT / 'LICENSE', destination)
    for name in ('LICENSE.md', 'CREDITS.md', 'THIRD_PARTY_NOTICES.md', 'ThirdPartySources.json'):
        shutil.copyfile(ROOT / name, destination / name)
    for target in ('MacDown', 'macdown-cmd'):
        source = ROOT / 'Pods/Target Support Files' / ('Pods-' + target) / ('Pods-' + target + '-acknowledgements.markdown')
        if not source.is_file():
            raise ValueError('Missing CocoaPods license notices for ' + target)
        shutil.copyfile(source, destination / (target + '-CocoaPods-notices.md'))


def collect(output):
    check()
    manifest = json.loads((ROOT / 'ThirdPartySources.json').read_text())
    if {r['name'] for r in manifest['components']} != {'JJPluralForm', 'viz.js', 'Graphviz', 'mermaid'}:
        raise ValueError('Incomplete source-materials manifest')
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_STORED) as archive:
        archive.writestr('README.txt', 'Third-party source materials for MacDown. See THIRD_PARTY_NOTICES.md.\nThe Viz.js source archive includes its Graphviz build recipe and patches.\n')
        for name in ('ThirdPartySources.json', 'THIRD_PARTY_NOTICES.md', 'CREDITS.md', 'LICENSE.md'):
            archive.write(ROOT / name, name)
        for path in (ROOT / 'LICENSE').iterdir():
            if path.is_file():
                archive.write(path, 'LICENSE/' + path.name)
        for record in manifest['components']:
            if Path(record['archive']).name != record['archive'] or not record['url'].startswith('https://'):
                raise ValueError('Invalid source archive path or URL')
            with urllib.request.urlopen(record['url'], timeout=90) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != record['sha256']:
                raise ValueError('Source archive changed: ' + record['name'])
            archive.writestr('sources/' + record['archive'], data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=['check', 'public-check', 'bundle', 'sources'])
    parser.add_argument('--app', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.phase == 'check': check()
    elif args.phase == 'public-check': check(public=True)
    elif args.phase == 'bundle':
        if not args.app: parser.error('--app is required')
        bundle(args.app)
    else:
        if not args.output: parser.error('--output is required')
        collect(args.output)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        raise SystemExit(str(error))
