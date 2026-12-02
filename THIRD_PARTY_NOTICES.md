# Third-party notices and source information

MacDown's own code is MIT licensed. That does not change the licenses of the
components below. Retain the original copyright notices and license texts in
`LICENSE/`, the localized application credits, and the CocoaPods acknowledgements.
Built apps carry these files in `Contents/Resources/Licenses`.

| Component | Distributed version / origin | Terms and notice |
| --- | --- | --- |
| MacDown | Original project by Tzu-ping Chung and contributors | MIT, `LICENSE/macdown.txt` and `LICENSE.md` |
| PEG Markdown Highlight, peg-markdown, greg/peg, list sort | Vendored sources in `Dependency/peg-markdown-highlight` | MIT option of the dual MIT/GPL offer, with the original generator and sort notices; `LICENSE/peg-markdown-highlight.txt` |
| handlebars-objc | 1.4.5, MacDownApp's fork | MIT, `LICENSE/handlebars-objc.txt` and generated pod notices |
| hoedown / extensions | 3.0.7 and the existing MacDown patches | Permissive hoedown license and MIT extension notice, `LICENSE/hoedown.txt`, `LICENSE/hoextdown.txt` |
| JJPluralForm | 2.1, junjie/JJPluralForm | MPL 2.0, `LICENSE/jjpluralform.txt`, full terms in `LICENSE/mpl-2.0.txt`; source obligation below |
| LibYAML and YAML.framework code | LibYAML 0.1.4 and vendored YAML serialization | MIT, `LICENSE/libyaml.txt`, `LICENSE/yaml.framework.txt` |
| M13OrderedDictionary | 1.1.0 | MIT, `LICENSE/m13ordereddictionary.txt` |
| MASPreferences | 1.3 | BSD-2-Clause, `LICENSE/maspreferences.txt` |
| PAPreferences | 0.5 | BSD-3-Clause, `LICENSE/papreferences.txt` |
| GBCli | 1.1 | MIT, `LICENSE/gbcli.txt` |
| Sparkle | 2.9.6 | MIT and the included third-party notices in `LICENSE/sparkle.txt` |
| Prism | Git submodule revision recorded by this repository | MIT, `LICENSE/prism.txt` and the submodule's notice |
| Mermaid | 8.4.3; its bundled file matches the publisher's npm archive | MIT, `LICENSE/mermaid.txt`, `LICENSE/mermaid-8.4.3.txt`, and bundled dependency notices described below |
| Viz.js | 1.3.0; its bundled file matches the publisher's npm archive | BSD-3-Clause, `LICENSE/viz-js.txt`; incorporates Graphviz |
| Graphviz in Viz.js | 2.38.0, as specified by Viz.js 1.3.0's build recipe | EPL 1.0, `LICENSE/graphviz.txt`; source obligation below |
| MathJax loader | 2.7.3, copyright 2009–2018 The MathJax Consortium | Apache-2.0, `LICENSE/mathjax.txt`; the app also uses configured CDN resources |
| Generated GitHub stylesheet | primer-markdown 4.0.0, built using the locked Sass toolchain | MIT, `LICENSE/primer-markdown.txt` |
| Solarized palette | Ethan Schoonover | MIT, `LICENSE/solarized-palette.txt` |
| Solarized editor themes for Mou | John Yanarella / CodeCatalyst | MIT as reproduced in the original application credits, `LICENSE/solarized-themes.txt` |
| Markdown Mark | dcurtis/markdown-mark | CC0, `LICENSE/markdown-mark.txt` |
| DMTemplates and original artwork/translations | Original MacDown sources and preserved contributor credits | Retain `LICENSE/dmtemplates.txt` and the localized credits; no upstream endorsement is implied |

The generated CocoaPods notices are authoritative for the exact pod binaries in
an app. Include both the `MacDown` and `macdown-cmd` acknowledgements, including
any additional copyright notices in their dependencies. Build tools such as
Bundler, CocoaPods, Sass and the test scanner are not shipped as app executables.

## Source availability

`LICENSE/mermaid-dependencies.txt` preserves the notices for libraries embedded
in Mermaid, including D3, Dagre, Graphlib, Lodash, Moment, and browser shims.
Their declared licenses are MIT, BSD-3-Clause, ISC, or MIT together with
BSD-3-Clause. `LICENSE/mermaid-dependencies.json` records publisher archive hashes
and source paths matched against the published bundle's source map. When several
versions have identical bundled source, notices for all matching versions are
retained. Webpack's generated empty Moment locale-context module has no separate
package source. The portable check detects bundle or notice changes and requires
the audit to be repeated.

Some historical packages put their full license in their README instead of a
license file. Moment and is-regexp notices also use the corresponding upstream
version's license. Scope-css declares MIT in its package metadata without a
separate copyright notice; that declaration, its author, and MIT terms are
preserved explicitly rather than inventing a copyright statement.

The `MacDown-third-party-sources.zip` release asset provides JJPluralForm 2.1,
Viz.js 1.3.0, Graphviz 2.38.0, and Mermaid 8.4.3 source archives. The Viz.js archive
includes its build recipe and patches. `ThirdPartySources.json` records their
publisher URLs, versions, archive names and checked SHA256 values. The public
release workflow must attach this archive alongside the app.

JJPluralForm's MPL-covered source remains under MPL 2.0. Graphviz's EPL-covered
source remains under EPL 1.0. Recipients can obtain those sources through the
same release page without a charge. This fork does not claim to relicense those
components under MIT, and its distribution terms must not take away the rights
provided by their licenses. The currently vendored files and any future changes
to covered files need matching source availability at each release.

## Assets requiring a permission check

The original credits say that several Mou themes and CSS files were extracted
from Mou.app and are “used under permission.” The permission terms are not in
this repository. These files and the older Solarized CSS files are excluded from
the current stock resources. Do not restore them without verifying their terms.
The documented Solarized editor themes have their own MIT notice.

The `public-check` phase fails while unreviewed stock themes or styles remain.
The defaults use the documented Solarized (Light) editor theme and the generated
GitHub-2020 stylesheet. Custom theme/style support and original credits remain.

## Review boundaries

This inventory documents the identified components and their notices. Recheck
new or changed dependencies and any restored historical assets before
publication. Mac App Store distribution also needs the separate technical work
listed in `docs/distribution.md`.
