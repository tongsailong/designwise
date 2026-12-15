# DesignWise 4.1 · Native Design Craft 原生设计体系重构方案

- 任务：DesignWise 4.1 架构重构方案（仅方案设计，不实施 4.1）
- 日期：2026-12-15
- DesignWise 基线：`master` / `3917c5513ca9c0ba4d9c8d7e8be32b34f7445562` / 4.0.0
- 真实案例：运动走路计步器（`pedometer` 仓库，`com.tskj.jibuq`）STILL / 静夜读数
- 最终 APK SHA-256：`7864582b4c8982b13ae9b960618b0e6ce31aebc3248f13a7cf60f5df333d13e7`
- 前置独立 REVIEW：本地 Git 忽略的 Copilot 评审记录（未纳入版本库），原始裁定保持 **PARTIAL**，本轮未重跑、未改写
- 本轮架构 CONSULT：本地 Git 忽略的 Copilot 咨询记录（未纳入版本库），模型 `gpt-6.3-astra`，`CONSULT`（不是新的独立 REVIEW）
- 范围状态：**方案任务完成（PASS，限于本方案范围）**；4.1 工程实施、真机验证与方案有效性的实证仍尚未开始

---

## 1. 执行摘要

DesignWise 4.0 的问题不是“HTML 原型做得不够好”，也不是“没有使用 Material 控件”，而是 **设计意图、原生体验规格、工程实现与最终真机验收之间没有形成可追踪、不可被低等级证据替代的约束链**。DesignWise 4.0 已经把“HTML 不是 App”“不得只换 token”“必须真机双验收”写进规则，但 STILL 案例显示：规则主要停留在文档鼓励与文件/结构检查层，交出的 Handoff 可以只有 token 概览、旧视觉退役清单和 5 行状态说明，缺少逐页/逐组件映射、状态矩阵、交互行为、导航返回、动效与触感规格；检查器对缺失动效基线只给 warning；SG3 又把“可用 View XML + Material 实现”当作原生可落地性通过；SG6 用静态截图和简单点击 JSON 支撑页面 pass，动态体验仍未验证却不受对应颗粒度的阻断。结果就是：高保真 HTML 完成后，Android 实现仍可能继承旧布局骨架、替换 token 和圆角，报告仍可写出“达成”。

4.1 的核心方案是保留 Huashu 的探索体系与 Six-candidate → Three-direction gate，把 **同一份渐进成熟的 Native Design Contract** 从 SG2 贯穿到 SG6：SG0 固定产品不变量、核心任务与目标平台底线；SG1 在保留视觉探索和用户选择的前提下，为每个方向增加原生体验主张、代表任务叙事和平台可行性；SG2 起草可观察的设计义务与原生规格；SG3 拆成产品视觉评审（A）和原生体验/平台可行性评审（B），二者不可互替；SG4 冻结可实施、可验收的契约，缺失核心义务/无理由 N/A/引用冲突阻断交接；SG5 由 ZCode 自主决定 Android 架构与控件实现，但用 Intent-to-Code 映射和偏差记录说明如何满足设计意图；SG6 以最终候选真机实现为对象做 Native Design Critique，把设计规格、HTML 原型、原生实现、真机验证和证据不足分开记录，并将 Native Polish Loop 合并进现有打磨与修复循环。

关键架构取舍：

1. **Design Intent 是规范真源，HTML 是限定范围的设计参考与探索媒介。** HTML 不删除、不降级为可选：三方向门、真实渲染截图、交互模拟、SG3-A 评审都保留；但 HTML 不再自动成为原生实现与最终验收的唯一基线或“像素答案”。
2. **十类 Handoff 内容是契约的整体覆盖域，不是每条 Intent 的十项必填表。** 采用“元数据 + 共享规则 + 设计义务 Intent + 引用关系”，共享平台规则继承，页面/组件/转场/适配按作用域例外覆写，N/A 必须有理由。
3. **Native Craft Acceptance 使用七维审查视角，但不生成无意义的 7×5 强制矩阵。** “设计规格已定义 / HTML 原型已验证 / 原生实现已完成 / 真机已验证 / NOT VERIFIED”是并行里程碑与结论轴，不是互斥枚举；另以 PASS / FAIL / NOT_VERIFIED / BLOCKED / N/A 表达每条设计义务的验收结果，保证“真机已验证但失败”不会被写成通过。
4. **证据与声明能力匹配。** 静态截图只支持静态视觉/布局；点击 JSON 只支持被断言的那个动作；动态转场、弹层、滚动需要录屏/连续帧或可复核操作观察；触感需要独立真机观察；旧候选、HTML 截图和脚本全绿都不能越权支持新的原生体验结论。
5. **最小充分、不重复造工程能力。** 不新建 skill、不建第二套 handoff 包或缺陷账、不新增 Android 工程框架/模板生成器、不强制 Material/Compose、不要求 SG4 产出 APK；P0 先打通 Home、Stats、Privacy overlay 三个代表性切片并做负向测试与纵向试点，再扩展到 P1。

本方案已完成一次真实 Copilot 架构 CONSULT（请求/实际模型均为 `gpt-6.3-astra`，fallback false，reasoning high，零工具，身份有效，`verify` exit 0）。GPT 的核心建议已被采纳进本方案，特别是：单一渐进契约、契约作用域化而非逐 Intent 平铺、五状态不能作为互斥枚举、更精确的候选/义务证据绑定、作用域由 SG0/SG2/SG4 冻结而非由已实现结果反推、以及 P0 必须包含交互/动效/触感/设备证据的最小真实部分。完整原始结果与逐项 ADOPTED/MODIFIED/REJECTED 见第 12 节。

---

## 2. 4.0 根因与证据

### 2.1 已确认事实、证据强度与不能外推的部分

本节将现场直接核验与报告记载分开，不把“看到截图”写成“真机动态已验证”。

| 编号 | 结论 | 证据 | 性质/置信度 |
|---|---|---|---|
| R1 | **结构性的 HTML 中心偏置存在，但不是“制度只允许像素复刻”** | `SKILL.md:34,62-90,112-122`、`design-handoff.md:5,121-145,239-253`、`app-visual-workflow.md` 的 SG1/SG2 以 HTML 初稿/原尺寸截图为评审对象，SG4 以 HTML baselines 为参考，SG5 才进入原生；但 `SKILL.md:34,183`、`design-handoff.md §3.4`、`native-platform.md` 同时明确允许重构、反对只换 token、承认平台差异 | 高置信度结构判断；不是对 STILL 主观“网页感”全部成因的定量归因 |
| R2 | **交接契约名义存在、实质未建立** | STILL `handoff/README.md:15-21` 的四类契约第 1 项实际指向 `design-tokens.md §4` 的 6 行组件概览和 `assets.md §3` 的 Night Atlas 退役清单；没有逐页/逐组件“页面/状态 → HTML 意图 → 原生组件/行为 → 禁止替代 → 理由 → 证据”表，也没有页面级组件清单、交互状态矩阵或平台行为映射 | 高置信度事实；与 REVIEW F1/F2/C4 一致 |
| R3 | **状态、交互、动效、触感规格不足以支撑实现与验收** | `states-interactions.md` 仅 5 个场景段；无 pressed/selected/disabled/loading/focus 状态矩阵；`baselines-and-motion.md` 仅 6 行文字，无时长/缓动/中断/减少动态的运动字段级规格；无触感策略、无 N/A 规则；`handoff/baselines/motion/` 目录不存在。原型 `prototype-notes.md §4` 写“进度 240ms 插值、弹层 240ms 进/160ms 出”，交接却写“系统默认、不新增自定义动画”，验证报告又写无自定义转场且无录屏 | 高置信度事实；动效/触感实际质量未验证 |
| R4 | **检查器把高影响缺口降级为警告** | `scripts/check-deliverables.py:35-44` 阶段 4 仅要求七件套文件存在；`scripts/check-deliverables.py:1642-1645` 缺少 `handoff/baselines/motion/` 仅 `rep.warn("motion-baseline-missing", ...)`；阶段 4 无组件映射/状态/动效/触感语义校验；`check-android-layout.py` 是 advisory 静态事实，明确不判断设计好坏、不替代真机渲染 | 高置信度事实 |
| R5 | **原生实现存在大面积旧结构继承 + token/局部表现层调整，而不是全应用结构重建** | 从基线 `e165ecc` 到交付 `3e804ef`：75 files changed, +879/-987；30 个 layout +390/-577；其中 `fragment_stats.xml` 与 `fragment_profile.xml` **0 改动**；`fragment_home.xml` 11+/20-；`frag_journey_home.xml` 17+/18-；values/drawable 38 文件 +226/-327；Java 仅 5 文件 +253/-77。旧布局注释仍保留 Night Atlas 2.0 / Field Atlas / 赤陶 / 旧纸面规则；`ds_colors.xml` 将旧 Night Atlas 名称映射到 STILL 色板；`Ds.Button.Primary`/`Ghost` 仍基于 `Widget.AppCompat.Button`；`Ds.Cta` 复用 `ds_btn_primary`；大量旧 ProgressBar/LinearLayout/旧布局 ID 继承 | 事实高置信度；“旧结构继承”对“网页感”的贡献为中等置信度解释，不能把“沿用 AppCompat/自定义 View/XML”本身当作原生质量不合格的充分条件 |
| R6 | **SG3 的“原生可落地性”自评不能证明原生体验/平台品质** | STILL `prototype-notes.md` 六维评审把“原生可落地性”记为通过，理由是“布局/控件均可用 View XML + Material 实现”；但实际没有组件映射/状态/动效/触感/适配契约，也没有对原生旧结构继承、组件等价或真机动态行为的验证。`critique-guide.md` 的原生质感检查与 `verification.md` 明确“HTML CSS/静态截图不证明 Android dp/运行体验”的边界没有变成阻断条件 | 高置信度事实；SG3 结论是设计规格层不足，不是断言所有原生控件都错误 |
| R7 | **SG6 的静态截图与简单点击 JSON 不能证明动态交互、转场、触感或原生质感** | STILL `verification-report.md §5` 明确“动效与反馈/体验状态与转场”未完成录屏、NOT TESTED；`device/runtime/P01/P02/P04/P06/P14.json` 只有简单可见性/点击断言（如 `bottom_tab_统计`），无按压、滚动、转场、弹层拖拽、系统返回或触感记录；`device/screens` 有 51 张静态截图，但未提供每张图的完整采集元数据与最终候选逐件绑定清单 | 高置信度证据能力边界；实际动态/触感质量 **NOT VERIFIED**（不能从“grep 无动画/触感调用”推出系统控件没有默认行为） |
| R8 | **验证报告出现“达成”声明与实际源文件/预期不一致** | `verification-report.md` §1.6 写“重写/调整 28 个布局”并列出 `fragment_stats.xml` token/字体更新，但现场 diff 显示 `fragment_stats.xml` 0 改动；§3 落地映射表 P02 写 HTML 目标为“周期→指标→趋势→概览”，标 1.0/2.0“达成”，但 `fragment_stats.xml` 未改、原版布局仍保留，最终截图可见结构为“指标切换 → 今日概览 → 日/周/月页签 → 空态卡（走 20 步看看）”，与 HTML 原型顶部“日/周/月 → 指标 → 本周总览/趋势 → 今日概览”的阅读顺序不同 | 高置信度现场事实（diff 与截图）；具体某一条视觉/交互断言是否构成缺陷仍应在 4.1 契约下按同状态、同候选证据裁定，不追溯改写旧 REVIEW |
| R9 | **“HTML 视觉语言导致网页感”是中等置信度推断，未证实为主因** | HTML 与最终原生截图都可见大号衬线读数、大圆角卡片、全宽胶囊主按钮、细线/弱色彩等共同特征；但网页感也可能来自信息层级、密度、结构继承、平台行为与动态反馈缺失。缺少同状态、同任务盲评与受控对照，不能将视觉语言定为单一根因 | 中等置信度 INFERENCE；保留反例条件，不把 HTML 当作技术原罪 |

### 2.2 分层根因裁决

1. **设计与交接层（最确定，最高可操作）**：设计意图没有变成可执行、可检查的义务。`handoff/` 名义齐全但契约不足，状态/动效/触感/适配未定义，检查器无法阻断，结果设计选择和 web 化表现可以穿过 SG3/SG4。此层是 4.1 的第一优先级。
2. **验收层（确定）**：验收声明使用了超出证据能力的形式。静态截图、布局覆盖、简单点击 JSON 被当作页面“达成”的依据，而动态体验、触感、真实交互状态与候选绑定没有对应的状态轴；缺少动态证据时没有强制降级为 NOT VERIFIED/PARTIAL。此层是 4.1 的第三优先级（P0-3）。
3. **HTML 中心流程层（结构性偏置成立，因果大小未定）**：SG1–SG3 的主要可见产物与评审对象都是 HTML，导致视觉构图和屏幕静态效果比平台行为/反馈获得更早、更强的注意力；但这不等于应删除三方向 HTML 或禁止 HTML。应把 HTML 定位为受限设计参考与探索媒介，并在 SG0–SG2 提前建立平台行为与交互义务。
4. **原生实现层（事实强、归因中等）**：旧布局继承与 token 替换是确定存在的；但是否为观感主因及每个页面的贡献比例未被独立测量。4.1 不采用“禁止 AppCompat/必须 MaterialButton/按 XML 行数或组件数量判定”的机械规则；改为要求 ZCode 对核心 Intent 说明实现机制、允许有理由的复用、禁止无证据的达成声明。
5. **动效/触感/真实体验层（NOT VERIFIED）**：本轮没有新增真机观察或录屏，STILL 也没有相应原始动态证据；只能指出证据缺失和规格漂移，不能断言实际动效/触感好坏。

