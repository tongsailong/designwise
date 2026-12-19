# App 视觉工作流 · 阶段展开（V7.1）

> **本文件是 `SKILL.md` §2 的阶段执行细则权威展开，不是第二套流程。** 阶段编号、Gate 编号与核心契约以 `SKILL.md` 为准；**每阶段的执行顺序、模板、通过条件细化、证据格式与常见失败以本文件为权威**；不另立阶段或 Gate。
> 冲突时以 `SKILL.md` 的阶段契约修正本文件；专业方法细节分别以对应 Reference 为准。Reference 按需加载的唯一路由权威是 `references/routing-table.md`；本文不另列路由集合。
> V7 关键变化：视觉创作主线改为 **GPT Image 主导的高保真 App UI 设计稿**（SG3 三模式：创意探索/方向深化/精确制作；按需 1..N；取消创作阶段必须先写代码/HTML 候选的限制；真实 meta/prompt/sha256 可追溯）；方向选定后深化体系与视觉还原基线（SG4），保留 **Native-first**：优先原生代表任务切片、同条件评审与体系冻结（SG5），体验成立后再扩全应用并真机验收（SG6）。HTML/可交互原型仅在交互差异或可行性需要验证时按需补充，仅作原型/表达，不是产品，不作原生路线通过条件。

## 1. 媒介与创作路线（同一流程，不平行）

| 条件 | 默认路线 | 核心证据 |
|---|---|---|
| 新产品 / 全新视觉体系 / 重大视觉重构 / 已有原生工程重大改版 | **GPT Image 高保真 UI 设计稿创作（SG3）→ 方向深化与体系基线（SG4）→ 原生代表任务切片（SG5）→ 原生扩展与真机验收（SG6）** | SG3 真实生成设计稿 + `designwise-image-meta/v1` + prompt/sha256；SG4 体系与还原基线；SG5 原生构建/设备真实单屏、关键状态、连续交互、动效/触觉（有则采，无则 `NOT_VERIFIED`）；SG6 七维验收证据 |
| 交互差异或可行性需要验证 | 按需补可交互原型或原生探针 | 真实渲染/运行证据并标明回答的问题；原型不替代生成设计稿，也不作为原生通过条件 |
| 局部修改 / 既有设计还原 / 同项目已选定方向后的迭代 | 复用既有设计体系与视觉基线 | 按受影响项直接实现与复验；不重走方向选择门、不强制重新生图或完整流程 |
| 原生运行条件不可用（概念/早期阶段） | 可先用 GPT Image 视觉创作、HTML/可交互原型或独立同栈探针验证部分方法 | 如实记录能力边界；HTML/生成图只证明表达/视觉创作，不得宣称原生体验成立 |

- 原生路线不要求 HTML 七件套/APK：原生路线不要求 HTML 七件套、`prototype/index.html`、APK 作为前置；HTML 不得作为原生路线通过条件或验收证据。`coverage.json` 用全部项 `prototype=deferred-native`（单页/局部）或 `design_validation.medium=native-runtime`（多页/整机）声明原生路线；`design_validation` 只属于 multi-page/full-app，`html-prototype`/`mixed` 路线必须存在真实 rendered 项；旧 `media` 顶层字段、非 `designwise-coverage/v1` schema 或缺 `design_validation` 不构成原生路线豁免。
- 原生路线不建平行 native workflow：所有路线共用 SG0–SG6、同一证据绑定与同一 `handoff/native-contract.json`。
- 原生运行条件不可用时，如实记能力边界；可用独立同栈探针验证部分方法（标范围），否则相关体验义务 `NOT_VERIFIED`，不以 HTML PASS 补位。

## 2. SG0 产品事实、任务与语境

**动作**：读源码/规则/构建配置与设备能力；核实既有页面/导航/组件/数据/授权；写 `product-facts.md`、`design-brief.md`、`brand-spec.md`（涉品牌）、`coverage.json` 初版、`design-cognition.json`。

**必须产出**：
- 产品定位、目标用户、核心价值、痛点/爽点/痒点、商业约束与使用场景的事实与来源；痛点/爽点/痒点是洞察不是第五层，不要求齐备、不虚构。
- 事实带来源与日期；既有工程可运行性（构建命令、工具链、设备/模拟器、数据/授权能否取得）核实并记录（原生可行性前置）。
- `P*/S*/X*` 页面-状态地图与出处；每页任务、首眼答案、用户此刻要知道什么、主要操作或零动作判断。
- **区分不可变业务/平台/数据/隐私/品牌约束与可探索结构**：不可变约束逐条写出处；视觉答案（布局/色值/组件等）不在这阶段提前规定；结构确被业务锁定时诚实写明。
- Form 五问、状态闭环（0/正常/稀疏/未授权/加载/失败/恢复）、目标可判定、资产计划、范围冻结。
- GPT 认知按 `gpt-cognition-loop.md` 规定节点走正式接口。

