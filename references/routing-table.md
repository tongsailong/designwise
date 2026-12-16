# 任务路由与 Reference 按需加载 · 唯一权威

> 收到任务或进入新阶段时判断载体、成熟度、阶段与需加载的 Reference；读本表不等于预读 Reference。
> 阶段/Gate/红线/规则类型定义以 `SKILL.md` 为准（0–6 / SG0–SG6）；**Reference 加载时机、任务/阶段加载集合、默认规则类型与文件目录以本文为唯一权威**。冲突时按 `SKILL.md` 阶段契约修正本文。

## 0. 知识分层与加载原则

| 层 | 内容 | 加载 |
|---|---|---|
| **Layer 1 · Skill 主文件** | `SKILL.md`：角色/授权、SG0–SG6、GPT 触发、红线、产物/验收、失败原则、设计继承总纲 | 调用 Skill 时整体注入，不预加载 Reference |
| **Layer 2 · References** | `references/*.md`：阶段细则、上游设计方法（三方向/素材/风格库/范式/进化）、专业方法、模板、专项失败处理 | 按本文与阶段/任务触发按需读取 |
| **Layer 3 · 任务现场证据** | 源码/规则、Brief、设计系统/token、真实图片/截图、方向初稿、GPT 记录 | 从现场读取；复用仍有效的证据 |

**加载纪律**：**禁止默认预加载全部 Reference**（阶段 0 只读 SG0/当前触发项）；已掌握的 Reference/节不重复读；同一 GPT 咨询/问题/像素无新证据不重复（规定触发见 `gpt-cognition-loop.md`）；不做第二套索引或台账（目录只在本表，记录沿用 `design-cognition.json`、Copilot 官方记录与任务产物）；宿主不能自动加载时按需 Read；像素诊断按 `visual-diagnosis.md` + `gpt-cognition-loop.md`，不得用文字替代图片。

## 1. Reference 默认规则类型

`SKILL.md` §7 定义四类规则；下表只给默认类型，不改优先级：`MUST` 无条件/规定场景必须执行，违反即缺陷；`WHEN_APPLICABLE` 满足触发才执行，不因文件存在而加载；`OPTIONAL` 按价值决定，跳过写理由；`REFERENCE` 专业知识与方法，不构成执行要求。

## 2. 任务入口与阶段判定

### 2.1 第一判断：是不是 App UI

| 任务信号 | 入口 |
|---|---|
| App/移动应用/iOS/Android 界面、改版、多页面视觉体系 | 阶段 0 起（整机/多页建全量页面-状态地图） |
| App 的 HTML 高保真/可交互原型、方向探索、设计研究 | 阶段 0 起；已有有效 brief 可从阶段 1 进（三方向门） |
| App UI 图片素材生成/处理/复用/清单 | 阶段 3 素材环节；不改方向与结构；真实图片网关见 `materials.md` |
| 商店截图/分发宣传图（主体是**真实界面**） | 阶段 3 素材 + 身份对齐 + `appstore.md`；**不走 0–6 全流程**（`SKILL.md` §0、§6.5） |
| App 设计评审 / 视觉方向判断 | 按产物进阶段 1 或 3；只评审不改文件 |
| App 原生 UI 交付/实现/真机验收 | 阶段 4/5/6（按已有 `handoff/`） |
| 原生质感/动效/体验状态专项评审 | 按产物进阶段 2 或 3；看真实截图与录屏 |
| 幻灯片/PPT/deck、视频/动画、配音/音频/SFX、信息图/海报/封面/纯平面、生产级 Web App/后端/SEO、纯代码重构/可编辑 PPTX | **不在范围**：说明边界，转交相应工具 |

**分界线在内容来源，不在画布形状**：主体是真实 App 界面（含界面+版式+文案）→ 在范围；纯图形/插画/照片拼贴且与 App 界面无关 → 不在范围。**不确定载体时问一句**：「这是 App 界面任务，还是其他载体？」

### 2.2 第二判断：从哪个阶段进入