---

## 3. 4.1 产品目标和设计原则

### 3.1 目标

1. 让“高保真 HTML 完成后，Android 原生仍像网页”的结构性风险在 **设计阶段被提前定义和暴露**，而不是在真机实现后才发现。
2. 让 **原生设计意图（Native Design Intent）** 成为可被工程直接使用、可被评审检查、可被真机证据验证的约束，而不是截图、口号或退役清单。
3. 保留 Huashu 专业设计体系的探索能力、品牌表达和视觉质量；原生感不通过强制默认组件实现，自定义 View/品牌视觉只要有其产品/平台理由与等价验收即可通过。
4. 让验收结论 **按声明类型与证据能力匹配**：设计规格、HTML 原型、原生实现、真机体验、未验证分别记录，不能相互冒充；任何严重缺陷不得被平均分或汇总 PASS 掩盖。
5. 用最小必要的流程与数据结构实现上述目标，不新建平行 skill/工具/台账，不把 4.1 变成文档工程。

### 3.2 核心原则

- **Native-first Design（原生优先设计）**：从目标平台、设备形态与屏幕空间、单手握持/拇指区、触控目标、系统导航与返回、原生组件与平台习惯、字体缩放与无障碍、动效/触感、真实状态出发。允许原始视觉组件、自定义 View 和平台组件，只要选择有产品/平台理由，并有可观察的验收条件。
- **Design Intent 是设计规范真源**：产品目标、业务不变量、设计语言、Native Design Contract 约束最终设计；HTML 原型是探索、沟通、视觉表达和部分交互模拟媒介；原生实现由 ZCode 负责；真实设备结果是最终设计质量验证和证伪来源，但现状不会自动成为规范。
- **视觉质量与原生体验并重**：一份合格设计必须同时满足视觉/产品设计质量与原生体验/平台可行性；HTML 评审通过不推出原生体验通过，布局覆盖通过不推出交互/动效/触感通过。
- **可观察、可追溯、可证伪**：每条核心设计义务必须有稳定的 Intent ID、适用范围、不变量和可观察通过条件；偏离必须记录为平台允许偏差、已批准变更或缺陷，不能默默视为达成。
- **最小充分、证据分级**：共享规则继承，例外才覆写；N/A 必须有理由；静态证据、动态证据、触感证据、运行时日志、源码事实各自只能支持对应命题；缺失必需证据只能是 NOT VERIFIED/NOT TESTED/PARTIAL，不能是 PASS。
- **保留有效能力与用户决策权**：保留六候选/三方向门、用户选择、用户方向批准、既有资产与工具链；DesignWise 不替用户选方向，不接管 Android 架构细节，ZCode 不替用户决定产品取舍。

---

## 4. 新 SG0–SG6 流程

编号保持不变，阶段职责、产物与证据门按以下方式重构。流程仍以 `SKILL.md` 为唯一阶段权威，`app-visual-workflow.md`、`workflow.md`、`routing-table.md` 只做展开，不产生第二套 Gate。

| 阶段 | 新职责 | 核心产物 | 证据门（4.1） |
|---|---|---|---|
| **SG0 产品 + 平台语境** | 在原有产品事实/设计语境上，固定业务不变量、核心任务/核心体验目标、目标平台与设备范围（如 Android 版本/屏幕/字体缩放/导航方式）、输入/系统行为底线、原生可行性前置约束；确定 P*/S*/X* 核心范围与必验义务全集 | `product-facts.md`、`design-brief.md`（含 Platform Context）、`brand-spec.md`、`coverage.json` 初版、`design-cognition.json` | 产品事实有来源/日期；业务不变量与平台约束明确；核心任务与状态闭环可判定；范围冻结；平台约束是结果性约束（导航/返回/触控/状态/适配），不是预选组件库或 Material 外观 |
| **SG1 设计探索（保留 Huashu 三方向门）** | 保留六候选（最佳设计师×2 / 真实优秀作品参考×2 / 风格轮盘×2）→ 三方向 → 每方向完整 HTML 初稿 + 真实截图 + 一轮打磨 → 摆出来等用户选择或合法豁免；每个方向新增：原生体验主张、关键组件语义与原生表达思路、交互机制、平台可行性、代表任务的入口→操作→结果→返回连续叙事、最大风险。方向可对信息层级/空间组织/密度/操作入口/品牌语言/反馈表达作实质不同设计；高风险且可能改变选择的机制允许做局部原生可行性验证 | `directions.md`、三份 HTML 与截图、`polish-log.md`、`direction-approved.md`、Native 方向卡 | 三方向实质不同且都遵守平台行为底线；每个方向能说明同一核心任务如何在目标平台成立、失败风险是什么；不得用静态皮肤换色或默认 Material 控件锁死视觉探索；用户选择仍为必需（合法豁免只按既有规则） |
| **SG2 原生体验设计 + 高保真原型** | 只做选定方向。HTML 高保真原型继续产出，同时起草 **Native Design Contract**（与后续 SG4 同一份，不新建第二包）：组件语义、原生组件选择/自定义理由、页面布局规则、状态矩阵、导航/返回、交互行为、动效规格、触感适用性（含 N/A）、字体/无障碍、系统适配规则；开始为每条核心义务分配稳定 Intent ID。HTML 用于呈现视觉意图和可交互模拟，不再承担原生行为证明 | `prototype/`、截图、`prototype-notes.md`、`coverage.json`、`asset-manifest.json`、**`handoff/native-contract.json`（草稿 v0.x）** | 覆盖每项有去向；核心页面/流程/组件有可观察义务与证据要求；状态/导航/动效/触感/适配中不适用的明确写 N/A+理由；HTML 键盘/点击/渲染检查通过；CSS px 不当作 Android dp；允许原生实现方式差异但必须在契约中限定哪些视觉属性为参考、哪些为必须保持 |
| **SG3 专业设计评审（双维、不可互替）** | **SG3-A 视觉/产品设计质量**：基于当前版本真实 HTML 截图与录屏（如有），审查任务优先级、首眼信息、阅读顺序、操作显著性、数据表达、视觉层级、状态完整性、品牌一致性、大字体/无障碍等。**SG3-B 原生体验与平台可行性**：审查契约中的平台语义、原生/自定义组件选择、状态矩阵、交互/导航/返回/滚动、动效/触感、系统适配、禁用替代与可行性；可读取 HTML 模拟与平台参考资料，但不能把 HTML 通过写成原生机能通过。 | `prototype-notes.md`（SG3-A）、契约内 `review`/问题记录或 `native-design-review.md`（SG3-B，可放同一任务目录；不新增审批系统）、`polish-log.md`、更新后的 `native-contract.json` | A/B 分别给出结论：A 证明 HTML 原型质量与产品视觉质量，B 只能证明设计规格/可行性通过或指出缺口；B 中未实现的原生行为只能记“设计规格已定义”，不能记真机通过；致命缺口清零；共享的核心任务不成立时同时阻断相关设计意图；不把“可用 View XML + Material 实现”当作原生质量通过 |
| **SG4 设计验收与 Native Design Handoff** | 冻结 `native-contract.json`（与 SG2 草案同一文件、版本化）和既有 `handoff/` 七件套 + `baselines/`，完成十类覆盖域、稳定 Intent、适用性/N/A 理由、证据要求和允许偏差规则；SG4 只定义可交付、可验收设计契约，**不要求先产出 APK** | `handoff/` 七件套、`handoff/native-contract.json`（冻结版本）、`baselines/`、`baselines/motion/`（适用时）、更新后的 `coverage.json` 契约索引 | 七件套齐全；核心义务覆盖完整、引用有效、无未裁决核心冲突；每条核心义务有可观察通过条件与证据要求；十类覆盖域均有覆盖或明确 N/A 理由；缺失核心映射/强制内容/无理由 N/A/SG3-B 阻断缺口时 **SG4 不得 PASS**；动作演示基线仅在契约要求参考演示时强制，平台默认规则可明确替代；空目录不能作为已提供证据 |
| **SG5 原生实现** | ZCode 自主决定 Android/iOS 技术架构、原生或自定义控件、页面实现、性能与兼容、编码与工程测试。按冻结契约实现设计意图；可因平台适配调整实现，但必须保留意图并记录：Intent ID、实现定位、复用/新增/调整、满足意图的机制、偏差/理由、关联验证项。不得机械 1:1 翻译 HTML；旧结构复用必须有合理产品/可读性/平台惯例理由并证明满足当前 Intent | 原生工程、构建/安装/启动日志、`verification-report.md`（含 Intent-to-Code 映射与偏差）、更新后的 `coverage.json`、必要中间证据 | 构建/安装/启动/关键流程；核心 Intent 均有实现定位与结果说明；组件替换/自绘层级/状态/动效/触感/减少动态有实现记录；pre-device 自检通过；token 替换/旧布局继承/构建成功不能替代映射表；无证据的差异不能自行写成等价 |
| **SG6 原生设计 Critique + Polish Loop** | 对最终候选真机原生实现做视觉与体验 Critique：视觉质量、材质与空间层级、字体与数据表达、组件比例、触控反馈、动效、手势、系统行为、大字体/小屏、各状态；静态视觉与动态交互分别取证/判定；按七维审查视角和设计义务状态矩阵验收。发现偏差按设计/实现/交接/平台/证据归因；修 bug、改设计或补证据；Polish Loop 合并进现有打磨/修复流程，不另建工具 | `verification-report.md`（工程验收/设计验收分开、Native Craft Acceptance 矩阵、缺陷与复验）、`coverage.json`（义务/证据/缺陷/候选绑定）、真机截图/录屏或关键帧/操作观察/日志、`handoff/baselines/motion/`（适用时）、经验回流 | 每项义务按证据类型记 PASS/FAIL/NOT_VERIFIED/NOT_TESTED/N/A；设计规格/HTML/原生实现/真机验证分别记录；缺少真机动态证据时相关体验不得 PASS；任何核心适用义务 FAIL 或 NOT VERIFIED/未测时整体不得 PASS；修复需绑定新候选/同条件复验；未测写 NOT VERIFIED 与缺什么；不用代码量/测试数/视觉百分比替代设计结论 |

### 4.1 SG3 两维的关系与非替代性

- **SG3-A** 回答：“这个产品视觉和任务层级在 HTML 原型层是否成立，是否值得作为设计方向？”它不能回答：“Android 上的按压/滚动/返回/系统适配/触感是否成立？”
- **SG3-B** 回答：“选定方向的平台行为、组件语义、状态/交互/动效/触感/适配是否被设计成可实现、可验收的契约？哪些还是空泛说法或网页惯性？”它不是跑 APK 验收，也不是工程实现评审；未实现行为只可标“设计规格已定义”，不得标“原生已验证”。
- 两条结论互不替代，但共享核心任务失败时必须联动阻断相关设计意图；避免 A 通过视觉截图、B 通过抽象检查，最后共同放过违反核心任务的结果。

---

## 5. 设计真源和 HTML 定位

### 5.1 真源与约束层级（采纳 CONSULT 的修正）

GPT 指出不能把五层全部叫“真源”；本方案采用以下分层：

1. **上位约束（用户/项目权威）**：产品目标、业务不变量、合规/广告/隐私边界、用户选择的方向。不可被设计程序、契约或工具擅自改变。
2. **规范层（设计真源）**：选定方向的设计意图 + 冻结的 Native Design Contract。它把产品意图转成可观察的设计义务、组件/状态/交互/动效/触感/适配规则与允许偏差。契约是工程实现和设计验收的规范依据。
3. **有适用范围的设计参考**：HTML 原型及真实渲染截图/交互模拟。它证明“HTML 原型层”的视觉与可交互表达，可作为契约中某些视觉属性（层级、色彩语义、字体角色、组件表达、密度关系等）的参考；只有被契约/批准的基线明确引用的属性才构成设计约束，未被引用的 DOM/像素细节不是工程义务。
4. **实现层**：原生代码、组件树、页面结构、资源与工程测试。由 ZCode 负责技术选型和实现，必须满足契约中的结果性义务。
5. **观察层**：AGP/APK、安装、真机截图/录屏/运行断言/触感观察/日志。它支撑或推翻关于真实体验的声明，也可以揭示需要修订契约的设计问题；它不能自动把当前实现变成正确规范。

### 5.2 HTML 的保留与降级边界

