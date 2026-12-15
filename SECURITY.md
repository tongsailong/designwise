# Security & Data-Flow Statement

This document declares every network destination, credential touchpoint, subprocess and deletion this skill can perform, so that users and automated reviewers can verify the claims against the code.

**TL;DR — the design pipeline is local-first.** Product understanding, design research, the three-direction HTML drafts, information architecture, HTML/React prototyping, screenshot verification, mechanical checks, asset processing and the manifest live on your machine. Network access exists only in explicit, user-initiated paths:

| Path | Leaves your machine when |
|---|---|
| `scripts/zcode_image.py` — real image generation | you (or the agent, inside an agreed task) generate direction probes, main visuals or formal asset images |
| `scripts/fetch_images.py` — real reference photographs | the task needs real content images from Wikimedia Commons |
| `scripts/appstore_shots.py` — App Store reference board | you ask for real App Store reference screenshots |
| `scripts/ref_board.py` / `scripts/check-ui.mjs` — headless Chrome | you pass reference URLs or a page that itself loads remote assets |
| `scripts/offline.py` — self-contained HTML packaging | you ask to inline remote assets/fonts into a single offline file |
| Brand asset protocol — brand official sites | the design is brand-specific and no local brand asset exists |
| Formal Copilot cognition/review consult (host `copilot` skill) | a task authorises a formal GPT consult and its own rules allow the material to leave the machine |

There is **no telemetry**, no analytics, no author-controlled server, and no background call of any kind. Nothing in this repo sends data anywhere on its own.

---

## 1. Network destinations