按**已有产物成熟度**；完整入口表以 `SKILL.md` §2.1 为准：无有效 brief → 阶段 0；有效 brief+地图+出处、未走方向门 → 阶段 1；方向已实施基线（含用户选择/合法豁免） → 阶段 2；原型仅局部改动 → 阶段 3（只改受影响屏）；有效 `handoff/` → 阶段 5；只改后端 → 不触发；已有成熟设计系统 → 阶段 0 缩短并引用现有 token，同项目已选定方向后迭代不重走方向。**判不准按更高阶段处理。**

## 3. 局部迭代深度参考（只判断深度）

| 改动 | 走法 |
|---|---|
| 文案/间距/圆角/单组件状态/Bug/适配/替换已登记素材 | 阶段 3（只改受影响屏）或直接改原生；复用 brief/方向记录；只复验受影响项 |
| 新增页面或一条核心流程 | 阶段 0（该页+出入状态）→ 该页原型 → 受影响项评审；结构沿用现有体系，不重走三方向 |
| 信息架构/导航变化 | 阶段 0 起，**必须重看状态地图** |
| 换 token/圆角/字体（不改 IA 与视觉母题） | 阶段 3 局部修正；按全局影响重渲染并重审全部 token 消费者（`app-visual-workflow.md`） |
| 换视觉母题/视觉语言 | 阶段 1 起（三方向门，除非同项目已选方向迭代/用户明说跳过） |
| 跨多页面视觉体系/品牌探索 | 阶段 0 起完整走 |
| 用户要求「再探索几个方向」 | 阶段 1（`directions.md` 三方向门），不是局部迭代 |

**深度写进 `coverage.json.scope`**（`local-patch`/`single-page`/`multi-page`/`full-app`，有地图任务阶段 2 起必填）：`multi-page` 至少一个 rendered 或代表性 action/reach 证据，`full-app` 须有 `design_validation`；`deferred-native` 须结构化 `defer`（`state-map.md` §7）。

## 4. 场景加载集合（A–E）

> 这是**加载集合**，不是流程；流程与 Gate 以 `SKILL.md` §2 / SG0–SG6 为准。条件项满足才读，未触发不读。

### 场景 A · 新产品 / 整机 UI/UX 重设计（全流程）