- **保留**：六候选/三方向门、三份完整 HTML 初稿、真实截图、每方向一轮打磨、用户选择、SG2 高保真原型、SG3-A 视觉评审、HTML baselines、`check-ui.mjs`/`design_lint.py`/`offline.py` 等现有能力都不删除。HTML 仍是早期视觉探索与可比沟通的高效媒介。
- **降级**：HTML 不再是“原生唯一目标”或“最终验收基准”；HTML 截图不能证明 Android dp、insets、字体缩放、系统行为、触控反馈、动效/触感；`baselines/` 从“实现端按像素复刻的答案”改为“契约指定视觉属性的参考/对意图负责，不对像素负责”。不再以“与 HTML 截图相似”作为唯一或主要原生质量判据。
- **冲突处理**：
  - 产品意图/契约与 HTML 冲突：以产品意图/契约为准，不允许实现端默默照截图或默默改契约。
  - HTML 真实渲染发现更好的视觉/交互表达：回写契约并版本化（记录原值/新值/理由/受影响 Intent），不得事后用“参考 HTML”合理化不符实现。
  - 真机平台约束迫使调整：记录为契约允许的平台偏差或修订契约；未记录、未批准的偏差按缺陷或设计问题处理。
  - 原型与规格动效冲突（如 STILL 的 240ms 目标 vs “系统默认”）：SG4 前必须明确裁决并写入同一 Intent；未裁决核心冲突阻断冻结。

---

## 6. Native Design Handoff 方案

### 6.1 定位与文件布局

不新建第二套交付包。继续使用 `handoff/` 七件套与 `baselines/`，在 SG2 起草、SG3-B 审查、SG4 冻结同一份 `handoff/native-contract.json`（结构索引与义务主源）；七件套文档负责展开说明与表格，**同一规范值只维护一处**，JSON 用引用/覆盖指向共享规则与 Markdown/资源，不重复搬运数值。

建议结构（摘要，实施时以 schema 与测试锁定）：

```json
{
  "schema": "designwise-native-contract/v1",
  "version": "0.1.0",
  "status": "draft|reviewed|frozen",
  "platform": "android|ios|multi",
  "direction_ref": "direction-approved.md + sha256",
  "scope": ["P01", "P02", "P14", "..."],
  "metadata": {"device_baseline": [], "target_versions": [], "font_scales": []},
  "shared_rules": {
    "platform_baseline": [],
    "component_state_policy": [],
    "typography_and_scaling": [],
    "motion_policy": {},
    "haptic_policy": {},
    "adaptation_policy": {}
  },
  "intents": [
    {
      "id": "NC-P01-02",
      "scope": ["P01", "X01"],
      "type": "page|flow|component_family|transition|adaptation|custom_component|state",
      "coverage_domains": ["component_map", "states", "interaction", "navigation"],
      "task": "…",
      "invariants": ["…"],
      "observable_pass": ["…"],
      "rule_refs": ["shared_rules.motion_policy"],
      "overrides": {"motion": {"…": "…"}},
      "forbidden_substitutions": ["…"],
      "allowed_deviations": ["…"],
      "custom_component_intent": {"z_order": [], "hit_test": [], "drawing": []},
      "evidence_requirements": [
        {"claim": "…", "required": ["device_screenshot", "screen_recording"], "required_before": "SG6"}
      ],
      "na": []
    }
  ],
  "references": {"baselines": [], "docs": [], "assets": [], "coverage": "coverage.json"}
}
```

### 6.2 十类必选覆盖域（契约整体覆盖，不要求逐 Intent 平铺）

| # | 覆盖域 | 契约必须回答 | 承载/展开 |
|---|---|---|---|
| 1 | 页面/组件映射 | 每个核心页面/状态的关键组件：语义角色、目标平台表达（原生控件/自定义/组合）、选择或自定义理由、禁止的廉价替代、允许实现自由、对应证据 | `intents[].type` + `component_map` 字段/表；`design-tokens.md`/`structure.md` 展开，不用旧视觉退役清单替代 |
| 2 | 状态矩阵 | 页面/组件的默认、空、加载、错误、权限、禁用、选中、提交中、完成、数据不足等适用状态；每个状态的外观/主操作/下一步/恢复；不适用的状态有理由 | `intents[].states`/`states-interactions.md`；区分“设计规格有”与“原生已实现/真机已验证” |
| 3 | 交互行为 | 点击/长按/滑动/拖拽/展开/选择/提交等触发、结果、反馈、撤销/恢复、边界与假控件禁止 | `intents[].interactions`/`states-interactions.md` |
| 4 | 导航/返回规则 | Tab/页面/栈/弹层/手势/系统返回/预测性返回、焦点/键盘/状态保留、关闭与恢复路径、滚动容器与可达 | `intents[].navigation`/`states-interactions.md`/`adaptation-a11y.md` |
| 5 | 动效规格 | 每个适用动效/转场的触发、起止、时序（时长/缓动或平台默认理由）、中断/重复/减少动态、性能/证据要求；明确禁用替代；区分“需要参考演示”与“平台默认可明确规则化” | `shared_rules.motion_policy` + `intents[].motion`/`motion-design.md`/`baselines-and-motion.md`；`baselines/motion/` 仅在需要参考演示时强制 |
| 6 | 触感规格 | 哪些动作适用（确认/选择/完成/错误等）、触感类型/强度或平台映射、系统关闭/不支持时行为、哪些不适用（N/A+理由）、证据方式（真机观察） | `shared_rules.haptic_policy` + `intents[].haptic`；不得默认所有点击都震 |
| 7 | 字体/无障碍规则 | 字体角色/字号 sp/行高/数字等宽、1.0–2.0 字体缩放替代形态、触控 ≥48dp、content description/焦点顺序/对比度/色盲冗余、非颜色状态提示 | `shared_rules.typography_and_scaling` + `intents[].a11y`/`adaptation-a11y.md` |
| 8 | 系统栏/平台适配 | status/navigation bars、edge-to-edge、insets、手势条、键盘/IME、深色、横竖屏/小屏、返回/焦点、系统控件差异与允许偏差 | `shared_rules.adaptation_policy` + `intents[].adaptation`/`adaptation-a11y.md` |
| 9 | 自定义组件设计意图 | 仅对影响结果的自定义/自绘组件：绘制层/层级 z-order、命中/命中优先级、状态/尺寸/焦点、绘制/动画约束、失败/大字体行为 | `intents[].custom_component_intent`/`native-platform.md`/`native-composition.md`；不要求每个 View 都写 |
| 10 | 验收证据要求 | 每条核心义务要求什么证据来支持什么声明：静态截图/录屏或连续帧/运行断言/触感观察/日志；绑定候选、设备、系统、字体档、场景/状态；NOT VERIFIED/N/A 条件 | `intents[].evidence_requirements` + `coverage.json` 增量验收记录 + `verification-report.md` |

### 6.3 作用域、继承、N/A 与冻结规则

- **分层而非平铺**：共享规则承载平台默认行为、组件族状态、字体适配、动效/触感策略；页面/流程/组件/转场只写自己的不变量、例外和证据。标准条目可通过 `rule_refs` 继承，仅在有真实例外时覆写，避免每 Intent 复制十列造成大量假 N/A。
- **适配性判定**：不能因为“还没想清楚”写 N/A；N/A 必须写理由（产品规则排除、平台无此能力、非本轮范围等）。`core` Obligations 必须有可观察通过条件；批量 N/A 试图消除义务时 SG3-B/SG4 阻断。
- **核心与标准**：核心页面/核心流程/关键组件/关键转场/高风险适配必须有完整契约记录；非核心条目可继承共享规则或最小记录，但必须能在 `coverage.json` 中找到，不得静默从冻结集合消失。SG0 定核心范围，SG2 展开义务，SG4 冻结必验集合；SG6 从冻结集合生成待验项，**不能只按已实现/已截图的条目定义分母**。
- **冻结与变更**：SG4 冻结 `version`、scope、义务集合、引用快照；后续修改记录原值、新值、原因、批准依据、受影响 Intent，并使受影响的评审/验收结论重新进入待确认状态。修正规格与接受实现偏差必须区分。
- **SG4 不要求 APK**：设计契约与参考演示/规格足以冻结；真实设备运行证据由获授权的 SG5/SG6 产生。

### 6.4 契约强制阻断规则与检查器边界

`scripts/check-deliverables.py`（或同职责检查器）在阶段 4/6 必须对结构性问题报 error 并阻断对应 PASS：

1. `handoff/native-contract.json` 缺失、schema 无法解析、元数据/版本/方向引用无效、核心范围为空或核心 Intent 缺失；
2. 十类覆盖域中，属于本次范围的核心义务没有覆盖，或 `coverage_domains` 无法解析到合并后的 shared/intent 规则；
3. 核心 Intent 缺 `observable_pass`、缺证据要求、`rule_refs` 指向不存在/已变化版本，或存在未裁决核心规则冲突（例如动效目标与平台默认冲突）；
4. 无理由 N/A（空字符串/通用“不适用”不算理由）或试图用 N/A 覆盖已明确适用的核心行为；
5. 契约要求参考动效演示（`evidence_requirements`/motion policy）但 `handoff/baselines/motion/` 缺失或为空；平台默认动效在契约中有明确规则且不要求演示时，不应仅因空目录被误判；
6. 证据绑定候选变化/错误状态/旧截图/HTML 截图冒充原生设备证据，或缺少必需里程碑证据；
7. 结构校验只保证“存在、可解析、引用完整”，**不判断视觉好坏、不判断动效方向、不推断触感、不把结构通过当设计通过**；语义完整性由 SG3-B、SG6 Critique 与 ZCode 判断。

---

## 7. Native Critique 与 Polish 方案

### 7.1 SG3-A / SG3-B 双维评审

- **SG3-A（HTML/产品视觉设计质量）**：在真实渲染截图上按 App 十问、六维、构成关系、App 三项、原生质感参考清单评审；覆盖任务优先级、首眼信息、阅读顺序、操作显著性、数据表达、状态完整性、品牌一致性、字号/对比度/大字体/触控尺寸。SG3-A 的“通过”只代表 HTML 原型层质量与设计方向表达，不能写成 Android 原生体验通过。
- **SG3-B（原生体验与平台可行性）**：按契约逐 Intent 审查平台语义/组件选择/自定义理由、状态矩阵、交互行为、导航/返回/滚动、动效/触感、系统适配、禁用替代和证据要求；检查 HTML 模拟是否只是静态表现、有没有未定义的原生行为、是否把网页惯性强加给 Android。可通过真实平台参考、现有代码约束、契约样例和必要的局部可行性验证辅助；**不需要也不要求每个方向做 APK**。
- 结论记录：SG3-A 记录缺陷/严重度/改后证据；SG3-B 记录契约缺口/阻断项与“规格已定义/待验证”。两者分别给出的结论不得互相替代；核心任务层级等共享问题同时影响两边时必须联动阻断，避免各自通过后整体放行。

### 7.2 SG6 Native Design Critique

1. **冻结分母**：从 SG4 冻结的 Intent/核心义务集合与 `coverage.json` 生成 SG6 待验项，不以“已经实现了什么/截了什么图”反推验收范围；范围变更必须有显式理由与契约版本记录。
2. **候选与场景绑定**：每个验收声明绑定候选（APK SHA-256/build.id）、契约版本、设备/OS/屏幕、字体档、数据/状态、操作路径与证据来源。旧候选截图、不同状态截图、HTML 基线、简单点击 JSON 只能支持其实际覆盖的命题。
3. **两类证据分开**：
   - **静态视觉证据**：真机同状态/同设备条件截图，支持视觉层级、材质/空间、排版/数据表达、组件比例、裁切/遮挡、字体档可达性等静态命题。
   - **动态交互证据**：录屏或可复核首/中/末帧序列、真实操作观察，支持转场方向/时序/中断、Tab/页面切换、底栏可见性、弹层拖拽/返回、滚动、按压反馈、减少动态等动态命题。
   - **触感证据**：独立真机观察/适当设备证据；录屏不能证明触感，grep 不到动画/触感调用也不能证明系统控件没有默认行为；触感系统关闭/设备不支持需记录。
   - **运行/日志证据**：点击断言仅支持被断言动作的实际结果；工程测试/构建成功支持工程事实，不自动支持设计体验结论。
4. **整体任务走查 + 负面判断**：除逐义务验收外，SG6 保留一次不被字段完成率替代的整体任务走查（入口→主任务→反馈→返回/恢复），要求每条负面判断定位到场景、感知现象与用户影响；允许发现契约未预见的问题并回写缺陷/契约修订。
5. **七维是审查视角而非每页 7×5 强制矩阵**：用 Visual Craft、Native Feel、Interaction Craft、Motion Craft、Component Craft、Accessibility、Device Adaptation 组织问题；一条验收义务可关联多个维度，但结果和缺陷只登记一次；Native Feel 用于整体平台连贯性判断，不作为含义不清的兜底分数。

### 7.3 Native Polish Loop（合并，不新建模块）

合并进现有 `polish-loop.md` 与 SG6 修复循环：

