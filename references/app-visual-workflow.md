# App 视觉工作流 · 阶段展开（V6.0）

> **本文件是 `SKILL.md` §2 的阶段执行细则权威展开，不是第二套流程。** 阶段编号、Gate 编号与核心契约以 `SKILL.md` 为准；**每阶段的执行顺序、模板、通过条件细化、证据格式与常见失败以本文件为权威**；不另立阶段或 Gate。
> 冲突时以 `SKILL.md` 的阶段契约修正本文件；专业方法细节分别以对应 Reference 为准。Reference 按需加载的唯一路由权威是 `references/routing-table.md`；本文不另列路由集合。
> V6 关键变化：已有原生工程的重大改版默认走**原生代表任务切片**优先；HTML 仅是可选表达媒介；删除强制六候选、秒数轮盘、三份完整 HTML、默认展示板与固定打磨轮次；SG3-A/B 共用同一组真实证据；工具只提供单屏可靠事实（`--screen`）。

## 1. 两条媒介路线（同一流程）

| 条件 | 路线 | 核心证据 |
|---|---|---|
| 已有可运行原生工程、重大改版/新体系/复杂交互 | **原生代表任务切片（默认）** | 真实构建/设备上的原尺寸单屏、关键状态、连续交互、动效/触觉（有则采，无则 `NOT_VERIFIED`） |
| 新项目早期概念、用户明确只要表达稿、原生运行条件不可用 | **可选 HTML 表达/原型** | 真实浏览器渲染、单屏独立或以 `check-ui.mjs --screen` 隔离、点击/状态断言、无控制台错误；不得宣称原生体验成立 |

- 原生路线不要求 HTML 七件套/APK：原生路线不要求 HTML 七件套、`prototype/index.html`、APK 作为前置；HTML 不得作为原生路线通过条件或验收证据。`coverage.json` 用全部项 `prototype=deferred-native`（单页/局部）或 `design_validation.medium=native-runtime`（多页/整机）声明原生路线；`design_validation` 只属于 multi-page/full-app，`html-prototype`/`mixed` 路线必须存在真实 rendered 项（否则声明自相矛盾，不能据此豁免 HTML 证据）；`native-runtime` 若又含 rendered 项同样视为矛盾的未知声明。旧 `media` 顶层字段、非 `designwise-coverage/v1` schema 或缺 `design_validation` 不构成原生路线豁免。
- 原生运行条件不可用时，如实记能力边界；可用独立同栈探针验证部分方法（标范围），否则相关体验义务 `NOT_VERIFIED`，不以 HTML PASS 补位。

## 2. SG0 产品事实、任务与语境

**动作**：读源码/规则/构建配置与设备能力；核实既有页面/导航/组件/数据/授权；写 `product-facts.md`、`design-brief.md`、`brand-spec.md`（涉品牌）、`coverage.json` 初版、`design-cognition.json`。

**必须产出**：
- 事实带来源与日期；既有工程可运行性（构建命令、工具链、设备/模拟器、数据/授权能否取得）核实并记录。
- `P*/S*/X*` 页面-状态地图与出处；每页任务、首眼答案、用户此刻要知道什么、主要操作或零动作判断。
- **区分不可变业务约束与可探索结构**：不可变约束逐条写出处；其它结构允许在 SG1 被挑战；结构确被业务锁定时诚实写明。
- Form 五问、状态闭环（0/正常/稀疏/未授权/加载/失败/恢复）、目标可判定、资产计划、范围冻结。
- 原生可行性与可运行路径前置核实；不可用如实记录（不阻塞可做部分，写明边界）。
- GPT 认知按 `gpt-cognition-loop.md` SG0 规定节点走正式接口。

**通过**：产品/技术/版本事实有来源与日期；系统、代码、导航、构建能力已核实；数量与截图不能证明理解。**常见失败**：把旧流程模板当业务约束；没查设备/构建就宣布原生不可行或可行；页面/状态缺出处。

## 3. SG1 设计研究、方向选择与用户选择