| 阶段 | 按需加载（触发后） |
|---|---|
| 开工入口 | 本表 `routing-table.md`；`workflow.md`（提问/异常/早对齐）、`evolution.md`（开工三件事/偏好/外观账）、`materials.md`（能力分档） |
| **SG0 产品事实与设计语境** | `product-understanding.md`、`design-context.md`、`brand-asset-protocol.md`（具名品牌/可识别产品）、`gpt-cognition-loop.md`（阶段 0 规定咨询）、`state-map.md`、`native-composition.md`、`native-platform.md`、`experience-states.md`、`art-direction.md`、`image-assets.md`；条件：`product-value.md`（项目未定义产品原则）、`visual-identity.md`（对外/身份/跨端）、`design-research.md`/`design-lessons.md`/`aesthetic-cases.md`（经验检索）、`app-paradigms.md`（Form 五问选型）、`copilot-integration.md`（治理准入通过） |
| **SG1 设计研究与三方向** | `directions.md`（唯一方法权威）、`materials.md`、`app-paradigms.md`、`appstore.md`（商店图/竞品截图口径时）、`image-generation.md`、`model-capabilities.md`（真实生图时）、`image-assets.md`、`art-direction.md`、`native-composition.md`、`gpt-cognition-loop.md`（方向咨询/ Prompt 共创）、`design-styles.md`（六候选/秒数轮盘必用完整风格库）；条件：`typography.md`、`aesthetic-cases.md`/`design-research.md`（参考拆解）、`steady-track.md`（受限/无看图/脚本红灯时） |
| **SG2 高保真 App 原型** | `app-visual-workflow.md`、`app-prototype.md`、`native-composition.md`、`native-platform.md`、`motion-design.md`、`experience-states.md`、`visual-depth.md`、`typography.md`、`components-and-output.md`、`react-setup.md`（React+Babel 时）、`content-guidelines.md`、`image-assets.md`、`materials.md`（补真实素材/能力不够时）、`verification.md`、`state-map.md` |
| **SG3 设计评审与打磨** | `critique-guide.md`、`visual-diagnosis.md`、`polish-loop.md`（App 十问/`polish.py`/`polish-log`）、`steady-track.md`（受限时）、`visual-depth.md`、`native-composition.md`、`motion-design.md`、`experience-states.md`、`typography.md`、`app-visual-workflow.md`、`verification.md`、`gpt-cognition-loop.md`、`evolution.md`（账本/经验）；条件：`aesthetic-cases.md`、`design-research.md`、`visual-identity.md`、`cross-product-differentiation.md`、`design-review-handoff.md`、`appstore.md` |
| **SG4 设计验收与原生交接** | `design-handoff.md`、`native-platform.md`、`components-and-output.md`、`image-assets.md`、`visual-depth.md`、`motion-design.md`、`experience-states.md`、`app-visual-workflow.md`、`critique-guide.md` |
| **SG5 原生实现** | `design-handoff.md`、`native-platform.md`、`app-prototype.md`、`android-implementation.md`（Android）、`motion-design.md`、`visual-depth.md`、`experience-states.md`、`image-assets.md`、`verification.md`、`zcode-host.md`/`runtime-adapters.md`（宿主/适配需要时） |
| **SG6 真机验收与持续迭代** | `verification.md`（真机矩阵）、`native-platform.md`、`motion-design.md`、`experience-states.md`、`critique-guide.md`、`visual-diagnosis.md`、`android-implementation.md`（Android）、`evolution.md`（经验回流）、`runtime-adapters.md`/`zcode-host.md`（宿主/工具链问题） |

**5.0 竞品/产品/视觉纠偏路由**：竞品真实使用机制拆解读 `design-research.md` §2.2（与 `design-research.md` §1/§2 像素实测一起，按需加载）；痛点/爽点/痒点转译与产品独有表达读 `product-understanding.md` §3.1/§4.1；GPT 全链路视觉判断/原生偏差与主动纠偏读 `gpt-cognition-loop.md` §2/§3.8（按需、不设固定多轮）；证据目标绑定/媒体事实/工程交叉核验读 `verification.md` §5.5/§5.7 与 `design-handoff.md` §2.4。局部任务不强制全部加载。

**典型任务加载范围（5.0 省成本约定，不改变阶段适用性）**：

| 任务 | 入口 | 必读（在已有 Brief/技能上下文之外） | 明确不加载 |
|---|---|---|---|
| 单按钮/单组件/样式微调 | 场景 D / 阶段 3 | `native-composition.md` 相关节或 `typography.md`（字号/排印时）+ 受影响 `experience-states.md` | 方向/生图/竞品研究/全套交接/全套真机矩阵 |
| 单个弹层/对话框 | 场景 D / 阶段 3 | `experience-states.md`、`native-platform.md`（输入/键盘/返回时）、`motion-design.md`（需动效时） | 三方向门（非新视觉体系）、完整 SG0、无关原型/真机 |
| 单页重设计（不换视觉体系） | 阶段 0 该页 → 2 → 3 | `product-understanding.md`、`state-map.md` 该页、`app-prototype.md`/`native-composition.md`、`verification.md` 受影响项 | 全量地图/六候选（除非换视觉母题或用户要求探索）、其他页未受影响证据 |
| 整机/新体系重设计 | 场景 A 全流程 | 按场景 A 各阶段按需加载 | 不预加载后续阶段全部规范 |
| 竞品/参考学习（只研究） | SG1 场景 B/研究局部 | `design-research.md` §1–§2.2、`directions.md` 参考方法、`gpt-cognition-loop.md` §3.3/§3.8（需要判断时） | 不在范围内的生产实现/真机验收；无授权不装不登录参考 App |
| 诊断/评审（只看问题） | 场景 C 或只评审 | `gpt-cognition-loop.md` §3.6/§3.8、`visual-diagnosis.md`、`critique-guide.md` 相关节、证据类型见 `verification.md` §5.6 | 不重新走完整 SG0–SG6；不重走已定方向；不改文件（评审只读） |
| 原生实现/保真修复（已有 handoff/实现） | 场景 E / 阶段 5–6 | `design-handoff.md`、`android-implementation.md`（Android）、`native-platform.md`、`verification.md` §5.5/§5.7/§8 | 不重做方向/初稿/无关素材；不把 token 改动冒充结构修复 |