- **归因分类**：设计意图/规格问题（回 SG2/SG4 修订契约或方向）、实现问题（交 ZCode 修复）、交接引用失效（补契约/引用）、平台允许偏差（记录理由与边界）、证据不足（补取证，不先改代码）、真实缺陷（按严重度修）。不把设计缺陷用局部实现补丁掩盖，也不把证据缺口写成缺陷或反过来。
- **修复/复验闭环**：一条义务 → 缺陷记录（`coverage.json` 顶层 `defects` 或既有 defect ledger，不新建第二账）→ 修复/契约变更 → 新候选构建（在获授权实施阶段）→ 同条件复验 → 更新里程碑/证据。修复必须绑定最终候选，旧 PASS 不能沿用。
- **迭代节奏**：按最伤缺陷/核心任务优先，不追求“多打磨几轮”；致命/核心义务未解决不能因其他项通过而整体 PASS；停止条件仍是可观察问题清零或明确剩余风险，而不是固定轮次或分数。
- **工具边界**：不新增独立 native polish 工具；沿用 `polish.py`/`check-ui.mjs`/现有截图/记录方式，SG6 原生证据在授权真机入口采集；不存在/未授权真机则如实 NOT VERIFIED/PARTIAL，不伪造。
- **经验回流**：SG6 的共性原生问题可按既有 `learn.py`/`evolution.md` 回流，不破坏现有外观账唯一入口。

---

## 8. Native Craft Acceptance 标准

### 8.1 七个维度

| 维度 | 核心问题 | 典型通过依据 | 失败/阻断信号 |
|---|---|---|---|
| **Visual Craft** | 视觉层级、版式、色彩/表面关系、字体与数字表达、构图与节奏、品牌一致性是否成立 | 同状态真机截图；SG3-A 视觉评审；跨页对照 | 首眼主角错误、层级压平、数据不可读、视觉失真/裁切、跨页语言断裂 |
| **Native Feel** | 去装饰后导航/任务结构是否成立；平台行为、空间层级、密度、触控/手势/系统返回/弹层是否符合平台任务；有无网页默认结构痕迹 | 真机静态 + 动态操作/转场/返回/滚动/弹层证据；SG3-B + SG6 任务走查 | 导航/返回不符合平台、底栏/系统栏遮挡、卡片堆/网页 Dashboard 结构、弹层像全屏网页、触控反馈缺失；注意：不是以控件 API 类型判分 |
| **Interaction Craft** | 点击/滚动/展开/选择/提交/取消后的结果是否符合预期；状态可达、恢复、上下文保留、无死控件/假控件 | 真机交互观察/运行断言 + 状态截图；SG2/SG4 交互契约 | 点击无反馈/结果不符、假开关、无法返回/取消、失败无恢复、状态丢失、入口不可达 |
| **Motion Craft** | 动效是否有目的、方向正确、时长/缓动符合契约、可中断/可重复、尊重减少动态、无假进度/锁输入 | 录屏或关键帧；必要时运行时/动画参数记录；契约 motion policy | 转场方向错、超过预算/锁输入、无法中断、减少动态无效、动画掩盖加载失败、无理由的平台默认与契约冲突 |
| **Component Craft** | 关键组件语义/形态/比例/层级/命中区/自绘组件行为是否符合设计意图；禁止替代是否被违反 | 组件映射逐项核对；真机截图/操作；自绘层级/命中证据 | 组件降级替换（如分段 gauge→单值 ProgressBar）、层级/命中错误、自绘组件比例/状态不对、状态层/触感缺失 |
| **Accessibility** | 字体缩放 1.0–2.0、对比度、触控 ≥48dp、content description/焦点顺序、色盲冗余、减少动态 | 各档截图/实际可达测量；无障碍检查/树/焦点记录；手动对比度数据 | 大字体裁切/重叠/按钮不可达、对比度不足、焦点顺序混乱、仅靠颜色表意、屏蔽系统缩放/fontScale 硬塞 |
| **Device Adaptation** | 目标设备/屏幕/系统版本/深色/edge-to-edge/insets/键盘/系统栏/手势条/横竖屏/权限异常适配 | 设备矩阵截图/操作/insets/键盘/系统返回/大字体等证据 | 系统栏遮挡、底栏被手势条遮挡、键盘遮按钮、超出屏幕不可滚、不同设备/系统版本崩溃或不可用 |

### 8.2 五类状态必须分开记录（不是互斥枚举）

为同时满足任务要求和证据真实性，**每条维度/义务记录以下并行轴，不合并成一个状态词**：

| 状态轴（用户要求必须区分） | 允许值 | 证明对象 | 不能推出什么 |
|---|---|---|---|
| **设计规格已定义** | defined / missing / N/A + 理由 | SG2/SG4 的契约与可观察条件是否存在 | 不能推出 HTML 或原生已实现，更不能推出真机通过 |
| **HTML 原型已验证** | verified / not_verified / N/A + 理由 | HTML 原型层的视觉/交互模拟是否有真实渲染/点击证据 | 不能推出 Android dp/原生组件/系统行为/触感通过 |
| **原生实现已完成** | done / partial / not_started / N/A + 理由 | SG5 代码/资源中是否有对应实现定位和实现说明 | 不能推出运行正确或体验合格；复用旧布局也算实现但需证明意图 |
| **真机已验证** | pass / fail / not_tested / N/A + 理由 | SG6 最终候选在真机上的对应证据是否实际观察且结果如何 | **真机已验证不等于通过**：可以 pass 也可以 fail；旧候选/错状态证据不能支持当前候选 |
| **NOT VERIFIED** | 适用/不适用标记 | 对某条必需声明缺乏足够有效证据的结论标记（可与其他轴并列） | 不能当作通过，也不能被“规格已定义/HTML 已验证/代码已就位”抵消 |

并在每条设计义务的验收结果上使用 **PASS / FAIL / NOT_VERIFIED / NOT_TESTED / BLOCKED / N/A**（N/A 必须有理由；BLOCKED 需记录阻塞原因）。说明：

- “设计规格已定义 / HTML 已验证 / 原生已实现 / 真机已验证”是不同对象的事实，**可以同时成立**；NOT VERIFIED 是某条声明证据不足的结论标记，不是第五个互斥状态。因此采用并行轴而非单一互斥枚举，既保留任务要求的状态区分，也能表达“真机已验证但失败（FAIL）”。
- 任一适用核心义务存在 FAIL，或声明原生体验通过所需的核心动态/触感/适配证据缺失（NOT VERIFIED/未测）时，整体原生体验结论不得 PASS；布局 `device.<scale> pass` 只支持该档布局事实，不等于 Native Feel/Interaction/Motion Craft 通过。
- 汇总只报告各状态数量、阻断缺陷、证据缺口与未验证项，**不使用平均分、总分或“整体 80%”隐藏严重缺陷**；致命项与核心义务阻断优先。

### 8.3 证据能力与绑定规则

| 证据类型 | 可支持 | 不可支持 | 绑定要求 |
|---|---|---|---|
| 真机静态截图 | 同条件/同状态布局、层级、字体/裁切/对比度、组件形态/比例、静态状态 | 转场/滚动/按压全过程/触感/未展示状态 | candidate APK sha/build、设备/OS、font_scale、状态/数据、滚动位置、采集时间/路径 |
| 录屏/关键帧序列 | 转场方向/时序/中断、弹层开合/拖拽、Tab/页面切换、滚动、按压反馈、减少动态 | 触感、未出现状态、超过录制精度的时序声明 | 同上 + 操作脚本/起止条件、帧时间戳/关键帧 |
| 运行断言/操作观察 | 实际执行的动作结果、路径可达、状态变化 | 未断言的视觉/体验质量、触感 | 候选、设备、操作路径、期望/实际、日志/证据路径 |
| 触感观察 | 特定动作触感有无/强弱分级、系统关闭/设备不支持 | 视觉/布局/动效其他方面 | 设备/系统、触感开关、动作、观察记录/录屏可辅证但需说明观察方式 |
| 源码/资源静态分析 | 实现事实、组件/资源存在、阈值/布局风险线索 | 真机行为/视觉质量/动效实际表现；不能证明系统默认行为不存在 | 文件/行号/候选版本；作为 advisory 或待验证线索 |
| HTML 截图/点击 JSON | HTML 原型层视觉/交互模拟 | Android 原生体验、dp/insets/系统返回/触感 | HTML 构建/版本/浏览器与视口，不得填原生 device 证据字段 |

---

## 9. STILL 历史案例回放

> 以下是对历史证据的 **4.1 方案回放**（分析性反事实），不是新的真机验证，不修改计步器项目、历史设计产物或原 REVIEW；所有动态/触感结论仍为 NOT VERIFIED。截图引用来自本地 Git 忽略评审记录中的评审对照图（原图来自 STILL 证据目录）；现场源码/报告事实见第 2 节。

### 9.1 历史证据边界

- **Home**：HTML `prototype/screens/home.png` 为 4,280 步示例数据；最终 APK `device/screens/home-final-1.0.png` 为 MI 6 零步状态（0 步、目标 8,000、0%）。两者状态/数据不同，不能直接做像素级同态结论；可见共同特征为巨数读数、细进度带、三列指标、旅程承接和四 Tab；最终原生零步态有一枚全宽实心苔绿 CTA，旅程卡底部被底栏/屏幕边缘截断（是否可滚动可达需交互证据，不能只凭截图断言永久遮挡）。`fragment_home.xml` 有小改（11+/20-），旧 Night Atlas 注释仍在。
- **Stats**：HTML `prototype/screens/stats.png` 是示例数据（顶部日/周/月 → 指标胶囊 → 本周总步数/日均 → 折线趋势 → 今日概览）；最终 APK `stats-final-1.0.png` 为零数据（顶部指标切换 → 今日概览 → 日/周/月页签 → 空态卡/CTA）。数据状态不同不能判断趋势图质量，但**信息顺序差异可直接观察**：周期/指标/趋势/概览的层级与顺序不同于报告声称的“达成”；`fragment_stats.xml` 从基线到交付 **0 改动**，与 `verification-report.md` §3 把 `fragment_stats.xml` 写成已 token/字体更新的表述冲突。
- **Privacy overlay/page**：HTML `prototype/screens/privacy.png` 为整页式（顶部品牌行/标题、提示带、说明区、了解更多、协议链接、实底同意、文字拒绝）；最终 APK `privacy-final-1.0.png` 为黑色背景上的居中圆角卡（圆点/标题/说明/提示带/了解更多/链接/实底同意/描边拒绝）。差异可直接观察，但没有冻结契约说明它是允许的平台/形态适配还是偏离；列表滚动、展开、返回、焦点、进入退出动效、触感均无最终候选动态证据，全部 **NOT VERIFIED**。已有 1.0–2.0 隐私静态截图证明该页面在这些字体档下操作区可见（报告记载），但不证明动态或触感通过。
- 历史 `verification-report.md` 结论本身是工程/设计/整体 PARTIAL，且明确无录屏/动效证据；本次不把它改写成 PASS，也不因 4.1 回放而重新裁定旧 REVIEW。

### 9.2 六个回放问题的回答

#### 问题 1：如果 4.1 被使用，STILL 在 SG1 会多出哪些原生设计判断？

- **Home**：SG1 方向卡必须明确核心任务不是“展示大数字+卡片”，而是走路中 1 秒确认真实步数/目标/下一步；必须回答主读数在不同数据态（零/有进度/达标/异常）如何保持唯一主角、零步态主操作应处于内容流还是固定拇指区、进度带是纯信息表达还是可交互、旅程承接是否与主任务竞争、底栏/insets 如何不压住最后内容、以及大字体下读数/指标/CTA 的替代形态。平台行为底线（返回/滚动/触控/系统栏/状态）在探索前确定，但具体视觉语言仍由三方向自由探索。
- **Stats**：SG1 必须用代表任务叙事定义“看当前周期/切换指标/看趋势/看概览”的先后与反馈，先确定用户为什么来、一次切换改变什么，再探索视觉；不得把 HTML 顶部周期→指标或另一套顺序当作无需说明的默认。需要给出周期控件与指标切换各自的平台组件语义、选中态/空态/切换结果、可触摸区域和数据不足时的解释。
- **Privacy overlay**：SG1 必须决定它是平台式整页门控、底部弹层还是可居中 dialog（以及为什么）；明确阅读区滚动、决定按钮固定/可达、系统返回/关闭规则、焦点与背景是否可交互、展开/链接跳转、1.0–2.0 字体下固定操作区、以及“同意/拒绝/了解更多”的层级和触感策略（若不适用说明理由），避免到实现时才在整页与卡片之间漂移。

#### 问题 2：SG2 如何定义原生组件、状态与交互？

