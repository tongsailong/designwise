<sub>🌐 <b>中文</b> · <a href="README.en.md">English</a></sub>

<div align="center">

# DesignWise

### 面向 AI Agent 的 App UI 设计与原生落地能力

[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Agent](https://img.shields.io/badge/Agent-Agnostic-blueviolet)](https://skills.sh)
[![skills.sh](https://img.shields.io/badge/skills.sh-Compatible-green)](https://skills.sh)

**完整继承 [huashu-design](https://github.com/alchaincyf/huashu-design) 3.5.0 的设计体系，保留并强化 DesignWise 的 App UI 生产与 Android 原生落地闭环。**

把一句 App UI 需求做成可验收的原生产品：产品事实与设计语境 → 设计研究与三方向（六候选、三份完整 HTML 初稿、用户选择）→ 高保真可交互 App 原型与渐进 Native Design Contract → SG3-A 视觉/产品评审 + SG3-B 原生体验/平台可行性评审与打磨 → 冻结原生设计契约与交接 → ZCode 自主 Android 原生实现与 Intent-to-Code 映射 → SG6 七维 Native Craft Acceptance 真机验收、持续迭代与经验回流。**5.0 起 Native-first**：原生 App 是最终设计目标，HTML 只用于探索/视觉表达/交互模拟；同一份 `handoff/native-contract.json`（schema v2，v1 仅显式 legacy 只读）贯穿 SG2–SG6。**5.0 定向重构**解耦 Copilot 正式校验（合法别名/授权 fallback 权威消费，拒绝未授权/伪造/错绑定）、统一证据事实与意图目标绑定、强化动态/真机证据真实性、Intent→工程真实源码与基线交叉核验、竞品真实使用机制学习、GPT 全链路视觉纠偏、痛点/爽点/痒点转译与产品独有表达、校验模块化及任务渐进加载；保留 4.1–4.2 的 Native-first、材料工艺、原生交互、动效触觉与同条件真机验收能力，不新增第二套流程或契约。

> **正式版本**：DesignWise 5.0.0（以 [`SKILL.md`](SKILL.md) frontmatter 的 `version` 为唯一权威）。继承基线：上游 huashu-design **3.5.0**（`43dc901889c24750a5661fd8defdd98695c57155`）；MIT 许可与署名保留见 [`LICENSE`](LICENSE)、[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) 与[上游项目与致谢](#上游项目与致谢)。**本分支独立维护**：不跟随上游发布、不做运行时同步、不依赖其他 skill。

```bash
npx skills add tongsailong/designwise
```

[标准流程](#唯一标准流程) · [设计继承](#设计体系继承) · [原生落地](#app-原生落地闭环) · [工具链](#真实工具链) · [能力范围](#能力范围) · [安装](#安装) · [依赖](#支持平台与依赖) · [上游与致谢](#上游项目与致谢)

</div>

> **TL;DR**
> **是什么** — 一个只服务 App UI 的设计 skill：把 huashu-design 的工作室角色、事实研究、品牌资产协议、风格库与样张、参考板、三方向门、素材分档、打磨环、设计体检、外观账与经验进化，和 DesignWise 的页面-状态覆盖、高保真原型、原生交接、Android 实现与真机验收整合成一条闭环。
> **怎么走** — 唯一流程 SG0–SG6，没有 L1/L2/L3 分层：产品事实与设计语境 → 设计研究与三方向（用户选）→ 高保真 App 原型 → 真实截图评审与打磨 → 设计验收与原生交接 → Android 原生实现 → 真机双验收与持续迭代。
> **不能跳的** — 三方向门（六候选→三份完整初稿+真实截图→每方向一轮打磨→停下等用户选，仅合法豁免）、真实材料与生图来源、真实交互与截图评审、四类等价交接契约、原生落地映射、真机四态证据。
> **不做的** — 幻灯片 / PPT / deck、视频 / 动画成片、配音 / 音频 / SFX、信息图 / 海报 / 封面等静态平面载体、生产级 Web App / 后端、纯代码重构。共享风格库与样张作为参考保留，非 App 生产模块不进入生产范围。

---

## 唯一标准流程

**一条流程，深度按改动范围。** 阶段与证据门固定为 SG0–SG6；入口看产物成熟度（[`SKILL.md`](SKILL.md) §2.1），局部修正复用已有 brief 与方向记录、只复验受影响项，整机 / 新体系 / 重大重设计走完整 0–6。判不清按更宽范围处理，**不因范围小降低真实证据、三方向门、致命项清零与不伪造结论的底线**。

| 阶段 | 做什么 | 证据门 |
|---|---|---|
| **0 产品事实与设计语境** | 核实产品事实与技术/发布状态；设计语境调查、品牌资产五步、Form 五问、页面-状态地图与出处、艺术论证链、素材计划与能力分档、范围冻结 | 事实先于提问且写进 `product-facts.md`；品牌资产取全进 `brand-spec.md`；`P*`/`S*`/`X*` 有稳定 id 与 `file:line` 或 `ASSUMPTION`；目标可判定、原生可行性前置；数量与截图不证明理解 |
| **1 设计研究与三方向** | 真实参照/竞品截图与测量、六候选（最佳设计师×2 / 现实参照×2 / 秒数轮盘×2）→ 挑最强最不同三张 → 三份完整 HTML 初稿与真实截图 → 每方向一轮打磨 → 摆出来停下等用户选 | 三方向门 100% 触发（合法豁免记原话/依据）；方向差异实测与参照对照；用户原话写入 `direction-approved.md`（唯一实施基线）；GPT / ZCode 不代选 |
| **2 高保真 App 原型与覆盖** | 只做已选方向；Form 先于屏幕；4–6 核心屏平铺可交互展示板（`hero`/`flow`/`closeup`）、独立状态机、平台设备框、真实图片素材、真实交互；同步建立渐进式 `handoff/native-contract.json`（schema v2，draft；Intent/observable_pass 后续由证据 targets 绑定） | 真实渲染与控制台 0 error；覆盖矩阵每项有去向；缩放 `1.0/1.3/1.6/2.0`；减少动态；`check-ui.mjs` 点击/可达断言真实状态变化；契约覆盖组件/状态/交互/导航/动效/触感/无障碍/平台适配；渲染成功不算通过 |
| **3 设计评审与打磨** | 当前版本逐屏原图 + 录屏；SG3-A 视觉/产品评审与 SG3-B 原生体验/平台可行性评审独立进行；App 十问、六维、App 三项、原生质感与动效/深度/体验附加检查；每轮只改最伤三处，至少 2 轮；机械体检；外观账 | 致命项清零；重要项已改或有依据；复验覆盖受影响项；SG3-A/B 结论分别写入契约 `reviews`、互不替代；`polish.py shot`、`design_lint.py check`、`check-ui.mjs`、`offline.py`（如需）通过；打分/机械全绿不替代缺陷清单与看图 |
| **4 设计验收与原生交接** | 交规格不是截图：七件套 + baselines；冻结 `native-contract.json` 作为正式交接依据；十类规范域、N/A 需具体理由；四类等价契约；语义 token；允许偏差 vs 缺陷；旧资源清理；动效与体验交接 | 设计验收通过才交接；契约 `status=frozen`、十域完整、SG3-A/B 均 pass、需演示动效有物化基线，缺强制内容阻断交接；四类契约缺一不得进入实现 |
| **5 原生实现** | ZCode 自主决定 Android 架构/控件并落地结构、视觉、动效与触感；Intent-to-Code 映射与偏差；`project_root`/`baseline_ref`/`code_refs[]` 真实源码与基线交叉核验；组件替换 diff、落地映射、首批三方对照（旧版 App ↔ HTML 目标 ↔ 新版真机） | 构建/安装/可启动/关键流程真实证据；dp/sp 不照抄 CSS px；禁止把 HTML 嵌入 App；核心结构/行为 Intent 只改 token/颜色/圆角/字体即报换皮；不靠修改行数/组件数量判断 |
| **6 真机验收与持续迭代** | Native Craft Acceptance 七维（Visual Craft/Native Feel/Interaction Craft/Motion Craft/Component Craft/Accessibility/Device Adaptation）；每条 Intent 记录规格/HTML/原生/真机四轴与 PASS/FAIL/NOT_VERIFIED/NOT_TESTED/BLOCKED/N/A；真机四态矩阵与工程/设计双验收；Polish Loop 归因设计/实现缺陷并复验；产品交付收偏好与经验 | 每项覆盖矩阵只能 PASS/FAIL/NOT TESTED/N/A 且须本轮真实证据；范围内有 NOT TESTED 只能 PARTIAL；工程与设计双达标才 PASS；原生证据绑定最终候选/设备/目标，结构化运行观察/关键帧/触觉观察验证真实变化，HTML/静态截图/空 success 不能替代动态交互与触感；允许真机已验证但结果 FAIL |

### 不可省略的规则

1. **三方向门是硬门。** 任何会产出新视觉设计的任务都按 [`references/directions.md`](references/directions.md) 执行：三套逻辑各出两个候选写成六张方向卡（不画缩略图页）→ 挑最强、彼此最不同、不撞外观账本的三张 → 三份完整 HTML 初稿（`design-demos/dir-1..3.html`）+ 真实截图 + 每方向一轮打磨 → **摆出来就停，等用户选择**，原话写入 `direction-approved.md`。指定风格或品牌也不豁免；唯一豁免仅限用户本次会话明说跳过、同项目已选定方向后的迭代、非设计机械操作，且须记录原话或依据。**有来源的候选借一层，不借一身**：只借机制，配色/字体/形状从本次题材重新生长。
2. **用户选方向，ZCode 做设计判断与工程决策，GPT 只给建议。** GPT 认知经正式 Copilot 咨询在需求认知、现场证据修正、方向咨询、Prompt 共创、真实像素诊断、原型/原生偏差与真机体验诊断及迭代等节点按需触发（全链路视觉纠偏见 `references/gpt-cognition-loop.md` §3.8）；合法别名与授权 fallback 由 Copilot 正式校验权威接受并透明披露；方向咨询只作建议，不投票、不代选、不审批。ZCode 做方向记录、差异实测、逐方向合格性与工程执行，逐条记录 `ADOPTED/MODIFIED/REJECTED` 到 `design-cognition.json`（`scripts/cognition_record.py verify` 校验）。可选只读复核是补充证据，不是审批节点。
3. **方向差异要实测。** `design_lint.py compare`（App 可 `--ignore-layout` / `--brand`）量色板与骨架，`ref_card.py compare` 做参照并排对照；`same-skeleton`/`reskin` 是待复核信号，确认结构同构才换骨架重做。**不得用「看起来不一样」替代实测**，也不得靠堆概念图凑数。
4. **素材诚实且分级。** 按 [`references/materials.md`](references/materials.md)：T1 真实图片网关 `scripts/zcode_image.py`（默认 `gpt-image-2.6-sunburst` high/high，`--health` 零成本、首次正式生成前 Prompt 共创、失败不静默降级）→ T0 开放许可真图 `fetch_images.py` / 程序化材质 / 数据即图像 / 字即图 → T2 宿主可选且已授权扩展。内容必需的图先取齐再设计，不得用 emoji、手画 SVG、灰块或文字描述冒充。方向初稿/探针图不是 UI 真相与正式素材。
5. **HTML 原型必须真实。** 默认单页 inline React（本地 vendor，`file://` 可双击开），4–6 个核心屏平铺展示板、每屏独立状态机、真实可点击；iOS 用 `assets/ios_frame.jsx`，Android 用 `assets/android_frame.jsx`，禁止手写 Dynamic Island / 状态栏。页面/弹层/全局状态要么可达，要么在 `coverage.json` 标 `deferred-native` + 理由 + 原生验证义务；`1.0/1.3/1.6/2.0` 缩放矩阵中高风险结构必须在最大档渲染。**HTML 是原型也是设计目标，不是配色参考，但不得嵌入 App。**
6. **机械通过不等于设计通过。** 阶段 3 基于当前版本真实截图与录屏按六维 + App 三项附加检查 + 原生质感与动效附加检查评审；客观缺陷与主观偏好分开，致命/重要/打磨分级，致命项清零；打磨一轮只改最伤三处，顺序构图与主角 → 层级与节奏 → 关系与语言 → 工艺细节，至少 2 轮，认真逐屏看不出值得改的三处才停。
7. **交接是规格，原生契约是唯一设计真源。** 七件套 + baselines 与四类等价契约；冻结 `handoff/native-contract.json`（v2）为 SG4 正式交接依据（缺失、未冻结、无理由 N/A、SG3-B 未过即阻断）；证据 `targets[]` 绑定 Intent 冻结的 `observable_pass` 并覆盖全部，结构化运行/关键帧/触觉事实拒绝空 success、目标错配、矛盾与静态冒充；SG5/SG6 的 `implementation.project_root`/`baseline_ref`/`code_refs[]` 经真实源码与 git 基线交叉核验（皮肤换皮/声明不符/无现场 fail closed）。
8. **验收双轨且真实。** 工程验收与设计验收分别给结论，两项都达标才 PASS；SG6 另按 Native Craft 七维与并行状态轴记录原生义务，所有原生证据绑定最终候选与页面/状态/目标；每项覆盖矩阵须本轮真实证据、只能四态；同一证据合法复用需时间/关键帧/断言定位；不得用代码修改量、视觉变化百分比、页面数或测试数替代设计成功。
9. **按平台语法设计，不把网页做小。** 屏幕原型、首眼对象与主动作先定，再谈视觉；列表优先于卡片墙、一屏一个主角与一个主动作、无重复入口、等权块 ≤3、空态不是落地页；Material / HIG 是底线不是照搬。
10. **动效与状态是设计对象。** 触发、起止、时长、缓动、中断、重复与减少动态降级写清；统一 motion token；加载/空/错误/离线/权限/锁定/完成/转场都必须被设计。
11. **竞品学习真实使用，视觉纠偏看真实证据。** 参考研究不止看颜色/圆角/卡片：按 `references/design-research.md` §2.2 拆任务路径、首屏、构图密度、字体数字单位图标、组件记忆点、导航反馈、动效与空错/情绪动机，区分观察/推断/未知并回答值得学/为何有效/是否适合/如何原创转译/如何验证；GPT 参与原型、原生偏差与真机诊断时给证据化问题、UX 影响、根因与不确定性、最高优先级修复、可观察修复信号与后续验证，不设固定多轮。
12. **产品洞察落到设计，不套通用模板。** 痛点/爽点/痒点转译到真实层级/构图/组件/交互反馈/状态变化/验收判据（`references/product-understanding.md` §3.1/§4.1）；提炼产品独有表达与核心交互记忆点，计步器只作方法示例，不把任何产品的样式/组件/业务硬编码为通用模板；卡片/圆角/渐变/玻璃不是默认答案。

**局部迭代**（文案、间距、单组件状态、Bug、适配、替换已登记素材）复用 brief 与方向记录，从阶段 3 或 5 继续，不重走三方向；**实质变化**（换视觉母题/信息架构/导航、跨多页面体系、品牌探索、新核心流程）按新任务重走 0–6。

---

## 设计体系继承

DesignWise 4.1 **完整继承 huashu-design 3.5.0 的设计体系**，不是只复制一份 `SKILL.md`：

- **工作室角色与专业原则**：艺术总监 / 品牌研究员 / 视觉设计 / 动效 / 前端 / 文案的协同视角，事实先于假设，专业设计判断与诚实边界。
- **设计研究与素材**：产品事实核实、设计语境调查、品牌资产五步协议、T0/T1/T2 素材分档、真实参考与风格样张。
- **风格库与视觉探索**：完整 92 风格 `references/design-styles.md`、`assets/style-specimens/` 样张与总览图、`assets/showboard.jsx` 展示板、`app-paradigms.md` 8 类 App 范式与 45 个 App Store Awards 参照。
- **三方向门与选择**：六候选 → 六张方向卡 → 挑三张 → 三份完整 HTML 初稿 + 真实截图 + 每方向一轮打磨 → 摆出来停下等用户选 → `direction-approved.md`；失败处理、非法混合、借一层规则见 `references/directions.md`。
- **参考研究工具**：`ref_board.py`（参考板）、`appstore_shots.py`（商店截图接触表）、`ref_card.py measure/compare`（测量与并排对照）、`design-research.md`（六行拆解与对照表）。
- **质量与打磨**：`critique-guide.md` 六维与构成十条关系、`polish-loop.md` App 十问与打磨环、`design_lint.py` 设计体检与外观对比、`design_measure.py` 事实测量、`offline.py` 离线自包含、`appstore.md` + `appstore_render.py` 商店截图。
- **进化系统**：唯一外观账 `design_lint.py ledger`（`~/.designwise/ledger.jsonl`，`DESIGNWISE_HOME` 可覆盖）；唯一偏好/经验系统 `learn.py add/harvest`（`~/.designwise/experience.md` 与随 skill 分发的 `references/experience.md`）。`check-visual-identity.py` 只给事实、不另建账本。

共享风格库与样张可供参考，但 **非 App 生产模块**（幻灯片 / PPT、视频动画、网页、信息图、小红书、小程序、PPTX 导出）不进入生产范围。

---

## App 原生落地闭环

保留并强化 DesignWise 原本的 App 生产与 Android 落地能力，与继承的 Huashu 设计体系在同一条流程内衔接：

- **Form 先于屏幕**：主屏形态 / 签名处 / 数据的形状 / 颜色回答什么 / 嗓音五问，先定结构骨架再画屏；App 范式选型见 `references/app-paradigms.md`。
- **高保真可交互原型**：默认 4–6 个核心屏平铺可交互展示板，每屏独立状态机；关键流程真实点击、弹层开合、返回可达；`check-ui.mjs` 是唯一渲染/截图/点击/可达/体检通道（Node + 本机 Chrome/CDP，**不依赖 Python Playwright**，无 npm 依赖）。
- **真实素材与清单**：`asset-manifest.json` 记录 id、路径、sha256、类型、来源/provenance、变体、消费者、许可与状态；槽位合同 `asset_slot.py`、系列锁 `series_check.py`、编辑局部性 `edit_quality.py`、图标 `icon_check.py`。
- **设计交接**：`handoff/` 七件套（README、structure、design-tokens、states-interactions、copy-data、assets、adaptation-a11y）+ baselines + motion；四类等价契约（组件等价与禁用替代、绘制层级与命中优先级、滚动与可达、业务规则出处）。
- **Android 原生实现**：按真实技术栈把 HTML 设计意图翻译为原生结构、组件、token、素材、状态、交互与动效；保留业务规则与 traceability；组件替换 diff + 落地映射 + 三方对照；遵守触控 ≥48dp（iOS ≥44pt）、dp/sp、安全区、字体缩放、深色与减少动态。
- **真机验证与持续迭代**：构建/安装/启动、真实截图/录屏、视觉/布局/交互/状态/业务规则核对、旧版 ↔ HTML ↔ 新版对照；缺陷按设计/实现/交接/设备根因分流修复并回流，不另起平行流程；装包只走宿主授权入口（MI 6 走固定 `adb-auto-install.sh`，禁裸 `adb install`）。
- **商店截图相邻载体**：App UI 衍生的 App Store 截图 / 宣传图（1320×2868 等真实规格，只放真实 UI 与可查证信息，`assets/appstore/template.html` + `appstore_render.py` + `appstore_shots.py`）；不放预览视频，不走完整 SG0–SG6。

---

## 真实工具链

不依赖 Python Playwright，不用 mock 冒充真实能力。关键入口：

| 工具 | 作用 |
|---|---|
| `scripts/check-ui.mjs` | Node + 本机 Chrome/CDP 单通道：`--shot` 截图、`--click/--expect` 交互断言、`--reach` 滚动可达、`--structure` 结构事实、`--record` 连续帧、体检与商店图截图 |
| `scripts/zcode_image.py` | 真实图片网关：`--health`、`--prompt-out`/`--meta-out`、`--ref`/`--ref-intent`、`--markup`、尺寸/格式/透明；失败不静默降级 |
| `scripts/fetch_images.py` | T0 开放许可真图获取（带作者与许可） |
| `scripts/design_lint.py` | `check` 模板装饰/对比度等体检、`compare` 多版本差异、`ledger add/check` 唯一外观账本 |
| `scripts/polish.py` | `shot` 逐屏原尺寸截图与 polish 记录 |
| `scripts/offline.py` | 原型离线自包含打包（内联样式/脚本/字体/真实图片，去掉外网依赖） |
| `scripts/ref_board.py` · `ref_card.py` · `appstore_shots.py` | 参考板、参照色板/版面测量与并排对照、App Store 截图接触表 |
| `scripts/appstore_render.py` | 商店截图版式渲染（`assets/appstore/template.html`） |
| `scripts/learn.py` · `capabilities.py` | 经验 `add/harvest` 与外观偏好查询；素材/生图能力分档探测 |
| `scripts/design_measure.py` · `review_packet.py` · `benchmark_packet.py` | 客观测量事实（只给事实，不裁决）；评审交接包与匿名对照包 |
| `scripts/asset_slot.py` · `series_check.py` · `edit_quality.py` · `icon_check.py` · `asset_manifest.py` | 槽位合同、系列漂移、编辑局部性、图标导出、素材清单登记与校验 |
| `scripts/check-contrast.py` · `check-motion.py` · `check-android-layout.py` | 对比度、动效 token/减少动态、Android 高风险布局静态检查 |
| `scripts/check-deliverables.py` · `check-skill.py` · `sync_runtime.py` | 产物与 `coverage.json` 只读自检、skill 结构/引用自检、运行时单向同步 |
| `scripts/extract_grid.py` · `contact_sheet.py` · `chroma_key.py` | 图片处理（MIT 移植，来源与许可见 `THIRD_PARTY_NOTICES.md`） |

**生图凭据**：`ZCODE_CPA_BASE_URL` / `ZCODE_CPA_API_KEY`，或本机 `~/.zcode/v2/provider_config.json`；不随仓库分发，不写入产物，新增 Provider/改路由/充值需用户授权。

---

## 能力范围

| 能力 | 交付物 |
|---|---|
| 产品事实与设计语境 | `product-facts.md`、`design-brief.md`（页面-状态地图与出处、目标→问题映射、约束、假设）、`brand-spec.md`（涉品牌）、`coverage.json` 初版、`design-cognition.json` |
| 设计研究与三方向 | `directions.md`（研究、六候选方向卡、挑三与理由、三份初稿、差异实测、用户选择）、`design-demos/dir-1..3.html` + 真实截图、`polish-log.md`、`direction-approved.md` |
| 高保真 App 原型 | `prototype/index.html`（单页 inline React、4–6 核心屏展示板、独立状态机、可点击）、每屏截图、`prototype-notes.md`、`coverage.json`、`asset-manifest.json` |
| 设计评审打磨 | 逐屏真实截图与录屏、缺陷清单与严重度、前后对照、两轮以上打磨记录、`design_lint.py`/`check-ui.mjs`/`offline.py` 证据 |
| 素材与视觉体系 | `assets/`、视觉资产计划、艺术方向卡、`asset-manifest.json`、T0/T1/T2 来源与许可、槽位/系列锁/编辑质量 |
| 原生构图与质感 | 七类屏幕原型、首眼对象与主动作、视觉配重、11 项结构替代、模板味 12 项、跨页一致性；平台语法、动效 token、减少动态、完整体验状态 |
| 设计交接 | `handoff/` 七件套 + baselines + motion；四类等价契约；token/动效映射；旧资源清理 |
| 原生实现与真机验收 | 原生工程改动、构建/安装/启动日志、落地映射、三方对照、真机四态矩阵与工程/设计双结论 `verification-report.md` |
| 商店截图 | App Store 1320×2868 等静态截图（真实 UI/证据，概念稿标注）、`appstore_render.py` 渲染产物 |
| 进化系统 | 外观账本 `~/.designwise/ledger.jsonl`、偏好/经验 `learn.py add/harvest` |

**唯一范围**：iOS / Android 移动应用的界面、交互、原型与原生落地。**唯一相邻载体**：以真实 App 界面为主体的 App Store 截图 / 分发宣传图（不走完整 SG0–SG6）。**不在范围内**：幻灯片 / PPT / deck、视频 / 动画成片 / 宣传片、配音 / 音频 / 音乐 / SFX、信息图 / 海报 / 封面等静态平面载体、生产级 Web App 与后端系统、纯代码重构、图层级可编辑 PPTX。

---

## 安装

```bash
npx skills add tongsailong/designwise
```

装完先自检（skill 不只有 `SKILL.md` 一个文件）：

```bash
python3 scripts/check-skill.py            # 结构 + 引用 + 版本格式（exit 0 才算过）
python3 scripts/check-skill.py --strict   # 额外检查孤儿文件（已知误报需逐条解释）
```

若安装目录只有 `SKILL.md`，升级 skills CLI 或 `git clone https://github.com/tongsailong/designwise.git ~/.claude/skills/designwise` 兜底。

### 使用示例

```
「做个 AI 番茄钟 iOS 原型，先出三个方向给我选，再把选中的做成 4 个可点击核心屏」
「我们的记账 App 首页太乱，帮我重新设计并给出完整三方向初稿」
「按选定方向把原型打磨到能交付，做逐屏截图评审和离线包」
「把这个设计做成 Android 原生界面，装到我的测试机上验一遍」
「给我这版做一组 App Store 截图，只要真实界面和可查证信息」
「真机看一下这版的对比度、字号缩放、空态和动效」
```

---

## 支持平台与依赖

**Agent 支持**：Claude Code · Codex · Cursor · Trae · OpenClaw · Hermes Agent，或任何支持 markdown-based skill 的 agent。能力与载体解耦，宿主映射见 [`references/runtime-adapters.md`](references/runtime-adapters.md) / [`references/zcode-host.md`](references/zcode-host.md)。

**本地工具链**（按需）：

| 依赖 | 用途 |
|---|---|
| Node.js ≥22 + Chrome/Chromium | `scripts/check-ui.mjs` 单通道渲染/截图/点击/可达/结构/录制，无 npm 依赖 |
| Python 3 | 设计研究与生图/素材/体检/同步脚本（`zcode_image.py`、`design_lint.py`、`polish.py`、`offline.py`、`learn.py`、`capabilities.py`、`ref_card.py`、`appstore_render.py`、`asset_manifest.py`、`check-deliverables.py`、`check-skill.py` 等）；Pillow 用于图片读写，部分测量脚本另需 numpy |
| Android SDK / Xcode | 原生构建；真机装包只走宿主授权安装入口（见 [`SECURITY.md`](SECURITY.md)） |

---

## 项目限制

- **只做 App UI**。幻灯片、视频、音频、信息图、生产级 Web App / 后端不是合适工具。
- **方向初稿/探针图不是 UI 真相**。初稿中的文字示意、伪控件、不可实现效果必须按真实产品与平台规范修正，修正点写进 `prototype-notes.md`。
- **三方向门不可跳过**。除非用户本次明说跳过、同项目已选定方向后的迭代或机械操作；任何豁免都须记录原话或依据。
- **机械校验不是设计验收**。脚本全绿只证明没坏；设计质量要看真实截图评审，落地要看三方真实对照。
- **HTML 的 CSS px 不能直接证明 Android 48dp**。dp/sp 必须在原生侧按密度与字体缩放实测。
- **真机证据不可替代**。设备不在线或缺工具链时标 `PARTIAL` / `BLOCKED`，不写成通过。
- **生图能力不足时诚实降级**。降档取真实素材或报告缺图，不用假图/占位冒充。

---

## 仓库结构

```
designwise/
├── SKILL.md                 # agent 执行入口（行为契约、SG0–SG6、GPT 触发、红线与优先级）
├── README.md / README.en.md # 中英文说明
├── SECURITY.md              # 安全与数据流声明
├── THIRD_PARTY_NOTICES.md   # 上游与移植代码许可全文
├── LICENSE                  # MIT（始终随运行时副本分发）
├── references/              # 49 份方法与阶段细则（按需加载，不默认全读）
│   ├── app-visual-workflow.md   # SG0–SG6 执行细则、模板与核对口径
│   ├── directions.md            # 三方向门唯一方法权威（六候选/方向卡/三份初稿/用户选择/失败处理）
│   ├── materials.md             # 素材 T0/T1/T2、真实图片网关与诚实降级
│   ├── design-styles.md         # 完整 92 风格库（含样张索引）
│   ├── app-paradigms.md         # 8 类 App 范式与 App Store Awards 参照
│   ├── appstore.md              # App Store 截图规格、硬规则与模板
│   ├── app-prototype.md         # Form 五问、展示板、设备框、状态与覆盖
│   ├── polish-loop.md · critique-guide.md · visual-diagnosis.md  # 评审与打磨
│   ├── evolution.md · experience.md  # 外观账本与经验系统
│   ├── steady-track.md · workflow.md · routing-table.md  # 稳定流程、提问与按需路由
│   └── ……（原生平台、构图、动效、深度、体验、交接、实现、验收、身份、协作等）
├── assets/                  # 起手组件与素材参考
│   ├── ios_frame.jsx · android_frame.jsx · showboard.jsx · design_canvas.jsx
│   ├── appstore/template.html · vendors（React/Babel 本地副本）
│   └── style-specimens/     # 风格总览与分区样张（参考；非 App 生产模块不进入生产范围）
├── scripts/                 # 真实工具链与开发测试（test_*.py 开发资产不随副本分发）
└── demos/                   # App UI 能力演示（中英双版）
```

> `test-prompts.json` 是人工/会话内逐条执行的**验收提示集**；`scripts/test_*.py` 是开发契约测试，不随运行时副本分发。

### 维护者：源码仓库与运行时副本

本仓库是**唯一源码**；agent 的 skills 目录是**运行时副本**，只由 `scripts/sync_runtime.py` 单向写入，不手改副本：

```bash
python3 scripts/sync_runtime.py --to ~/.zcode/skills/designwise --check   # 0 = 无漂移
python3 scripts/sync_runtime.py --to ~/.zcode/skills/designwise --apply   # 写入缺失/不同文件
```

脚本排除 `.env` / `.env.*`、`assets/personal-asset-index.json`、`.git`、`node_modules`、`design-demos`、`__pycache__` 及开发资产（根目录 `AGENTS.md`、`scripts/test_*.py`、`.zcode/`）。**`LICENSE` 始终随副本分发**。排除对源与副本两侧同时生效，因此排除生效前已存在的旧开发资产不会触发漂移或自动删除，需单独核实处理。详见 [`references/zcode-host.md`](references/zcode-host.md)。

---

## 上游项目与致谢

本项目的设计体系、方法论文本、风格库、样张与部分组件/脚本移植自上游：

**[花叔Design · huashu-design](https://github.com/alchaincyf/huashu-design)** — 作者 [@alchaincyf](https://github.com/alchaincyf)（花生 / 花叔），MIT License；本分支继承基线为上游 **3.5.0**（commit `43dc901889c24750a5661fd8defdd98695c57155`）。

- 上游 Star 趋势：<https://star-history.com/#alchaincyf/huashu-design&Date>
- **继承与移植**：完整继承上游设计方法（工作室角色、事实研究、品牌与语境、风格库、参考板、三方向门、素材分档、打磨、体检、进化等）；移植/改编的脚本（`learn.py`、`design_lint.py`、`polish.py`、`appstore_render.py`、`offline.py`、`ref_card.py`、`appstore_shots.py`、`fetch_images.py`、`capabilities.py` 等）、资产（风格样张、`showboard.jsx`、`appstore/template.html`、vendors 等）与方法论文档均在 `THIRD_PARTY_NOTICES.md` 记录来源与 MIT 许可，文件头保留来源说明。
- **样张说明**：`assets/style-specimens/` 来自上游（与其同路径字节一致），是原创 HTML/CSS 演绎（题材与数字虚构）；风格名中的设计师/工作室与书名只作**风格参照**，不是其作品复制，也不代表作者授权或背书。
- **另移植**：`scripts/extract_grid.py`、`contact_sheet.py`、`chroma_key.py` 移植自 huashu-gpt-image（MIT），许可见 `THIRD_PARTY_NOTICES.md`。

> 上游作者的自我介绍归上游：花生是 AI Native Coder、独立开发者、AI 自媒体博主。

**本分支的差异**（谁做了什么，不混淆）：本分支由本仓库维护者**独立维护**，不跟随上游发布，在完整继承上游设计体系的同时只面向 App UI 生产与 Android 原生落地闭环，并整合页面-状态覆盖、真机四态双验收、外观账与经验进化。README 中标注「上游 / 原作者」的内容，其版权与贡献归上游作者；非 App 生产模块不在本分支生产范围。

---

## License

[MIT License](LICENSE)。可自由使用、修改、分发（含商业用途），保留版权与许可声明即可。运行时副本、Releases、镜像与打包产物都必须随附 `LICENSE`，不得删除、替换或删减；生成的设计素材不自动继承 MIT。移植代码与上游资产的来源、版权与许可全文见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。
