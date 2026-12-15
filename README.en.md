<sub>🌐 <a href="README.md">中文</a> · <b>English</b></sub>

<div align="center">

# DesignWise

### App UI design and delivery for AI agents

[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Agent](https://img.shields.io/badge/Agent-Agnostic-blueviolet)](https://skills.sh)
[![skills.sh](https://img.shields.io/badge/skills.sh-Compatible-green)](https://skills.sh)

One job, end to end: take an App UI requirement from **whole-app product understanding** to **dual engineering/design acceptance on a real device** — first build a page-state map with real provenance, then generate concept directions by scenario (a **new product concept** defaults to three independent structural hypotheses; an **existing product** uses actual structural divergence, 1..N — a visual-system rebuild with unchanged information architecture defaults to one) and measure it, let ZCode decide adopt / fuse / reject from real pixels, take the HTML high-fidelity prototype through coverage closure, native platform grammar, motion and a professional design review on real screenshots and recordings, and finally hand the design intent (structure, visuals, motion and states — not just colours) to a native app, verified with an old ↔ HTML ↔ new three-way comparison and a four-state device matrix. Along the flow, GPT cognition joins at the designated nodes of `references/gpt-cognition-loop.md` through the official Copilot consultation entry for requirement cognition, site-evidence correction, direction/Prompt co-creation, real-pixel visual diagnosis and iteration (required scenarios must trigger, and do not require a governance contract); ZCode records adopted/modified/rejected advice and before/after version links in `design-cognition.json` (checked by `scripts/cognition_record.py verify`), while design decisions stay with ZCode.

> **Current release**: DesignWise 3.0.1 — the version number is authoritative only in the [`SKILL.md`](SKILL.md) frontmatter `version` field. V3 and DesignWise 3.0 denote the same product generation, and V3 is no longer a codename independent of the formal release; requirement cognition, site-evidence correction, direction co-creation, Prompt co-creation, real-pixel visual diagnosis and iteration are official DesignWise 3.0 capabilities. 3.0.0 (historical) established the GPT design-cognition loop; **3.0.1** keeps the 0–6 stages, evidence gates and behavioural contract unchanged while layering knowledge for progressive loading: `SKILL.md` holds the behavioural contract, precedence and core red lines, stage execution detail lives in `references/`, and on-demand Reference loading is governed solely by `references/routing-table.md`.

```bash
npx skills add tongsailong/designwise
```

[Standard flow](#the-one-standard-flow) · [Product principles](#product-principles) · [Image generation & assets](#gpt-image-generation-and-asset-reuse) · [Scope](#scope) · [Install](#install) · [Dependencies](#supported-platforms-and-dependencies) · [Upstream & credits](#upstream-project-and-credits)

</div>

> **TL;DR**
> **What it is** — a design skill that serves **App UI only**: information architecture, navigation, layout, visual, motion and interaction specs, HTML high-fidelity prototype, native translation, image asset generation and reuse, on-device acceptance.
> **How it runs** — one standard flow, no L1/L2/L3 tiers: whole-app understanding and page-state map → concept directions by scenario (new product concept: three independent hypotheses; existing product: divergence-driven) → ZCode direction decision → HTML prototype and coverage closure (native grammar, motion and complete states included) → six-dimension review and polish → assets → native handoff and implementation → four-state device acceptance with separate engineering/design verdicts.
> **What cannot be skipped** — the page-state map and provenance for whole-app redesigns, real concept images with measured divergence, the real-screenshot and recording design review, the four handoff contracts, the native landing map, and four-state device evidence. Local iteration reuses the chosen direction and does not re-explore.
> **What it does not do** — slides, video, audio, infographics, posters, production web apps, backend systems.

> ℹ️ **This project is an independent fork of [huashu-design](https://github.com/alchaincyf/huashu-design) (by [@alchaincyf](https://github.com/alchaincyf), MIT License).** It keeps the upstream visual methodology, style library, asset protocol and delivery chain, and preserves `LICENSE` and attribution as MIT requires (see [Upstream & credits](#upstream-project-and-credits) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)). **The fork is maintained independently**: it does not follow upstream releases, and at runtime it depends on neither upstream nor any other skill.

---

## The one standard flow

**One flow, depth scaled to the change scope.** No task tiers and no L1/L2/L3 labels; stages and evidence gates are fixed, but each task only runs the depth its change actually needs: a local fix reuses the existing brief and direction record and re-verifies only affected items; a single-page addition covers only that page and its entry/exit states; a whole-app redesign runs the full 0–6. When unsure, take the wider scope — and never lower the bar on real evidence, zero fatal defects, or honest verdicts.

| Stage | Goal | Evidence gate |
|---|---|---|
| **0 Product understanding & design goal** | Pin down the real product, rules, states, visual positioning and this task's goal | Pages/sheets/global states have stable ids and real provenance (`file:line` or `ASSUMPTION`); goals are judgeable; native feasibility checked; visual positioning and asset plan written; counts and screenshots do not prove understanding |
| **1 Concept directions** | Explore and decide the design direction in real pixels (material, light, graphics, motion personality) | Direction count matches the scenario rule (new product concept: three independent structural hypotheses by default; existing product: real structural divergence, one when only the visual system is rebuilt); images real, same ratio, hard constraints unbroken; divergence measured; decision records kept/dropped reasons and experience tone; reject-all has a next step |
| **2 HTML prototype & coverage** | Turn the chosen direction into real interactive visuals (platform grammar, motion, complete states) | Real render, zero console errors; every coverage item has a destination; structures that need it rendered at max scale; motion playable and reduced-motion respected; a green render is not a pass |
| **3 Design review & polish** | Find real defects by criteria and converge, including native feel and motion | Review uses current real screenshots and recordings; fatal items cleared; important items fixed or justified; re-verification covers affected items; a score does not replace a defect list |
| **4 Native handoff** | Turn design intent (motion, haptics, state transitions included) into a spec the implementer does not have to guess | Seven-piece package; four contract areas complete (component equivalence incl. motion/haptics, draw order, scroll/reachability, rule provenance); no need to read screenshots to infer structure |
| **5 Native implementation** | Build structure, visuals, motion and haptics from the handoff, not a reskin | Build/install/launch/key flows; component-substitution diff, custom draw order and motion/haptics checked; landing map and three-way comparison started |
| **6 On-device acceptance** | Dual engineering/design acceptance on real devices (feel, motion, experience included) | Every item has fresh real evidence and is PASS/FAIL/NOT TESTED/N/A only; both verdicts must pass for PASS; untested items labelled |

### Rules that never bend

1. **Whole-app redesigns build a page-state map first; counting pages and collecting screenshots is not understanding.** For every page, sheet and global state, record with a stable id: user goal, entry/exit, main functions, key information with data/rule provenance, state set, platform constraints, current problems, mature experience worth keeping (with grounds) and what must be rebuilt. Every displayed value and business rule needs real provenance (`file:line`); conflicts between documented rules and the UI path are listed as pending, never silently resolved.
2. **The number of directions follows real divergence, not habit.** Structure fixed with no real divergence → one best direction; real structural divergence → 2–3 (more only when several independent structural hypotheses genuinely exist); complementary → candidates then fusion; all violate hard constraints → reject all and redo. **Never manufacture A/B/C for show.** Write a direction card (seven columns, including the core interaction) first; differences must be structural — layout skeleton, information organisation, visual motif. Swapping colours, radii or spacing is not a direction. The card must also state the **art-direction argument** (product fact → emotional goal → visual thesis → motif and form) with the motif derived from product content; "premium, minimal, modern, techy" is not a reason.
3. **With multiple directions, the task block and principle-translation block are byte-identical.** The shared blocks pin the product/users/page problem/business rules and data/hard constraints/prohibitions; only the direction block differs. One prompt per direction, one real generation each, portrait `1024x1536` by default, same ratio/size/model, with `scripts/direction_divergence.py` measuring palette distance and skeleton correlation — **"they look different" is not measurement**.
4. **ZCode decides from real pixels; the decision is not outsourced to a remote model.** Judge eligibility per direction first, then give **adopt / fuse into one plan / reject all**: fusion states what is kept, dropped and the unified hierarchy/interaction logic, and a structural fusion needs a real merged image; reject-all gives actionable fixes and only affected directions are regenerated. A built-in ZCode subagent may do a read-only review of complex or high-risk work; that is supplementary evidence, not an approval node. `call_gpt.py` / remote `CONSULT` / the retired `sol-*` commands (including the old path that treated a remote model as design approval) are gone. Copilot cognition advice is not a design approval: DesignWise defines the GPT cognition triggers, materials and output contract, and ZCode actually invokes the official Copilot consultation entry at the mandated nodes and independently decides to adopt/modify/reject the advice (independent of whether a governance contract exists). Beyond the mandated triggers, real screenshots plus a review packet may be submitted for supplementary aesthetic consultation; advice is verified and dispositioned without changing the decision owner or stage flow. The entry point, subcommands and default model are whatever the host's live `--help` / `doctor` reports (see `references/copilot-integration.md` §4.0), never a frozen name in these docs.
5. **The HTML prototype must express real states and interactions.** Tabs switch, buttons/sheets open and close, back is reachable; every page/sheet/global state is either reachable or marked `deferred-native` with a reason and a native verification obligation. The id sets in `coverage.json` and the page map must match; in the `1.0/1.3/1.6/2.0` scale matrix, multi-column, inline label+value and fixed-height structures must render at max scale.
6. **A green mechanical check is not a finished design.** Stage 3 reviews current real screenshots (sheets, empty/error, large font) against the **six dimensions plus the three App checks** (state completeness, interaction authenticity, native feasibility) plus the **native-feel and motion checks** (platform grammar and anti-web patterns, including screen archetype and weight, visual depth, motion purpose/fallback, experience transitions). Visual hierarchy and craft must be grounded in the **ten composition relations** (visual weight, first read, gaze path, layout proportion, type rhythm, colour relations, shape/line, material/light, graphic language, density and cross-screen rhythm), with objective defects separated from subjective taste. Grade fatal/important/polish — composition that blocks comprehension counts as important. Fatal items must be zero; fix only the three worst per round in the order composition → hierarchy → relations → craft; stop when a careful read finds no three worth fixing.
7. **Handoff is a spec, not screenshots.** Four contracts are mandatory: component equivalence plus forbidden substitutes (motion and haptics included); draw order and hit priority; scroll and reachability; business-rule provenance. **HTML is the design target, not a colour reference**: native work may rewrite structure, component hierarchy, IA and interaction, and **minimal diff is not a design reason**; but intent, hierarchy, state and business-data errors are defects while platform differences are allowed deviations — judge them separately.
8. **Acceptance has two lines and a three-way comparison.** Engineering acceptance (behaviour, business rules, tests, build, real run) and design acceptance (product goals, page/state completeness, principles, prototype intent, device experience) get separate conclusions; both must pass for an overall PASS. Every item is PASS / FAIL / NOT TESTED / N/A with fresh real evidence; old app ↔ HTML ↔ new device real evidence checks improvement and regression. **Code volume, visual-change percentage, page counts and test counts never substitute for design success.**
9. **Design with platform grammar, not a shrunken web page; fix web feel at the structural layer first.** Decide the screen archetype, first-read object and primary-action position before colour and radius: lists before card walls, one protagonist and one primary action per viewport, no duplicate entry, at most three equal-weight blocks, empty states are not landing pages, and the task must be visible in the first fold (`native-composition.md`). Navigation, density, touch feedback, surface layers, system bars/safe areas/keyboard/font scaling/dark mode follow Android/iOS conventions; no card soup, capsule-button soup, desktop dashboards or landing heroes, hover-only actions, or hand-drawn status bars. Material/HIG are the floor, not a licence to ship default components.
10. **Motion and states are designed artefacts.** Every important motion states trigger, start/end, duration, easing, interruption, repeat and reduced-motion fallback; tokens are shared. Every interaction has feedback, every navigation has direction, every data change has an outcome. Loading/empty/error/offline/permission/locked/complete/transition states are all designed; normal-state-only is not a complete experience.

**Local iteration** (copy, spacing, a single component state, bug, adaptation, replacing a registered asset) reuses `design-brief.md` + the direction record and resumes at stage 3 or 5 without re-exploring. **Substantive change** (new/replaced design tokens or visual motif, IA or navigation change, cross-screen visual system, brand exploration, new core flow) is a new task and runs 0–6 again.

---

## Product principles

**Order: useful → understandable → comfortable → meaningful. If an earlier layer fails, a later one cannot compensate.**

| Layer | The question | Cost of getting it wrong |
|---|---|---|
| **Useful** | Does it serve a real need and a real task, or something we think should exist? | Attractive but unneeded = refined slop |
| **Understandable** | How much effort does understanding take? Who carries the complexity? | The feature exists but cannot be found or read = it does not exist |
| **Comfortable** | Any pointless steps, or interactions that fight platform habits? | One extra step and thought every time = long-term friction |
| **Meaningful** | Can the direction explain which positioning, scenario and users it serves? | Style lottery; points, badges or animation standing in for real value |

- **Gamification is an optional means, not a product goal.** No mandatory points, badges, leaderboards, streaks or quest systems; no forced tasks, loss anxiety, fake scarcity, punitive streaks or excessive competition; never trade long-term value for short-term activity. Choosing not to gamify can be the better design.
- **Autonomy, mastery and growth are lenses, not a feature checklist.** No product, screen or release has to provide all three at once.
- **Professional information density is legitimate.** Tools, data and context-aware products may be dense; but every piece must carry content value — decorative icons, meaningless stats and status dots are still slop.
- **The system carries the complexity.** What the system should judge, merge or explain is not pushed onto the user as step-by-step manual work.

Full method: [`references/product-value.md`](references/product-value.md). Stage-by-stage application: [`references/app-visual-workflow.md`](references/app-visual-workflow.md).

---

## GPT image generation and asset reuse

Image generation is built in and depends on no other skill: `scripts/zcode_image.py` talks to an OpenAI-compatible image endpoint, defaulting to `--profile final` = `gpt-image-2.6-sunburst` / complexity `high` / quality `high`, with `premium` (xhigh), `max`, `explore` (`gpt-image-2.6-flare` / medium) and `draft` (low) profiles. It supports `--health` for a zero-cost check (fails closed if the default 2.6 model is missing), `--ref` reference-image edits, `--size` / `--fit` sizing and cropping, `--output-format png|jpeg|webp`, `--compression`, `--background transparent`, and `--meta-out` metadata. Credentials come from environment variables or the local provider config and are never committed.

- **Plan first, generate second**: stage 0 lists the visual asset plan (page/sheet/state × role × content responsibility × source × size/crop × variants × consumers). GPT generation is a first-class design capability, not something only done on request — but never image-for-image's-sake; decoration is off by default.
- **Pick the tier per task**: Sunburst for production assets and precise edits, Flare for fast exploration; production defaults to high/high, and only core hero art goes to xhigh/max. `complexity` controls pre-render planning and `quality` controls rendered detail — they are not interchangeable, and failures never silently fall back to an older model.
- **One art direction**: production assets share an art-direction card (palette/light/material/line/composition/prohibitions); characters and objects get a clean master first, then `--ref`, so the whole app keeps one visual language.
- **Slot contract before composition**: before generating, write the real container's ratio/crop/focal point/safe area/output pixels/transparency; `scripts/asset_slot.py` validates the contract and, after generation, crops the real asset to display size and exports a centre-safe-area preview. Insufficient retained area or excessive upscaling fails immediately — no "beautiful image that cannot fit the page".
- **Series style lock**: for a series, produce an anchor first and confirm it, then batch with the anchor as a reference on every asset. `scripts/series_check.py` checks palette drift, luminance, hue signature and duplicates against a project-defined spec, and only failing assets are regenerated. Thresholds come from the project's measured envelope, never global hue/brightness rules.
- **AI vs native routing**: generated imagery for scenes, complex backgrounds and hero art; native vectors or UI for small icons, 44dp medallions, exact lines and text. When the same structural error repeats, switch route (reference constraint / local edit / VectorDrawable / native) instead of repeating the prompt, and record the route and reason in the manifest.
- **Edit quality is measured**: after a local edit, `scripts/edit_quality.py` compares before/after plus the markup and reports in-region/out-of-region change, concentration and out-of-region blocks. Pixel-perfect preservation is never claimed, and out-of-region drift is reported as measured.
- **Used across the flow**: direction concepts (stage 1) → filling in prototype visuals (stage 2) → empty/onboarding/texture/celebration assets (stage 3). All three share one visual language, reference set, sizing and cropping rules.
- **Generated assets must enter the design**: files go into `assets/`, are actually referenced by the prototype, and are registered in `asset-manifest.json`; accepted at the real screen ratio and crop. **A prompt or temporary file alone is not completion**; important text stays in real UI, and generated images never impersonate real products/brands/people.
- **Reuse first, generate second**: check `asset-manifest.json`, existing project assets, and already-registered concept and prototype assets. If an asset fits, do not regenerate it, and do not re-generate for microscopic differences.
- **Three asset states**: reference image (judgement input, not output) / concept image (direction comparison only) / production asset (shippable). Concept images never ship as production assets.
- **The manifest is the single source of truth**: `asset-manifest.json` records id, path, sha256, type, source, provenance (model/prompt/references), variants, consumers, licence and status. `scripts/asset_manifest.py` registers and verifies entries (missing files, hash mismatches and leftover temp images fail).
- **Processing and conversion**: sizing, cropping, transparency, compression, format and colour run through the local Pillow toolchain. CSS `object-fit: cover` and native `CENTER_CROP` are not the same thing — **focal points and crop parameters must be recorded**; px and dp/sp are never mixed.
- **If generation is unavailable**: report it and pause that step. You may hand over complete prompts for external generation, then continue from **real returned files**; never silently substitute HTML/SVG drawings for concept images, and never let placeholders masquerade as restored visuals.

---

## Scope

| Capability | Deliverables |
|---|---|
| Product understanding & design goal | `design-brief.md` (page-state map with provenance, goal → problem mapping, constraint tiers, success criteria, non-goals, assumptions), `coverage.json` (initial) |
| Direction exploration | Direction cards + real concept images in the scenario-driven count (new product concept: three independent hypotheses) + `concept-prompts.md` + `concept-index.json` (with sha256) + `direction-divergence.json` |
| Direction decision | `direction-approved.md` (per-direction eligibility, adopt / fuse / reject, target plan, rationale, risks) |
| High-fidelity prototype | `prototype/index.html` (single-page inline React, libraries vendored locally, real device frame, clickable), coverage matrix, scale matrix, motion matrix, baseline screenshots, review and polish record, `prototype-notes.md` |
| Native composition | Seven screen archetypes (entry, browse, detail, edit, stats, settings, empty/error), first-read object and primary action, weight budget (one protagonist, one primary action, <=3 equal-weight blocks, <=35% non-content hero), 11 structural replacements, 12-item template-smell self-check, cross-screen consistency ledger (`native-composition.md`) |
| Native feel & motion | Platform grammar/density/touch feedback/surface-layer rules, motion tokens, basic and advanced motion inventory, reduced-motion fallback, `check-motion.py` static checks |
| Visual depth | Colour/material/light/spatial layers, graphic and illustration system, cross-screen visual DNA (style bible), anti-web-pattern checklist |
| Art direction | A content-derived visual argument (product fact → emotional goal → visual thesis → motif), eight checkable decisions, default-answer test — not style adjectives |
| Aesthetic review & consultation | Ten composition relations (weight, first read, gaze path, type rhythm, colour relations, material, cross-screen), objective facts from `design_measure.py`, and review packets for Copilot GPT cognition consultation (`review_packet.py` + the host's image-capable consultation entry; mandated and supplementary consultation are advisory, never an approval gate) |
| Complete experience states | Data/interaction/transition state design, loading/empty/error/offline/permission/locked/complete, rollback and cross-screen narrative |
| Asset system | `assets/`, asset plan, art direction, `asset-manifest.json`, generation and reuse log |
| Product visual identity & cross-product differentiation | A visual identity file inside the product repo (motif / invariants / anti-patterns, `visual-identity.md`), campaign direction with template-drift guards, six checks when confusion risk is real (rename / motif / composition / visual language / reference contamination / in-product consistency), and `check-visual-identity.py` frame-level fact comparison (facts only, never a verdict) |
| Native handoff | `handoff/` seven-piece package + baselines (structure / tokens / states / assets / adaptation / accessibility / four contracts) |
| Native implementation & acceptance | Build and install logs, on-device screenshots/recordings, landing map, `verification-report.md` (four-state matrix + separate engineering/design verdicts) |

**In scope**: iOS / Android mobile app interface and interaction design, and carrying it through to a native app.

**One adjacent carrier**: App UI derived assets (store / distribution screenshots and promo images) — the subject is the *real app interface*, so the boundary is content provenance, not canvas shape. These assets skip the full 0–6 flow but must read the product's visual identity file first.

**Out of scope**: slides / decks, video / motion pieces / promo films, voice-over / audio / music / SFX, infographics / posters / covers and other static print-like media, production web apps and backend systems, pure code refactors, layer-editable PPTX.

---

## Install

```bash
npx skills add tongsailong/designwise
```

Self-check after installing (this skill is more than `SKILL.md`):

```bash
python3 scripts/check-skill.py            # structure + references + version format (exit 0 required)
python3 scripts/check-skill.py --strict   # additionally reports orphan files
```

If only `SKILL.md` shows up in the install directory, your `skills` CLI is too old (≤1.5.15 had a single-file sync bug, fixed in 1.5.19):

```bash
npm i -g skills@latest        # or npx skills@latest add tongsailong/designwise
```

Otherwise clone the repo into any skills directory:

```bash
git clone https://github.com/tongsailong/designwise.git ~/.claude/skills/designwise
```

### Example prompts

```
"Build an AI pomodoro iOS prototype — four core screens, actually clickable"
"Our budgeting app home screen is a mess; redesign it and give me real directions"
"Turn this design into a native Android UI and verify it on my test device"
"Add a set of illustrations and backgrounds to this screen, reusing the existing visual language"
"Check contrast, font scaling and empty states on the device"
```

---

## Supported platforms and dependencies

**Agent support**: Claude Code · Codex · Cursor · Trae · OpenClaw · Hermes Agent, or any agent that supports markdown-based skills. Capabilities are decoupled from carriers: docs state what a step needs (file I/O, local commands, real image generation, browser rendering, design judgement from real pixels/renders, on-device evidence, public search) and the agent maps that to its own tools. See [`references/runtime-adapters.md`](references/runtime-adapters.md).

**Local toolchain** (as needed):

| Dependency | Used for |
|---|---|
| Node.js >=22 + Chrome/Chromium | `scripts/check-ui.mjs` (structure/overflow/images/contrast/tap/font collection, `--shot` screenshots, `--click/--expect` interaction assertions (observable state change required), `--record` frame capture, `--structure` structural facts (cards, full-width buttons, duplicate actions, first-fold image ratio, fixed bars; exit code unchanged), `--ledger-*` appearance ledger; no npm deps) |
| Python 3 | `scripts/zcode_image.py` (real generation), `scripts/asset_slot.py` (slot-contract check and real crop preview), `scripts/series_check.py` (series drift and duplicates), `scripts/edit_quality.py` (edit locality measurement), `scripts/check-contrast.py`, `scripts/asset_manifest.py`, `scripts/check-deliverables.py` (read-only consistency check for artifacts and `coverage.json`), `scripts/direction_divergence.py` (measured direction divergence), `scripts/prompt_lint.py` (executable-prompt lint, advisory), `scripts/check-android-layout.py` (advisory Android layout XML risk facts), `scripts/icon_check.py` (six-size icon export and facts), `scripts/benchmark_packet.py` (blind A/B review packet), `scripts/ref_board.py` (reference board, needs Chrome), `scripts/extract_grid.py` / `contact_sheet.py` / `chroma_key.py` (image processing), `scripts/check-skill.py`; Pillow (image I/O, optional but recommended; `extract_grid.py` / `design_measure.py` also need numpy) |
| Android SDK / Xcode | Native builds; on-device installs go only through the host-authorised installer (see [SECURITY.md](SECURITY.md)) |

**Image credentials**: `ZCODE_CPA_BASE_URL` / `ZCODE_CPA_API_KEY`, or the local `~/.zcode/v2/provider_config.json`. Not distributed with the repo, never written into deliverables.

---

## Limitations

- **App UI only.** For slides, video, audio, infographics or a production web app, this is not the right tool.
- **Concept images are not UI truth.** Text, fake controls and impossible effects in them must be corrected against real product and platform rules, with corrections recorded in `prototype-notes.md`.
- **A green mechanical check is not design acceptance.** All scripts passing only proves nothing broke; design quality needs the real-screenshot review, and landing needs the real three-way comparison.
- **CSS px in the HTML prototype cannot prove Android 48dp.** dp/sp must be measured natively against density and font scaling.
- **On-device evidence cannot be substituted.** If the device is offline or the toolchain is missing, mark `PARTIAL` / `BLOCKED` — never "passed". A missing old-version baseline is reported as a gap; never downgrade-install, clear data or restore an old package to fabricate one.
- **A completely blank brand designed from nothing will lose quality.** Drawing hi-fi out of thin air is a last resort.

---

## Repository layout

```
designwise/
├── SKILL.md                 # agent entry point (behaviour contract, precedence and flow/gate authority)
├── README.md                # Chinese README
├── README.en.md             # English README (this file)
├── SECURITY.md              # security and data-flow statement
├── THIRD_PARTY_NOTICES.md   # full third-party licence text for ported code
├── LICENSE                  # MIT
├── references/              # method detail, read by stage
│   ├── app-visual-workflow.md   # stages 0–6 in full
│   ├── state-map.md             # page-state map, provenance, coverage closure
│   ├── direction-strategy.md    # direction count, sources, cards, divergence
│   ├── polish-loop.md           # polish loop: 10 questions, 3 fixes/round, stop rule
│   ├── native-platform.md       # platform grammar, density, touch feedback, anti-web patterns
│   ├── native-composition.md    # screen archetypes, first-read and primary action, weight budget, structural replacements
│   ├── motion-design.md         # motion tokens, basic/advanced motion, fallback, verification
│   ├── visual-depth.md          # colour/material/light/space and cross-screen visual language
│   ├── experience-states.md     # data/interaction/transition states and cross-screen narrative
│   ├── image-generation.md      # asset plan, art direction, prompt method, sizes, quality
│   ├── image-assets.md          # asset states, manifest, integration, provenance
│   ├── design-handoff.md        # native package, contracts, token/motion mapping
│   ├── app-prototype.md         # HTML prototype spec
│   ├── verification.md          # four-state matrix, motion evidence and dual acceptance
│   ├── product-value.md         # product principles
│   ├── art-direction.md         # art direction: a visual argument derived from content
│   ├── critique-guide.md        # six dimensions + ten composition relations + App/native checks
│   ├── design-review-handoff.md # review packet, nine questions, host-adapted consultation boundaries
│   ├── copilot-integration.md   # collaboration contract: admission questions, contract/evidence link, SG↔A/B/C/E, failure triage
│   ├── design-styles.md         # native-HTML style library
│   ├── design-research.md       # reference board, six-row extraction and appearance ledger
│   ├── visual-identity.md       # product visual identity: three layers, dimensions, derivation, campaign drift guards
│   ├── cross-product-differentiation.md  # six cross-product checks, triggers and attribution table
│   ├── brand-asset-protocol.md  # five-step brand asset protocol
│   ├── routing-table.md · workflow.md   # sole on-demand Reference routing authority · kickoff interaction and directory conventions
│   └── runtime-adapters.md · zcode-host.md  # host capability mapping
├── assets/                  # starter components and specimens
│   ├── ios_frame.jsx · android_frame.jsx · design_canvas.jsx
│   └── style-specimens/     # style specimens (App / CJK-East Asian)
├── scripts/                 # generation / processing / verification / divergence / measurement / review packet / sync
└── demos/                   # capability demos (zh + en HTML)
```

> `test-prompts.json` is an **acceptance prompt set** (an assertion checklist run manually or in-session), not an automated test framework; `scripts/check-skill.py` only checks that it exists.

### Maintainers: source repo and runtime copy

This repository (git working tree) is the **only source**; the agent's skills directory is a **runtime copy** written one-way by `scripts/sync_runtime.py`. Do not hand-edit the copy:

```bash
python3 scripts/sync_runtime.py --to ~/.zcode/skills/designwise --check   # 0 = no drift
python3 scripts/sync_runtime.py --to ~/.zcode/skills/designwise --apply   # write missing/different files
python3 scripts/sync_runtime.py --to ~/.zcode/skills/designwise --apply --prune  # delete extra files in target (dangerous)
```

The script excludes `.env` / `.env.*` (keeping `.env.example`), `assets/personal-asset-index.json`, `.git`, `node_modules`, `design-demos`, `__pycache__`, and the **development assets**: root `AGENTS.md`, `scripts/test_*.py` and `.zcode/`. **`LICENSE` always ships with the copy** (MIT obligation; never exclude or trim it). Exclusions apply symmetrically to source and copy, so development assets that were already in the copy before the exclusion existed are neither reported as drift by `--check` nor deleted by `--prune`; clean them separately. See [`references/zcode-host.md`](references/zcode-host.md).

---

## Upstream project and credits

The visual methodology and part of the assets come from upstream:

**[花叔Design · huashu-design](https://github.com/alchaincyf/huashu-design)** — by [@alchaincyf](https://github.com/alchaincyf) (花生 / 花叔), MIT License.

- Star history: <https://star-history.com/#alchaincyf/huashu-design&Date>
- **Specimen assets**: `assets/style-specimens/` comes from the same upstream path and is byte-identical. Upstream publishes the repo under the MIT License; the specimens are original HTML/CSS interpretations (subjects and figures fictional). Designer/studio names and book titles in style names are **style references only** — not copies of their work, and not an endorsement by them.
- **Ported code**: `scripts/extract_grid.py`, `contact_sheet.py` and `chroma_key.py` are ported from huashu-gpt-image (MIT). The copyright and full licence text are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), and each file keeps a header pointing to its origin.

> The upstream author's self-introduction belongs to upstream: 花生 (Huashu) is an AI-native coder, indie developer and AI writer.

**How this fork differs** (who did what, kept separate): this fork is maintained independently by this repository's maintainers. It keeps the upstream visual methodology and style library while restructuring into a **GPT-first, single standard flow for App UI**, folding product-value judgement, asset manifests with provenance, native translation and on-device acceptance into that one flow. Content marked "upstream / original author" in this README belongs to the upstream author.

---

## License

[MIT License](LICENSE). Use, modify and redistribute freely, **including commercially** — internal company use, client work, even a paid product. No prior permission, no fee. Attribution is welcome but not required.

Retained MIT code and copyright notices must not be removed or rewritten: see `LICENSE` and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Generated design assets do not automatically inherit MIT.