- **Home**：为“今日步数读数”定义语义角色、系统衬线/等宽数字策略、字号角色与最大字号替代、数字刷新策略（步数真实值更新，是否允许 240ms 过渡需在契约中统一）；为进度带明确是平台 ProgressBar 还是自定义 ProgressView（若自定义，写厚度/圆头/轨道/进度语义/动画/无假进度/禁止替代与理由）；为主 CTA 定义零步/正常/完成/异常状态下的显隐、全宽胶囊/其他形态的组件选择与按压反馈、点击结果；为三列指标、旅程承接、底栏定义组件层级/点击区/大字体布局（三列转纵向等）；状态矩阵至少覆盖零步、正常、达标、权限/传感器异常、加载/读取失败、大字体 1.0–2.0；交互明确点击/滚动/回到顶部/切换 Tab/系统返回后的状态保留；触感只在确认/完成/错误等适用场景定义，不默认每次点击；动效明确步数/进度/按压/转场的平台默认或自定义与减少动态。
- **Stats**：为周期切换与指标切换分别选择平台语义（如 Tab/分段/过滤芯片），明确选中态、切换后内容更新/滚动位置、空态无记录时的说明与 CTA、图表加载/数据不足、日/周/月切换、点击图表详情入口、无障碍读取顺序；状态矩阵覆盖有数据/零数据/加载/错误/切换中/大字体；交互写清切换结果和恢复路径；动效写清切换/图表出现/减少动态。
- **Privacy overlay**：选择一个明确容器形态（page/dialog/bottom sheet）并定义滚动区与固定操作区、按钮主次与最小触控区、展开/收起“了解更多”、协议链接打开、拒绝确认、系统返回/关闭/重新进入、状态保留；状态矩阵覆盖 1.0–2.0、展开/折叠、链接返回、拒绝确认、权限/门控；交互与触感/动效给出适用/不适用理由；证据要求明确需要整页/卡片截图、展开/滚动录屏/操作观察和字体档可达证据。

#### 问题 3：SG3 如何发现网页感与原生质感/可行性不足？

- **旧 SG3 的盲点**：STILL `prototype-notes.md` 只按 HTML 截图评六维并把“原生可落地性”写成“布局/控件均可用 View XML + Material 实现”。这不是原生体验结论；它没有检查组件语义/状态/动效/触感/导航适配，也未验证旧布局作为“可复用”是否满足 STILL 意图。
- **4.1 SG3-B 的具体发现**：它会检查并指出：(a) Handoff 组件契约只有 token 概览/退役清单，没有逐页/逐组件映射与禁止替代；(b) 状态矩阵只有 5 段场景，无 pressed/selected/disabled/loading/focus 等交互状态；(c) 动效规格冲突/缺失（240ms 目标 vs 系统默认、无统一 motion policy）；(d) 触感无策略/无 N/A 理由；(e) 系统返回/insets/键盘/底栏/底部遮挡/滚动可达未定义；(f) HTML 全宽实心 CTA/居中/全页隐私与原生居中卡片等形态若无契约裁决，不能直接判定为合理适配或缺陷，必须列为待裁决；(g) Stats 的 HTML 阅读顺序与现有 layout 0 改动直接冲突，必须在 SG3-B/SG4 被阻断而非进入实现后标“达成”。SG3-A 同时继续检查 HTML 截图本身的视觉/层级问题；两者不能互相抵消。

#### 问题 4：SG4 如何避免错误 Handoff？

- 如果使用 4.1，STILL 当前这份 `handoff/` 在 SG4 会被阻断/退回，而不能通过“七件套齐全”：
  - 第 1 类组件映射不满足：`README.md` 指向的是 token 概览（主/次按钮、卡片、标题、步数、城市、启动页、按钮反馈）和旧 Night Atlas 退役清单，缺少按页面/状态列出的原生组件/行为/禁止替代/理由/证据，不能指导 `fragment_stats` 等页面的结构或交互实现；
  - 状态矩阵/交互/导航返回/触感/适配覆盖不足：`states-interactions.md` 只有 5 行场景，未形成页面/组件级状态和恢复路径；
  - 动效规格冲突未裁决且 `baselines/motion/` 缺失；在 4.1 下若契约要求演示而目录为空会阻断；若平台默认则必须写明规则、允许理由和所需原生证据，不能只写“系统默认”；
  - 十类覆盖域需整体覆盖：页面/流程、组件族、转场、触感、平台规则、自定义组件意图、证据要求必须能解析；缺核心项/无理由 N/A/断链引用阻断 SG4；
  - SG4 不要求 APK，但要求“工程端看完不需要回来猜状态/按钮/行为”的冻结契约；并让 `coverage.json` 的冻结义务集成为 SG6 的验收分母。

#### 问题 5：SG5 如何避免只换 token/圆角而不重建核心页面？

- 4.1 不按“必须改多少 XML/必须用 MaterialButton/必须重写多少行”判定，而是要求 **Intent-to-Code 映射**：每个核心 Intent 的实现位置（文件/组件/资源/函数）、复用/新增/调整说明、满足意图的机制、偏差及理由、关联验证项。旧结构可保留，但必须证明它满足当前任务层级、状态、交互和原生体验；不能以“代码可复用/测试锁住了/最小 diff”作为理由。
- **STILL 回放**：
  - `fragment_stats.xml` 0 改动意味着它仍继承旧结构；面对 4.1 的 Stats 契约（顺序、周期/指标语义、状态/交互）必须给出满足意图的映射或明确改造；报告里“周期→指标→趋势→概览达成”无法再仅靠零改动与静态截图成立。
  - `fragment_profile.xml` 0 改动、`fragment_home.xml` 11+/20-、`frag_journey_home.xml` 17+/18-等小改加大量 token/圆角/字体重映射，说明主要是局部表现和旧骨架保留；在 4.1 下，SG5 pre-device 检查会要求核心页面逐 Intent 说明结构/组件/状态/反馈是否保持、是否有依据保留，而不是把 `ds_colors` 别名和 `Ds.*` 样式替换当作全应用重构完成。
  - 旧 Night Atlas 注释残留、`MaterialButton/MaterialCardView` 未使用、自定义底栏、无显式 haptic/动效代码等只作为 **advisory 线索**（触发重点审查/证据要求），不作为机械失败阈值；真正阻断的是契约中的核心义务（任务结构、组件语义、状态、反馈、动效/触感/适配）未满足或无证据。
  - 构建成功、token 替换、圆角统一、测试通过都不能替代落地映射；若实现选择与契约冲突，必须记录为偏差并进入设计裁决或缺陷，不得自行宣布等价。

#### 问题 6：SG6 如何发现静态截图无法证明的交互问题？

- **可发现/无法证明的区分**：STILL 的 51 张静态截图 + 5 个简单 runtime JSON 只能支持已截图布局/被断言动作的有限命题，不能支持转场、按压/波纹/状态层、底栏遮挡后的滚动可达、ViewPager 手势、弹层开合/拖拽/系统返回、展开收起、减少动态、触感等。验证报告已如实说动效/体验 NOT TESTED；4.1 会把它变成对应义务的 NOT VERIFIED，而不是让页面因布局截图存在而整体无保留 PASS。
- **4.1 SG6 会要求/检查**：
  - Home：零/有数据/达标/异常状态截图 + 按压/点击 CTA 的实际反馈与结果录屏、滚动至底确认底栏不挡内容、数字/进度刷新（若有过渡）录屏与减少动态、触感观察（若适用）；
  - Stats：周期/指标切换前后录屏或连续帧、顺序与可见内容核对、空态/加载/错误状态、图表/概览切换后的滚动与状态保留、点击图表详情入口（若实现）；
  - Privacy overlay：1.0–2.0 截图之外，展开/折叠、滚动到底、协议链接打开/返回、拒绝/同意路径、系统返回与重新进入、焦点与背景可交互性、进入退出动效/减少动态、触感观察；无真机证据的一律 NOT VERIFIED，修复后按新候选复验。
- 这些是回放要求，不是声称历史已有这些证据；历史 STILL 的动态/触感质量保持 **NOT VERIFIED**。

---

## 10. 现有能力 KEEP/MODIFY/MERGE/RETIRE 清单

### 10.1 保留（KEEP）

| 能力/资产 | 决策 | 理由 |
|---|---|---|
| Huashu 专业设计体系（工作室角色、事实先行、设计语境、Form 五问、品牌资产协议、艺术指导、视觉 DNA、构成关系判据、六维） | **KEEP** | 有效设计核心，不因 Native-first 拆掉；在 SG0–SG3 继续使用 |
| 六候选 → 三方向门、三份 HTML 初稿+真实截图、每方向一轮打磨、用户选择/合法豁免 | **MODIFY**（保留机制） | 保留上游探索与用户决策权；每个方向补原生体验主张/代表任务叙事/风险，仍可用 HTML 表达；不由 GPT/脚本代选 |
| 92 风格库与样张（`design-styles.md`、`assets/style-specimens/`） | **KEEP** | 上游共享资产，不扩展、不重写、不强行纳入 4.1 改造 |
| Reference Board 与测量（`ref_board.py`、`ref_card.py`、`appstore_shots.py`） | **KEEP** | 真实参考与测量能力有效；原生参考按需使用，不新建平行板 |
| App Paradigms（`app-paradigms.md`） | **KEEP** | 作为屏幕原型/范式参考继续使用；不新增组件库或强制范式 |
| GPT Image / Prompt 共创 / 素材分档/生成记录 | **KEEP** | 4.1 不扩大到生图体系；SG0/SG2 中必要素材规则照旧 |
| 素材管理（`asset-manifest.json`、`asset_slot.py`、`series_check.py`、`edit_quality.py`、`fetch_images.py`） | **KEEP** | 与本案无关，不扩大范围；素材许可/消费者记录继续有效 |
| Showboard（`showboard.jsx` 等） | **KEEP** | 展示板仍用于三方向/核心屏比较；不成为原生验收依据 |
| App Store 设计工具（`appstore.md`、`appstore_render.py`、`appstore_shots.py`） | **KEEP** | 非本轮重构对象；仅继续按原规则使用 |
| offline 原型（`offline.py`） | **KEEP** | 原型交付能力保留 |
| Wikimedia 图片抓取（`fetch_images.py` 与代理配置） | **KEEP** | 数据/网络边界不变，不纳入 4.1 范围 |
| Design Lint（`design_lint.py`）与账本 | **KEEP** | 事实测量与外观账有效；不把 lint 分数当设计通过，不在 4.1 改其角色 |
| 经验回流（`learn.py`、`evolution.md`、`design_lint.py ledger`） | **KEEP**（调用点可补） | 继续唯一入口；SG6 原生经验可按原机制回流，不新建系统 |
| `check-ui.mjs`、`polish.py`、`check-android-layout.py` 的既有能力 | **KEEP** | 作为 HTML/原生事实采集与 advisory 工具；不将其机械输出升级为审美/体验裁决 |
| 既有工程/测试/构建基线与历史记录 | **KEEP** | 不改写历史 REVIEW/产物/APK/证据；4.1 版本化增量生效 |

### 10.2 修改（MODIFY）

| 文件/模块 | 4.1 修改方向 |
|---|---|
| `SKILL.md` | 重写 SG0–SG6 核心职责、SG3 双维、Native Design Contract、Native Craft Acceptance 口径、红线条 27 扩充；保持阶段编号与唯一权威 |
| `references/app-visual-workflow.md` | 展开新 SG0–SG6、SG2 契约起草、SG3-A/B、SG4 冻结阻断、SG5 Intent-to-Code、SG6 Critique/Polish |
| `references/workflow.md`、`routing-table.md` | 同步新入口/场景加载集合；避免两套流程；加入 native contract/verification 按需加载路线 |
| `references/directions.md` | 方向卡增加 Native 体验主张、代表任务叙事、平台可行性/最大风险；保留六候选/三方向门 |
| `references/native-platform.md`、`native-composition.md` | 强化“结果性平台行为 vs 组件外观自由”、任务/密度/状态/平台语义；将反网页清单改为语义检查，避免外形禁令 |
| `references/design-handoff.md` | 升级为 Native Design Contract + 既有七件套展开；定义十类覆盖域、作用域/继承/N/A/冻结、四类/扩展契约、禁止替代、允许偏差、证据要求；明确 SG4 不需 APK |
| `references/critique-guide.md` | SG3-A/B 维度边界；原生体验/构成/材质/组件/可访问性审查口径；去除以可实现性自评替代原生质量 |
| `references/polish-loop.md` | 合并 Native Polish Loop 与 SG6 修复归因/复验；保留 HTML 打磨为 SG3 活动 |
| `references/verification.md` | 增加 Native Craft Acceptance 七维、五类状态轴、证据能力矩阵、候选绑定、SG6 动态/触感/字体/适配要求；保持真机入口与真实证据底线 |
| `references/motion-design.md`、`visual-depth.md`、`android-implementation.md` | 补齐动效/触感规格在契约中的最小字段、减少动态/平台默认理由、材质/深度与原生落地边界；不新增平行模块 |
| `references/state-map.md`、`coverage.json` schema 与文档 | **增量/版本化**加入设计义务 Intent 索引、里程碑/状态轴、证据与候选绑定；保留现有页面覆盖与工程事实，不破坏历史结构 |
| `scripts/check-deliverables.py` | 增加 `native-contract.json` 结构校验、核心范围/N/A/引用/证据要求校验、适用时 motion baseline 缺失阻断；保留语义由人/GPT 判断；保持结构检查不等于设计通过 |
| 相关测试 `scripts/test_check_deliverables.py`、`test_skill_routing.py`、`test_prompts_contract.py` 等 | 同步契约 schema、阶段路由、负向样例、兼容旧任务行为；保持 `check-skill.py` 与全测试通过 |
| `scripts/check-motion.py`、`check-android-layout.py` | 可保持现有静态事实能力；仅在 schema 需要合法 motion 字段/报告关联时做最小增量，不把它们升级为体验门禁（check-android 仍 advisory） |