**动作**（唯一方法权威 `directions.md`）：
1. 任务与信息建模：用户先获得什么答案、如何到下一层、什么不常驻。
2. 真实竞品/范式研究（`design-research.md`）：从真实截图/+操作提炼“场景—机制—收益/代价—适配/原创转译—如何验证”；区分观察/推断/未知；看不到的交互标 `NOT_VERIFIED`。
3. 做 **2–3 个可比较候选**（用户指定方向/结构被业务锁定时可 1 个并在 `directions.md` 写明只比较交互/工艺）；候选至少在产品形态/任务关系/信息架构/交互机制之一有实质差异；**颜色/字体/命名/装饰变化不算机制差异**。
4. 每个候选用同数据、同设备/视口、同初始态的真实证据：
   - 原生路线：最小可运行原生任务切片（初始/首屏 + 主查看或操作 + 下一层/状态）的真实单屏原图与关键交互记录；
   - 可选 HTML 路线：真实浏览器渲染的单屏（`--screen` 或独立渲染）与可操作状态变化；不用概念图/色块/文字描述冒充。
5. 展示候选真实证据 + 一句话策略 + 优势/代价/风险 + 机制差异；**停等用户选择原话**。GPT/Copilot 只能给建议，不能投票或代选。
6. 记录 `directions.md`；取得选择（或合法豁免）后写 `direction-approved.md`（状态、决策出口、用户原话/豁免、候选截图路径+sha256 表、默认答案测试、唯一实施基线、融合逻辑/机会成本）。

**通过**：方向选择门完成并有原话或三种合法豁免之一记录；候选差异可被说明与证据支撑；证据真实存在且路径/sha256 可核验；`direction-approved.md` 不在展示并取得选择前创建。**常见失败**：候选换皮同骨架却宣称机制不同；用展示板/缩略图/跨不同步数截图比较；未停等用户选择就进 SG2。

## 4. SG2 原生代表任务切片 / 可选高保真原型

**原生路线（默认）**：
- 只做已选方向；选一条能完成真实任务的纵向切片：首屏/初始态 → 主查看或操作 → 下一层（详情/选择/筛选/弹层）→ 返回/状态保持；包含该任务成立所依赖的关键反例状态（0/稀疏/未授权/失败/恢复，按适用范围）。
- 用真实 Android/iOS/同栈工程运行与渲染；真实或可控数据；同数据/同设备/同初始态；**不先建通用组件库/令牌/完整导航框架**；切片代码可丢弃。
- 真实素材/单位/预测降级：数值含单位与范围/基线；0、单点、缺测、预测值分别设计；不把缺测画成 0。
- 每屏/状态原尺寸单屏证据（原生截图），关键交互前后变化记录（`runtime_observation` 或录屏）；动效/触觉按条件采集或标 `NOT_VERIFIED`。
- `coverage.json` 同步覆盖矩阵：每项 `P*/S*/X*` 标 `prototype` 去向；`deferred-native` 写 `defer_reason` 与结构化 `defer`，不静默消失。
- 渐进起草 `handoff/native-contract.json`（`designwise-native-contract/v2`，`status=draft`）；只有跨页稳定或已验证的意图才升级，不把 HTML 结构当契约。

**可选 HTML 路线**（用户明确要求/概念表达/无原生运行条件）：
- 单页或真实可交互原型（`app-prototype.md`/`react-setup.md`），真实渲染、点击断言、无控制台错误。
- 单屏独立渲染或用 `scripts/check-ui.mjs --screen <selector>`；展示板仅展示，不作单屏量测对象；无 `--screen` 的多屏页 `scope.comparableAsSingleScreen=false`，不得用 `design_lint.py compare` 比较。
- 仍须建立渐进 `native-contract.json` 草稿；HTML 通过不等于原生体验成立。

**通过**：切片/原型真实可运行/渲染；`coverage.json` 与地图对应；证据绑定当前构建/版本；`prototype-notes.md` 记录范围与决策；渲染成功不算通过。

## 5. SG3 同条件设计评审与迭代

**评审对象**：当前版本的真实单屏原图与连续操作证据（原生用真机/模拟器；HTML 用真实浏览器单屏），不用文字/源码/初稿图/整页缩略图代替。两视角**共用同一组真实证据**：

- **SG3-A 体验与视觉观察**：六维 + App 三项 + 原生工艺四问（此刻用户要知道什么 / 视线如何阅读 / 直接操作哪个对象 / 跨状态与设备是否成立）+ App 十问 + 零主动作是否成立、首眼与层级、数字单位、材质与素材、平台语法。
- **SG3-B 设计意图/平台可行性与迁移视角**：对照 `native-contract`/设计意图、不变量与状态完整、无障碍/大字号/平台适配、跨页一致性、实现风险与反例；检查是否出现原型→原生漂移。