**通过**：产品/技术/版本事实有来源与日期；系统、代码、导航、构建能力已核实；数量与截图不能证明理解。**常见失败**：把旧流程模板当业务约束；没查设备/构建就宣布原生不可行或可行；页面/状态缺出处；在 SG0 提前写死具体视觉答案。

## 3. SG1 产品与竞品研究

**动作**（方法见 `product-understanding.md` / `design-research.md`）：
1. 明确产品定位、目标用户、核心价值、痛点/爽点/痒点、商业约束与使用场景，形成可用于设计的输入而非形容词（`product-research.md`）。
2. 研究真实 App 与强竞品：用真实截图/商店接触表（`appstore_shots.py`/`ref_board.py`）、有真实操作时记录操作链；观察其**视觉语言、构图、排印、层级、交互、动效与细节**；只把看到/操作到的写为观察，推断/未知分开，看不到的交互标 `NOT_VERIFIED`。
3. 从真实证据提炼**优点、代价、可借鉴机制与差异化机会**；参考只借机制/信息关系/方法，不借品牌资产与外观结论；不把某竞品外观（卡片/圆环/FAB/模块数）当原生标准；不用通用风格模板当研究结论。
4. 记录参考路径/来源/日期与观察索引到 `product-research.md`。

**通过**：`product-research.md` 有真实产品/竞品证据与来源；视觉语言/构图/排印/层级/交互/动效/细节均有观察依据；差异化机会可追溯；未看到的交互标 `NOT_VERIFIED`。**常见失败**：只抄外观当研究；只用商店文案或模型记忆下结论；把竞品外观当设计规范。

## 4. SG2 设计理念与艺术指导

**动作**（方法见 `art-direction.md`；GPT 共创按 `gpt-cognition-loop.md`）：
1. 与 GPT 推导**设计哲学、视觉隐喻、情绪价值、视觉母题、品牌辨识度与交互语言**；每个核心设计决定有产品/用户依据。
2. 按 `art-direction.md` 论证链写成 `art-direction.md`：产品事实 → 情绪目标 → 视觉论点 → 母题与形式 → 具体决定；完成**默认答案测试**（八个关键决定逐条回答：换到同类产品是否仍成立/能否被截图检验/去掉是否变差/是否只是更贵的默认值）。
3. 输出 SG3 的**创作意图与硬约束清单**：只含产品事实、设计意图与必要硬约束（业务/平台/数据/隐私/品牌/可访问性，逐条出处）；**不提前规定具体布局/色值/字体/组件答案**，把构图/排版/色彩/材质/图形/组件创新留给模型与探索。
4. 需区分视觉身份（产品长期资产）与本次视觉方向；不把通用风格库或样张当默认答案。
5. 标出数据粒度与状态边界（可用值/范围/缺失/覆盖状态；无粒度不画趋势，待记录/未到达不等于 0/完成）；写清哪些视觉属性承担数据编码、哪些是定性/装饰，精确比例交原生；同时列核心任务/入口/状态/隐私可达清单，不因视觉精简静默删除。
6. 核对目标设备逻辑视口、内容区与系统栏安全区（来自真实设备/截图，不凭模型默认），作为 SG3 画幅与源图核验依据。

**通过**：`art-direction.md` 含设计哲学/隐喻/母题/情绪价值/品牌辨识度/交互语言与产品依据，以及数据粒度/视觉编码、业务可达与视口边界；默认答案测试逐条有结论；探索约束清单不越权预写设计答案。**常见失败**：用暖/简洁/高级等形容词代替视觉论点；母题来自风格库而非产品内容；把通用模板当艺术指导；无粒度却给趋势，或把入口暗示删掉当极简。

## 5. SG3 GPT Image 视觉创作与方向选择

