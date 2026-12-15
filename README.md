<sub>🌐 <b>中文</b> · <a href="README.en.md">English</a></sub>

<div align="center">

# DesignWise

### 面向 AI Agent 的 App UI 设计与落地能力

[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Agent](https://img.shields.io/badge/Agent-Agnostic-blueviolet)](https://skills.sh)
[![skills.sh](https://img.shields.io/badge/skills.sh-Compatible-green)](https://skills.sh)

只做一件事：把一个 App UI 需求，从**全页面产品理解**一路做到**真机双验收**——先建页面-状态地图与真实出处，再按场景与实质分歧生成真实概念方向（新产品概念默认三个独立结构假设，已有产品 1..N）并实测差异，由 ZCode 基于真实像素决定采用 / 融合 / 拒绝，HTML 高保真原型经覆盖闭合、原生平台语法、动效与真实截图的专业设计评审，最后把设计意图（结构、视觉、动效、状态，不是只把配色）交接并落到原生 App，用旧版 / HTML / 新版三方真机对照与四态矩阵验收。GPT 认知按 `references/gpt-cognition-loop.md` 规定节点经正式 Copilot 入口参与需求认知、现场证据修正、方向/Prompt 共创、真实图片视觉诊断与迭代（规定场景必须触发，不要求治理合同）；ZCode 记录采纳/修改/拒绝与前后版本链（`design-cognition.json`，由 `scripts/cognition_record.py verify` 校验），设计决策仍在 ZCode。

> **正式版本**：DesignWise 3.0.1（版本号以 [`SKILL.md`](SKILL.md) frontmatter 的 `version` 为唯一权威）。V3 与 DesignWise 3.0 属于同一代产品体系，V3 不再作为独立于正式版本的工作流代号；GPT 需求认知、现场证据修正、方向共创、Prompt 共创、真实像素视觉诊断与迭代是 DesignWise 3.0 的正式能力。3.0.0（历史）确立 GPT 设计认知闭环；**3.0.1** 在不改变 0–6 阶段、证据门与行为契约的前提下做知识分层与渐进加载：`SKILL.md` 保留行为契约、优先级与核心红线，阶段执行细则归位 `references/`，Reference 按需加载以 `references/routing-table.md` 为唯一权威。

```bash
npx skills add tongsailong/designwise
```

[标准流程](#唯一标准流程) · [产品原则](#产品原则) · [生图与素材](#gpt-生图与素材复用) · [能力范围](#能力范围) · [安装](#安装) · [依赖](#支持平台与依赖) · [上游与致谢](#上游项目与致谢)

</div>

> **TL;DR**
> **这是什么** — 一个**只服务 App UI** 的设计 skill：信息架构、导航、布局、视觉与交互动效规范、HTML 高保真原型、原生转译、图片素材生成与复用、真机验收。
> **怎么走** — 唯一标准流程，没有 L1/L2/L3 分层：全页面理解与页面-状态地图 → 按场景生成真实概念方向（新产品概念默认三个独立假设，已有产品按结构分歧）→ ZCode 方向决策 → HTML 原型与覆盖闭合（含原生质感、动效与完整状态）→ 六维评审与打磨 → 素材 → 原生交接与实现 → 真机四态与工程/设计双验收。
> **不能跳的** — 整机重设计的页面-状态地图与出处、真实概念图与差异实测、真实截图与录屏设计评审、四类等价交接契约、原生落地映射、四态真机证据。局部迭代复用已定方向，不重新探索。
> **不做的** — 幻灯片、视频、音频、信息图、海报，生产级 Web App 与后端系统。

> ℹ️ **本项目是 [huashu-design](https://github.com/alchaincyf/huashu-design)（作者 [@alchaincyf](https://github.com/alchaincyf)，MIT License）的独立二次开发分支。** 保留了上游的视觉方法论、风格库、资产协议与交付链，并按 MIT 义务保留 `LICENSE` 与署名（见 [上游项目与致谢](#上游项目与致谢)、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)）。**本分支独立维护**：不跟随上游同步，运行时也不依赖上游或其他 skill。

---

## 唯一标准流程

**一条流程，深度按改动范围。** 不按任务名分层、不设 L1/L2/L3 标签；阶段与证据门固定，但每个任务只跑本次改动真正需要的深度：局部修正复用已有 brief 与方向记录、只复验受影响项；单页增量只做该页与出入状态；整机重设计走完整 0–6。判不清按更宽范围处理，且不因范围小而降低真实证据、致命项清零与不伪造结论的底线。

| 阶段 | 目标 | 证据门 |
|---|---|---|
| **0 产品理解与设计目标** | 搞清真实产品、真实规则、真实状态、视觉定位与本次目标 | 页面/弹层/全局状态有稳定 id 与真实出处（`file:line` 或 `ASSUMPTION`）；目标可判定；原生可行性已检查；视觉定位与资产计划已写；数量与截图不证明理解 |
| **1 概念方向** | 用真实像素探索并决定设计方向（含材质、光影、图形与动效人格） | 方向数符合场景规则（新产品概念默认三个独立结构假设；已有产品按实质分歧）；图真实、同比例、硬约束不破；差异有实测；决策写明保留/舍弃/理由与体验基调；全部拒绝有下一步 |
| **2 HTML 原型与覆盖** | 把选定方向变成可交互真实视觉（含平台语法、动效与完整状态） | 真实渲染、控制台 0 error；覆盖矩阵每项有去向；需渲染的已在最大缩放档渲染；动效可演且尊重减少动态；渲染成功不算通过 |
| **3 设计评审与完善** | 用判据找真缺陷并改到收敛，含原生质感与动效 | 评审基于当前版本真实截图与录屏；致命项清零；重要项已改或写明依据；复验覆盖受影响项；打分不替代缺陷清单 |
| **4 原生交接** | 把设计意图（含动效/触感/状态转场）变成实现端不需要猜的规格 | 七件套齐；组件等价与禁用替代、绘制层级、滚动可达、业务出处四类契约齐全（动效/触感并入组件等价）；实现端不需要看图猜结构 |
| **5 原生实现** | 按交接落地结构、视觉、动效与触感，不是换皮 | 构建/安装/可启动/关键流程；组件替换、自绘层级与动效/触感已核对；落地映射与三方对照已开始 |
| **6 真机验收与收口** | 真实设备上做工程与设计双验收（含质感、动效、体验） | 每项有本轮真实证据且状态只能是 PASS/FAIL/NOT TESTED/N/A；工程与设计分别达标才 PASS；未测已标注 |

### 不可省略的规则

1. **整机重设计先建页面-状态地图，不能只数页面、收截图。** 每页/每个弹层/全局状态用稳定 id 写清用户目标、入口出口、主要功能、关键信息与数据/规则出处、状态集合、平台约束、当前问题、值得保留的成熟体验与依据、要重构的部分。每个展示值与规则必须有真实出处（`file:line`），文档与 UI 路径冲突列为待决，不静默选一个。
2. **方向数量按场景决定，不按惯例。** 新产品概念 → 默认三个独立结构假设（增减要写依据）；已有产品且结构无分歧 → 1 个最优；存在真实结构分歧 → 2–3 个；互补 → 先出候选再融合；全部违反硬约束 → 全部拒绝并重做。**不为展示选项制造 A/B/C。** 每个方向先写方向卡（七栏，含核心交互），必须有独立结构假设，差异落在布局骨架 / 信息组织 / 视觉母题等结构层；只换配色、圆角、间距不算方向。方向卡还要写出**艺术指导论证**（产品事实 → 情绪目标 → 视觉论点 → 母题与形式），母题必须来自产品内容；「高级、简约、现代、科技感」不算方向理由。
3. **多方向时共享任务块与原则转译块。** 所有 prompt 逐字共用**任务块**（产品/用户/本页问题/业务规则与数据口径/硬约束/禁止项）与**原则转译块**（把「有用 → 好懂 → 舒服 → 有意义」转成本页可检查的要求）；差异只落在方向块。每个方向一个 prompt、一次真实生图，App 默认竖版 `1024x1536`，同比例同尺寸同模型，并用 `scripts/direction_divergence.py` 实测色板距离与骨架相关性——**不得用「看起来不一样」替代实测**。
4. **方向由 ZCode 基于真实像素决策，不外包给远程模型。** 先逐方向判合格性，再给**采用 / 融合为统一方案 / 全部拒绝**之一：融合要说明取用、舍弃与统一层级交互逻辑，结构性融合须补真实整合图；全部拒绝时给出可执行修正，只重出受影响方向。复杂或高风险任务可派 **ZCode 内置子 Agent 做只读复核**，复核是补充证据，不是审批节点。`call_gpt.py` / 远程 `CONSULT` / 把远程模型当设计批准者的旧链路与 `sol-*` 命令已退役；Copilot 的咨询/评审入口与默认模型以宿主现场 `--help` / `doctor` 为准（见 `references/copilot-integration.md` §4.0），文档不把某个历史命令或模型名写成契约。GPT 认知建议不是设计批准；DesignWise 定义认知触发时机、材料与输出契约，ZCode 在规定节点经正式 Copilot 咨询入口实际调用并自主决定采纳/修改/拒绝（与是否建治理合同无关）。规定触发之外可提交真实截图与评审交接包做补充审美咨询：意见核实后处置，不改变决策主体与阶段推进。
5. **HTML 原型必须表达真实状态与交互。** tab 可切、按钮/弹层可开可关、返回可达；每个页面/弹层/全局状态要么可到达，要么在覆盖矩阵写 `deferred-native` + 理由 + 原生验证义务。`coverage.json` 与页面地图的 id 集合必须一致；`1.0/1.3/1.6/2.0` 缩放矩阵中，多列/同行 label+value/固定高度结构必须在最大档渲染。
6. **机械校验通过不等于设计完成。** 阶段 3 用当前版本真实截图（含弹层与空/错/大字体）按**六维 + App 三项附加检查**（状态完整性 / 交互真实性 / 原生可实现性）+ **原生质感与动效附加检查**（平台语法与反网页套路（含屏幕原型与配重） / 视觉深度 / 动效目的与降级 / 体验转场）评审，视觉层级与细节执行要落到**构成十条关系**（视觉重心 / 第一眼对象 / 视线路径 / 版式比例 / 字体节奏 / 色彩关系 / 形状线条 / 材质与光 / 图形语言 / 密度与跨页），并分开写客观缺陷与主观偏好；按致命/重要/打磨分级，构图妨碍理解按重要处理；致命项清零，一轮只改最伤的三处，打磨顺序为构图 → 层级 → 关系 → 工艺，认真看完找不出值得改的三处才停。
7. **交接是规格，不是截图。** 四类等价契约缺一不得进入实现：组件等价 + 禁用替代（含动效与触感等价）、绘制层级与命中优先级、滚动与可达、业务规则出处。**HTML 是设计目标，不是配色参考**：原生允许重构页面结构、组件层级、IA 与交互，**最小改动不是设计理由**；但设计意图、层级、状态与业务数据错误属缺陷，平台差异属允许偏差，两者分开判定。
8. **验收分两条线，且要三方对照。** 工程验收（功能/业务规则/测试/构建/真实运行）与设计验收（产品目标/页面与状态完整/原则/原型意图/真机体验）分别给结论，两项都达标才 PASS；每项只能是 PASS / FAIL / NOT TESTED / N/A 且必须有本轮真实证据；用旧版 App ↔ HTML ↔ 新版真机的真实证据检查改善与退化。**不得用代码修改量、视觉变化百分比、页面改动数量或测试数量替代设计成功。**
9. **按平台语法设计，不把网页做小。** 网页感先在结构层解决：先判这一屏的屏幕原型、首眼对象与主动作位置，再谈配色与圆角——列表优先于卡片墙、一屏一个主角与一个主动作、无重复入口、同尺寸等权块 ≤3、空态不是落地页、首屏必须看到任务（`native-composition.md`）。导航、密度、触控反馈、表面层级、系统栏/安全区/键盘/字体缩放/深色按 Android/iOS 规范；禁止大卡堆叠、胶囊按钮堆、桌面 Dashboard/landing hero、hover 才出现的操作与手写状态栏。Material/HIG 是底线，不是默认组件照搬。
10. **动效与状态是设计对象。** 每个重要动效写清触发、起止、时长、缓动、中断、重复与减少动态降级；统一 motion token；每个交互有反馈、每次导航有方向、每个数据变化有结果。加载/空/错误/离线/权限/锁定/完成/转场都必须被设计；只做正常态不算完整体验。

**局部迭代**（文案、间距、单个组件状态、Bug、适配、替换已登记素材）复用 `design-brief.md` + 方向记录，从阶段 3 或阶段 5 继续，不重新探索方向。**实质变化**（换 token 或视觉母题、信息架构/导航变化、跨多页面视觉体系、品牌探索、新核心流程）按新任务重走 0–6。

---

## 产品原则

**顺序：有用 → 好懂 → 舒服 → 有意义。前一层不成立，后一层补不上。**

| 层 | 要问的一句话 | 判错了会怎样 |
|---|---|---|
| **有用** | 服务真实需求与真实任务，还是我们自己觉得该有？ | 好看但没人需要 = 精致的 slop |
| **好懂** | 用户理解它要花多少力气？复杂度由谁承担？ | 功能在，但找不到 / 看不懂 = 等于没有 |
| **舒服** | 有没有无意义操作、违背平台习惯的交互？ | 每次多一步、多想一下 = 长期摩擦 |
| **有意义** | 方向能说明它服务什么定位、场景、用户吗？ | 风格抽签；用积分/徽章/动画代替真实价值 |

- **游戏化是可选手段，不是产品目标。** 不强制积分、勋章、排行榜、签到或任务体系；不用强制任务、损失焦虑、虚假稀缺、惩罚性连续或过度竞争制造压力；不以短期活跃牺牲长期价值。不采用游戏化也可以是更好的设计。
- **自主感 / 掌控感 / 成长感是判断视角，不是功能清单。** 不要求每个产品、每个页面、每个版本同时提供三者。
- **专业信息密度正当。** 工具、数据、上下文感知类产品允许高密度；但每一处信息都要有内容价值，装饰性 icon、无意义 stats 与状态点仍是 slop。
- **系统承担复杂度。** 该由系统判断、合并、解释的东西，不推给用户逐步操作。

完整方法见 [`references/product-value.md`](references/product-value.md)；落地到各阶段的检查见 [`references/app-visual-workflow.md`](references/app-visual-workflow.md)。

---

## GPT 生图与素材复用

生图是**本 skill 内建能力**，不依赖其他 skill：`scripts/zcode_image.py` 走 OpenAI 兼容的图像接口，默认 `--profile final` = `gpt-image-2.6-sunburst` / complexity `high` / quality `high`；另有 `premium`（xhigh）、`max`、`explore`（`gpt-image-2.6-flare` / medium）与 `draft`（low）档位。支持 `--health` 零成本核验（默认 2.6 缺失时失败关闭）、`--ref` 参考图编辑、`--size` / `--fit` 尺寸与裁切、`--output-format png|jpeg|webp`、`--compression`、`--background transparent` 与 `--meta-out` 元数据。凭据来自环境变量或本机 provider 配置，不写进仓库。

- **先规划，再生成**：阶段 0 列出视觉资产计划（页面/弹层/状态 × 角色 × 内容职责 × 来源 × 尺寸/裁切 × 变体 × 消费者）。GPT 生成是正式设计能力，不是用户点名才考虑；但也不为使用图片而使用图片，装饰图默认不生成。
- **按任务选档**：Sunburst 做正式素材与精细编辑，Flare 做快速探索；正式默认 high/high，核心主题插画才升 xhigh/max。`complexity` 控制渲染前规划、`quality` 控制渲染细节，两者不混用；失败不静默回退旧模型。
- **统一艺术方向**：正式素材共用一张 art-direction 卡（色板/光照/材质/线宽/构图/禁止项）；角色/物体先出 master 再作 `--ref`，同一 App 保持统一美术风格。
- **槽位合同先于构图**：生成前按真实容器写清比例/裁切/焦点/安全区/输出像素/透明，`scripts/asset_slot.py` 校验合同并在生成后用真实产物裁到显示尺寸、导出中心安全区预览；裁切保留不足或放大过大会直接判失败，避免"好看的图塞不进页面"。
- **系列风格锁**：同系列先出锚点、确认后再批量，后续每张带锚点作参考图；批量后用 `scripts/series_check.py` 按项目自定规格查色板漂移、明度、色相签名与重复，只重出失败项。阈值来自项目实测，不设全局色相/亮度硬规则。
- **AI 与原生分流**：场景插画、复杂背景用生成；小图标、44dp 徽章、精确线条与文字用原生矢量或 UI。同一结构错误重复出现就换路（参考约束 / 局部编辑 / VectorDrawable / 原生），并把路由与理由写进清单。
- **编辑质量可量**：局部编辑后用 `scripts/edit_quality.py` 对比前后与蒙版，报告区内/区外差异、集中度与越界块；不承诺像素级保持，区外漂移如实报告。
- **贯穿全程**：方向概念图（阶段 1）→ 原型补齐视觉（阶段 2）→ 空态/引导/纹理/完成态等专属素材（阶段 3）。三处保持同一视觉语言、参考图、尺寸与裁切规则。
- **生成必须进入设计**：文件放进 `assets/` 并被原型真实引用，登记 `asset-manifest.json`；按真实屏幕比例与裁切验收。**只留下 prompt 或临时图不算完成**；重要文字用真实 UI，不生成进图；不冒充真实产品/品牌/用户照片。
- **先复用，再生成**：查 `asset-manifest.json`、项目已有素材、已登记的概念图与原型资产；能复用就不重新生成，不为微小差异重复生图。
- **素材三态**：参考图（判断输入，不是产出）/ 概念图（只用于方向比较）/ 正式素材（可进产品）。概念图不得直接当生产素材。
- **清单是唯一事实源**：`asset-manifest.json` 记录 id、路径、sha256、类型、来源、provenance（模型/prompt/参考图）、变体、消费者、许可、状态。`scripts/asset_manifest.py` 负责登记与校验（缺文件、hash 不符、临时图残留都会报错）。
- **处理与转换**：尺寸、裁切、透明、压缩、格式、色彩由本机 Pillow 链路完成；`object-fit: cover` 与原生 `CENTER_CROP` 不是同一件事，**焦点与裁切参数必须登记**；px 与 dp/sp 不混用。
- **生图不可用**：明确报告并暂停该环节，可交付完整 prompt 供你在外部真实出图后交回**真实文件**继续；**不静默改用 HTML/SVG 绘图冒充概念图**，也不用占位图冒充已还原。

---

## 能力范围

| 能力 | 交付物 |
|---|---|
| 产品理解与设计目标 | `design-brief.md`（页面-状态地图与出处、目标→问题映射、约束分层、成功标准、非目标、假设）、`coverage.json`（初版） |
| 方向探索 | 方向卡 + 真实概念图（按场景定数：新产品默认 3 个独立假设）+ `concept-prompts.md` + `concept-index.json`（含 sha256）+ `direction-divergence.json` |
| 方向决策 | `direction-approved.md`（逐方向合格性、采用/融合/拒绝、目标方案、理由、风险） |
| 高保真原型 | `prototype/index.html`（单页 inline React，库用本地 vendor，真机机身、可点击）、覆盖矩阵、缩放矩阵、动效矩阵、基准截图、评审与打磨记录、`prototype-notes.md` |
| 原生构图 | 七类屏幕原型（入口/浏览/详情/编辑/统计/设置/空错）、首眼对象与主动作、视觉配重预算（一个主角、一屏一个主动作、等权块 ≤3、首屏 ≤35% 非内容大图）、11 项结构替代对照、模板味 12 项自检、跨页一致性账本（`native-composition.md`） |
| 原生质感与动效 | 平台语法/密度/触控反馈/表面层级规范、motion token、基础与高级动效清单、减少动态降级、`check-motion.py` 静态校验 |
| 视觉深度 | 色彩/材质/光影/空间层级、图形与插画体系、跨页视觉 DNA（Style Bible）、反网页套路清单 |
| 艺术指导 | 产品内容 → 视觉论点的论证链、母题来源、八个可检查决定、默认答案测试（不是风格形容词） |
| 审美评审与咨询 | 构成十条关系（重心/第一眼/视线路径/字体节奏/色彩关系/材质/跨页）、`design_measure.py` 客观事实、补充评审交接包与 Copilot GPT 认知咨询（`review_packet.py` + 宿主带图咨询入口；规定触发与补充咨询均不审批） |
| 完整体验状态 | 数据/交互/转场状态设计、加载/空/错误/离线/权限/锁定/完成、失败回滚与跨页叙事 |
| 素材体系 | `assets/`、资产计划、art-direction、`asset-manifest.json`、生成与复用记录 |
| 产品视觉身份与跨产品差异化 | 产品项目内的视觉身份档案（母题 / 不变量 / 反模式，`visual-identity.md`）、Campaign 方向与防固化、存在混淆风险时的六项检查（换名 / 母题 / 构图 / 视觉语言 / 参考污染 / 产品内一致性）、`check-visual-identity.py` 帧层事实对比（只给事实，不裁决） |
| 原生交接 | `handoff/` 七件套 + baselines（结构 / tokens / 状态 / 素材 / 适配 / 无障碍 / 四类等价契约） |
| 原生实现与验收 | 构建与安装日志、真机截图/录屏、落地对照表、`verification-report.md`（四态矩阵 + 工程/设计双结论） |

**唯一范围**：iOS / Android 移动应用的界面与交互设计，以及把它落地成原生 App。

**唯一相邻载体**：App UI 衍生素材（商店 / 分发渠道的截图与宣传图）——画面主体是**真实 App 界面**，界线在内容来源而不是画布形状。这类素材**不走 0–6 全流程**，但必须先读产品视觉身份档案。

**不在范围内**：幻灯片 / PPT / deck、视频 / 动画成片 / 宣传片、配音 / 音频 / 音乐 / SFX、信息图 / 海报 / 封面等静态平面载体、生产级 Web App 与后端系统、纯代码重构、图层级可编辑 PPTX。

---

## 安装

```bash
npx skills add tongsailong/designwise
```

装完先自检（本 skill 不只是 `SKILL.md` 一个文件）：

```bash
python3 scripts/check-skill.py            # 结构 + 引用 + 版本格式（exit 0 才算过）
python3 scripts/check-skill.py --strict   # 额外检查未被引用的孤儿文件
```

若安装目录里只有 `SKILL.md`，说明 `skills` CLI 版本过旧（≤1.5.15 有只同步单文件的 bug，已在 1.5.19 修复）：

```bash
npm i -g skills@latest        # 或 npx skills@latest add tongsailong/designwise
```

仍异常就用 `git clone` 兜底：

```bash
git clone https://github.com/tongsailong/designwise.git ~/.claude/skills/designwise
```

### 使用示例

没有按钮、没有面板——只需要一句话：

```
「做个 AI 番茄钟 iOS 原型，4 个核心屏幕要真能点击」
「我们的记账 App 首页太乱，帮我重新设计并给出几个真实方向」
「把这个设计做成 Android 原生界面，装到我的测试机上验一遍」
「给这个页面补一套插画和背景，复用已有的视觉语言」
「真机看一下这版的对比度、字号缩放和空态」
```

---

## 支持平台与依赖

**Agent 支持**：Claude Code · Codex · Cursor · Trae · OpenClaw · Hermes Agent，或任何支持 markdown-based skill 的 agent。能力与载体解耦：文档只规定「这一步需要什么能力」（文件读写 / 本地命令 / 真实生图 / 浏览器渲染 / 设计判断（真实像素与渲染） / 真机取证 / 公开检索），具体工具由 agent 按当前环境映射，见 [`references/runtime-adapters.md`](references/runtime-adapters.md)。

**本地工具链**（按需）：

| 依赖 | 用途 |
|---|---|
| Node.js ≥22 + Chrome/Chromium | `scripts/check-ui.mjs`（结构/溢出/图片/对比度/触控/字号采集，`--shot` 截图、`--click/--expect` 交互断言（要求可观察状态变化）、`--record` 连续帧、`--structure` 只报卡片/全宽按钮/重复动作/首屏图片占比/固定栏等结构事实（不改退出码），`--ledger-*` 外观账本；无 npm 依赖） |
| Python 3 | `scripts/zcode_image.py`（真实生图）、`scripts/asset_slot.py`（槽位合同校验与真实裁切预览）、`scripts/series_check.py`（系列风格漂移与重复）、`scripts/edit_quality.py`（编辑局部性量测）、`scripts/check-contrast.py`、`scripts/asset_manifest.py`、`scripts/check-deliverables.py`（产物与 `coverage.json` 一致性只读自检）、`scripts/direction_divergence.py`（方向差异实测）、`scripts/prompt_lint.py`（提示词可执行性自检，advisory）、`scripts/check-android-layout.py`（Android 布局 XML 高风险结构，advisory）、`scripts/icon_check.py`（图标六档导出与事实）、`scripts/benchmark_packet.py`（匿名 A/B 评审包）、`scripts/ref_board.py`（参考板，需 Chrome）、`scripts/extract_grid.py` / `contact_sheet.py` / `chroma_key.py`（图片处理）、`scripts/check-skill.py`；Pillow（图片读写，可选但推荐；`extract_grid.py` / `design_measure.py` 另需 numpy） |
| Android SDK / Xcode | 原生构建；真机装包只走宿主授权的安装入口（见 [SECURITY.md](SECURITY.md)） |

**生图凭据**：`ZCODE_CPA_BASE_URL` / `ZCODE_CPA_API_KEY`，或本机 `~/.zcode/v2/provider_config.json`。不随仓库分发，不写入产物。

---

## 项目限制

- **只做 App UI**。要幻灯片、视频、音频、信息图或生产级 Web App，本 skill 不是合适工具。
- **概念图不是 UI 真相**。图中的文字、伪控件、不可实现效果必须按真实产品与平台规范修正，修正点写进 `prototype-notes.md`。
- **机械校验不是设计验收**。脚本全绿只证明没坏；设计质量要真实截图评审，落地要三方真实对照。
- **HTML 原型的 CSS px 不能直接证明 Android 48dp**。dp/sp 必须在原生侧按密度与字体缩放实测。
- **真机证据不可替代**。设备不在线或缺工具链时标 `PARTIAL` / `BLOCKED`，**不写成通过**。
- **完全空白的品牌从零设计，质量会掉**。凭空画 hi-fi 本来就是 last resort。

---

## 仓库结构

```
designwise/
├── SKILL.md                 # agent 执行入口（行为契约、优先级与流程/Gate 权威）
├── README.md                # 中文 README（默认，本文件）
├── README.en.md             # 英文 README
├── SECURITY.md              # 安全与数据流声明
├── THIRD_PARTY_NOTICES.md   # 移植代码的第三方许可全文
├── LICENSE                  # MIT
├── references/              # 方法论细则（按阶段读）
│   ├── app-visual-workflow.md   # 0–6 阶段完整展开
│   ├── state-map.md             # 页面-状态地图、出处与覆盖闭合
│   ├── direction-strategy.md    # 方向数量、来源、方向卡与差异实测
│   ├── polish-loop.md           # 打磨环：10 问、3 项/轮、停止规则
│   ├── native-platform.md       # 原生平台语法、密度、触控反馈与反网页套路
│   ├── native-composition.md    # 屏幕原型、首眼对象与主动作、配重预算、结构替代与跨页一致性
│   ├── motion-design.md         # 动效 token、基础/高级动效、降级与验证
│   ├── visual-depth.md          # 色彩/材质/光影/空间与跨页视觉语言
│   ├── experience-states.md     # 数据/交互/转场状态与跨页叙事
│   ├── image-generation.md      # 资产计划、art-direction、生图方法与尺寸/质量
│   ├── image-assets.md          # 素材三态、清单格式、集成与溯源
│   ├── design-handoff.md        # 原生交付包、等价契约、token/动效映射
│   ├── app-prototype.md         # HTML 原型规格
│   ├── verification.md          # 四态矩阵、动效证据与工程/设计双验收
│   ├── product-value.md         # 产品原则
│   ├── art-direction.md         # 艺术指导：从产品内容推出视觉论证
│   ├── critique-guide.md        # 六维评审 + 构成十条关系 + App 三项 + 原生质感与动效
│   ├── design-review-handoff.md # 评审交接包、九个问题与 Copilot 认知咨询采纳边界
│   ├── copilot-integration.md   # 协作契约：准入两问、合同与证据关联、SG↔A/B/C/E、失败分流
│   ├── design-styles.md         # HTML 原生风格库
│   ├── design-research.md       # 参考板、六行拆解与外观账本
│   ├── visual-identity.md       # 产品视觉身份：三层职责、分析维度、推导、Campaign 防固化
│   ├── cross-product-differentiation.md  # 跨产品六项检查、触发条件与归因表
│   ├── brand-asset-protocol.md  # 品牌资产 5 步
│   ├── routing-table.md · workflow.md   # Reference 按需加载唯一权威 · 开工交互与目录约定
│   └── runtime-adapters.md · zcode-host.md  # 宿主能力映射
├── assets/                  # 起手组件与样张
│   ├── ios_frame.jsx · android_frame.jsx · design_canvas.jsx
│   └── style-specimens/     # 风格样张（App / 中文东亚）
├── scripts/                 # 生图 / 处理 / 验证 / 差异实测 / 截图测量 / 评审包 / 同步
└── demos/                   # 能力演示（中英双版 HTML）
```

> `test-prompts.json` 是**验收提示集**（人工或会话内逐条执行的断言清单），不是自动测试框架；`scripts/check-skill.py` 只校验它存在。

### 维护者：源码仓库与运行时副本

本仓库（git 工作区）是**唯一源码**；agent 的 skills 目录是**运行时副本**，只由 `scripts/sync_runtime.py` 单向写入。不要手工改副本：

```bash
python3 scripts/sync_runtime.py --to ~/.zcode/skills/designwise --check   # 0 = 无漂移
python3 scripts/sync_runtime.py --to ~/.zcode/skills/designwise --apply   # 写入缺失/不同的文件
python3 scripts/sync_runtime.py --to ~/.zcode/skills/designwise --apply --prune  # 删除副本多余文件（危险）
```

脚本自动排除 `.env` / `.env.*`（保留 `.env.example`）、`assets/personal-asset-index.json`、`.git`、`node_modules`、`design-demos`、`__pycache__`，以及**开发资产**：根目录 `AGENTS.md`、`scripts/test_*.py` 与 `.zcode/`。**`LICENSE` 始终随副本分发**（MIT 义务，不得排除或删减）。排除对源与副本两侧同时生效，因此排除生效前已存在于副本中的旧开发资产不会被 `--check` 报为漂移、也不会被 `--prune` 删除，需单独清理。详见 [`references/zcode-host.md`](references/zcode-host.md)。

---

## 上游项目与致谢

本项目的视觉方法论与部分资产来自上游：

**[花叔Design · huashu-design](https://github.com/alchaincyf/huashu-design)** — 作者 [@alchaincyf](https://github.com/alchaincyf)（花生 / 花叔），MIT License。

- 上游 Star 趋势：<https://star-history.com/#alchaincyf/huashu-design&Date>
- **样张资产来源**：`assets/style-specimens/` 取自上游同一路径，与本仓库文件字节一致。上游以 MIT License 发布仓库内容，样张是其**原创 HTML/CSS 演绎**（题材与数字虚构）；风格名中的设计师 / 工作室与书名只作**风格参照**，不是其作品的复制，也不代表作者授权或背书。
- **移植代码**：`scripts/extract_grid.py`、`contact_sheet.py`、`chroma_key.py` 移植自 huashu-gpt-image（MIT），copyright 与许可全文见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)，各文件头部保留来源声明。

> 上游作者的自我介绍归上游：花生是 AI Native Coder、独立开发者、AI 自媒体博主。

**本分支的差异**（谁做了什么，不混淆）：本分支由本仓库维护者独立维护，在保留上游视觉方法论与风格库的前提下，重构为 **GPT-first 的 App UI 单一标准流程**，并把产品价值判断、素材清单与溯源、原生转译与真机验收纳入同一流程。README 中标注「上游 / 原作者」的内容，其版权与贡献归上游作者。

---

## License

[MIT License](LICENSE)。你可以**自由使用、修改、分发**，**包括商业用途**——公司内部用、客户商单交付、做成付费产品对外卖，都没问题。无需事先授权、无需付费。注明出处不强制，但欢迎。

保留的 MIT 代码与版权声明不得删除或改写：见 `LICENSE` 与 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。生成的设计素材不自动继承 MIT。