**迭代环**（`polish-loop.md`）：
- 致命项必须全列并修，不受“一轮几处”限制；其余按当前最影响任务/体验的一组问题聚焦。
- 每轮记录：**问题（具体屏/元素/状态）→ 改动（改前→改后）→ 同条件复看（同数据/同设备/同状态）→ 保留或撤销**；记 `polish-log.md`/`prototype-notes.md`。
- **不设固定轮次/固定三处配额**；停止信号是当前范围认真看完、覆盖关键反例与迁移边界后找不出值得改的问题；致命项清零。不为凑轮次改，也不以轮次够停。
- 问题回对应阶段：任务/形态→SG1；结构→SG2；契约→SG4；实现→原生工程；平台→适配记录。实现忠实契约仍网页化时回 SG1–SG3 重想任务/交互/视觉语言，不在交接层加字段。
- GPT 视觉诊断按 `gpt-cognition-loop.md` 提交真实像素，指出图号/位置/状态；ZCode 核实并记录处置。

**工具（只给事实）**：`polish.py shot --screen` 采 HTML 单屏；`check-ui.mjs --screen` 单屏结构/对比/溢出事实；`design_lint.py compare --screen` 仅对可单屏比较的候选给相似信号（`--ignore-layout` 已弃用，骨架始终比较）；`check-contrast.py`、`check-motion.py`、`offline.py` 按需。打分/全绿不替代看图与判断；`design_lint.py ledger`/`learn.py` 按需。原生量测用平台/设备工具与 `evidence_facts.py`/`native_contract.py`，不拿 CSS px 证明 dp。

**通过**：SG3-A 与 SG3-B 均 pass（有真实证据支撑）；致命项清零；`prototype-notes.md`/`polish-log.md` 记录完整；`native-contract.json` 的 `reviews` 更新；原生路线不得仅凭 desk review/HTML 证据冻结。**原生路线（无 HTML 原型且非 local-patch）SG3/SG4 机械门**：`check-deliverables.py` 要求当前 `build.id` 非空（缺失报 `coverage-native-review-build-missing`），并对每个适用目标（`design_validation.representative` 声明的代表项，否则 `deferred-native` 页面项）同时具备该目标的原生单屏图像（`kind: device|native` 且 `evidence.build` 为当前构建）与该目标自身的原生 `runtime_observation`（`kind: native` JSON，`candidate` 当前构建、`target_scope` 等于该项 id、`observable` 非空且校验全部通过）。缺图像报 `coverage-native-review-image-missing`，缺运行观察报 `coverage-native-review-runtime-missing`；静态 PNG、HTML/源码、旧构建、他项证据跨 cid 拼凑、HTML `action`/`reach`、`coverage` 声明或 `reviews.pass` 均不能顶替（按情况报 `coverage-evidence-kind-unproven` 或上述缺失码），不因契约冻结放行。

## 6. SG4 体验成立后的体系提炼与交接

**前提**：只有选中方向的代表任务体验在真实媒介上成立、SG3 两视角通过后才冻结。SG4 不要求先产出 APK/七件套。

**动作**：
- 把已验证的层级/组件/状态/交互/动效触觉/字体无障碍/平台约束提炼为体系与**最小充分契约**；
- `handoff/README.md` + 必要规范（`baselines/` 按需）；HTML 路线按 `design-handoff.md` 七件套与 token 语义（原生路线不强制）；
- `handoff/native-contract.json` 置 `status=frozen`：十类规范域完整或有具体 N/A 理由；核心 Intent 有任务、不变量、`observable_pass`、证据要求；SG3-A/B 均 pass；`requires_motion_demo=true` 时有物化基线；跨页复用尚未验证的意图标为待验证，不假装已验证；
- 只冻结已验证的意图；缺失强制内容必须阻止交接 PASS。

**通过**：冻结状态与必需域完整；SG3 通过；`check-deliverables.py` 无 `native-contract-*` 阻断。**常见失败**：未验证就冻结；把 HTML 结构/样式当契约；缺 Intent 可观察通过条件；未通过体验就扩全应用。

## 7. SG5 原生实现与扩展