**动作**（唯一方法权威 `directions.md`，生图契约 `image-generation.md` §3.2）：
1. 选择模式：**创意探索 / 方向深化 / 精确制作**；新产品/全新视觉体系/重大视觉重构默认**创意探索**真实调用 GPT Image。
2. 探索输入最小集：产品事实 + 设计意图（SG2 艺术指导）+ 必要硬约束；不预写具体布局/色值/组件清单/界面答案；需要时按 `gpt-cognition-loop.md` 做正式 Prompt 共创。
3. 真实调用 `scripts/zcode_image.py` 生成完整高保真 App UI 设计稿（核心页面及必要状态）；每次成功生成落盘图像、`designwise-image-meta/v1`（`status: ok`、`request_id`、prompt sha256、model、asset sha）与 prompt 文件；按实际需要探索 1..N 个有价值差异方向，不机械规定数量。
4. 候选差异须覆盖产品形态/任务关系/信息架构/交互机制/视觉论点之一；颜色/字体/风格名/装饰变化不算机制差异。
5. 生成失败/模型不可用/部分页面缺失如实记录（失败 meta、`design-cognition.json`、`directions.md` 失败段），不进入候选表、不标完成；不用代码绘制/HTML 截图/咨询记录冒充真实生成。
6. `directions.md` 记录约束、设计意图、探索计划、候选表（模式/路径/sha256/meta/prompt/request_id/model/理念机制取舍）、跨页与状态覆盖、失败缺口；展示真实作品并**停等用户选择原话**（合法豁免仅三种：用户本次明说跳过/同项目已选定方向后的迭代/非设计机械操作）；取得选择或豁免后写 `direction-approved.md`。
7. 交互差异或可行性需要验证时才按需补可交互原型/原生探针，标明回答的问题；不强制 HTML 候选，不以 HTML 截图作为唯一方向证据。
8. 生成前后核对：数据粒度/视觉编码与装饰边界、目标视口/源图尺寸比例/裁切；无粒度趋势、比例明显不符或裁切伤及内容/安全区判失败重生成并保留记录；结构/母题/信息层级/数据语义问题回 SG2/SG3 重构，不靠局部修图；生成稿精确比例/系统栏/字号不当事实。

**通过**：真实生成设计稿、meta、prompt、sha256 可核验；`direction-approved.md` 在展示并取得选择（或合法豁免）前未创建；候选差异有机制依据；数据粒度/视觉编码、视口核验与失败/缺页如实记录。**常见失败**：用代码/HTML 画候选；只换色/字体称多方向；生成失败偷偷用 mock；未等用户选择就进 SG4；把生成图当业务事实或原生验证；无粒度画峰谷、裁切凑画幅。

## 6. SG4 方向深化、设计体系与视觉基线

**前提**：`direction-approved.md` 已存在（用户选择或合法豁免）；唯一实施基线明确。

**动作**（方法见 `image-generation.md`、`visual-depth.md`、`design-handoff.md`）：
- 围绕选定设计稿用 `--ref` 参考图、`--markup` 编辑、系列锚点继续深化，补齐核心页与必要状态，保持母题/视觉语言/跨页一致性。
- 提炼**跨页视觉语言、组件语言、交互、动效、状态规范、排印/色彩/材质/图形规则**到 `design-system.md`；建立**视觉还原基线**（每关键页/状态的设计稿路径+sha256、可检查还原点、token/component 意图）；跨页保持视觉/数据语法与签名细节，不机械复制每页构图，每页主角由本页任务决定。
- 逐条核对业务事实、数字/单位/状态/文案真实性、数据粒度与视觉编码边界、目标视口/系统栏安全区与业务可达——**生成图不能替代业务事实、交互验证或原生验收**；精确进度/刻度/状态变化由原生数据与交互实现；未验证/未知状态明确 `NOT_VERIFIED`。
- `handoff/README.md` 与必要规范（原生路线按需，HTML/表达路线按 `design-handoff.md` 七件套）；`handoff/native-contract.json` 写渐进草稿（十类规范域与核心 Intent 可观察通过条件），此阶段不冻结。

**通过**：`design-system.md` 含跨页体系与视觉基线；设计稿/修订链可追溯；业务事实核对记录；契约草稿存在且不冒充冻结。**常见失败**：没深化就冻结；生成图数字直接进产品；跨页各画各的；把 HTML/token 当契约。

## 7. SG5 原生代表任务切片、同条件评审与体系冻结

