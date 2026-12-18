<sub>🌐 <a href="README.md">中文</a> · <b>English</b></sub>

<div align="center">

# DesignWise

### App UI design and native delivery for AI agents

[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Agent](https://img.shields.io/badge/Agent-Agnostic-blueviolet)](https://skills.sh)
[![skills.sh](https://img.shields.io/badge/skills.sh-Compatible-green)](https://skills.sh)

**Full inheritance of the [huashu-design](https://github.com/alchaincyf/huashu-design) 3.5.0 design system, focused on DesignWise's App UI production and Android native delivery loop.**

One flow takes an App UI request to an accepted native product: product facts and design context → design research with 2–3 mechanism-different candidates (or a reasoned single direction) + user direction selection → **native representative task slice first** (HTML is an optional expression medium) with a progressive Native Design Contract → SG3 review from two perspectives on the same real-evidence set (experience/visual observation + intent/platform feasibility and migration risk) and same-condition iteration → frozen minimal-sufficient contract and handoff once the experience holds → ZCode-owned Android implementation with Intent-to-Code mapping → SG6 seven-dimension Native Craft Acceptance on real devices, continuous iteration and experience capture. **Native-first from 6.0**: for a major redesign of an existing runnable native project, build a runnable native representative task slice first, prove the experience, then extract the system and extend across the app; HTML remains an optional exploration/expression medium and never enters the native route's required artifacts, dependencies or pass criteria. One `handoff/native-contract.json` (schema v2; v1 is explicit legacy read-only) runs through SG2–SG6. **6.0 restructuring** removes mandatory six candidates, the random seconds wheel, three complete HTML drafts, the default showboard and fixed polish rounds; direction divergence comes first from product form, task relationships, information architecture and interaction mechanisms; strengthens the four native-craft questions, glance-and-done zero-action scenarios, number units/prediction degradation, direct manipulation and state continuity, competitor mechanism learning, GPT native-representative-page diagnosis, and single-screen isolation tool facts (`check-ui.mjs --screen` / `design_lint.py compare --screen` / `polish.py shot --screen`).

> **Formal version**: DesignWise 6.0.0 (the `version` field in [`SKILL.md`](SKILL.md) frontmatter is the sole authority). Inheritance baseline: upstream huashu-design **3.5.0** (`43dc901889c24750a5661fd8defdd98695c57155`). MIT license and attribution are preserved in [`LICENSE`](LICENSE), [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) and [Upstream and credits](#upstream-and-credits). **This branch is maintained independently**: it does not track upstream releases, does not sync at runtime, and does not depend on other skills.

```bash
npx skills add tongsailong/designwise
```

[Standard flow](#the-one-standard-flow) · [Design inheritance](#design-system-inheritance) · [Native delivery](#app-native-delivery-loop) · [Toolchain](#real-toolchain) · [Scope](#scope) · [Install](#install) · [Dependencies](#supported-platforms-and-dependencies) · [Credits](#upstream-and-credits)

</div>

> **TL;DR**
> **What it is** — an App-UI-only design skill that merges Huashu Design's studio roles, fact-based research, brand-asset protocol, style library and specimens, reference boards, material tiers, polish loop, design lint, appearance ledger and evolution system with DesignWise's page-state coverage, native representative task slice, progressive native contract, Android implementation and real-device acceptance.
> **How it runs** — one SG0–SG6 flow, no L1/L2/L3 tiers and no parallel native workflow: product facts and design context → design research and direction selection (2–3 mechanism-different candidates or a reasoned single direction, user selects) → native representative task slice (HTML optional) → same-condition real-evidence review and iteration → frozen handoff once experience holds → Android implementation → real-device seven-dimension acceptance and continuous iteration.
> **Never skipped** — the user direction-selection gate (present real candidate evidence and stop for the user's own selection; three legal exemptions only), honest materials and image provenance, real render/native evidence and same-condition re-check, minimal-sufficient native contract, native landing mapping and Intent-to-Code cross-check, seven-dimension device acceptance with structured evidence.
> **Not in scope** — slide decks/PPT, video/animation, voice/audio/SFX, infographics/posters/covers and other static print carriers, production web apps/backends, pure code refactoring. Shared style specimens remain available as optional reference; non-App production modules are excluded from production.

---

## The one standard flow

**One flow; depth follows the change surface.** Stages and evidence gates are fixed as SG0–SG6; entry is decided by existing artifact maturity ([`SKILL.md`](SKILL.md) §2.1). Local fixes reuse the existing brief and direction records and re-verify only affected items; full-app / new-system / major redesigns run the full 0–6. Treat unclear scope as broader. **Smaller scope never lowers real evidence, the user direction-selection gate, zero critical defects or the ban on fabricated results.**

| Stage | Work | Evidence gate |
|---|---|---|
| **SG0 Product facts and design context** | Verify product facts, technical/build/device status and design context; five-step brand asset protocol, Form five questions, page-state map with sources (including what the user needs to know right now), immutable constraints vs explorable structure, asset plan and capability tiers, scope freeze; native feasibility and runnable path checked first | Facts before questions in `product-facts.md`; complete brand assets in `brand-spec.md`; stable `P*`/`S*`/`X*` ids with `file:line` or `ASSUMPTION`; testable goals; build toolchain/device/data/authorization verified or capability boundary recorded honestly; counts and screenshots do not prove understanding |
| **SG1 Design research and direction selection** | Extract mechanisms from real products/usage (scenario → mechanism → gain/cost → adaptation/original translation → validation) → default 2–3 comparable candidates (user-specified direction/locked structure may use 1 with a single-direction basis; divergence in at least product form/task relationship/IA/interaction mechanism) → same-data/same-device/same-initial-state real evidence → present and stop for user selection | Direction gate triggered 100% (three legal exemptions with verbatim words/basis); candidate evidence exists with verifiable path+sha256; color/font/naming/decoration are not mechanism differences; `direction-approved.md` must not exist before presentation and selection; GPT/Copilot never select or vote |
| **SG2 Native representative task slice / optional high-fidelity prototype** | Selected direction only; native route builds one vertical slice completing a real task (home/initial → primary view or action → next layer → back/state retention) covering key counterexample states with real build and single-screen evidence; HTML only as optional expression; progressive `handoff/native-contract.json` draft | Real run/render, per-screen originals and key interaction before/after evidence; every `coverage.json` item has a destination (`deferred-native` with reason and structured defer); `check-ui.mjs --screen` isolates a screen, multi-screen without `--screen` must not claim single-screen comparability; a green render is not a pass |
| **SG3 Same-condition design review and iteration** | Two perspectives on the same real single-screen originals and continuous interaction evidence: SG3-A experience/visual observation (six dimensions + App three checks + four native-craft questions + App ten questions) and SG3-B design intent/platform feasibility/migration risk; each round issue → change → same-condition re-check → keep/undo | Both perspectives pass; critical defects cleared; no fixed rounds or three-issue quota; complete `prototype-notes.md`/`polish-log.md`; faithful implementation still web-feeling returns to SG1–SG3 to rethink task/interaction/visual language; native route never freezes on desk review/HTML only |
| **SG4 Design acceptance and native handoff** | Only after the experience holds, extract the verified hierarchy/components/states/interactions/motion-haptics/accessibility/platform constraints into the system and a **minimal-sufficient contract**; freeze `native-contract.json` (ten rule domains complete or specific N/A reasons, core Intents with `observable_pass`, SG3-A/B both pass) | Handoff only after design acceptance; native route does not require the HTML seven-piece package/APK; missing mandatory content blocks handoff; unverified cross-page intents marked as pending honestly |
| **SG5 Native implementation** | Implement and verify the validated slice first, then extend under the same system; ZCode owns Android architecture/components and lands structure, visuals, motion and feel; Intent-to-Code mappings (`project_root`/`baseline_ref`/`code_refs[]`) cross-checked against real source/baseline; first three-way comparison (old/target/new native) | Real build/install/launch/critical-flow evidence; dp/sp never copies CSS px; embedding HTML in the App banned; core structure/behavior Intents changed only with token/color/radius/font flagged as reskins; no line/component-count thresholds; device install only through host-authorized entry (MI 6 fixed `adb-auto-install.sh`, bare `adb install` banned) |
| **SG6 Real-device acceptance and continuous iteration** | Seven-dimension Native Craft Acceptance (Visual Craft/Native Feel/Interaction Craft/Motion Craft/Component Craft/Accessibility/Device Adaptation); each Intent records four fact axes (spec defined/prototype verified/native implemented/device verified) and PASS/FAIL/NOT_VERIFIED/NOT_TESTED/BLOCKED/N/A; defects triaged by six root causes and re-verified on the new candidate; engineering/design/product conclusions reported separately | Coverage items have current-round real evidence with limited states; in-scope untested caps at PARTIAL; native evidence only real device/runtime/keyframes/haptics bound to final candidate; HTML/static source cannot replace dynamic interaction or haptics; missing evidence remains `NOT_VERIFIED` |

### Rules that never bend

1. **The user direction-selection gate is mandatory.** Every task producing new visual design follows [`references/directions.md`](references/directions.md): default 2–3 comparable candidates (user-specified direction/locked structure may use 1 with a single-direction basis), divergence in at least product form / task relationship / IA / interaction mechanism; each candidate shows same-data/same-device/same-initial-state real evidence (native route uses a minimal runnable native task slice; HTML is optional expression); **present and stop for the user's own selection**, recorded verbatim in `direction-approved.md`. Specified styles or brands never exempt it; only three legal exemptions: the user explicitly skipping this session, iteration after a same-project direction is selected, or non-design mechanical operations, all with verbatim words or basis recorded. Color/font/style-name/decoration changes are not mechanism differences.
2. **User selects direction, ZCode makes design judgments and engineering decisions, GPT only advises.** GPT cognition goes through the formal Copilot consult channel at requirement cognition, field-evidence correction, direction consultation, Prompt co-creation, real-pixel diagnosis, native representative page diagnosis and device experience diagnosis as needed/mandated (see `references/gpt-cognition-loop.md`); legal aliases and authorized fallback are accepted by Copilot official validation with transparent disclosure; GPT/Copilot never votes, selects or approves and does not own design decision authority (not an approval gate). ZCode records and executes, with `ADOPTED/MODIFIED/REJECTED` dispositions in `design-cognition.json` (verified by `scripts/cognition_record.py verify`).
3. **Measure divergence.** `design_lint.py compare --screen <selector>` (only single-screen comparable candidates; multi-screen/non-comparable refused; `--ignore-layout` deprecated and skeleton always compared), `ref_card.py compare` side-by-side reference comparison; `same-skeleton`/`reskin` are re-review signals, change the skeleton when structure is genuinely identical. **Never pass divergence by recoloring, changing fonts or adding decoration**, and never pad with concept images.
4. **Honest, tiered materials.** Per [`references/materials.md`](references/materials.md): T1 real image gateway `scripts/zcode_image.py` (default `gpt-image-2.6-sunburst` high/high; zero-cost `--health`; Prompt co-creation before first formal generation; failures never silently downgrade) → T0 open-license real images via `fetch_images.py` / procedural materials / data-as-image / type-as-image → T2 host optional, authorized extensions. Content-essential images are obtained before design; never fake them with emoji, hand-drawn SVG, grey blocks or prose. Direction concept drafts are not UI truth or production assets.
5. **HTML is an optional expression medium, not a required native-route artifact.** HTML route still requires a real single-page inline React prototype (local vendor), real state machines and clickable state changes, real rendering; single-screen standalone render or `check-ui.mjs --screen <selector>`, showboards are display-only and never a single-screen measurement target; only after `--screen` isolation may `scope.comparableAsSingleScreen` become true. Every page/overlay/global state is reachable or marked `deferred-native` with reason and native verification obligation in `coverage.json`; high-risk structures render at max scale in the `1.0/1.3/1.6/2.0` matrix. **HTML must never be embedded in the App; an HTML pass is not native experience proof.**
6. **Mechanical pass is not design pass.** SG3 reviews current-version real single-screen originals and continuous interaction evidence against six dimensions + App three checks + four native-craft questions (what the user needs to know now / how the eye reads / which object the user directly manipulates / whether states and devices hold); critical defects are all listed and fixed, with no fixed rounds or three-issue quota; the stop signal is finding nothing worth changing after covering key counterexamples and migration boundaries.
7. **Handoff is specification; the native contract is the single design source.** Freeze the minimal-sufficient `handoff/native-contract.json` (v2) only after the experience holds (missing, unfrozen, unjustified N/A or SG3-B not passed blocks handoff); evidence `targets[]` bind to the Intent's frozen `observable_pass` and cover all of it; structured runtime observation/keyframes/haptic facts reject empty success, target mismatch, contradictions and static screenshots posing as dynamic/haptic proof; SG5/SG6 `implementation.project_root`/`baseline_ref`/`code_refs[]` are cross-checked against real source and a git baseline (skin-only changes, declaration mismatch or missing engineering site fail closed).
8. **Dual acceptance with real evidence.** Engineering acceptance and design acceptance report separately, with real commercial App product acceptance as its own report; SG6 also records native obligations across seven Native Craft dimensions and parallel state axes, with native evidence bound to the final candidate and page/state/target; coverage items require current-round real evidence and limited states; legal reuse of one evidence file needs time/keyframe/assertion localization. Code delta, visual-change percentage, page count or test count never substitute for design success.
9. **Design for platform grammar, not a shrunken website.** Decide screen archetype, first-eye object and primary action before visuals: lists before card walls, one hero and one primary action per screen, no duplicate entries, ≤3 equal-weight blocks, empty states are not landing pages; support glance-and-done zero-action scenarios and avoid marketing feel, dashboard walls, module stacking and over-decoration; Material/HIG are floors, not templates to copy.
10. **Motion and states are design objects.** Specify trigger, start/end, duration, easing, interruption, repeat and reduced-motion fallback; unify motion tokens; design loading, empty, error, offline, permission, locked, complete and transition states; keep real evidence as applicable for direct manipulation/controls near controlled data/scroll-back continuity/overlay cancellation/motion-haptics.
11. **Study competitors through real use; correct visuals with real evidence.** Beyond colors/radii/cards, `references/design-research.md` §2.2 extracts task path, first screen, composition/density, typography/numbers/units/icons, component memory points, navigation/feedback, motion and loading/empty/error/emotion-motivation; mark observation/inference/unknown and answer what to learn, why it works, fit, original translation and validation. Major designs combine real frames for diagnosis at the native representative page stage; GPT participation gives evidence-backed issues, UX impact, root cause with uncertainty, highest-priority fixes, observable fix signals and follow-up validation without a fixed multi-round process.
12. **Product insight becomes design, not templates.** Translate pain/sweet/itch points into real hierarchy/composition/components/interaction feedback/state changes/acceptance (`references/product-understanding.md` §3.1/§4.1); define product-unique expression and a core interaction memory point. A pedometer is only a method example—never hardcode its styles/components/business into every product; cards/radii/gradients/glass are not default answers.

**Local iteration** (copy, spacing, single-component state, bug, adaptation, replacing a registered asset) reuses the brief and direction record and resumes from stage 3, 5 or 6 without re-running the direction-selection gate. **Substantive change** (visual motif, IA/navigation, cross-page system, brand exploration, new core flow) runs 0–6 as a new task.

---

## Design system inheritance

DesignWise 6.0 **fully inherits the huashu-design 3.5.0 design system**, not just a copied `SKILL.md`:

- **Studio roles and professional principles**: art director, brand researcher, visual designer, motion, front-end and copy perspectives; facts before assumptions; professional judgment and honesty boundaries.
- **Design research and materials**: product fact verification, design-context research, five-step brand-asset protocol, T0/T1/T2 tiers, real references and style specimens.
- **Style library and visual exploration**: full 92-style `references/design-styles.md`, `assets/style-specimens/` sheets and overviews (optional visual reference, no random draw), `assets/showboard.jsx` (display-only, never a single-screen measurement target), `app-paradigms.md` with 8 App paradigms and 45 App Store Awards references.
- **Direction-selection gate and user choice**: 2–3 mechanism-different candidates (product form/task relationship/IA/interaction mechanism; single direction needs a basis) → same-condition real evidence → present and stop for the user's own selection → `direction-approved.md`; failure handling, all-rejected/fusion and borrow-one-layer rules in `references/directions.md`.
- **Reference research tools**: `ref_board.py`, `appstore_shots.py`, `ref_card.py measure/compare`, `design-research.md`.
- **Quality and polish**: `critique-guide.md` six dimensions and ten composition relations, `polish-loop.md` App ten questions and polish loop, `design_lint.py`, `design_measure.py`, `offline.py`, `appstore.md` + `appstore_render.py`.
- **Evolution system**: one appearance ledger via `design_lint.py ledger` (`~/.designwise/ledger.jsonl`, override with `DESIGNWISE_HOME`); one preference/experience system via `learn.py add/harvest` (`~/.designwise/experience.md` and shipped `references/experience.md`). `check-visual-identity.py` reports facts only and keeps no second ledger.

Shared style library and specimens remain available as reference, but **non-App production modules** (slide decks/PPT, video/animation, web, infographics, Xiaohongshu, mini-programs, PPTX export) are outside production scope.

---

## App native delivery loop

DesignWise's App production and Android landing chain is preserved and strengthened inside the same flow:

- **Form before screens**: main-screen form / signature detail / shape of data / what color answers / voice — decide structure before drawing screens; paradigms in `references/app-paradigms.md`.
- **Native representative task slice first / optional high-fidelity prototype**: major redesigns of existing runnable native projects explore and validate with a real native slice first (home/initial → primary view or action → next layer → back/state retention), then extract the system and extend once the experience holds; HTML is only an optional expression medium. `check-ui.mjs --screen` is the only HTML render/screenshot/click/reach/structure isolation channel (Node + local Chrome/CDP, **no Python Playwright**, no npm dependencies); single-screen measurement must be isolated and multi-screen pages never claim single-screen comparability.
- **Real assets and manifest**: `asset-manifest.json` records id, path, sha256, type, provenance, variants, consumers, license and status; slot contract `asset_slot.py`, series lock `series_check.py`, edit locality `edit_quality.py`, icons `icon_check.py`.
- **Design handoff**: freeze the minimal-sufficient `handoff/native-contract.json` (v2, Intent/observable pass conditions/ten rule domains/acceptance) once the experience holds; the HTML seven-piece package + baselines + motion and four equivalence contracts are as needed; the native route does not require the HTML seven-piece package/APK.
- **Android native implementation**: translate HTML design intent into native structure, components, tokens, assets, states, interactions and motion for the real stack; preserve business rules and traceability; component-substitution diff + landing map + three-way comparison; follow touch ≥48dp (iOS ≥44pt), dp/sp, safe areas, font scaling, dark mode and reduced motion.
- **Real-device verification and continuous iteration**: build/install/launch, real screenshots/recordings, visual/layout/interaction/state/business-rule checks, old ↔ HTML ↔ new comparison; defects fixed by design/implementation/handoff/device root cause and fed back without a parallel loop; installation goes only through the host-authorized entry (MI 6 uses the fixed `adb-auto-install.sh`, bare `adb install` banned).
- **Adjacent App Store screenshot carrier**: App-UI-derived App Store screenshots/promo images (1320×2868 and other real specs, real UI and verifiable facts only; `assets/appstore/template.html` + `appstore_render.py` + `appstore_shots.py`); no preview video, no full SG0–SG6.

---

## Real toolchain

No Python Playwright, no mock pretending to be a real capability. Key entries:

| Tool | Role |
|---|---|
| `scripts/check-ui.mjs` | Single Node + local Chrome/CDP channel: `--screen <selector>` single-screen isolation, `--shot`, `--click/--expect`, `--reach`, `--structure`, `--record`, lint and store screenshots |
| `scripts/zcode_image.py` | Real image gateway: `--health`, `--prompt-out`/`--meta-out`, `--ref`/`--ref-intent`, `--markup`, size/format/transparency; never silently downgrades |
| `scripts/fetch_images.py` | T0 open-license real image fetch with author and license |
| `scripts/design_lint.py` | `check` lint, `compare --screen` skeleton/palette signals only for single-screen comparable candidates (multi-screen/non-comparable refused; `--ignore-layout` deprecated), `ledger add/check` single appearance ledger |
| `scripts/polish.py` | `shot --screen` single-screen full-size screenshots and V6 polish records (issue → change → same-condition re-check → keep/undo) |
| `scripts/offline.py` | Self-contained offline prototype packaging (inline styles/scripts/fonts/real images, remove external network dependencies) |
| `scripts/ref_board.py` · `ref_card.py` · `appstore_shots.py` | Reference board, reference palette/layout measurement and side-by-side comparison, App Store screenshot contact sheets |
| `scripts/appstore_render.py` | Store screenshot layout render (`assets/appstore/template.html`) |
| `scripts/learn.py` · `capabilities.py` | Experience `add/harvest` and appearance/preference lookup; material/image capability probes |
| `scripts/design_measure.py` · `review_packet.py` · `benchmark_packet.py` | Objective measurement facts only; review handoff packet and anonymous comparison packet |
| `scripts/asset_slot.py` · `series_check.py` · `edit_quality.py` · `icon_check.py` · `asset_manifest.py` | Slot contracts, series drift, edit locality, icon export, manifest registration and verification |
| `scripts/check-contrast.py` · `check-motion.py` · `check-android-layout.py` | Contrast, motion tokens/reduced-motion and Android high-risk layout static checks |
| `scripts/check-deliverables.py` · `check-skill.py` · `sync_runtime.py` | Read-only deliverable/`coverage.json` check, skill structure/reference check, one-way runtime sync |
| `scripts/extract_grid.py` · `contact_sheet.py` · `chroma_key.py` | Image processing (MIT ports; see `THIRD_PARTY_NOTICES.md`) |

**Image credentials**: `ZCODE_CPA_BASE_URL` / `ZCODE_CPA_API_KEY` or local `~/.zcode/v2/provider_config.json`; never distributed, never written to artifacts; adding providers, changing routing or billing requires user authorization.

---

## Scope

**Only scope**: iOS / Android mobile App UI, interaction, prototype and native landing. **Only adjacent carrier**: App Store screenshots / promo images whose subject is real App UI (no full SG0–SG6). **Out of scope**: slide decks/PPT, video/animation, voice/audio/music/SFX, infographics/posters/covers and other static print carriers, production web apps/backends, pure code refactoring, layer-editable PPTX.

---

## Install

```bash
npx skills add tongsailong/designwise
```

Self-check (the skill is more than `SKILL.md`):

```bash
python3 scripts/check-skill.py            # structure + references + version format (exit 0 required)
python3 scripts/check-skill.py --strict   # orphan check (explain known false positives)
```

If only `SKILL.md` arrived, upgrade the skills CLI or fall back to `git clone https://github.com/tongsailong/designwise.git ~/.claude/skills/designwise`.

### Example prompts

```
"Design an AI pomodoro iOS prototype: first give me 2–3 mechanism-different direction candidates to choose from, then build the selected one as a native representative task slice"
"Our finance App home is a mess; first verify the native project and real problems, then build runnable native representative page candidates for me to choose from"
"Polish the selected prototype to handoff quality with per-screen screenshot review and an offline bundle"
"Turn this design into a native Android UI and verify it on my test device"
"Make a set of App Store screenshots using only the real UI and verifiable facts"
"Check contrast, font scaling, empty states and motion on the real device"
```

---

## Supported platforms and dependencies

**Agents**: Claude Code · Codex · Cursor · Trae · OpenClaw · Hermes Agent or any markdown-skill agent. Capability mapping lives in [`references/runtime-adapters.md`](references/runtime-adapters.md) / [`references/zcode-host.md`](references/zcode-host.md).

**Local toolchain** (as needed):

| Dependency | Use |
|---|---|
| Node.js ≥22 + Chrome/Chromium | `scripts/check-ui.mjs` single render/screenshot/click/reach/structure/record channel, no npm dependencies |
| Python 3 | Research, image, asset, lint, sync scripts (`zcode_image.py`, `design_lint.py`, `polish.py`, `offline.py`, `learn.py`, `capabilities.py`, `ref_card.py`, `appstore_render.py`, `asset_manifest.py`, `check-deliverables.py`, `check-skill.py`, etc.); Pillow for image I/O, numpy for some measurement scripts |
| Android SDK / Xcode | Native builds; real-device install only through the host-authorized entry (see [`SECURITY.md`](SECURITY.md)) |

---

## Limitations

- **App UI only.** Not the tool for slides, video, audio, infographics, production web apps or backends.
- **Concept drafts/probes are not UI truth.** Text placeholders, fake controls and unimplementable effects must be corrected to real product and platform rules; record corrections in `prototype-notes.md`.
- **The user direction-selection gate cannot be skipped.** Legal exemptions are explicit user skip this session, iteration after same-project direction selection, or non-design mechanical operations; record verbatim words or basis.
- **Mechanical checks are not design acceptance.** Green scripts only prove nothing broke; design quality needs real-screenshot review and native landing needs three-way real comparison.
- **CSS px does not prove Android 48dp.** Measure dp/sp natively with density and font scaling.
- **Real-device evidence cannot be substituted.** Missing device or toolchain is `PARTIAL` / `BLOCKED`, never reported as pass.
- **Honest degradation when image capability is missing.** Drop a tier to real materials or report missing images; never fake them.

---

## Repository layout

```
designwise/
├── SKILL.md                 # agent entry (behaviour contract, SG0–SG6, GPT triggers, red lines, precedence)
├── README.md / README.en.md # Chinese and English docs
├── SECURITY.md              # security and data-flow statement
├── THIRD_PARTY_NOTICES.md   # upstream and ported-code license texts
├── LICENSE                  # MIT (always shipped with runtime copies)
├── references/              # 50 method and stage references (loaded on demand, never preloaded)
│   ├── app-visual-workflow.md   # SG0–SG6 execution details, templates and gate criteria
│   ├── directions.md            # sole authority for direction selection and user choice (2–3 mechanism-different candidates/single-direction basis)
│   ├── native-craft.md          # native representative task slice, four questions, minimal native evidence, same-condition comparison
│   ├── materials.md             # T0/T1/T2 materials, real image gateway, honest fallback
│   ├── design-styles.md         # full 92-style library with specimens
│   ├── app-paradigms.md · appstore.md · app-prototype.md  # App paradigms, store screenshots, prototype
│   ├── polish-loop.md · critique-guide.md · visual-diagnosis.md  # review and polish
│   ├── evolution.md · experience.md  # appearance ledger and experience system
│   ├── steady-track.md · workflow.md · routing-table.md  # steady track, questions, on-demand routing
│   └── …… (native platform/composition/motion/depth/experience/handoff/implementation/acceptance/identity/collaboration)
├── assets/                  # starter components and material references
│   ├── ios_frame.jsx · android_frame.jsx · showboard.jsx · design_canvas.jsx
│   ├── appstore/template.html · local vendor copies (React/Babel)
│   └── style-specimens/     # overview sheets and section specimens (reference; non-App modules not in production)
├── scripts/                 # real toolchain and dev tests (test_*.py dev assets are not shipped to runtime)
└── demos/                   # App UI capability demos (zh/en)
```

> `test-prompts.json` is a human/in-session acceptance checklist; `scripts/test_*.py` are development contract tests and are not shipped to the runtime copy.

### Maintainers: source repo and runtime copy

This repo is the **sole source**; the skills directory under the agent home is a **generated runtime copy** written one-way by `scripts/sync_runtime.py`. Never edit the copy directly:

```bash
python3 scripts/sync_runtime.py --to ~/.zcode/skills/designwise --check   # 0 = no drift
python3 scripts/sync_runtime.py --to ~/.zcode/skills/designwise --apply   # write missing/different files
```

The sync excludes `.env` / `.env.*`, `assets/personal-asset-index.json`, `.git`, `node_modules`, `design-demos`, `__pycache__` and development assets (root `AGENTS.md`, `scripts/test_*.py`, `.zcode/`). **`LICENSE` is always shipped.** Exclusion is symmetric, so legacy dev assets already present in a runtime copy do not trigger drift and are not pruned; inspect and handle them separately. See [`references/zcode-host.md`](references/zcode-host.md).

---

## Upstream and credits

The design system, methodology texts, style library, specimens and some components/scripts are inherited or ported from:

**[花叔Design · huashu-design](https://github.com/alchaincyf/huashu-design)** — author [@alchaincyf](https://github.com/alchaincyf) (花生 / 花叔), MIT License; this branch inherits upstream **3.5.0** (commit `43dc901889c24750a5661fd8defdd98695c57155`).

- Upstream star trend: <https://star-history.com/#alchaincyf/huashu-design&Date>
- **Inheritance and ports**: full inheritance of upstream design methods (studio roles, fact research, brand and context, style library, reference boards, direction-selection gate, material tiers, polish, lint, evolution). Ported/adapted scripts (`learn.py`, `design_lint.py`, `polish.py`, `appstore_render.py`, `offline.py`, `ref_card.py`, `appstore_shots.py`, `fetch_images.py`, `capabilities.py`, etc.), assets (style specimens, `showboard.jsx`, `appstore/template.html`, vendor copies) and methodology documents record source and MIT license in `THIRD_PARTY_NOTICES.md`, with source notes kept in file headers.
- **Specimens**: `assets/style-specimens/` comes from upstream (same paths, byte-identical), original HTML/CSS interpretations with fictional subjects and numbers; designer/studio/book names are style references only, not copies of their works and not an endorsement.
- **Other ports**: `scripts/extract_grid.py`, `contact_sheet.py`, `chroma_key.py` are ported from huashu-gpt-image (MIT), license in `THIRD_PARTY_NOTICES.md`.

> Upstream author self-description belongs upstream: 花生 is an AI Native Coder, independent developer and AI media creator.

**Differences in this branch** (who did what, not conflated): maintained independently by this repository's maintainer; does not track upstream releases; fully inherits the upstream design system for App UI production and Android native delivery, integrating page-state coverage, real-device four-state dual acceptance, appearance ledger and experience evolution. Content labelled upstream/original author belongs upstream; non-App production modules are outside this branch's production scope.

---

## License

[MIT License](LICENSE). Free to use, modify and distribute including commercially, provided the copyright and permission notice are retained. Runtime copies, releases, mirrors and packages must bundle `LICENSE` unchanged; generated design assets do not automatically inherit MIT. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) for upstream and ported-code notices.