加载集合按触发裁剪；**不得借轻量化删除三方向门（合法豁免除外）、真实证据、致命项清零或禁止伪造结论**。同一 Reference 已掌握且未变不重复读；同一证据/问题无新依据不复用 GPT 调用。

**禁止在 SG0 预加载 SG1–SG6 的全部专业规范**；SG0 只需产品事实/语境/品牌、状态地图、GPT 认知、屏幕原型/可行性/体验基调与资产计划；方向阶段才加载 `directions.md`/`materials.md`/`app-paradigms.md`/`image-generation.md`；原型/评审/落地再按阶段加载。**场景 A 中不得再出现已退役的 `direction-strategy.md`、`concept-*` 管线。**

**4.1 Native-first 契约路由（5.0 延续）**：SG2 建立/完善 `handoff/native-contract.json`（`designwise-native-contract/v2`；v1 仅显式 `--legacy-v1` 历史只读）时读 `design-handoff.md` §2.4 + `app-visual-workflow.md` §3.5；SG3 双维评审读 `app-visual-workflow.md` §4.4 + `critique-guide.md`；SG4 冻结/阻断读 `design-handoff.md` + `app-visual-workflow.md` §5.6；SG5 Intent-to-Code 映射与真实源码交叉核验读 `app-visual-workflow.md` §6.3/§6.4 + `android-implementation.md` + `verification.md` §5.7；SG6 七维验收、目标绑定证据、结构化运行/关键帧/触觉与 Polish Loop 读 `verification.md` §5.5/§5.7/§8 + `polish-loop.md` §8。原生架构与控件选型由 ZCode 决定，不强制 Material Design 3；契约缺失/未冻结/换皮/证据目标错配/工程声明不符由 `scripts/check-deliverables.py` 经 `evidence_facts.py`/`impl_crosscheck.py` 的 `native-contract-*` 阻断。

**4.2 P1 原生设计工艺路由**：SG1 方向与 SG2/3 构图视觉读 `native-composition.md` §0.5/§3.8/§6、`visual-depth.md` §3.4/§4.4/§8.2、`critique-guide.md`（P1-5）；关键任务前/中/后与触控/滚动/弹层/输入/恢复读 `native-platform.md` §4.5、`experience-states.md` §5.1、`design-handoff.md` §3.6；动效九项策略与触觉确认/静默/系统设置/无硬件读 `motion-design.md` §5.1/§8.1；真机同条件比较、证据边界与六类根因回读 `verification.md` §5.6、`critique-guide.md`（P1-8）、`polish-loop.md` §8、`state-map.md` §7.1；GPT 像素最小咨询契约读 `gpt-cognition-loop.md` §3.6。全部并入既有 SG0–SG6 与 references，不新增独立流程/工具/契约；默认/安静反馈/朴素列表合法，不机械审美。

### 场景 B · 图片生成 / Prompt 优化 / 素材研究