**检查点 5.1 原生代表任务切片（Native-first 保留）**：
- 方向选定后优先实现**原生代表页面/任务切片**：首屏/初始态 → 主查看或操作 → 下一层（详情/选择/筛选/弹层）→ 返回/状态保持；包含任务成立所依赖的关键反例状态（0/稀疏/未授权/加载/失败/恢复，按适用范围）。
- 核实原生工程/设备/数据/授权可行性；使用真实或可控数据、真实设备/模拟器或同栈环境；真实素材/单位/预测降级；不先建通用组件库/令牌锁定方向；切片代码可丢弃。
- 每屏/状态原尺寸单屏证据（原生截图），关键交互前后变化记录（`runtime_observation` 或录屏）；动效/触觉按条件采集或 `NOT_VERIFIED`。
- `coverage.json` 同步覆盖矩阵；`deferred-native` 写 `defer_reason` 与结构化 `defer`，不静默消失。SG5 `full-app` 必须有 `design_validation`（≥2 个不同页面代表、`core` 非空且被 representative 覆盖、代表项各自真实运行证据）；未进入代表集的其余页面可暂 `native: todo`，但 SG6 仍须完成全部页面、核心 Intent 映射与验收；不能用纯 HTML 代表项替代原生目标。
- 可选 HTML/可交互原型仅在交互验证/表达需要时按需补充：真实浏览器渲染、单屏独立或 `check-ui.mjs --screen`，展示板仅展示不作单屏量测对象；`comparableAsSingleScreen=false` 的多屏页不得用 `design_lint.py compare`；HTML 通过不等于原生体验成立。

**检查点 5.2 同条件评审与迭代**：
- **原版 / 竞品 / 选定设计稿 / 真机实际效果**同数据、同设备、同初始态对照；通过 GPT 视觉诊断持续纠偏；区分设计问题与实现偏差。
- 两视角**共用同一组真实证据**：**SG5-A 体验与视觉观察**（六维 + App 三项 + 原生工艺四问 + 零主动作/首眼/数字单位/材质/平台语法 + 与选定设计稿对照）；**SG5-B 设计意图/平台可行性与迁移视角**（对照 `native-contract`/设计意图、不变量与状态完整、无障碍/大字号/平台适配、跨页一致性、实现风险、原型/设计稿→原生漂移）。契约兼容键名 `reviews.sg3_a`/`sg3_b`。
- 迭代环（`polish-loop.md`）：问题 → 改动 → 同条件复看 → 保留或撤销；致命项必须全列并修，不设固定轮次/固定配额；停止信号是覆盖关键反例与迁移边界后无可改问题且致命项清零。
- 问题回对应阶段：任务/形态/研究→SG1；理念/艺术指导→SG2；视觉创作/方向→SG3；体系/契约→SG4；实现→原生工程；平台/设备→适配记录。实现忠实契约仍网页化时回 SG1–SG3 重想任务/交互/视觉语言，不在交接层加字段。
- 原生路线机械门：当前构建 `coverage.json` 的 `build.id` 非空，且每个适用原生目标（`prototype=deferred-native` 或 `native=done` 且 `native != not-applicable`，页面/状态/弹层同等）具备绑定当前构建的原生单屏图像（`kind: device|native`）与该目标自身的原生 `runtime_observation`；显式 `representative` 时目标限定为其内全部适用原生目标，声明代表项却无适用原生目标报 `coverage-native-review-target-missing`（纯 HTML 代表不能替代），未声明时优先全部适用原生页面项否则全部适用项，纯表达任务不强制原生门；缺图像/运行时报 `coverage-native-review-image-missing`/`coverage-native-review-runtime-missing`，静态 PNG、HTML/源码或他项证据不能顶替。该目标集合与 `native-contract.json` SG5 核心 Intent 映射/源码核验共用；SG6 仍要求全部核心 Intent。

**检查点 5.3 体验成立后冻结**：
- `handoff/native-contract.json` 置 `status=frozen`：十类规范域完整或有具体 N/A 理由；核心 Intent 有任务、不变量、`observable_pass`、证据要求；`requires_motion_demo=true` 时有物化基线；两视角 pass；致命项清零；`prototype-notes.md`/`polish-log.md` 记录完整。
- **体验成立后才冻结**；缺失强制内容必须阻止冻结/交接 PASS；未通过体验不得扩全应用。

**通过**：原生代表切片真实可运行/渲染，`coverage.json` 与地图对应，两视角通过，致命项清零，`native-contract.json` 已冻结且无 `check-deliverables.py` 阻断。**常见失败**：只做 HTML/生成图就宣布原生成立；未验证就冻结；把 HTML 结构写进契约；固定轮次或分数代替证据。

## 8. SG6 原生扩展实现与真机验收

**同一份报告分别给工程验收与设计验收**；`verification-report.md`、`coverage.json` 终版、`native-contract.json`（`implementation`/`acceptance`）、经验回流按需。

