# Third-Party Notices

DesignWise is distributed under the MIT License (see `LICENSE`). It also contains materials inherited,
adapted or ported from the MIT-licensed projects below, and vendors two browser libraries under their
own MIT licenses. The original copyright and permission notices are reproduced below and apply to the
listed files.

## huashu-design

Baseline: huashu-design 3.5.0, commit `43dc901889c24750a5661fd8defdd98695c57155` (2026-12-11).

DesignWise 4.0 inherits the shared design system of huashu-design; non-App production modules are not
part of its production scope, while the shared style library and specimens remain as reference.

Inherited or adapted documentation (`references/`, rewritten or adapted for DesignWise 4.0's App UI
scope, paths and single-channel tools; each file carries a source note where adapted):

- `references/app-prototype.md`, `references/appstore.md`, `references/directions.md`,
  `references/evolution.md`, `references/materials.md`, `references/polish-loop.md`,
  `references/steady-track.md`, `references/workflow.md`
- Shared design-system knowledge incorporated into other references, including `design-styles.md`,
  `app-paradigms.md`, `experience.md`, `routing-table.md`, `app-visual-workflow.md`

Inherited or adapted scripts (`scripts/`, with source headers where ported; adapted to DesignWise paths,
single `check-ui.mjs` browser channel, App UI scope and `DESIGNWISE_HOME`):

- `scripts/learn.py`, `scripts/design_lint.py`, `scripts/polish.py`, `scripts/offline.py`,
  `scripts/capabilities.py`, `scripts/ref_card.py`, `scripts/ref_board.py`, `scripts/fetch_images.py`,
  `scripts/appstore_render.py`, `scripts/appstore_shots.py`
- Adapted tools that originated in this repository's earlier lineage and were aligned with the upstream
  design system (for example `scripts/check-ui.mjs`, `scripts/zcode_image.py`, `scripts/check-deliverables.py`)

Inherited assets:

- `assets/style-specimens/` — the style specimen pages, rendered JPG specimens and overview sheets
- `assets/showboard.jsx`, `assets/appstore/template.html`, `assets/appstore/template-sheet.jpg`
- `assets/style-specimens/xhs/_kit/stickers/` — bird sticker images from huashu-bird-sticker
  (Copyright (c) 2026 Huashu, https://github.com/alchaincyf/huashu-bird-sticker), licensed separately
  under PolyForm Shield License 1.0.0 rather than MIT; see the directory's `LICENSE.md`

MIT License

Copyright (c) 2026 alchaincyf (花叔 · 花生)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## huashu-gpt-image

Files: `scripts/extract_grid.py`, `scripts/contact_sheet.py`, `scripts/chroma_key.py`
(ported with a header comment; functionality unchanged except for removal of the original shebang line
duplication and path-neutral wording where needed).

MIT License

Copyright (c) 2026 huashu

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## Vendored browser libraries (`assets/vendor/`)

Static copies shipped for offline prototype rendering; upstream license headers are preserved in the files.

### React and ReactDOM

Files: `assets/vendor/react.production.min.js`, `assets/vendor/react-dom.production.min.js`,
`assets/vendor/react.development.js`, `assets/vendor/react-dom.development.js`

MIT License

Copyright (c) Facebook, Inc. and its affiliates.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

### Babel (`assets/vendor/babel.min.js`)

MIT License

Copyright (c) 2014-present Sebastian McKenzie and other contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