- **加载**：`materials.md`、`gpt-cognition-loop.md`、`image-generation.md`、`model-capabilities.md`、`art-direction.md`；槽位/登记加 `image-assets.md`；身份/混淆加 `visual-identity.md`/`cross-product-differentiation.md`；图标加 `app-icon.md`；商店图加 `appstore.md`；参考截图/测量加 `app-paradigms.md`/`directions.md`（§参考方法）与 `design-research.md`。
- **输入**：`asset-manifest.json`、`generation-log.md`、Prompt/参考图、真实图片像素、Brief。
- **跳过**：不加载原生实现/原型交付/交接/真机验收；无页面落地时不走完整 SG0–SG6；仍须 Prompt 落盘/共创、真实生成记录与素材登记；不得用 mock/假图冒充真实生成。

### 场景 C · 对生成图不满意 / 真实像素诊断

- **加载**：`gpt-cognition-loop.md`、`visual-diagnosis.md`、`image-generation.md`；材质/构图/排印疑问按需加 `critique-guide.md`/`native-composition.md`/`typography.md`；必要时 `design-review-handoff.md`。
- **输入**：`design-brief.md`、真实图片（路径/哈希/可解码像素）、生成记录/模型参数、可选真实渲染截图。
- **执行边界**：直接进入像素诊断与分类迭代，保留版本链；**不重新走完整 SG0–SG6，也不重新探索已定方向**；要求新方向才回阶段 1 并记理由。

### 场景 D · 局部 UI 修改

- **加载**：`SKILL.md`（已在上下文）+ 目标页面/项目规则 + 相关 Reference（单组件状态/单弹层→`app-prototype.md`/`experience-states.md`/`native-platform.md`；间距/圆角→`native-composition.md`/`native-platform.md`；字号/排印→`typography.md`；动效/触觉→`motion-design.md`；素材→`image-assets.md`；修完复验→`polish-loop.md`/`verification.md` 受影响项；单页重设计加 `product-understanding.md` 与 `state-map.md` 该页；不按整机加载）。
- **复用**：复用原 Brief、设计系统/token、方向批准记录、既有截图与真实产物；只读目标页面与受影响区域证据。
- **执行边界**：不启动完整 SG0–SG6；只验受影响项与必要回归；不重采全套证据、不重出方向、不重复 GPT 咨询（除新规定触发或重要证据变化）。

### 场景 E · 原生实现 / 交付（已有 handoff）

- **加载**：`native-platform.md`、`design-handoff.md`、`android-implementation.md`（Android 必读）、`verification.md`；动效/状态加 `motion-design.md`/`experience-states.md`；素材加 `image-assets.md`；工具链问题加 `zcode-host.md`/`runtime-adapters.md`。
- **输入**：`handoff/`、`baselines/`、`asset-manifest.json`、`verification-report.md`、旧版基线与真机信息。
- **跳过**：不加载无关艺术方向/品牌/生图规范；不重新做方向与初稿；落地不是换皮、组件等价与真机验收不能省；缺规格先补不靠猜。**4.1/5.0 已有 handoff 需核对 `native-contract.json`（schema v2；缺契约或未冻结先按 `design-handoff.md` §2.4 补齐，v1 仅历史只读），实现阶段写 `implementation` 含真实 `project_root`/`baseline_ref`/`code_refs[]`，真机阶段写七维 `acceptance` 与 `targets[]` 并绑定最终候选；用 `impl_crosscheck`/`evidence_facts` 核验源码变化与结构化证据（`verification.md` §5.7）。4.2 P1 实现按关键任务前/中/后与动效/触觉策略落地，真机按同条件比较与证据能力边界评审（`verification.md` §5.6）；5.0 按需做 GPT 视觉纠偏（`gpt-cognition-loop.md` §3.8）。**

### 场景 F · App Store 截图 / 派生宣传图

- **加载**：`appstore.md`、`app-paradigms.md`、`materials.md`（真实 UI/证明）、`visual-identity.md`、`cross-product-differentiation.md`（按需）、`directions.md`（前三张方向门）；出图脚本 `appstore_render.py`。
- **边界**：只放真实 UI 与可查证信息；不作预览视频；概念稿须注明；三方向各出前三张并停等用户选；不重跑完整 SG0–SG6，不靠换色通过差异化。

## 5. Reference 目录与默认类型