### 10.3 合并（MERGE）

| 能力方向 | 合并到 | 不新建 |
|---|---|---|
| Native Interaction Design | `states-interactions` 契约域 + `native-platform.md` + SG3-B/SG6 Interaction Craft | 不新建交互工具/框架 |
| Material & Depth Craft | `visual-depth.md` + `native-composition.md` + SG6 审查项 | 不新增材质库/强制 Material 模块 |
| Motion & Haptic Specification | `motion-design.md` + `design-handoff.md` 必填条件字段 + `check-deliverables.py` 结构检查 | 不新建动效平台/触感引擎 |
| Device-based Visual Validation | `verification.md` + SG6 矩阵 + `coverage.json` 证据记录 | 不新建独立截图/验证 App 或第二缺陷账 |
| Native Polish Loop | `polish-loop.md` + SG6 修复循环 + `coverage.json defects` | 不新建 native polish 模块/工具 |

### 10.4 退役（RETIRE，仅错误推理路径，不删有效资产）

| 退役对象 | 原因/替代 |
|---|---|
| 以“HTML 截图相似/与 baselines 像素接近”作为原生体验主要或唯一验收 | 改为契约对意图/可观察条件负责；HTML 仅支持其自身范围 |
| 以“布局/控件可用 View XML + Material 实现”作为 SG3 原生可落地性通过 | 改为 SG3-B 检查契约的平台语义/行为/状态/证据；可落地不等于体验合格 |
| 以“七件套文件齐全 / 组件等价契约写在 README / 旧视觉退役清单”视为组件等价契约完成 | 改为十类覆盖域 + 稳定 Intent 契约 + 结构阻断 + SG3-B 语义评审 |
| 缺失 `baselines/motion/` 仅 warning / 无录屏仍宣称动效体验通过 | 契约要求演示时缺失阻断；平台默认需明确规则与原生证据；无证据 = NOT VERIFIED/PARTIAL |
| 以“旧 layout 继承 + token/颜色/圆角/字体替换 + 构建/测试通过”当作设计落地或重设计完成 | 改为 Intent-to-Code 映射 + 旧结构复用理由 + 核心义务可观察结果；工程事实不替代设计结论 |
| 以代码修改量、布局更改数量、测试数量、组件 API 类型/数量、grep 零匹配、平均分/总分替代设计质量判断 | 改为义务级 PASS/FAIL/NOT_VERIFIED + 缺陷/证据缺口；旧布局零改动、旧注释、token 别名、Material/AppCompat 等只作 advisory 重点审查线索 |
| 把 `check-android-layout.py`/`check-motion.py`/`design_lint.py` 机械全绿当作设计通过 | 保持工具事实/advisory 定位；真实检查器只校验结构与完整性，不裁决审美/体验 |

---

## 11. P0/P1 重构范围

> 设计原则：P0 必须能闭合“设计意图 → 契约 → 实现说明 → 真机证据 → 修复复验”的最小链路；P1 只做深化、扩大覆盖与表达力。由于验收真实性需要动态/触感/设备证据最小规则，P0 会引入 P1 能力中 **最小、不可缺少的字段/证据条款**；完整交互模式/材质表现/动效库/设备矩阵扩展仍为 P1。不把基础验收真实性推到 P1。

### P0-1 Native-first Design 与设计真源/HTML 定位（SG0–SG2）

- **当前问题**：SG0/SG1/SG2 以 HTML 可见产物为主，原生行为/组件/交互思考后置；STILL SG3 只能用“可实现”评估原生；平台行为未成为设计约束。
- **目标能力**：SG0 平台语境与任务底线；SG1 每方向原生体验主张/代表任务叙事/风险；SG2 起草 Native Contract；HTML 定位为探索/视觉参考/模拟，不是原生唯一验收。
- **现有实现**：`design-brief.md` 模板、`directions.md` 三方向门、`native-platform.md`、`native-composition.md`、`app-visual-workflow.md` SG0–SG2。
- **修改文件/模块**：`SKILL.md`、`references/app-visual-workflow.md`、`references/directions.md`、`references/native-platform.md`、`references/native-composition.md`、`references/workflow.md`、`references/routing-table.md`、`design-brief` 模板/提示集（按影响）。
- **是否需新能力**：否；增强现有参考与阶段规则，不给每个方向新建原生工程/模板/工具。
- **可复用性**：高；保留六候选/三方向/HTML 初稿/截图/一轮打磨/用户选择；复用现有原生平台与构图参考。
- **流程影响**：SG0 新增 Platform Context/核心义务范围；SG1 方向卡与展示增加原生体验叙事（不改变用户选择权）；SG2 起持续维护 `native-contract.json` 草案。
- **验收方法**：负向样例检查“方向仅皮肤/没有平台行为/没有代表任务叙事/用 Material 外观锁死探索”是否被识别；三方向差异与用户选择门继续通过；契约草案覆盖核心任务状态。
- **风险/迁移**：可能过度约束视觉探索或滑向默认控件同质化；只约束结果性平台行为与任务结果，不预定视觉语言；旧任务按版本迁移，不重写历史。

### P0-2 Native Design Handoff 最小充分契约（SG2 起草→SG3-B 审查→SG4 冻结）

- **当前问题**：STILL Handoff 组件映射空泛、状态/交互/动效/触感不足、motion 缺失仅 warning、检查器只验文件存在；设计与实现靠猜。
- **目标能力**：现有 `handoff/` 升级为 Native Design Contract：`native-contract.json` + 七件套展开；十类覆盖域；稳定 Intent；shared rules 继承/例外覆写；N/A 理由；核心/标准分层；证据要求；冻结与变更传播；结构检查阻断。
- **现有实现**：`references/design-handoff.md`、`app-visual-workflow.md` SG4、`handoff/` 七件套、`check-deliverables.py`、`coverage.json`。
- **修改文件/模块**：`design-handoff.md`、`app-visual-workflow.md`、`SKILL.md`、`check-deliverables.py`、`coverage.json` schema/文档、`test_check_deliverables.py`、示例契约模板/提示集；`baselines-and-motion.md` 规则明确演示条件。
- **是否需新能力**：是（但仅为现有 Handoff 内的结构化契约 schema/校验与阻断规则，不是新交付包/新工具）。
- **可复用性**：高；复用七件套、baselines、现有检查器骨架与 coverage 验证；同一规范值只维护一处。
- **流程影响**：SG2 不再是先做完 HTML 再临时补文档；SG3-B 审查同一契约；SG4 冻结义务集合并生成 SG6 分母；缺失核心内容/无理由 N/A/引用冲突阻断交接。
- **验收方法**：负向样例（七件套齐全但无核心映射、核心义务漏入 coverage、动效目标冲突、无理由 N/A、空 motion 目录但未说明 N/A、HTML 截图填原生证据、旧候选/错状态、点击断言冒充转场）均不能获得对应 PASS；合法平台默认/有依据的旧结构复用可通过；`check-skill.py`、契约测试通过。
- **风险/迁移**：契约形式主义/字段膨胀；用 shared rules + 作用域 + 只保留能改变实现/验收决策的字段；按版本启用新语义，旧项目不强制、不重写历史证据。

### P0-3 Native Design Critique 与证据分层（SG3-B + SG6）

- **当前问题**：SG3 将“XML+Material 可实现”写成原生通过；SG6 只有静态截图/简单点击 JSON，缺动态/触感证据却仍可能被页面布局 pass 掩盖。
- **目标能力**：SG3-A/B 非替代双维；SG6 Native Craft Critique；七维审查视角；并行里程碑/状态轴（设计规格/HTML/原生实现/真机验证/NOT VERIFIED）；义务级 PASS/FAIL/NOT_VERIFIED/BLOCKED/N/A；证据能力与候选绑定；整体任务走查。
- **现有实现**：`critique-guide.md`、`verification.md`、`app-visual-workflow.md` SG3/SG6、`coverage.json` 证据/缺陷、真机验收规则。
- **修改文件/模块**：上述 references、`SKILL.md`、`app-visual-workflow.md`、`coverage.json` schema/validator、`check-deliverables.py`、相关测试与提示集；SG3-B 记录格式模板（复用现有记录文件/任务目录，不建审批系统）。
- **是否需新能力**：新增 Native Design Critique 评审维度与证据状态模型，但不是新工具/新 agent/新技能；复用现有评审/验收载体。
- **可复用性**：高；复用 App 评审、真机入口、coverage 证据/defects、截图/录屏采集与应用现有工具。
- **流程影响**：SG3 产出两条独立结论；SG6 从冻结义务集生成验收列表，静态视觉与动态交互分别判；无动态/触感证据时对应体验 NOT VERIFIED 并阻止原生体验 PASS；缺证/旧候选/错状态不能通过。
- **验收方法**：以 Home/Stats/Privacy 三切片和负向样例验证状态语义；真机纵向试点记录设计→实现→设备走查→缺陷→修复→复验；任何不充分声明不能获得对应 PASS，合法平台默认/有依据复用可通过。
- **风险/迁移**：证据采集成本/设备可用性/七维交叉；七维仅作 lens、一条义务只登记一次结果/缺陷；只要求声明所需证据（不要求所有义务录屏）；设备不可用如实 PARTIAL/NOT VERIFIED，不造证据。

### P0-4 Native Polish Loop（合并 SG6 修复/复验）

- **当前问题**：现有 polish-loop 围绕 HTML 截图打磨；SG6 修复循环缺少与契约 Intent/证据/候选绑定的原生设计归因和复验规则。
- **目标能力**：把原生缺陷归因为设计规格/实现/交接引用/平台允许偏差/证据不足；同一义务从缺陷到修复到新候选同条件复验；缺陷进既有 `coverage.json defects`，不新建第二账。
- **现有实现**：`polish-loop.md`、`verification.md`、`app-visual-workflow.md` SG6、`coverage.json` defects、`learn.py` 经验回流。
- **修改文件/模块**：`polish-loop.md`、`verification.md`、`app-visual-workflow.md`、`coverage.json` 缺陷字段使用规则/校验、可能需要的小幅测试；不新增独立工具。
- **是否需新能力**：否（合并增强既有 Polish Loop/SG6 修复机制）。
- **可复用性**：高；复用现有轮次记录、缺陷严重度、复验流程、经验回流。
- **流程影响**：SG3 仍是 HTML 视觉打磨主段；SG6 原生修复按契约义务和证据缺口做定向修复/复验；设计不合理回写契约，不能用实现补丁掩盖。
- **验收方法**：模拟一个核心义务 FAIL → 缺陷/根因 → 修复/契约修改 → 新候选证据 → 复验关闭；检查无 open 致命/证据缺口被 PASS 掩盖；保留平台允许偏差正例。
- **风险/迁移**：打磨膨胀/掩盖设计问题；保留停止判据与归因；P0 先验证字段和流程有用再扩展 P1。

### P1-5 Material & Depth Craft

- **当前问题**：`visual-depth.md`/`native-composition.md` 已有规范，但在 SG4/SG6 中原生表面/材质/深度/空间关系往往只靠 HTML 或主观描述，缺少可验收表述。
- **目标能力**：把材质/空间/深浅层级/组件比例/密度/跨页视觉 DNA 的判断深化为契约可观察项与 SG6 审查清单；不新增独立模块。
- **现有实现/复用**：`visual-depth.md`、`native-composition.md`、`critique-guide.md`；复用现有评审与截图/像素能力。
- **修改文件/模块**：`visual-depth.md`、`native-composition.md`、`critique-guide.md`、SG6 检查/提示集（视需要）。
- **新能力**：否（P1 深化）。
- **流程影响**：仅在有用时进入契约/评审，不为每页增加必填篇幅。
- **验收方法**：P0 试点中出现实际无法稳定裁决的材质/空间分歧时，能用新增准则判定；无证据收益则不扩展。
- **风险/迁移**：泛化为风格教条/外形禁令；按语义问题与用户影响判定，保留品牌/平台例外。

### P1-6 Native Interaction Design

- **当前问题**：交互行为在 STILL 只有场景描述，手势/滚动/弹层/返回/状态保留/中断恢复没有页面级契约或证据规则。
- **目标能力**：将既有 platform/state/interaction 规则深化到手势、导航栈/返回、滚动容器、弹层拖拽、长按/滑动、键盘/焦点、状态保留与失败恢复，并按声明匹配动态证据。
- **现有实现/复用**：`native-platform.md`、`states-interactions`、`motion-design.md`、`verification.md`；P0 已含最小状态/交互/动态证据闭合。
- **修改文件/模块**：`native-platform.md`、`states-interactions`/`design-handoff.md`、`app-visual-workflow.md`、SG6 检查清单。
- **新能力**：否（合并）。
- **流程影响**：按页面/组件适用的交互增强；不需要所有页面录屏，但声明的动态体验必须有匹配证据。
- **验收方法**：用典型手势/返回/弹层/状态保留正反例检验；评估是否减少真实缺陷或歧义。
- **风险/迁移**：交互模式过度规定/平台差异；保留 ZCode 技术实现自由与平台默认例外。

### P1-7 Motion & Haptic Specification

