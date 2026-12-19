<sub>🌐 <b>中文</b> · <a href="README.en.md">English</a></sub>

<div align="center">

# DesignWise

### 面向 AI Agent 的 GPT Image 视觉创作与原生 App 落地能力

[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Agent](https://img.shields.io/badge/Agent-Agnostic-blueviolet)](https://skills.sh)
[![skills.sh](https://img.shields.io/badge/skills.sh-Compatible-green)](https://skills.sh)

**完整继承 [huashu-design](https://github.com/alchaincyf/huashu-design) 3.5.0 的设计体系，聚焦 DesignWise 的 App UI 生产与 Android 原生落地闭环。**

把一句 App UI 需求做成可验收的原生产品：产品事实与设计语境 → **产品与竞品研究**（定位/用户/价值/痛点爽点痒点/商业约束/场景 + 真实 App 视觉语言/构图/排印/层级/交互/动效/细节）→ **设计理念与艺术指导**（与 GPT 推导设计哲学/视觉隐喻/情绪价值/母题/品牌辨识度/交互语言 + 产品依据）→ **GPT Image 主导视觉创作与用户方向选择**（创意探索/方向深化/精确制作；按需 1..N 个真实生成高保真 App UI 设计稿，取消必须先用代码/HTML 制作候选的限制；展示真实作品/理念/取舍并停等用户选择；交互差异按需补可交互原型）→ 方向深化、跨页视觉体系与视觉还原基线 → **原生代表任务切片优先**（SG5）与同条件两视角评审、GPT 视觉诊断纠偏、体验成立后冻结最小充分契约 → ZCode 自主原生扩展实现与 Intent-to-Code 映射 → 真机七维 Native Craft Acceptance 验收、持续迭代与经验回流。**V7 保留 V6 Native-first 优势**：方向选定后优先实现原生代表页面，体验成立后才扩全应用；HTML 仅按需作原型/表达，不进入原生路线必需产物/依赖/通过条件。**V7 精确区分证据**：GPT 设计咨询、真实 GPT Image 生成（meta/prompt/sha256）、GPT 视觉诊断、原生实现/真机证据互不冒充；生图失败如实记录，不能用代码绘制或咨询记录冒充视觉创作完成；局部修改/既有设计还原按需执行，不强制完整流程或重新生图。

> **正式版本**：DesignWise 7.1.0（以 [`SKILL.md`](SKILL.md) frontmatter 的 `version` 为唯一权威）。继承基线：上游 huashu-design **3.5.0**（`43dc901889c24750a5661fd8defdd98695c57155`）；MIT 许可与署名保留见 [`LICENSE`](LICENSE)、[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) 与[上游项目与致谢](#上游项目与致谢)。**本分支独立维护**：不跟随上游发布、不做运行时同步、不依赖其他 skill。

```bash
npx skills add tongsailong/designwise
```

[标准流程](#唯一标准流程) · [设计继承](#设计体系继承) · [原生落地](#app-原生落地闭环) · [工具链](#真实工具链) · [能力范围](#能力范围) · [安装](#安装) · [依赖](#支持平台与依赖) · [上游与致谢](#上游项目与致谢)

</div>

> **TL;DR**
> **是什么** — 一个只服务 App UI 的设计 skill：把 huashu-design 的工作室角色、事实研究、品牌资产协议、风格库与样张、参考板、素材分档、打磨环、设计体检、外观账与经验进化，和 DesignWise 的页面-状态覆盖、原生代表任务切片、渐进原生契约、Android 实现与真机验收整合成一条闭环。
> **怎么走** — 唯一流程 SG0–SG6，没有 L1/L2/L3 分层，也不建平行 native workflow：产品事实与设计语境 → 产品与竞品研究 → 设计理念与艺术指导 → GPT Image 视觉创作与用户方向选择（创意探索/方向深化/精确制作；按需 1..N，不强制代码候选）→ 方向深化与视觉体系/还原基线 → 原生代表任务切片、同条件评审与体系冻结 → 原生扩展实现与真机七维验收；局部修改/既有设计还原按需执行。
> **不能跳的** — 用户方向选择门（展示真实候选证据后停等用户选择原话，仅三种合法豁免）、真实材料与生图来源、真实渲染/原生证据与同条件复看、最小充分原生契约、原生落地映射与 Intent-to-Code 交叉核验、真机七维与结构化证据。
> **不做的** — 幻灯片 / PPT / deck、视频 / 动画成片、配音 / 音频 / SFX、信息图 / 海报 / 封面等静态平面载体、生产级 Web App / 后端、纯代码重构。共享风格库与样张作为可选参考保留，非 App 生产模块不进入生产范围。

---

## 唯一标准流程

**一条流程，深度按改动范围。** 阶段与证据门固定为 SG0–SG6；入口看产物成熟度（[`SKILL.md`](SKILL.md) §2.1），局部修正复用已有 brief 与方向记录、只复验受影响项，整机 / 新体系 / 重大重设计走完整 0–6。判不清按更宽范围处理，**不因范围小降低真实证据、用户方向选择门、致命项清零与不伪造结论的底线**。

| 阶段 | 做什么 | 证据门 |
|---|---|---|
| **SG0 产品事实、任务与语境** | 核实产品/技术/版本事实与来源、既有工程与构建/设备/数据/授权可运行性；产品定位/用户/价值/痛点爽点痒点/商业约束/场景；`P*`/`S*`/`X*` 页面-状态地图与出处、Form 五问、不可变约束 vs 可探索结构、范围冻结 | 事实带来源与日期；不提前写死具体视觉答案；原生可行性前置核实；数量与截图不证明理解 |
| **SG1 产品与竞品研究** | 研究真实 App 与强竞品：视觉语言、构图、排印、层级、交互、动效、细节；结合真实截图/商店资料/操作记录提炼优点、代价、机制与差异化机会（观察/推断/未知分开） | `product-research.md` 来源与证据可追溯；参考只借机制/信息关系，不搬品牌外观；看不到的交互标 `NOT_VERIFIED`；不用通用风格模板当研究结论 |
| **SG2 设计理念与艺术指导** | 与 GPT 推导设计哲学、视觉隐喻、情绪价值、视觉母题、品牌辨识度、交互语言；每个核心设计决定有产品/用户依据；完成默认答案测试；输出 SG3 创作意图与硬约束 | `art-direction.md` 论证链成立；探索只给产品事实/设计意图/必要硬约束，不预写具体布局/色值/组件答案；避免通用风格模板与默认口味 |
| **SG3 GPT Image 视觉创作与方向选择** | 三模式：创意探索/方向深化/精确制作；探索输入最小集，释放构图/排版/色彩/材质/图形/组件创新；真实调用 GPT Image 产出完整高保真 App UI 设计稿（核心页+必要状态）；按需 1..N 个有价值差异方向；展示真实作品/理念/取舍并**停等用户选择**；交互差异按需补可交互原型 | 真实设计稿+`designwise-image-meta/v1`（status ok/request_id/prompt_sha256/model/asset sha）+prompt 可核验；模式与机制差异/取舍入表；取消必须先用代码/HTML 制作候选的限制；失败/缺页如实记录、不进候选表；`direction-approved.md` 展示并取得用户选择/合法豁免前不得创建；生成图不替代业务事实、交互或原生验收 |
| **SG4 方向深化、设计体系与视觉基线** | 围绕选定作品用参考图/编辑/迭代深化核心页与必要状态；提炼跨页视觉语言、组件、交互、动效、状态规范与视觉还原基线（设计稿路径+sha256）；核对业务事实；起草 `native-contract.json` | `design-system.md` 与视觉基线可检查；生成图不替代业务事实或交互验证；不提前冻结契约 |
| **SG5 原生代表任务切片、同条件评审与体系冻结** | 优先实现原生代表页面/任务切片；原版/竞品/选定设计稿/真机实际同条件对照；GPT 视觉诊断纠偏；SG5-A 体验与视觉观察 + SG5-B 设计意图/平台可行性与迁移两视角评审；问题→改动→同条件复看→保留/撤销；体验成立后冻结 `native-contract.json` | 原生真实单屏/连续交互证据绑定当前 build；区分设计问题与实现偏差；致命项清零；十类规范域/核心 Intent `observable_pass`/两视角 pass/冻结完整；原生路线不要求 HTML 七件套/APK；HTML 按需只作验证/表达 |
| **SG6 原生扩展实现与真机验收** | 按冻结体系扩展全应用；Intent-to-Code 映射（`project_root`/`baseline_ref`/`code_refs[]`）与 `impl_crosscheck.py` 源码核验；七维 Native Craft Acceptance；四轴事实与 `scope::observable` 目标绑定；缺陷六类根因归因复验；工程/设计验收分开 | 构建/安装/真机证据绑定最终候选；HTML/静态源码不能充作原生验收证据；未测项如实 `NOT_VERIFIED`/`NOT_TESTED`，范围有未测只能 `PARTIAL`；不得用代码修改量/视觉变化%/页面数/测试数替代设计成功 |

### 不可省略的规则

1. **用户方向选择门是硬门。** 任何新视觉体系/重大视觉重构都按 [`references/directions.md`](references/directions.md) 在 SG3 用真实 GPT Image 产出完整高保真 App UI 设计稿（创意探索/方向深化/精确制作；按需 1..N 个有价值差异方向，不机械数量；取消必须先用代码/HTML 制作候选的限制），展示真实作品、设计理念与取舍；差异至少覆盖产品形态 / 任务关系 / 信息架构 / 交互机制 / 视觉论点之一；**摆出来就停等用户选择原话**，原话写入 `direction-approved.md`。指定风格或品牌也不豁免；唯一合法豁免仅限用户本次会话明说跳过、同项目已选定方向后的迭代、非设计机械操作，均须记录原话或依据。颜色/字体/风格名/装饰变化不算机制差异。
2. **用户选方向，ZCode 做设计判断与工程决策，GPT 只给建议。** GPT 认知经正式 Copilot 咨询在需求洞察、产品/竞品研究、艺术指导推导、设计方向咨询、Prompt 共创、真实像素诊断、SG5 原生代表页诊断与 SG6 体验诊断等节点按需/规定触发（见 `references/gpt-cognition-loop.md`）；合法别名与授权 fallback 由 Copilot 正式校验权威接受并透明披露；GPT/Copilot 不投票、不代选、不审批，不拥有设计决策权（不是审批节点）。ZCode 记录并逐条处置 `ADOPTED/MODIFIED/REJECTED` 到 `design-cognition.json`（`scripts/cognition_record.py verify` 校验）。**GPT 设计咨询、真实生图、视觉诊断、原生实现/真机证据严格区分，不互相冒充。**
3. **真实生成与差异要可核验。** 每个 SG3 候选必须绑定真实 GPT Image 设计稿、`designwise-image-meta/v1`（status ok/request_id/prompt_sha256/model/asset sha）与 prompt 文件；失败/缺页如实记录，不用代码绘制/HTML 截图/咨询记录冒充。方向差异来自机制/视觉论点而非换色换字体；`design_lint.py compare --screen <selector>`（仅可单屏比较时；多屏/不可比较拒绝，`--ignore-layout` 已弃用）、`ref_card.py compare` 只给辅助事实，`same-skeleton`/`reskin` 是待复核信号。
4. **素材与生图诚实且分级。** 按 [`references/materials.md`](references/materials.md)：T1 真实图片网关 `scripts/zcode_image.py`（默认 `gpt-image-2.6-sunburst` high/high，`--health` 零成本、首次正式生成前 Prompt 共创、失败不静默降级/不静默换 Provider）→ T0 开放许可真图 `fetch_images.py` / 程序化材质 / 数据即图像 / 字即图 → T2 宿主可选且已授权扩展。内容必需的图先取齐再设计，不得用 emoji、手画 SVG、灰块或文字描述冒充。**SG3 设计稿是视觉创作与还原参照，不是业务事实、交互验证或原生验收证据，也不能直接当正式素材。**
5. **HTML 是按需原型/表达媒介，不是原生路线的必需产物。** 交互差异需要验证时才按需补可交互原型或原生探针，并标明回答的问题；HTML 路线仍须真实渲染、可操作状态变化与单屏隔离（`check-ui.mjs --screen <selector>`，展示板仅展示）；`--screen` 隔离后 `scope.comparableAsSingleScreen` 才可为真。原生路线按 `coverage.json` 声明 `native-runtime`/全 `deferred-native` 跳过 HTML 七件套，但必须有 SG5 原生单屏图像与运行观察证据。**HTML 不得嵌入 App，HTML 或生成图 PASS 不等于原生体验成立。**
6. **机械通过不等于设计通过。** SG5 基于当前版本真实单屏原图与连续操作证据，由两视角共用同一组证据评审（SG5-A 体验与视觉观察 + SG5-B 设计意图/平台可行性与迁移），结合六维 + App 三项 + 原生工艺四问与六维；致命项全部列出并修，不设固定轮次/固定配额；停止信号是覆盖关键反例与迁移边界后找不出值得改的问题。
7. **交接是规格，原生契约是唯一设计真源。** SG4 起草、体验成立后 SG5 冻结最小充分 `handoff/native-contract.json`（v2；缺失、未冻结、无理由 N/A、SG5 两视角未过即阻断）；证据 `targets[]` 绑定 Intent 冻结的 `observable_pass` 并覆盖全部，结构化运行观察/关键帧/触觉事实拒绝空 success、目标错配、矛盾与静态冒充；SG6 的 `implementation.project_root`/`baseline_ref`/`code_refs[]` 经真实源码与 git 基线交叉核验（皮肤换皮/声明不符/无现场 fail closed）。
8. **验收双轨且真实。** 工程验收与设计验收分别给结论，另单列真实商业 App 产品验收；SG6 另按 Native Craft 七维与并行状态轴记录原生义务，所有原生证据绑定最终候选与页面/状态/目标；每项覆盖矩阵须本轮真实证据、限定枚举；同一证据合法复用需时间/关键帧/断言定位；不得用代码修改量、视觉变化百分比、页面数或测试数替代设计成功。
9. **按平台语法设计，不把网页做小。** 屏幕原型、首眼对象与主动作先定，再谈视觉；列表优先于卡片墙、一屏一个主角与一个主动作、无重复入口、等权块 ≤3、空态不是落地页；支持以查看即完成为核心的零操作场景，避免营销化、仪表盘化、模块堆叠与过度装饰；Material / HIG 是底线不是照搬。
10. **动效与状态是设计对象。** 触发、起止、时长、缓动、中断、重复与减少动态降级写清；统一 motion token；加载/空/错误/离线/权限/锁定/完成/转场都必须被设计；直接操作/控件靠近受控数据/滚动返回连续性/弹层取消/动效触觉按条件保留真实证据。
11. **竞品学习真实使用，视觉纠偏看真实证据。** 参考研究不止看颜色/圆角/卡片：按 `references/design-research.md` §2.2 拆任务路径、首屏、构图密度、字体数字单位图标、组件记忆点、导航反馈、动效与空错/情绪动机，区分观察/推断/未知并回答值得学/为何有效/是否适合/如何原创转译/如何验证；重大设计在原生代表页阶段即结合真实画面诊断纠偏；GPT 参与时给证据化问题、UX 影响、根因与不确定性、最高优先级修复、可观察修复信号与后续验证，不设固定多轮。
12. **产品洞察落到设计，不套通用模板。** 痛点/爽点/痒点转译到真实层级/构图/组件/交互反馈/状态变化/验收判据（`references/product-understanding.md` §3.1/§4.1）；提炼产品独有表达与核心交互记忆点，计步器只作方法示例，不把任何产品的样式/组件/业务硬编码为通用模板；卡片/圆角/渐变/玻璃不是默认答案。

**局部迭代**（文案、间距、单组件状态、Bug、适配、替换已登记素材）复用 brief 与方向记录，从 SG4、SG5 或 SG6 继续，不重走方向选择门；**实质变化**（换视觉母题/信息架构/导航、跨多页面体系、品牌探索、新核心流程）按新任务走 SG0–SG6。

---

## 设计体系继承

DesignWise 7.1 **完整继承 huashu-design 3.5.0 的设计体系**，不是只复制一份 `SKILL.md`：

- **工作室角色与专业原则**：艺术总监 / 品牌研究员 / 视觉设计 / 动效 / 前端 / 文案的协同视角，事实先于假设，专业设计判断与诚实边界。
- **设计研究与素材**：产品事实核实、设计语境调查、品牌资产五步协议、T0/T1/T2 素材分档、真实参考与风格样张。
- **风格库与视觉探索**：完整 92 风格 `references/design-styles.md`、`assets/style-specimens/` 样张与总览图（可选视觉参考，不再随机抽签）、`assets/showboard.jsx` 展示板（仅展示/不作单屏量测）、`app-paradigms.md` 8 类 App 范式与 45 个 App Store Awards 参照。
- **方向选择门与用户选择**：SG3 展示真实 GPT Image 高保真设计稿，按需 1..N 个有机制差异的方向（不机械数量；单方向须依据，颜色/字体/风格名不算差异）→ 真实 meta/prompt/sha256 绑定 → 摆出来停等用户选择原话 → `direction-approved.md`；失败处理、全拒绝/融合与合法豁免见 `references/directions.md`。
- **参考研究工具**：`ref_board.py`（参考板）、`appstore_shots.py`（商店截图接触表）、`ref_card.py measure/compare`（测量与并排对照）、`design-research.md`（六行拆解与对照表）。
- **质量与打磨**：`critique-guide.md` 六维与构成十条关系、`polish-loop.md` App 十问与打磨环、`design_lint.py` 设计体检与外观对比、`design_measure.py` 事实测量、`offline.py` 离线自包含、`appstore.md` + `appstore_render.py` 商店截图。
- **进化系统**：唯一外观账 `design_lint.py ledger`（`~/.designwise/ledger.jsonl`，`DESIGNWISE_HOME` 可覆盖）；唯一偏好/经验系统 `learn.py add/harvest`（`~/.designwise/experience.md` 与随 skill 分发的 `references/experience.md`）。`check-visual-identity.py` 只给事实、不另建账本。

共享风格库与样张可供参考，但 **非 App 生产模块**（幻灯片 / PPT、视频动画、网页、信息图、小红书、小程序、PPTX 导出）不进入生产范围。

---

## App 原生落地闭环

保留并强化 DesignWise 原本的 App 生产与 Android 落地能力，与继承的 Huashu 设计体系在同一条流程内衔接：

- **Form 先于屏幕**：主屏形态 / 签名处 / 数据的形状 / 颜色回答什么 / 嗓音五问，先定结构骨架再画屏；App 范式选型见 `references/app-paradigms.md`。
- **原生代表任务切片优先 / 可选高保真原型**：已有可运行原生工程重大改版默认先用真实原生切片（首屏/初始态 → 主查看或操作 → 下一层 → 返回/状态保持）探索与验证，体验成立后再提炼体系并扩展；HTML 仅可选表达媒介。`check-ui.mjs --screen` 是唯一 HTML 渲染/截图/点击/可达/结构隔离通道（Node + 本机 Chrome/CDP，**不依赖 Python Playwright**，无 npm 依赖），单屏量测必须隔离，多屏页不得误判为可单屏比较。
- **真实素材与清单**：`asset-manifest.json` 记录 id、路径、sha256、类型、来源/provenance、变体、消费者、许可与状态；槽位合同 `asset_slot.py`、系列锁 `series_check.py`、编辑局部性 `edit_quality.py`、图标 `icon_check.py`。
- **设计交接**：体验成立后冻结最小充分 `handoff/native-contract.json`（v2，Intent/可观察通过条件/十类规范域/验收）；HTML 路线的七件套 + baselines + motion 与四类等价契约按需；原生路线不强制 HTML 七件套/APK。
- **Android 原生实现**：按真实技术栈把 HTML 设计意图翻译为原生结构、组件、token、素材、状态、交互与动效；保留业务规则与 traceability；组件替换 diff + 落地映射 + 四方对照；遵守触控 ≥48dp（iOS ≥44pt）、dp/sp、安全区、字体缩放、深色与减少动态。
- **真机验证与持续迭代**：构建/安装/启动、真实截图/录屏、视觉/布局/交互/状态/业务规则核对、旧版 ↔ HTML ↔ 新版对照；缺陷按设计/实现/交接/设备根因分流修复并回流，不另起平行流程；装包只走宿主授权入口（MI 6 走固定 `adb-auto-install.sh`，禁裸 `adb install`）。
- **商店截图相邻载体**：App UI 衍生的 App Store 截图 / 宣传图（1320×2868 等真实规格，只放真实 UI 与可查证信息，`assets/appstore/template.html` + `appstore_render.py` + `appstore_shots.py`）；不放预览视频，不走完整 SG0–SG6。

---

## 真实工具链

不依赖 Python Playwright，不用 mock 冒充真实能力。关键入口：

| 工具 | 作用 |
|---|---|
| `scripts/check-ui.mjs` | Node + 本机 Chrome/CDP 单通道：`--screen <selector>` 单屏隔离、`--shot` 截图、`--click/--expect` 交互断言、`--reach` 滚动可达、`--structure` 结构事实、`--record` 连续帧、体检与商店图截图 |
| `scripts/zcode_image.py` | 真实图片网关：`--health`、`--prompt-out`/`--meta-out`、`--ref`/`--ref-intent`、`--markup`、尺寸/格式/透明；失败不静默降级 |
| `scripts/fetch_images.py` | T0 开放许可真图获取（带作者与许可） |
| `scripts/design_lint.py` | `check` 模板装饰/对比度等体检、`compare --screen` 仅对可单屏比较候选给骨架/色板信号（多屏/不可单屏比较拒绝；`--ignore-layout` 已弃用）、`ledger add/check` 唯一外观账本 |
| `scripts/polish.py` | `shot --screen` 单屏原尺寸截图与 V7 打磨记录（问题→改动→同条件复看→保留/撤销） |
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
| 设计研究与方向选择 | `directions.md`（GPT Image 模式、prompt/meta/sha256/request_id/model、1..N 候选与机制差异/取舍）、真实高保真设计稿、SG5 原生切片证据、`polish-log.md`、`direction-approved.md` |
| 原生代表任务切片 / 可选原型 | 原生最小可运行切片与真实单屏/交互/动效触觉证据（或可选 HTML 单页原型 + `--screen` 单屏证据）、`prototype-notes.md`、`coverage.json`、`asset-manifest.json` |
| 设计评审打磨 | 同一组真实证据的两视角（SG5-A 体验/视觉观察 + SG5-B 意图/平台可行性与迁移风险；兼容字段键名 sg3_a/sg3_b）、缺陷清单与严重度、同条件复看与保留/撤销记录、六类根因归因、`design_lint.py`/`check-ui.mjs`/`evidence_facts.py`/`native_contract.py` 证据 |
| 素材与视觉体系 | `assets/`、视觉资产计划、艺术方向卡、`asset-manifest.json`、T0/T1/T2 来源与许可、槽位/系列锁/编辑质量 |
| 原生构图与质感 | 原生工艺四问（此刻用户要知道什么 / 视线如何阅读 / 直接操作哪个对象 / 跨状态与设备是否成立）、零主动作查看、数字单位与预测降级、直接操作与连续、平台语法、动效触觉、跨页迁移 |
| 设计交接 | 冻结 `handoff/native-contract.json`（最小充分契约，十类域/Intent/证据目标）；HTML 路线七件套 + baselines + motion 按需；token/动效映射；旧资源清理 |
| 原生实现与真机验收 | 原生工程改动、构建/安装/启动日志、落地映射、四方对照、真机四态矩阵与工程/设计双结论 `verification-report.md` |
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
「做个 AI 番茄钟 iOS 原型，先真实生成几个有机制差异的高保真方向设计稿给我选，再按选中的做原生代表任务切片」
「我们的记账 App 首页太乱，先核实原生工程与真实问题，再做可运行原生代表页候选给我选」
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
- **概念图/探针图不是 UI 真相**。概念图中的文字示意、伪控件、不可实现效果必须按真实产品与平台规范修正，修正点写进 `prototype-notes.md`。
- **用户方向选择门不可跳过**。除非用户本次明说跳过、同项目已选定方向后的迭代或非设计机械操作；任何豁免都须记录原话或依据。
- **机械校验不是设计验收**。脚本全绿只证明没坏；设计质量要看真实截图评审，落地要看四方真实对照。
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
├── references/              # 50 份方法与阶段细则（按需加载，不默认全读）
│   ├── app-visual-workflow.md   # SG0–SG6 执行细则、模板与核对口径
│   ├── directions.md            # 方向选择与用户选择唯一方法权威（GPT Image 三模式/1..N 按需/真实生成绑定/用户选择/失败处理）
│   ├── native-craft.md          # 原生代表任务切片、四问、最小原生证据与同条件比较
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
- **继承与移植**：完整继承上游设计方法（工作室角色、事实研究、品牌与语境、风格库、参考板、方向选择门、素材分档、打磨、体检、进化等）；移植/改编的脚本（`learn.py`、`design_lint.py`、`polish.py`、`appstore_render.py`、`offline.py`、`ref_card.py`、`appstore_shots.py`、`fetch_images.py`、`capabilities.py` 等）、资产（风格样张、`showboard.jsx`、`appstore/template.html`、vendors 等）与方法论文档均在 `THIRD_PARTY_NOTICES.md` 记录来源与 MIT 许可，文件头保留来源说明。
- **样张说明**：`assets/style-specimens/` 来自上游（与其同路径字节一致），是原创 HTML/CSS 演绎（题材与数字虚构）；风格名中的设计师/工作室与书名只作**风格参照**，不是其作品复制，也不代表作者授权或背书。
- **另移植**：`scripts/extract_grid.py`、`contact_sheet.py`、`chroma_key.py` 移植自 huashu-gpt-image（MIT），许可见 `THIRD_PARTY_NOTICES.md`。

> 上游作者的自我介绍归上游：花生是 AI Native Coder、独立开发者、AI 自媒体博主。

**本分支的差异**（谁做了什么，不混淆）：本分支由本仓库维护者**独立维护**，不跟随上游发布，在完整继承上游设计体系的同时只面向 App UI 生产与 Android 原生落地闭环，并整合页面-状态覆盖、真机四态双验收、外观账与经验进化。README 中标注「上游 / 原作者」的内容，其版权与贡献归上游作者；非 App 生产模块不在本分支生产范围。

---

## License

[MIT License](LICENSE)。可自由使用、修改、分发（含商业用途），保留版权与许可声明即可。运行时副本、Releases、镜像与打包产物都必须随附 `LICENSE`，不得删除、替换或删减；生成的设计素材不自动继承 MIT。移植代码与上游资产的来源、版权与许可全文见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。