> 路径相对仓库根；触发映射见 §4 与 §6，详细权威见各文件；默认类型按 §1。

- **MUST**：`references/app-prototype.md`、`references/app-visual-workflow.md`、`references/art-direction.md`、`references/critique-guide.md`、`references/design-handoff.md`、`references/directions.md`、`references/experience-states.md`、`references/gpt-cognition-loop.md`、`references/image-assets.md`、`references/image-generation.md`、`references/materials.md`、`references/motion-design.md`、`references/native-composition.md`、`references/native-platform.md`、`references/product-understanding.md`、`references/react-setup.md`、`references/routing-table.md`、`references/state-map.md`、`references/verification.md`、`references/visual-depth.md`、`references/visual-diagnosis.md`
- **WHEN_APPLICABLE**：`references/aesthetic-cases.md`、`references/android-implementation.md`、`references/app-icon.md`、`references/app-paradigms.md`、`references/appstore.md`、`references/brand-asset-protocol.md`、`references/components-and-output.md`、`references/content-guidelines.md`、`references/copilot-integration.md`、`references/cross-product-differentiation.md`、`references/design-context.md`、`references/design-lessons.md`、`references/design-research.md`、`references/design-review-handoff.md`、`references/evolution.md`、`references/polish-loop.md`、`references/product-value.md`、`references/runtime-adapters.md`、`references/steady-track.md`、`references/typography.md`、`references/visual-identity.md`、`references/workflow.md`、`references/zcode-host.md`
- **OPTIONAL**：`references/design-philosophy.md`（探索心态）、`references/design-styles.md`（六候选/风格库——SG1 需要时必读）、`references/experience.md`（分发层经验）、`references/tweaks-system.md`（用户要求实时调参）
- **REFERENCE**：`references/model-capabilities.md`（模型能力边界/失败归因）

## 6. 特殊入口与边界

### 6.1 涉及具体品牌/产品

先事实验证存在性/版本/规格/发布状态（`product-facts.md`），再按 `brand-asset-protocol.md` 取官方资产并固化 `brand-spec.md`；几个品牌取几个官方 logo，生成图不得冒充真实资产。先读产品视觉身份档案（通常 `docs/design/visual-identity.md`），没有则建最小三栏 `Core Motif`/`Visual Invariants`/`Anti-patterns`（`visual-identity.md` §2–§3）；跨项目参考写明借用维度（`cross-product-differentiation.md` §5）。

### 6.2 已有设计系统 / 代码 / 截图

从现有 token/组件/页面结构长出来（`design-context.md`）；沿用体系不等于继承旧 IA；IA/页面数/导航/交互/视觉语言属设计自由度，业务规则/隐私/安全/商业化边界不放宽。现有代码是**事实来源**，不证明设计已对。

### 6.3 需求模糊 / 用户不可达

补假设并标 `ASSUMPTION`，用真实视觉建立判断；只问阻塞实施的问题（`workflow.md`）。用户不可达可做方向探索初稿，但**不得把 ZCode 或 GPT 的倾向写成用户选择**；方向未获用户确认时停在 SG1（无权进入 SG2 实现，除非用户此前明确豁免）；权限/安全/发布/生产数据按全局与项目规则。

### 6.4 只做评审

方向判断看真实图片（三份初稿/截图）按 SG1 条件给结论；设计评审先按 `native-composition.md` §6 查模板味，再按 `critique-guide.md` 六维+构成十条+App 三项+原生质感与动效给缺陷/严重度/改法，并用 `polish-loop.md` App 十问；工具取事实不替判断；可选审美咨询按 `design-review-handoff.md`（无图声明未看画面，非审批）；规定 GPT 认知以 `gpt-cognition-loop.md` 为唯一权威，记录 `design-cognition.json`；动效看录屏；无视觉能力不得冒充视觉评审；只评审不改文件。

### 6.5 只做素材 / 生图