- **当前问题**：原型 240ms 目标与交接“系统默认”冲突未裁决；无 haptic policy；检查器仅静态扫描 HTML，无证据阻断。
- **目标能力**：在契约中明确动效/触感最小字段：触发/起止/时序或平台默认理由/中断/重复/减少动态/触感适用与 N/A 理由/证据要求；适用时补齐参考演示或明确原生证据计划；检查器验证结构与冲突。
- **现有实现/复用**：`motion-design.md`、`design-handoff.md`、`baselines-and-motion.md`、`check-motion.py`、`check-deliverables.py`；复用现有 motion tokens/演示/录屏。
- **修改文件/模块**：`motion-design.md`、`design-handoff.md`、`app-visual-workflow.md`、`check-deliverables.py`、相关测试/模板；`check-motion.py` 保持 HTML 静态事实定位（如需最小字段读取再评估）。
- **新能力**：否（合并，不建动效平台/触感引擎）。
- **流程影响**：SG2/SG4 对每个适用核心动作/转场写明策略；平台默认合法但需明确规则与原生验证；触感按动作适用而非默认全震。
- **验收方法**：负向：动效目标冲突、缺 motion policy、无理由 N/A、演示缺失但要求演示、触感证据缺失；正向：平台默认+明确理由+原生验证计划；减少动态/中断字段可检查。
- **风险/迁移**：过度动效/触感膨胀、演示成本；以证据声明必要性为限，不要求所有义务录制。

### P1-8 Device-based Visual Validation

- **当前问题**：STILL 静态截图与点击 JSON 无法覆盖动态/触感/多状态/大字体全页；证据缺口与候选绑定不够精细。
- **目标能力**：完善 SG6 设备视觉/体验验证协议：同状态/同候选/同任务证据、录屏/关键帧/触感观察/适配矩阵、证据能力声明与候选绑定、旧证据失效、NOT VERIFIED 处理；P0 已含最小证据规则，P1 扩展覆盖与效率。
- **现有实现/复用**：`verification.md`、`app-visual-workflow.md` SG6、`coverage.json` 证据/缺陷、宿主授权真机入口与现有测试工具。
- **修改文件/模块**：`verification.md`、`app-visual-workflow.md`、`coverage.json` schema/validator、`check-deliverables.py`、测试/证据模板；不建新的设备农场/截图框架。
- **新能力**：否（合并扩展），必要的最小证据模型已在 P0-3 实施。
- **流程影响**：SG6 从冻结义务生成验收集；静态/动态/触感/适配证据分列；缺证据不冒充通过；设备不在线/不支持如实 PARTIAL/BLOCKED/NOT VERIFIED。
- **验收方法**：负向：HTML 截图/旧 APK/错状态/点击 JSON 冒充动态/触感；正向：平台默认明确规则、同条件复验、合法旧结构复用；要求每核心义务至少一条有效同候选证据或明确 NOT VERIFIED。
- **风险/迁移**：真机/录屏/触感成本高、设备矩阵差异；先覆盖核心任务/关键风险，按风险扩展，不制造虚假证据或改变设备配置。

### P0/P1 明确不建设范围

- 不新建 DesignWise skill、独立 native skill、第二套 handoff 包、第二缺陷账/任务系统、独立审批流。
- 不提供或强制 Android 工程框架/模板生成器，不要求 Compose/MaterialButton/特定动画 API，不以代码行数/组件数量/截图差异百分比作门禁。
- 不要求 SG4 产出 APK 或真机截图（避免 SG4↔SG5 循环）；不重复 Android 工程能力。
- 不扩大 GPT Image、素材库、风格库、App Store 工具、Wikimedia 功能范围；不把 GPT/模型评审作为设计审批或新增 Provider。
- 不改写历史产物与已关闭任务；不把 4.1 规则追溯套到旧 REVIEW/APK。

---

## 12. Copilot CONSULT 原始结果及采纳判断

### 12.1 调用事实与身份核验（EXECUTED）

- 调用方式：正式 Copilot Skill 的 `scripts/copilot_sol.py consult`
- 咨询性质：**CONSULT（架构方案建议，不是新的独立 REVIEW）**；此前 REVIEW 原始记录保持 `PARTIAL`，未重复发起；本调用不是独立评审，不产出 review verdict。
- 请求材料：本地 Git 忽略的架构咨询材料（未纳入版本库；纯文本架构材料，按 Skill 显式 `--allow-text-visual --reason "本次为纯架构方案咨询，不涉及真实画面视觉裁决，无图像材料"`，`visual_review.satisfied=false`，不声称做过视觉评审）
- 输出记录：本地 Git 忽略的架构咨询输出记录（JSON / Markdown，未纳入版本库）
- `mode=CONSULT`，`schema=copilot-sol-consult/v2`，`problem_type=architecture`
- 请求模型/实际模型：`gpt-6.3-astra` / `gpt-6.3-astra`，`fallback_used=false`，`identity_valid=true`
- 推理：`reasoning_effort=high`、`mode=standard`；`reasoning_evidence=request+echo`，`upstream_echo_matched=true`（仅证明服务端接受参数，不等同独立验证上游实际算力）
- 零工具：`true`；尝试次数：1；延迟：179002 ms；结束时间：`2026-12-15T21:09:12+08:00`
- `request_key=d14da86050babd4163da9c89ae6e61f91587ab75375ec14d23eadd77916581f5`；`request_sha256=edcdc132fe1c7adfb72bbb49da8dd4f48ee32fcd775a7cef6759d8602e48ac63`；`materials_sha256=073c3a87aff85d258b8c348c761d4cdb2298a5a8c0554864429cad67bf9d9d75`；`reply_sha256=b5322df6f2d18d348b5d5046b05b7fe2384430477883729610ae88317708b268`；`response_id=resp_0a190cc38b029d28016b213b47214487d09d489f4afcaa9ba3`
- 核验：`copilot_sol.py verify --record ...` **exit 0**，`valid=true`，`problems=[]`，无 journal/身份异常（`ruling_valid` 不适用于无 verdict 的 CONSULT）。

### 12.2 原始结果要点（按记录原文归类，不夸大）

- **assessment**：建议采纳 Native-first 方向，但修改契约粒度、验收状态模型和 P0 边界；“真正解决结构性问题的不是增加原生设计文档，而是让关键设计意图在方向选择、工程实现和最终候选真机验收之间具有可追踪、不可被低等级证据替代的约束；当前提案尚未完全闭合这条链路。”
- **root_cause（INFERENCE）**：高置信度：设计意图在交接与验收之间丢失；高置信度：验收声明与证据能力不匹配；中高置信度：HTML 作为主要可见产物使设计偏向屏幕构图，但不能认定 HTML 必然导致网页感；中等置信度：旧结构继承可能固化问题，但布局未改/AppCompat/自定义 View 不是不合格充分条件。未新增 EXECUTED 证据，不改变原 REVIEW 的 PARTIAL。
- **recommendation**：单一路线——保留 Huashu 探索体系、阶段编号和既有交付目录；同一份渐进成熟的设计契约连接 SG2–SG6；升级现有 `coverage.json` 为按设计义务和最终候选索引的证据账；SG0 定任务与平台底线、SG1 验方向差异与平台假设、SG2 立可观察设计义务、SG3 分别判断产品视觉与原生行为设计、SG4 冻结规格、SG5 由 ZCode 自主实现并解释偏差、SG6 对最终候选做证据分层 Critique/修复/复验。若只能迭代一次，先以 Home、Stats、Privacy overlay 三类切片贯通，再扩展参考库/表现力指南。
- **challenges**：反对把平台行为先定理解为提前锁导航外形/组件库/动效风格；三方向仅换色换圆角不构成探索；每个方向至少给代表任务连续状态/交互叙事，允许高风险局部原生可行性验证（不要求每方向 APK）；反对把五层都叫真源；SG3-A 不只 HTML 制作品质；SG4 反对每条 Intent 平铺十类字段；SG6 反对五状态互斥枚举（前四项可同时成立，NOT VERIFIED 是证据状态，且该模型无法表达“真机已验证但失败”）；反对把 Native Interaction/Motion&Haptic/Device validation 的真实性最小部分整体放 P1。
- **发现（discoveries）**：① 验收范围可能被实现结果反向定义（应 SG0/SG2/SG4 定义务全集，SG6 不能只登已实现/已截图片段）；② 设计冻结后的变更传播缺规则（原值/新值/原因/批准/受影响 Intent/重新确认状态）；③ 视觉/产品可能被形式合规掩盖（SG6 保留不被字段完成率替代的整体任务走查）；④ 证据类型是证明不同命题而非简单高低等级；⑤ 兼容性若直接强制旧项目会重写历史状态；⑥ advisory 信号包括旧布局零改动/token 别名/组件类型/DOM-原生树相似度/默认动画/代码量/截图差异比例。
- **evidence_gaps（NOT_VERIFIED）**：Home/Stats/Privacy 的历史证据不能单独证明结构/首眼/反馈/单手操作/弹层行为等已满足新意图；51 张截图与 5 个 runtime JSON 是否逐件绑定最终候选缺少采集清单/设备配置/场景映射；现有 coverage.json 具体字段/消费方/迁移约束未在本次咨询材料中完整提供（需实施前调查）；尚无采用新契约后的对照结果、交接维护成本与评审一致性数据。
- **next_actions**：先调查 coverage/检查器承载能力与迁移；建立 STILL 三切片同状态/同候选/同任务历史证据链；制定三切片最小契约样例；负向样例优先验证门禁；一次真实原生候选纵向试点；以可证伪条件判断架构是否成立（Stats 明显违反层级仍通过/缺动态证据仍声明体验通过→否定契约；完整履约+充分真机证据仍稳定网页感→转向 SG1–SG3 视觉语言/交互范式；字段无收益且维护膨胀→缩减契约）。

### 12.3 ZCode 对 GPT 建议的逐项处置

| # | GPT 建议/判断 | 处置 | ZCode 理由与落点 |
|---|---|---|---|
| 1 | 保留 Huashu 体系/阶段编号/既有目录，单一渐进契约连接 SG2–SG6，不建平行包 | **ADOPTED** | 已写入 §3、§4、§6；升级 `handoff/` 内的 `native-contract.json` 与七件套，避免双包/双账 |
| 2 | 反对把五层全叫“真源”；产品不变量上位约束、批准意图+契约规范、HTML 有范围参考、代码实现、设备证据观察 | **ADOPTED** | 已改写 §5 层级；保留 HTML 三方向门/视觉证据能力，不把设备现状自动当规范 |
| 3 | 十类应是契约整体覆盖域，不是每条 Intent 平铺字段；共享规则继承、例外覆写 | **ADOPTED** | 已写入 §6.2/6.3；每条 Intent 只写作用域、不变量、可观察条件、差异/例外和证据 |
| 4 | 反对把五状态作为互斥枚举；NOT VERIFIED 是证据结论，且需表达真机失败 | **MODIFIED** | 用户要求必须区分五类状态，故改为**并行轴**：设计规格/HTML/原生实现/真机验证分别记录 + NOT VERIFIED 单列；另设 PASS/FAIL/NOT_VERIFIED/NOT_TESTED/BLOCKED/N/A 结果；详见 §8.2 |
| 5 | 验收记录增量进入 coverage.json，按义务和最终候选索引；保留布局覆盖与工程测试，不转成 Native Craft PASS | **ADOPTED（实施前先调查迁移）** | 已写入 §6/§8/§11/§13；保留旧覆盖/历史，版本化增量字段；具体字段消费方与迁移成本在实施第 0 步现场核实，当前标 NOT VERIFIED |
| 6 | coverage 不能只记已实现/已截图片段；SG0/SG2/SG4 冻结义务全集，SG6 从冻结集合生成待验项 | **ADOPTED** | 已写入 §4、§6.3、§7.2、§8；防止范围被实现结果反向定义 |
| 7 | 设计冻结变更传播规则：原值/新值/原因/批准/受影响 Intent/复审状态 | **ADOPTED** | 已写入 §5.2、§6.3；与动效漂移反例绑定 |
| 8 | SG3-A 不只 HTML 制作品质，要看任务优先级/层级/数据表达；B 看平台语义/可行性；共享任务失败联动阻断 | **ADOPTED** | 已写入 §4/§7.1；STILL 以 Stats 顺序和 Privacy 形态作回放案例 |
| 9 | SG1 保留三方向并增加代表任务入口→操作→结果→返回叙事与最大风险；允许高风险局部原生可行性验证，不要求每方向 APK | **ADOPTED** | 已写入 §4/§9；保留用户选择和视觉探索差异 |
| 10 | Intent-to-Code 最小映射，不逐 View；复用与新建同标准；不以文件量/API 类型/组件数/代码行数作门禁 | **ADOPTED** | 已写入 §4 SG5、§10.4、§11；旧布局零改动/token 别名等只作 advisory 线索 |
| 11 | 证据类型与声明匹配；静态/动态/触感不是高低等级；真机验证可失败；候选不匹配撤销当前通过 | **ADOPTED** | 已写入 §7/§8；证据能力矩阵与绑定字段；STILL 动态/触感标 NOT VERIFIED |
| 12 | 七维是 lens 而非每页 7×5 矩阵；一条断言可多维度但只登记一次结果/缺陷；Native Feel 不作兜底评分 | **ADOPTED** | 已写入 §7.2/§8.1；不出现单一总分 |
| 13 | P0 应包含决定交互/动效/触感/设备验收真实性的最小部分，不能全推 P1 | **ADOPTED（保留用户 P0/P1 模块标签）** | 保持用户要求的四 P0/四 P1 模块划分；P0-2/P0-3/P0-4 纳入最小交互/动效/触感/设备证据条款，P1-6/7/8 只做深化扩展；§11 已说明 |
| 14 | KEEP/MODIFY/MERGE/RETIRE：保留有效探索/外围工具；改阶段/交接/coverage/验收/检查器；能力归入既有载体；退役错误推理路径而非 HTML/旧布局/系统控件 | **ADOPTED** | 已写入 §10；明确不删 HTML、不删历史资产、不强制 Material |
| 15 | 负向样例优先验证门禁；三切片最小契约样例；先做真实候选纵向试点，再扩全部 reference/P1 | **ADOPTED** | 已写入 §11 P0/P1 与 §13 实施顺序；三切片取 Home/Stats/Privacy overlay |
| 16 | 实施前调查 coverage/检查器字段、消费方、迁移约束；STILL 历史证据绑定/采集元数据缺口；架构效果需实证 | **ADOPTED（作为未决调查/验证项）** | 已写入 §12.2/§14；本轮不修改源码、不新增历史验证结论；缺口保持 NOT VERIFIED，不把建议当已证实事实 |
| 17 | 七维中 Native Feel/Interaction/Component 存在交叉，建议合并归因 | **ADOPTED** | §7.2/§8 规定一条义务可挂多维但只登记一次结果/缺陷；Native Feel 仅整体平台连贯性判断 |
| 18 | 以五状态互斥枚举记录验收 | **REJECTED** | 与任务书明确要求区分五类状态冲突；且不能表达真机已验证失败。以 §8.2 并行轴 + 结果状态替代（见 #4），不是忽略问题而是改良实现 |
| 19 | 任何外形/控件类型禁令或机械阈值（如强制 MaterialButton/禁用胶囊）解决网页感 | **REJECTED（未被 GPT 建议，但本方案明确拒绝旧评审 F4 指出的风险）** | 形态需语义理由；允许自定义/品牌例外；只用契约结果与证据裁决 |