| Host | Where | What is sent | When |
|---|---|---|---|
| **Image endpoint** — configured `baseUrl` (default the local CPA proxy `http://127.0.0.1:8317`, OpenAI-compatible `/v1/images/generations` and `/v1/images/edits`) | `scripts/zcode_image.py` | Your prompt, model/profile, complexity/quality, size/format/background parameters, and any `--ref` reference images (base64) | Only when the script is invoked; `--health` performs a zero-cost reachability check |
| `commons.wikimedia.org` and `upload.wikimedia.org` | `scripts/fetch_images.py` | Keyword search queries and HTTPS GET requests for public-domain / CC images; optional proxy resolved from `DESIGNWISE_IMAGE_PROXY` or the user-local `~/.config/designwise/runtime.json` (`image_proxy`) routes **only** these two hosts through a local proxy (never exported to the environment, no DIRECT fallback; redirects to any other host are rejected; invalid local config fails explicitly) | Only when you ask for real content images |
| `itunes.apple.com` (iTunes Search / Lookup public API) | `scripts/appstore_shots.py` | App name or App Store id lookup and GET requests for publicly listed screenshots | Only when you ask for an App Store reference board |
| Reference URLs you supply | `scripts/ref_board.py` → `scripts/check-ui.mjs` (headless Chrome) | A normal page load of the URL you passed | Only when you ask for a reference board |
| External URLs referenced by a design HTML (`fonts.googleapis.com`, CDN scripts/fonts/images, and the local assets it links) | `scripts/offline.py` (Node/Chrome or Python fetch) | GET requests for the resources the page references, to inline them into an offline single file | Only when you explicitly run offline packaging |
| `fonts.googleapis.com`, `unpkg.com` and similar CDNs | Static `<link>` / `<script>` tags inside a generated prototype HTML | Standard browser font/library fetches when **you** open the file | Browser-side only; offline rendering degrades gracefully, or use `offline.py` |
| Brand official sites, `simpleicons.org`, Google favicon service | `references/brand-asset-protocol.md` (instructions, no script) | Plain GET requests for publicly served logos/brand assets | Only for a brand-specific design |
| Copilot bridge / configured GPT model endpoint (through the host `copilot` skill, not this repo's scripts) | Formal cognition or independent review consult invoked under the task's own authorisation | Only the task material needed for the consult, minimised per the `copilot` skill and global disclosure rules | Only when the task triggers a formal consult and authorisation covers the channel, data and purpose |

That is the entire list. Verify with:

```bash
grep -rn "urlopen\|requests\.\|fetch(" --include="*.py" --include="*.mjs" --include="*.js" scripts/
```

Every hit must map to a row above. The "formal Copilot consult" row is invoked through the host's `copilot` skill and its audit records; DesignWise ships no bridge script and reads none of its credentials.

---

## 2. API keys and credentials

- **No key is hardcoded.** The repo ships only `.env.example` placeholders; `.env` is gitignored and excluded from runtime sync.
- `scripts/zcode_image.py` reads the endpoint and key at call time from `ZCODE_CPA_BASE_URL` / `ZCODE_CPA_API_KEY`, or from ZCode's provider config (`~/.zcode/v2/provider_config.json`, overridable with `ZCODE_PROVIDER_CONFIG`). It never prints, copies or persists the key.
- `scripts/capabilities.py` only reports whether a key/environment variable **exists**; it never prints values.
- Design outputs never embed credentials: keys are not written into HTML, images, manifests or reports. `asset-manifest.json` records model, profile, complexity/quality, size/format, prompt reference and usage, never auth material. `scripts/asset_manifest.py verify` rejects credential-like fields and format/provenance mismatches.
- Copilot's own credentials and audit configuration belong to the **`copilot` skill**, not to this repo. DesignWise only calls its documented CLI surface and never reads its config.
- Adding a provider, purchasing credit, or changing billing is **outside** this skill's authority; it is a user/account decision.

---

## 3. Image generation and materials boundaries

`scripts/zcode_image.py` is the only generation path. The tier and gate rules live in `SKILL.md` and `references/materials.md`; three security/honesty rules apply here:

- **Scope and cost.** Generation is a normal model capability inside an agreed design task — direction probes, main visuals and formal assets according to the task's materials tier (T0 real material / T1 real generation / T2 real screenshot or evidence). Directions are decided by complete HTML drafts plus real screenshots, not by generated concept images. Reuse before regeneration, no unconditional retry batches, and `--ref` for local edits. A genuinely larger scope is handled as a normal task-scope change with the user.
- **Honesty.** If generation is unavailable, report the limit, declare the degraded tier honestly and pause that step; you may hand over complete prompts so the user can generate externally and return real files. Never substitute HTML/CSS/SVG drawings or placeholders and present them as generated images, and never silently downgrade a failed generation into a fake success.
- **Not relaxed.** Using generation does not permit changing credentials, model routing or account configuration, opening new paid services, widening file/system/network permissions, or bypassing any other authorisation rule (commit, push, release and production changes keep their own gates).

---

## 4. Design decisions stay local; GPT only advises

**The user selects the direction; the ZCode agent owns design judgment and implementation; GPT cognition is advice, not approval or direction choice.**

- Direction selection belongs to the user after the three-direction gate (`direction-approved.md` records the presented versions, screenshots and the user's own words), except for the explicit exemptions in `SKILL.md` SG1. Design review, polish, handoff and native checks are done by the agent on the local machine from real files and real renderings.
- Formal GPT cognition/review consult is an **external model call** made only through the host `copilot` skill when the task requires or the user explicitly asks for it, and only within the task's authorisation and the global data-disclosure boundary. No brief, image or decision is sent for direction approval; GPT advice is labelled `ADOPTED` / `MODIFIED` / `REJECTED` by ZCode with reasons, and never counts as approval or as a substitute for the user's choice.
- The retired `call_gpt.py --mode CONSULT` / `bridge_evidence.py --image` path is **not part of the current code and must not be invoked**; the retired `zcode_vision.py` external-review entry has also been removed. If any document or script reintroduces either path, treat that as a defect.
- `direction-approved.md` is the user's recorded SG1 direction choice, not an external approval and not SG4/SG6 acceptance.

---

## 5. Subprocesses

All subprocess calls invoke local tools only: Chrome/Chromium (via `scripts/check-ui.mjs`, `scripts/ref_board.py`, `scripts/polish.py`, `scripts/offline.py`, `scripts/appstore_render.py`, `scripts/appstore_shots.py`), `node`, `git` (used read-only by `check-skill.py` and the version self-check), `python3`, `ffmpeg` where available, and — for native verification — the host-authorised Android installer described below. No curl-pipe-sh patterns, no shell-to-network combinations.

`scripts/check-ui.mjs` is the single browser channel. It launches local Chrome/Chromium in headless mode against the URL you pass (normally `file://` or loopback) and talks to it over a loopback CDP port. The script itself makes no outbound requests; the browser loads the page as it normally would. It writes only to a temporary profile directory it creates and removes.

---

## 6. On-device installation

Native verification installs a build onto a **real device**. This repo ships no installer and does not call `adb install` directly. Installation goes **only** through the host-authorised entry point:

```
~/.zcode/skills/app-testing/runtime/mi6-verify/adb-auto-install.sh
```

- The script aborts when more than one device is connected, and the workflow records device model, system/API level, density and build hash alongside the evidence.
- Evidence capture (`adb shell`, `uiautomator dump`, `screencap`, `logcat`) stays on the local USB connection. Raw `adb install` is prohibited by project rule.
- If the device is offline or the toolchain is missing, the result is `PARTIAL` / `BLOCKED` — never "passed".

---

## 7. File deletion

Recursive deletion is limited to scratch directories the scripts create themselves with unique timestamp/PID names, plus Python `tempfile` directories. No script deletes user data or anything outside its own scratch space.

The single exception is the explicit maintenance flag `python3 scripts/sync_runtime.py --apply --prune`: it removes files in the **target runtime copy** that do not exist in the source. It is never on by default, excludes `.env` / `.env.*`, `assets/personal-asset-index.json` and other generated files, refuses when source and target are the same or ancestor/descendant, and never deletes anything in the source repository.

---

## 8. Dependencies

The runtime has **no npm dependencies**: `scripts/check-ui.mjs` uses Node.js built-ins (≥22) plus a locally installed Chrome/Chromium over CDP, and `package.json` declares an empty dependency set. Python code uses the standard library plus `Pillow` (via pip/uv) for image I/O; `extract_grid.py` and `design_measure.py` additionally import `numpy` and fail closed with an install hint when it is missing. No binary downloads from arbitrary URLs and no post-install scripts that fetch code at runtime. If a local checkout installs anything, `node_modules/` stays gitignored and excluded from runtime sync. Vendored browser libraries under `assets/vendor/` are static local copies with their upstream license headers (see `THIRD_PARTY_NOTICES.md`).

---

## 9. Hooks

This skill installs **no** hooks and writes nothing to any host configuration. The old render-time gate hook was retired with the video/PPT export chain; the direction gate lives in the flow as SG1 evidence (`direction-approved.md`), enforced by instruction and by `check-deliverables.py` checks rather than by a process hook.

Whatever hooks exist in your host configuration are yours and are outside this skill's scope.

---

## 10. Reporting

Found something that contradicts this document? Please open an issue — a mismatch between this file and the code is treated as a bug.