按场景 B；`materials.md` 定能力分档与来源顺序，`image-generation.md` 管上下文/槽位/锚点/路由/改图/登记，`image-assets.md` 管计划/清单；方向探针图/概念图不得当正式素材；商店图/宣传图按 `appstore.md` 不走 0–6，不靠换色通过差异化。

### 6.6 只做原生实现 / 验收

按场景 E；需 `handoff/`、`baselines/`、`asset-manifest.json`；缺规格先补不靠猜；真机装包只走宿主授权入口，无真机 → `PARTIAL`/`BLOCKED`；落地不是换皮，三方对照与验收矩阵见 `verification.md`/`app-visual-workflow.md` 阶段 6；Android 见 `android-implementation.md`。**4.1 起还须 `handoff/native-contract.json`：SG5 映射/偏差、SG6 七维验收证据与最终候选绑定；缺少强制契约内容阻断交接，只有静态截图不能声明动效/触感/交互通过。4.2 P1 真机验收按同条件比较、证据能力边界与六类根因（`verification.md` §5.6、`polish-loop.md` §8）；忠实实现仍网页化回 SG1–SG3，不在交接层加字段。**

## 7. 谁做什么（详细权威在 `SKILL.md` §1 与 `copilot-integration.md`）

- **用户/ChatGPT 侧**：产品目标、优先级、重大取舍、三方向选择、最终验收；不是设计实施。
- **ZCode 原生 Agent**：产品理解、方向探索、原型、评审、交接、实现、修复；不等外部批准；可派内置子 Agent 只读复核（非审批）。
- **Copilot 治理**：合同/状态/证据/收口（准入见 `copilot-integration.md`）；无设计决策权、**不做设计裁决**、非普通开发前置门；与认知咨询独立。
- **GPT 认知**（`gpt-cognition-loop.md` 规定节点经正式 Copilot 入口）：需求确认/现场修正/方向咨询（建议非选择）/ Prompt 共创/像素视觉诊断；只给建议、不做设计裁决、非审批；采纳由 ZCode 决定。
- **DesignWise**：方法/判据/产物契约与上游设计体系继承；不实施、不决策。

**已退役**：`call_gpt.py --mode CONSULT`、远程模型设计批准旧链路、`sol-*` 命令、任何「等模型批准」设计门、旧方向管线（`concept-prompts.md`/`concept-index.json`/`direction-strategy.md`/`direction_divergence.py`/`prompt_lint.py`）、`check-ui.mjs --ledger*` 与 `identity-frames.jsonl` 第二账本；正式入口以宿主 `--help`/`doctor` 为准（`copilot-integration.md` §4.0）。

## 8. 一句话路由

- **新 App UI → 阶段 0 起；任何新视觉设计先走三方向门（六候选三方向完整初稿，摆出来由用户选，合法豁免记原话）。**
- **整机重设计 → 先产品事实/设计语境/品牌资产与页面-状态地图，再三方向；无覆盖矩阵与三方对照不算落地。**
- **素材 → 先能力分档（`materials.md`）与资产计划，再真实生图/真图/程序化材质；生成物进原型与 manifest，只交 prompt 不算；缺能力诚实降级。**
- **原生质感/动效 → 按平台语法与 motion token，证据看录屏；只改网页套路不算升级；4.2 P1 关键任务前/中/后、动效/触觉策略、同条件真机评审与六类根因并入既有流程。**
- **商店图/宣传图 → 先读产品视觉身份与真实内容硬规则，再按前三张方向门；不走 0–6，不靠换色，不做视频。**
- **局部改动 → 复用记录从阶段 3 进；不重走方向；就地能验收 → 不入管，跨合同跟踪按 `copilot-integration.md`。**
- **GPT 认知闭环 → 规定触发以 `gpt-cognition-loop.md` 为唯一权威；只建议不裁决；记录由 `scripts/cognition_record.py verify` 校验。**
- **只改后端 → 不触发视觉流程；非 App 载体 → 说明不在范围；不确定 → 问载体再按成熟度进入。**