---

## 13. 迁移计划与实施顺序

> 本节是用户确认 4.1 方案后的下一阶段工程依据，**本轮不执行**。不修改 DesignWise 正式源码、测试、runtime，不修改计步器或历史产物，不重新构建/安装 APK。

### 13.1 版本与兼容策略

1. **版本化启用**：4.1 规则与 `designwise-native-contract/v1` 绑定；4.1 新任务/新阶段启用新语义。历史 4.0 任务与其记录保持原样，不改标、不重算历史 REVIEW/APK。
2. **兼容旧项目**：旧 coverage/旧手稿只产生缺口提示或显式迁移结果，不强制套用 4.1 新门禁导致历史状态被改写；若旧项目继续向 SG4+ 推进，由用户/项目选择迁移并生成新契约版本。
3. **增量 schema**：`coverage.json` 采用可选增量字段/版本门控（`native_contract_version` 或等价设计），保留现有 `device.<scale>` 布局证据、defects 与工程测试记录；不得把新字段反向解释成旧 PASS。
4. **回滚**：契约与 schema 版本化，保留 4.0 读取路径/兼容模式；在 pilot 发现字段无收益时按版本移除/降级，不破坏既有已记录证据。

### 13.2 实施顺序（每步完成后验证再继续）

**Step 0 · 迁移与检查器现场调查（P0，GPT investigation 项）**
- 现场读取 `coverage.json` 实际消费方、`check-deliverables.py` 阶段路径、状态汇总规则、相关测试/提示集与历史样本；形成“现有字段 → 新义务/里程碑字段”的映射与兼容方案。
- 明确增量落点、版本判定、旧任务不被误阻断的规则；不得凭本报告假设现有实现细节；未核实项保持 NOT VERIFIED。

**Step 1 · 最小契约样例与负向测试设计（P0，先于大改）**
- 为 Home（数据层级/关键反馈）、Stats（信息顺序/周期切换结果）、Privacy overlay（适用容器/弹层行为/返回）写三份最小 Intent 契约样例（作为待验证设计要求，不写成历史实现事实），并确认每个字段能改变工程决策/风险判断/验收结论，否则删除或上移共享规则。
- 建立负向样例集：七件套齐全但无核心映射、核心义务漏入 coverage、动效目标冲突、无理由 N/A、空 motion 目录且要求演示、HTML 截图冒充原生证据、旧候选/错状态、点击断言冒充转场、真机已检查但失败、旧组合法保留、平台默认动效有明确规则等。

**Step 2 · 规则与参考层更新（P0）**
- 按依赖顺序修改：`SKILL.md`（阶段/契约/验收红线）→ `references/app-visual-workflow.md`、`workflow.md`、`routing-table.md` → `directions.md`（Native 方向卡/叙事）→ `native-platform.md`/`native-composition.md`（结果性平台行为、语义检查）→ `design-handoff.md`（Native Design Contract 十域/继承/冻结/阻断）→ `critique-guide.md`/`verification.md`/`polish-loop.md`（SG3 双维、SG6 验收/Polish、证据能力）→ `motion-design.md`/`visual-depth.md`/`android-implementation.md`（P0 所需最小字段与边界）。
- 同一规范只维护一处；同步更新 `test-prompts.json`/提示契约若涉及；不扩大素材/风格/生图范围。

**Step 3 · 数据结构与检查器增量（P0）**
- 实现/更新 `native-contract.json` schema 校验与 `coverage.json` 增量字段/校验；扩展 `check-deliverables.py`：核心契约缺失/引用冲突/无理由 N/A/适用 motion 演示缺失时 error、阶段 4/6 状态汇总按新语义；保留语义评审由人/GPT 承担。
- 同步 `test_check_deliverables.py`、`test_skill_routing.py`、`test_prompts_contract.py` 等；保证负向样例失败、正向合法样例通过、旧格式不误伤。

**Step 4 · 三切片历史回放与纵向试点（P0）**
- 在不修改历史 STILL 产物/不重装 APK 的前提下，用新规则做只读回放/缺口标注，复核本报告 §9 的断言边界；验证当前 STILL handoff 会被正确阻断且不虚构历史验证结论。
- 后续经用户授权，对一次真实原生候选做纵向试点：设计→契约→Intent-to-Code→设备走查→缺陷→修复→新候选复验；记录视觉/操作/动态/触感/未验证项及新增维护工作。若试点显示字段无收益/维护膨胀，先缩减契约再推广；若充分履约+充分设备证据仍稳定网页感，转向 SG1–SG3 视觉语言/交互范式研究，不继续堆交接字段。

**Step 5 · P1 深化（按需）**
- 在 P0 有效性与维护成本有数据后，再深化 Material & Depth、Native Interaction、Motion & Haptic、Device-based Validation 指南/覆盖；只有能解释真实分歧或减少返工才加规则/字段。

**Step 6 · 正式验证与同步（获授权后）**
- 运行项目验证门：`python3 scripts/check-skill.py`、`python3 -m unittest discover -s scripts -p 'test_*.py' -t scripts`、`python3 scripts/sync_runtime.py --to <skill 目录> --check`（及必要 `--apply`，按项目 AGENTS 与授权）。
- 记录交付说明：源码是否提交/副本是否同步、遗留排除项；不得把方案完成误报为 4.1 已实现或已真机验证。

### 13.3 迁移风险控制

- 契约字段只用“能否改变实现、风险判断或验收结论”筛留；不添加重复于七件套的 JSON 数值。
- 关键迁移点（coverage 消费方/旧任务兼容/检查器分支）在 Step 0 现场核实，不凭猜测编码；历史记录只读保留。
- SG4 不要求 APK，维持设计/工程循环边界；真机/录屏/触感能力不足时保持 NOT VERIFIED/PARTIAL，不伪造。
- 任何新规则不得削弱既有三方向门、用户选择、真实证据、48dp/对比度/业务断言/双验收等硬约束。

---

## 14. 风险及尚未验证事项

### 14.1 本轮未验证与证据边界

- 本轮**未修改** DesignWise 正式源码、测试、runtime、版本号，未修改计步器源码/历史设计产物，未重新构建/安装业务 APK，未执行 COMMIT/PUSH/PR 等动作；本报告与本地 CONSULT 证据是新增的未跟踪/忽略产物。
- 4.1 尚未工程实现：新 schema、`check-deliverables.py` 改动、reference 同步、negative tests、纵向试点均未执行；上述验收方法属于方案设计，当前状态为 **NOT VERIFIED**（不是已通过）。
- STILL 历史动态/触感/手势/系统返回/大字体全页体验仍 **NOT VERIFIED**；51 张截图的逐件采集清单/设备配置/场景绑定未完整核实（GPT evidence gap 保留），不能推广为全应用行为通过。
- 现有 `coverage.json` 的实际消费方/历史兼容约束、检查器完整分支在本次方案中未逐行改动/验证；将其作为 Step 0 调查项，而不是声称迁移零成本。
- 尚无采用 4.1 后的对照实验、交接维护成本、评审一致性或实际减少网页感的实证数据；方案有效性只能通过 pilot 和可证伪条件检验。
- iOS/多平台仅保留原则与阶段通用性，本轮没有 iOS 案例/设备验证。

### 14.2 主要风险与缓解

| 风险 | 影响 | 缓解/停止条件 |
|---|---|---|
| 契约形式主义/文档膨胀 | 工程端复制默认答案、维护成本超过收益 | 共享规则继承、作用域例外、仅保留能改变决策/验收的字段；P0 三切片试点测量维护成本；字段无收益则缩减/上移 |
| 过度强调原生→Material 外观同质化 | 品牌/视觉识别受损，三方向探索失效 | 平台规则约束结果性行为（返回/焦点/触控/滚动/状态/适配），不规定卡片/底栏/阴影/品牌表现；自定义与默认接受相同任务验证 |
| 七维交叉/变成打分游戏 | Native Feel 变兜底分、严重缺陷被平均 | 七维仅作 lens；一条义务可多标签但只登记一次结果/缺陷；汇总只给阻断项/缺口/计数，不给平均分/总分 |
| 证据采集成本/设备不足 | 动态/触感/大字体无法取证，拖慢交付或诱发伪造 | 证据按声明匹配，不要求所有义务录屏；平台默认有明确规则可降低演示需求；缺设备如实 PARTIAL/NOT VERIFIED，不编造；先覆盖核心风险 |
| 检查器过强/机械阈值误伤 | 合法平台默认/旧结构复用被错误拦截 | 行为/组件类型/旧布局零改动等只作 advisory；结构检查只查完整性，语义由 SG3-B/SG6 判断；提供正向合法样例测试 |
| 旧项目迁移破坏历史 | 历史结论被改写、历史任务失败 | 版本化启用；旧 4.0 记录只读保留；显式迁移而非全量强制；旧 REVIEW 保持 PARTIAL |
| P0/P1 边界拉扯 | P0 号称闭环却缺动态/触感证据规则，或 P1 变成必要前置 | P0 纳入最小交互/动效/触感/设备证据条款；P1 只深化扩展；三切片与负向样例先验证闭环 |
| 范围膨胀 | 滑向 GPT Image/素材/风格库/Android 框架 | 明确不建设清单；非 App 生产模块/外围工具保持 KEEP；4.1 只改设计契约/评审/验收/最小检查器 |

### 14.3 可证伪条件（来自 CONSULT，后续 pilot 验证）

1. 若冻结契约 + 新证据门仍让明确违反设计层级的 Stats 结果获得通过，或缺少动态证据仍能声明动态体验通过，则否定当前契约/验收模型，需修正门禁或数据模型。
2. 若完整履约 + 充分真机视觉/动态证据下，整体体验仍稳定呈现网页感，则“HTML 中心/交接不足”的主因判断不够，应转向 SG1–SG3 的视觉语言、交互范式与方向选择机制研究，而不是继续堆交接字段。
3. 若新增字段不能提高缺陷识别或工程决策质量，却造成持续重复维护，则缩减契约/参考扩展（移除无收益字段，保留最小闭环）。

### 14.4 本轮最终状态

**方案任务状态：PASS（仅限“架构方案制定与证据核验”范围）。** 已覆盖：4.0 根因与证据核验、4.1 产品目标与原则、新 SG0–SG6、设计真源/HTML 定位、十类 Native Design Handoff、Native Critique/Polish、七维与状态轴 Native Craft Acceptance、STILL 三切片历史回放、能力 KEEP/MODIFY/MERGE/RETIRE、P0/P1 最小范围、一次真实 Copilot 架构 CONSULT 及逐项处置、迁移实施顺序与风险/未验证项。

**不改变的历史范围状态**：此前独立 REVIEW 仍为原始 **PARTIAL**；STILL 历史工程/设计验收仍为 **PARTIAL**（其未测动态/触感等保持 NOT VERIFIED）；4.1 未实施，不能宣称已经通过工程/设计/真机验收。等待用户确认本方案后再进入工程实施。