- 先实现已验证切片并核对体验，**再按同一体系扩展其余页面/切片**；逐切片验证迁移（单位、周期控制、组件复用、返回上下文、导航/状态连续）。
- 按意图实现：**只改 token/颜色/圆角/字体不算结构/行为完成**；dp/sp 不照抄 CSS px；触控≥48dp（iOS≥44pt）；系统栏/安全区/键盘/缩放/深色/减少动态；禁止把 HTML 嵌入 App/WebView 冒充原生。
- 核对组件替换/自绘层级/滚动与命中/z-order；首批三方对照（旧版/目标/新版原生）同条件。
- **Intent-to-Code 映射写入契约 `implementation`**：`project_root` + `baseline_ref`、`code_refs[]`（真实文件+有效行/symbol）、`change_type`（new/reused/adjusted）、`changed_scopes`、机制与 `preservation`；旧结构复用写理由。
- `impl_crosscheck.py` 按真实源码/基线核对：new 不得基线已有、adjusted 位置真实变化、reused 未变有理由；皮肤换皮/无关位置/缺现场 fail closed；不以布局改动行数/组件数量作门槛。
- 真机装包只走宿主授权入口（MI 6 按 `app-testing` 固定脚本 `~/.zcode/skills/app-testing/runtime/mi6-verify/adb-auto-install.sh`），**禁止裸 `adb install`**；报告不写设备序列号。
- 写 `verification-report.md`（构建/安装/三方对照/受影响项）。

**通过**：构建/安装日志真实；映射与源码一致；扩展页逐切片有迁移证据；`verification-report.md` 更新。

## 8. SG6 真机验收与持续迭代

**同一份报告分别给工程验收与设计验收**；`verification-report.md`、`coverage.json` 终版、`native-contract.json`（`acceptance`）、经验回流按需。

- **Native Craft Acceptance 七维**：Visual Craft / Native Feel / Interaction Craft / Motion Craft / Component Craft / Accessibility / Device Adaptation。
- 每条 Intent 记录四条事实轴：设计规格已定义、原型/表达已验证（如适用）、原生实现已完成、真机已验证（未完成 `NOT_VERIFIED`/`NOT_TESTED`）；`result` 支持 PASS/FAIL/NOT_VERIFIED/NOT_TESTED/BLOCKED/N/A；**允许真机已验证但 FAIL**。
- 原生证据仅限 `device_screenshot`/`screen_recording`/`motion_keyframes`/`runtime_observation`/`haptic_observation`，绑定最终候选 `coverage.json build.id`、设备/状态，真实存在且经受信解码/容器/帧校验。
- `targets[]` 按 `scope::observable` 逐项核销且 PASS 全覆盖；结构化 `runtime_observation`/`motion_keyframes`/`haptic_observation` 校验目标/前后变化/断言/像素变化/真实设备触觉政策；拒绝空 success/矛盾/模拟器冒充/截图录屏冒充/静态冒充动态。
- **HTML 截图、静态源码不能充作原生验收证据**；页面截图不能代替动态交互、动效与触觉；无条件测的项保持 `NOT_VERIFIED`（如无硬件触觉、无录屏工具）。
- 覆盖验证矩阵每项有本轮真实证据（PASS/FAIL/NOT TESTED/N/A）；缺陷按六类根因归因（`polish-loop.md` §7）修复复验并绑定新候选；未测项说明缺什么；范围有未测只能 `PARTIAL`；结论 PASS/PARTIAL/BLOCKED。
- 工具：`check-deliverables.py`、`evidence_facts.py`、`impl_crosscheck.py`、`native_contract.py`、`cognition_record.py verify`、`copilot_verify_adapter.py`。
- 不得用代码修改量/视觉变化%/页面数/测试数替代设计成功；产品交付收偏好/经验（`learn.py`/`design_lint.py ledger`，授权时）。

**通过**：七维/每条 Intent 证据绑定最终候选；核心 Intent 无 PASS 缺口；`coverage.conclusion` 与证据一致；参数记录（设备/构建/数据/初始态）完整；未验证项如实保留。

## 9. 各阶段共用的证据口径

- 候选身份：原生构建号/APK sha256/基线提交、HTML 文件 sha256；证据绑定候选，候选变化旧证据不平移。
- 同条件：同数据值/状态、同设备/视口、同字体与系统设置、同初始导航。
- 报告不写设备序列号/凭据等敏感信息；不覆盖已注册证据文件；失败/未测/阻塞如实保留。
- `check-deliverables.py` 只做机械一致自检：机械一致≠设计通过；无 HTML 的合法原生路线按 `coverage.json` 的 native-runtime/全 deferred-native 声明放行，不强制 HTML 七件套，但 SG3/SG4 仍须有绑定当前 build 的原生单屏图像与动态运行证据（非 local-patch）；缺失只阻止冻结/交接，不伪造成设计判断。