- 先实现已验证切片并核对体验，**再按同一体系扩展其余页面/切片**；逐切片验证迁移（单位、周期控制、组件复用、返回上下文、导航/状态连续）。SG5 代表切片通过不等于 SG6 完整验收：其余页面/状态、全部核心 Intent 映射与验收证据、设备/native 完成状态仍须逐项补齐。
- 按意图实现：**只改 token/颜色/圆角/字体不算结构/行为完成**；dp/sp 不照抄 CSS px；触控≥48dp（iOS≥44pt）；系统栏/安全区/键盘/缩放/深色/减少动态；**禁止把 HTML 嵌入 App/WebView 冒充原生**。
- **Intent-to-Code 映射写入契约 `implementation`**：`project_root` + `baseline_ref`、`code_refs[]`（真实文件+有效行/symbol）、`change_type`（new/reused/adjusted）、`changed_scopes`、机制与 `preservation`；旧结构复用写理由。`impl_crosscheck.py` 核验真实源码/基线；皮肤换皮/无关位置/缺现场 fail closed。
- 真机装包只走宿主授权入口（MI 6 按 `app-testing` 固定脚本 `~/.zcode/skills/app-testing/runtime/mi6-verify/adb-auto-install.sh`），**禁止裸 `adb install`**；报告不写设备序列号。
- **Native Craft Acceptance 七维**：Visual Craft / Native Feel / Interaction Craft / Motion Craft / Component Craft / Accessibility / Device Adaptation。
- 每条 Intent 记录四条事实轴：设计规格已定义、原型/表达已验证（如适用）、原生实现已完成、真机已验证（未完成 `NOT_VERIFIED`/`NOT_TESTED`）；`result` 支持 PASS/FAIL/NOT_VERIFIED/NOT_TESTED/BLOCKED/N/A；**允许真机已验证但 FAIL**。
- 原生证据仅限 `device_screenshot`/`screen_recording`/`motion_keyframes`/`runtime_observation`/`haptic_observation`，绑定最终候选 `coverage.json build.id`、设备/状态，真实存在且经受信解码/容器/帧校验。
- `targets[]` 按 `scope::observable` 逐项核销且 PASS 全覆盖；结构化 `runtime_observation`/`motion_keyframes`/`haptic_observation` 校验目标/前后变化/断言/像素变化/真实设备触觉政策；拒绝空 success/矛盾/模拟器冒充/截图录屏冒充/静态冒充动态。
- **HTML 截图、静态源码不能充作原生验收证据**；页面截图不能代替动态交互、动效与触觉；无条件测的项保持 `NOT_VERIFIED`。
- 覆盖验证矩阵每项有本轮真实证据（PASS/FAIL/NOT TESTED/N/A）；缺陷按六类根因归因（`polish-loop.md` §7）修复复验并绑定新候选；未测项说明缺什么；范围有未测只能 `PARTIAL`；结论 PASS/PARTIAL/BLOCKED。
- 工具：`check-deliverables.py`、`evidence_facts.py`、`impl_crosscheck.py`、`native_contract.py`、`cognition_record.py verify`、`copilot_verify_adapter.py`。
- 不得用代码修改量/视觉变化%/页面数/测试数替代设计成功；产品交付收偏好/经验（`learn.py`/`design_lint.py ledger`，授权时）。

**通过**：七维/每条 Intent 证据绑定最终候选；核心 Intent 无 PASS 缺口；`coverage.conclusion` 与证据一致；参数记录（设备/构建/数据/初始态）完整；未验证项如实保留；工程验收与设计验收分开。**常见失败**：构建/测试成功即宣称产品完成；HTML 或生成图充当原生证据；只改 token 宣称落地；未测项被 PASS 覆盖。

## 9. 各阶段共用的证据口径

- 候选身份：原生构建号/APK sha256/基线提交、HTML 文件 sha256、GPT Image 设计稿 sha256+meta+prompt；证据绑定候选，候选变化旧证据不平移。
- 生成图边界：真实生图 meta/sha256 只证创作可追溯，不证明业务事实、交互正确或原生/真机体验；生成稿核验数据粒度/视觉编码、源尺寸/比例/裁切与目标视口，模型自绘系统栏/精确进度/字号标 `NOT_VERIFIED`；结构问题回 SG2/SG3 重构，不用局部修图替代。
- 同条件：同数据值/状态、同设备/视口、同字体与系统设置、同初始导航。
- 报告不写设备序列号/凭据等敏感信息；不覆盖已注册证据文件；失败/未测/阻塞如实保留。
- `check-deliverables.py` 只做机械一致自检：机械一致≠设计通过；无 HTML 的合法原生路线按 `coverage.json` 的 native-runtime/全 deferred-native 声明放行，不强制 HTML 七件套，但 SG5 仍须按统一适用原生目标集合对当前 build 具备原生单屏图像与同目标动态运行观察（非 local-patch），`full-app` 还须代表切片证据、SG6 完整验收；缺失只阻止冻结/交接，不伪造成设计判断。
