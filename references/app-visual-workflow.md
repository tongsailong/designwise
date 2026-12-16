# App 视觉工作流 · 阶段展开

> **本文件是 `SKILL.md` §2 的阶段执行细则权威展开，不是第二套流程。** 阶段编号、Gate 编号与核心契约以 `SKILL.md` 为准；**每阶段的执行顺序、模板、通过条件细化、证据格式与常见失败以本文件为权威**；不另立阶段或 Gate。
> 冲突时以 `SKILL.md` 的阶段契约修正本文件；专业方法细节分别以对应 Reference 为准。Reference 按需加载的唯一路由权威是 `references/routing-table.md`；本文不另列路由集合。

---

## 0. 总览与追溯

```
0 产品事实与设计语境 ──SG0──> 1 设计研究与三方向 ──SG1──> 2 高保真 App 原型与覆盖 ──SG2──>
3 设计评审与打磨 ──SG3──> 4 设计验收与原生交接 ──SG4──> 5 Android 原生实现 ──SG5──>
6 真机验收与持续迭代 ──SG6──> 交付
```

**同一批 id 贯穿全程**：`P*` 页面 / `S*` 弹层 / `X*` 全局状态。它们在
`design-brief.md` → `coverage.json` → `direction-approved.md` → `prototype-notes.md` → `handoff/` → `verification-report.md`
之间互相引用。**不另建追溯报告，不重新编号。**

**治理接口不在本表**：SG 只是设计工作的事实状态。需要跨交接跟踪验收承诺时，按 `references/copilot-integration.md` 建立 Copilot 合同与证据关联；阶段、门与产物不因治理状态改变，也不新增阶段。

**GPT 设计认知闭环**：按 `gpt-cognition-loop.md` 经正式 Copilot 咨询做需求认知（新产品/整机重设计/全新视觉体系/无有效 Brief 或方向未定必须参与）、现场证据修正、方向咨询（真实结构/信息架构/导航/交互/视觉方向分歧时，只提供建议，**不决定方向**）、Prompt 共创（首次正式生成方向图/主视觉/重要素材前必须参与）、生图后真实像素视觉诊断（用户明确要求或关键素材评审必须参与，含明确对生成图不满意时）与分类迭代；每步产出与 ZCode `ADOPTED/MODIFIED/REJECTED` 处置写入 `design-cognition.json`（校验：`scripts/cognition_record.py verify`）。它是阶段内认知步骤，不新增阶段/Gate，不改变 `direction-approved.md` 的用户选择权，也不重复 Copilot 的调用身份与图片证据台账；设计认知咨询与 Copilot 治理是两条独立能力链，不要求建治理合同。

**上游设计体系继承（Huashu Design 3.5.0，MIT）**：共享设计方法只在 DesignWise 这一条流程里执行——开工三件事（`learn.py` 偏好、`design_lint.py ledger` 外观账、`capabilities.py` 能力）、事实验证先于假设、从已有上下文出发、品牌资产协议、三方向门、素材分档、模板装饰与诚实内容、打磨环、Gate 文件、风格库与样张、范式/参考板/测量工具、进化协议。非 App 模块（deck/motion/网页/信息图/小红书/小程序）不进入生产范围，但其共享风格库与样张保留作参考。

| 阶段 | 最小产物 | Gate 一句话 |
|---|---|---|
| 0 | `product-facts.md` + `design-brief.md` + `brand-spec.md`（涉品牌时）+ `coverage.json`(初版) + 可选 `design-cognition.json` | 事实有出处、范围与设计语境清楚、品牌资产已核验、目标可判定 |
| 1 | `directions.md` + `design-demos/dir-1..3.html` + 每方向截图 + `polish-log.md`（每方向一轮）+ `direction-approved.md` | 六候选按三逻辑、三份真实完整初稿、真实截图与打磨、**摆出来并由用户选择或记录合法豁免**、方向差异有实测/审查、八个决定默认答案测试有结论 |
| 2 | `prototype/index.html` + 每屏截图 + 覆盖矩阵 + `asset-manifest.json` | 已选方向做成完整可交互 App 原型、form 先于屏、真实素材、大档不崩、覆盖有去向 |
| 3 | `prototype-notes.md` + `polish-log.md` + 评审/打磨截图 + `asset-manifest.json` | 真实逐屏截图、致命零、至少 2 轮打磨、改有前后图、lint/点击/离线过 |
| 4 | `handoff/` 七件套 + baselines + 外观账登记 | 设计验收通过，实现端不用猜 |
| 5 | 原生工程 + 落地映射表 + 构建/安装日志 | 结构按设计落地、组件没被降级替换、业务规则保留 |
| 6 | `verification-report.md` + `coverage.json` 终版 | 四态矩阵有本轮真机证据、双验收分开、经验回流 |

---

## 1. 阶段 0 · 产品事实与设计语境（SG0）

### 1.1 执行顺序（阶段 0 权威展开）

0. **开工三件事（几秒钟，不阻塞）**：
   ```bash
   # $HD = 本 skill 根目录（SKILL.md 所在目录），不是用户项目目录
   python3 "$HD/scripts/learn.py" <主题词…>        # 用户偏好原话 + 相关经验
   python3 "$HD/scripts/design_lint.py" ledger      # 最近交付的外观，主动避开重复
   python3 "$HD/scripts/capabilities.py"            # 本机工具与图片能力分档（T0/T1/T2）
   ```
   没有记录就继续；偏好有适用范围，不把某类物料偏好外溢成所有设计默认。机制见 `evolution.md`，能力分档见 `materials.md`。
1. **事实先于假设**：涉及产品/技术/版本/规格/发布状态的断言先查权威来源（外部检索可用时核实官方来源）写进 `product-facts.md`；搜不到问用户并标 `NOT VERIFIED`。**这一步在问问题之前。** **GPT 需求认知**：新产品设计、整机 UI/UX 重设计、全新视觉体系、无有效 Brief 或方向未定任务的阶段 0 **必须**经正式 Copilot 咨询（`gpt-cognition-loop.md`），先于方向投入；已有有效 Brief、方向确定且仅局部修正可跳过记理由；不可用写原因。
2. **读现场**：项目规则、现有设计系统与 token、**代码**、真实素材、既有截图与运行记录；**已有有效 brief/地图/设计系统时直接复用，只补本次变化部分**。**开工经验检索**：本项目上次 `verification-report.md` 经验节 → `design-lessons.md` 标题与「症状」→ `aesthetic-cases.md` 索引 → 外观账本最近条（`design-research.md` §7.3）；命中写进 `design-brief.md`「已知风险」，零命中不阻塞。**设计语境调查**：按 `design-context.md` 读用户已有 design system、codebase、参考与竞品；没有则找，仍没有才说明「基于通用直觉做，通常做不出符合品牌的作品」并按 fallback 策略。**GPT 认知修正**：现场重要事实推翻/修正/补充原有认知时，用正式咨询（`--prior-consult` + `--feedback`）回传并保留原记录；无实质变化不重复。
3. **品牌资产协议**（`brand-asset-protocol.md`）：涉及具体品牌，或设计里出现任何能被认出的产品或品牌（对比、榜单、评测、介绍）时，两类都触发。**出现几个产品就取几个官方 logo**，不是有就用、没有拉倒；资产 > 规范：logo、产品图、UI 截图比色值重要。五步：问 → 搜官方渠道 → 下载 → 核验 → 固化为 `brand-spec.md`。不得凭想象画品牌。
4. **页面-状态地图**（方法见 `state-map.md`）：用稳定 id 覆盖范围内全部用户可见页面 `P*`、弹层 `S*`、全局状态 `X*`（权限拒绝、离线、首装首启、空数据、错误、计费/广告不可用、额度用尽等）。每项写：用户目标、入口与出口、主要功能、关键信息与**数据/规则出处**、状态集合、平台约束、当前问题、值得保留的成熟体验（附依据）、确认要重构的部分。**出处规则**：界面上每个数值与业务规则必须引用真实 UI 代码路径（`file:line`）或数据源；只找到文档/注释规则时区分「文档规则」与「UI 实际路径」，冲突**列为待决**，不静默采用。**深度按风险**：整机/多页面 → 全量地图；单页 → 该页 + 出入状态；只改 token → 不建地图。可复用现有清单与截图，但不得用数量或截图代替每页判断。
5. **产品模型、三问、屏幕原型与信息优先级**：按 `product-understanding.md` 写一页产品模型卡（七栏，逐条标 `VERIFIED|ASSUMPTION|UNKNOWN` 与出处；单页增量可只写本次相关事实）；答三问：谁在用、此刻要完成什么、系统替他承担了哪部分复杂性；范围内每页写一行：**屏幕原型**（`native-composition.md` §2：入口/浏览/详情/采集/统计/设置/空态）、第一眼看什么、主动作是什么及在哪、什么在下一层、什么不进首屏，并写系统替用户承担了什么。按 `product-value.md` §0.8 判一次可选用户心理驱动（痛点/爽点/痒点）：有真实依据才写，缺证据标 `ASSUMPTION`/`UNKNOWN`，不适用省略；它是洞察工具，不是第五层原则，不新增 Gate。
6. **Form 五问与方向准备**：按 `workflow.md` 在正式出方向前答 Form 五问（主屏形态/签名处/数据的形状/颜色回答什么/嗓音），可参考 `app-paradigms.md` 的 8 类范式与 45 个范例，但范式是弹药不是模板；这些答案进入方向卡并在 SG1 被用户选择检验。
7. **原生可行性前置检查**（不得推迟到阶段 4）：平台与最低版本、字体缩放上限、系统栏与安全区、键盘、dp/sp、触控、导航惯例、权限、深色模式、性能、动效与触感、减少动态、素材格式；**做不到的设计不要画进方向**。
8. **目标映射与范围冻结**：每个目标回指已识别问题（`P*`/`S*`/`X*`）或有依据的保留项，成功标准可判定；记录本次不做什么。整机/多页面任务初始化 `coverage.json`（schema 与字段见 `SKILL.md` §6.3 与 `state-map.md` §7；阶段 0 只写已发生事实，不预填 build/证据/设备 pass；旧版 `pages/overlays/global_states` 不是合法交付格式，`check-deliverables.py` 会拒绝）。
9. **视觉定位与资产计划**：按 `art-direction.md` §2–§3 写**论证链**（产品事实 → 情绪目标 → 视觉论点 → 母题与形式 → 具体决定）；八个决定（论点/母题/色彩关系/字体声音/构图/材质光/图形语言/节奏签名）各写一句可检查的话。「高级、简约、现代、科技感」不算艺术指导；默认答案测试按 `critique-guide.md` 概念维判据判。写清气质、色彩、材质、光影、字体、图形与动效人格（`visual-depth.md`），并按 `image-assets.md` §1.5 列出每个图像槽位（位置/角色/内容职责/来源/尺寸/变体/消费者）；计划外不临时加图。**产品视觉身份**（`visual-identity.md`）：有档案按它写定位与不变量；没有时，若涉及对外素材、与同开发者其他产品存在混淆风险或需跨端一致，先建最小三档（母题+不变量+反模式）；否则沿用现有设计系统。
10. **体验基调与核心任务状态闭环**：写核心流程的进入—行动—等待—结果—收束，以及本次必须出现的状态与转场（`experience-states.md`）。核心任务必须写状态闭环：目标 → 关键决策点 → 加载/空/错/权限/成功 → 失败恢复与下一步；阶段 2 逐项可演，`coverage.json` 与交接沿用同一批状态。只设计正常态或只写成功路径的方案在阶段 2 会被覆盖矩阵挡下。

**GPT 需求认知与现场修正（`gpt-cognition-loop.md` §2–§3）**：新产品设计、整机 UI/UX 重设计、全新视觉体系、无有效设计 Brief 或方向未定任务的阶段 0，必须先用正式 Copilot 咨询需求认知，输出问题与业务目的、目标用户/场景、痛点与体验诉求、期望视觉感受与使用效果、约束、设计空间、待验证事项、成功标准，并区分已确认事实 / GPT 推断 / 待验证假设 / 必须遵守约束 / 尚待用户决策；不能只复述原话，要主动指出隐含问题与设计机会。已有有效 Brief、方向确定且仅局部修正时可跳过并记录理由。随后 ZCode 读真实项目结构、页面组件、规范/资产、业务规则与运行约束，把证实/推翻/新增证据写回 brief 与 `design-cognition.json`；重要事实推翻、修正或补充时用 `--prior-consult` + `--feedback` 回传修正，保留原记录，无实质变化不重复。不可用或跳过时写清 `unavailable`/`skipped` 与理由，不伪造。

### 1.2 `product-facts.md` 与 `brand-spec.md`

`product-facts.md` 至少记录：产品/技术/版本/规格/发布状态事实、来源（官方文档/检索/代码）、核验日期；查不到标 `NOT VERIFIED` 与假设；不得凭记忆断言「还没发布」。

`brand-spec.md`（涉及具体品牌/产品时必须）记录：品牌/产品名称、官方 logo 与产品图/UI 截图的本地路径与 sha256、来源 URL、品牌色值/字体/资产使用边界、未能取得的资产与诚实替代说明；五步协议见 `brand-asset-protocol.md`。

### 1.3 `design-brief.md` 模板

```markdown
# 设计 Brief · <项目/功能名>

## 事实与出处
- product-facts.md 引用与关键事实（来源 + 日期）：
- 品牌资产：brand-spec.md 路径与关键约束（涉品牌时）
- 项目规则要点：
- 现有设计系统 / token / 组件：
- 数据与规则出处：`<file:line>`（逐条）

## 产品与用户
- 产品定位：
- 目标用户：
- 核心场景：
- 核心任务：
- 系统替他承担的复杂性：
- 心理驱动（可选，见 `references/product-value.md` §0.8；不适用就整段省略）：
  - 主要心理驱动：痛点 / 爽点 / 痒点（可写一个主要 + 辅助；不要求三个都有）
  - 具体用户场景与证据：谁、在哪个时刻、因为什么（只有结论没有场景 = 未验证）
  - 用户期待或担忧：
  - 产品可以兑现的价值：
  - 证据状态：`VERIFIED`（附出处）/ `ASSUMPTION` / `UNKNOWN`

> 心理驱动只在有真实信息时写：用户已提供的信息直接用，不重问；缺证据标 `ASSUMPTION`/`UNKNOWN`；不适用的产品不写，不为填模板补想象出来的需求，也不因此新增确认环节。

## 本次目标与范围
- 目标（回指 P*/S*/X*）：
- 范围内：
- 范围外（冻结）：
- 成功标准（可判定）：

## 页面-状态地图
（见 state-map.md 的字段表；整机/多页面必须全量，局部按风险取深度）

## 信息优先级与结构选择（范围内每个页面一行，生图前写）
| id | 屏幕原型 | 第一眼看什么 | 主动作（位置） | 下一层 | 不进首屏 | 拒绝的网页默认 | 系统替用户承担什么 |
|---|---|---|---|---|---|---|---|
| P1 | 入口/概览 | 今日步数与目标完成度 | 开始今日计划（内容流首个实心按钮） | 时段分布 | 历史明细 | 大 hero + 2×2 指标卡 | 自动合并同源数据，不让人手动汇总 |

> 原型取值见 `native-composition.md` §2；主动作一屏只一个，位置写清在内容流、固定主按钮还是行内；「拒绝的网页默认」写这个结构最容易被套用的网页做法（大 hero/卡片墙/等权 Dashboard/居中空态），没有则写「不适用」。

## Form 五问（每个新屏/方向开工前）
- 主屏形态（App 范式 / 数据形状）：
- 签名处：
- 数据的形状：
- 颜色回答什么：
- 嗓音：

## 约束
### 硬约束（任何方向都不可突破）
- 品牌 / 视觉资产：
- 平台 / 系统版本：
- 业务规则 / 数据口径（附出处）：
- 无障碍 / 法务 / 隐私：
- 必须保留的页面或流程（附依据）：

### 可探索约束（方向可以自由诠释）
- 布局骨架：
- 信息组织：
- 视觉母题 / 气质：
- 动效与反馈：

## 原生可行性
- 平台与最低版本 / 密度 / 字体缩放：
- 系统栏 / 安全区 / 键盘 / 深色：
- 触控 / 导航 / 权限：
- 性能 / 动效 / 触感 / 减少动态 / 素材限制：

## 视觉定位与艺术指导
- 论证链：产品事实 → 情绪目标 → 视觉论点 → 母题与形式 → 具体决定（见 `art-direction.md` §2）
- 八个决定（各一句可检查的话）：视觉论点 | 母题来源 | 色彩关系 | 字体声音 | 构图与主角 | 材质与光 | 图形语言 | 节奏与签名
- 默认答案测试：换到同类产品仍成立 / 无法截图检验 / 去掉不影响表达 → 重写或删除
- 额外无图论证咨询（规定需求认知之外）：论证链自评后仍有实质不确定、且影响面大时可按 `design-review-handoff.md` 发起**无图认知咨询**（只讨论论证链与母题；Copilot 未看画面，不评价像素）；跳过写理由
- 气质（三个能指向产品/用户的词）：
- 色彩 / 字体 / 材质 / 光影 / 图形 / 动效人格：
- 图像槽位：位置 | 角色 | 内容职责 | 来源 | 尺寸/裁切 | 主题变体 | 消费者
- 计划外不新增；生成物必须进原型与 manifest

## 体验基调与核心任务状态闭环
- 进入 → 行动 → 等待 → 结果 → 收束：
- 核心任务：目标 → 关键决策点 → 加载/空/错/权限/成功 → 失败恢复与下一步：
- 本次必须出现的状态与转场：
- 反馈与触感策略：

## 待决（规则冲突/需用户拍板）
- [ ] <文档规则> 与 <UI 路径> 不一致：影响 P3；需确认以哪个为准

## 假设
- [ASSUMPTION] ...（未确认，影响范围与验证方式）

## 非目标
```

### 1.4 SG0 核对口径

按 `SKILL.md` §2 阶段 0 的证据门逐条核对（事实来源、设计语境、品牌资产、范围、出处、待决、目标、可行性、冻结、id 集合、Form 五问、信息优先级与核心任务状态闭环）；本文件不重复抄写通过条件。**深度按改动范围**：整机/多页面建全量地图，单页只做该页与出入状态，只改 token 不建地图。

**不通过的高频原因**：只写页面清单没有状态；规则抄文档；不核实产品事实；涉品牌只抽色不取 logo；「保留依据」写成「保持原样」；目标写成「提升体验」。

---

## 2. 阶段 1 · 设计研究与三方向（SG1）

**唯一方法权威：`references/directions.md`（Huashu 三方向门）。** 本节只给 DesignWise 的执行顺序、记录格式与证据边界；旧版「按场景 1..N 概念图/共用块/差异实测脚本」管线已退役，不得混用。三方向门 **100% 触发**，指定风格或品牌也不豁免；唯一豁免（都要在 `direction-approved.md` 记用户原话或理由）：① 用户本次会话明说跳过；② 同一项目内已选定方向后的迭代；③ 非设计的机械操作。

### 2.1 执行顺序

1. **研究素材与参考（可与候选并行）**：
   - 能力分档按 `materials.md`：`capabilities.py` 探测，真实图片网关 `scripts/zcode_image.py`（T1）或 `fetch_images.py`（T0）或程序化材质；缺能力不阻塞但如实降级并说明。
   - **App 真实竞品/范式研究**：按 `app-paradigms.md` 选型/参照；用 `appstore_shots.py` 取同类目商店截图接触表、`ref_board.py` 把参考截成参考板，**亲眼看**；`ref_card.py measure` 量参照的色板与版面规则；版权参考留 `refs/` 不进交付物。
   - 每个方向先定**主角素材**（真图/生成图/程序化材质/数据图像/巨字等），写进方向卡；内容必需的图先取齐再设计，不让三个方向都是纯排版、不拿 emoji/SVG 灰块顶替。
   - Prompt 共创：首次正式生成探针图/主视觉/重要素材前必须按 `gpt-cognition-loop.md` §3.4 做 Prompt 共创（九字段完整优化版 Prompt + ZCode 处置落盘）；真实生图每张保留 `--prompt-out`/`--meta-out` 并绑定 sha256，记录 `asset-manifest.json`；不可用或失败不得用假图冒充。
2. **六候选（三套逻辑各两个）**：写成六张方向卡（不画缩略图页）：
   - **最佳设计师** ×2：预算无上限时最适合这个题材的两位设计师，用他的思维从头做；
   - **现实参照** ×2：同一媒介（App）里核实过的出色作品，用 `ref_board.py` / `appstore_shots.py` 截图亲眼看，再拆设计语言；
   - **秒数轮盘** ×2：按 `directions.md` 用当前秒数（`date +%S`）从完整 `references/design-styles.md` 与 `assets/style-specimens/` 抽风格并先看样张图。
   每张卡写清：主屏形态、签名处、数据的形状、颜色回答什么、嗓音、结构骨架、核心交互、来源与借用的一层、主角素材、form 来自产品的哪里。**有来源的候选借一层，不借一身**：看原图、量数字，只借机制（结构、数据形状、信息顺序），配色/字体/形状从题材重新长；做完和参照并排跑 `ref_card.py compare`（App 可用 `--ignore-layout` / `--brand`），像参照的新版本就换表达层重做。
3. **挑三张**：从六个候选里挑最强、彼此最不一样、不撞外观账本的三张；三张里最多一张「用力过头」（整页做成道具/万能隐喻，去掉手法信息反而更清楚）；另外三个用一两句话作为备选告知用户。三方向必须骨架上不同（App 结构/导航/首屏形态/数据形状至少两项不同），不是换色或换字体。
4. **三份完整初稿**：每方向做 1 个完整 HTML（`design-demos/dir-1.html`、`dir-2.html`、`dir-3.html`，或 `design-demos/<task>/dir-1..3.html` 并在 `directions.md` 记路径）+ 按目标设备宽度真实截图；App 方向默认做至少代表首屏/核心任务的完整可开页面，遵循 `app-prototype.md` 的架构与设备框，不手写 Dynamic Island/status bar。**不得用文字描述、色块页或 mock 图充当完整初稿**。
5. **每方向一轮打磨**：用 `polish.py shot <html> --mobile`（或 check-ui 逐屏截图）出原尺寸截图，逐张看、写下最伤的三处、改并复看一轮；记录写入 `polish-log.md`（含轮次、截图路径、改动）。初稿是给用户选方向的，不磨到完工。
6. **摆出来交给用户选（必须停）**：按 `directions.md` Phase 6 把三个真实初稿与截图并排摆给用户（文件名/路径 + 每方向一句话策略 + 来源/参照说明），说清下一步等选择；**不要替用户选**，也不要用 GPT 咨询结果代替用户选择。用户选择/混合/拒绝的原话与日期写进 `direction-approved.md`；用户一次拒绝全部时给可执行修正项并只重出受影响方向。豁免三方向的任务：把用户原话或豁免依据、方向与实现记录写进 `direction-approved.md`。
7. **方向审查与记录**：多方向外观差异用 `python3 "$HD/scripts/design_lint.py" compare <dir-1.html> <dir-2.html> <dir-3.html> --ignore-layout`（必要时 `--brand`）量色板/骨架，`same-skeleton`/`reskin` 是待复核信号，结合方向卡判断，确认结构同构才换骨架；App 初稿之间与参照做 `ref_card.py compare`；查外观账本避免与最近交付重复。GPT 方向咨询（有真实结构/IA/导航/交互/视觉分歧时按 `gpt-cognition-loop.md` §3.3）只提供意见，ZCode 逐条 `ADOPTED/MODIFIED/REJECTED`，不是选择者。八个决定的默认答案测试、机会成本、与 `P*`/`S*` 对应、体验基调、状态字段（实施基线 / 实验推荐，**唯一基线**）写入 `direction-approved.md`。
8. **可选独立复核**：高风险或用户要求第二意见时派 ZCode 内置子 Agent 做只读复核。

### 2.2 `directions.md` 记录格式

```markdown
# 三方向探索 · <任务>

## 研究
- 能力档位：T0 / T1 / T2（capabilities.py 依据）
- 真实竞品/范式：<参考名 + refs 路径 + appstore_shots/ref_board 截图>；借的一层与不借的一层：
- 品牌资产：brand-spec.md 路径/约束（涉品牌时）
- 风格库抽签：秒数 <S> → 风格 1/2（样张路径）

## 六候选方向卡（三逻辑各两张）
| id | 逻辑 | 来源/参照 | 主屏形态 | 签名处 | 数据的形状 | 颜色回答什么 | 嗓音 | 结构骨架 | 核心交互 | 主角素材 | form 来自产品的哪里 | 借用的一层/不借的 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | 最佳设计师 | … | … | … | … | … | … | … | … | … | … | … |
| ... |

## 挑三张与理由
- 选中：C? / C? / C?（为什么最强、为什么彼此最不一样、为什么不合谋成同一外观家族）
- 备选一句话：C? / C? / C?
- 用力过头检查（最多一张）：

## 三份初稿
| 方向 | HTML 路径 | 截图路径 | 打磨轮次（polish-log） | 一句话策略 |
|---|---|---|---|---|
| 1 | design-demos/dir-1.html | design-demos/shots/dir-1.png | 1 | … |
| 2 | … | … | 1 | … |
| 3 | … | … | 1 | … |

## 差异实测与对照
- design_lint.py compare 输出：…
- ref_card.py compare（vs 参照）：…
- 外观账本检查：…

## 用户选择
- 呈现日期/版本：…；用户原话：…（豁免时写豁免原话/理由）
```

### 2.3 `direction-approved.md` 模板

```markdown
# 设计方向决策

## 状态
- 状态：实施基线 | 实验推荐
- 任务 / 日期 / 决策人：用户选择（ZCode 记录）；豁免时记录依据
- 与 P*/S* 的对应：

## 方向与呈现版本
- 方向数：3（或豁免后 1 主＋1 变体）
- 呈现给用户的版本与截图：
  | 方向 | HTML 路径 | 截图路径 | sha256 | 来源 | 结构骨架一句话 |
  |---|---|---|---|---|---|

## 差异实测
- 文件/命令输出：design_lint.py compare（--ignore-layout/--brand）、ref_card.py compare
- 判定与复核：distinct / same-skeleton / reskin（待复核信号如何核对）

## 逐方向合格性
| id | 核心需求 | 信息与操作清晰 | 严重可用性问题 | 违反产品规则 | 编造数据/诱导 | 原生可实现 |
|---|---|---|---|---|---|---|

## 用户选择（必填；方向门核心证据）
- 展示内容：三个初稿路径 + 截图 + 每方向一句话策略
- 用户选择原话（逐字，含日期/轮次）：…
- 混合选择（如有）：…
- 豁免（仅用户本次明说跳过/同项目已选方向迭代/非设计机械操作）：原话或依据…
- 未替用户选择的确认：ZCode 没有把 GPT 咨询或自判当作选择

## 体验基调（决定后写）
- 材质/光影气质：
- 图形与图像语言：
- 动效人格（克制/精密/活泼）与主缓动：
- 签名细节（一处）：

## 八个决定的默认答案测试
| 决定 | 换到同类产品是否仍成立 | 能否被截图检验 | 去掉是否变差 | 是否只是更贵的默认值 | 结论 / 替换或降级理由 |
|---|---|---|---|---|---|
| 视觉论点 | | | | | |
| 母题来源 | | | | | |
| 色彩关系 | | | | | |
| 字体声音 | | | | | |
| 构图与主角 | | | | | |
| 材质与光 | | | | | |
| 图形语言 | | | | | |
| 节奏与签名 | | | | | |

## 机会成本与风险

## 咨询与复核
- GPT 方向咨询（如有）：记录路径 / 身份核验 / 处置
- 可选独立复核：复核方 / 范围 / findings / 未采纳意见与反证
```

### 2.4 SG1 核对口径

按 `SKILL.md` §2 阶段 1 的证据门核对；**已有有效方向记录且目标未变时直接复用，不重新生成；同项目选定方向后的迭代不再重走三方向**。高频失败：跳过方向门或没让用户选就进入原型；三方向只是同骨架换色；没有真实完整初稿/截图；初稿没做一轮打磨；只夸采用的那个；混合选择没写统一逻辑；把 GPT 咨询当用户选择。

---

## 3. 阶段 2 · 高保真 App 原型与覆盖（SG2）

### 3.1 执行清单

1. 只做用户已选定方向（`direction-approved.md` 状态=实施基线）；不做未采用方向的 HTML；没走三方向的合法豁免先补齐方向/实现记录。
2. **Form 先于屏幕**：先答 Form 五问（主屏形态/签名处/数据的形状/颜色回答什么/嗓音），再定设计系统并写入 HTML 开头注释或 `design-brief.md`；不先套模板再补理由。
3. 架构默认**单页 inline React**（`app-prototype.md` §0；库可用 `assets/vendor/` 本地副本，`file://` 可双击开）；iOS 用 `assets/ios_frame.jsx`，Android 用 `assets/android_frame.jsx`；**不手写 Dynamic Island / status bar / Home Indicator / 设备外框**。
4. **默认交付形态：4–6 个核心屏的平铺可交互展示板**（`assets/showboard.jsx` 的 `hero|flow|closeup` 一种布局，不要五六台手机等距排一排），每屏各自独立状态机、能真实点 tab/按钮/开关/弹层；覆盖矩阵决定其余 `P*`/`S*`/`X*` 通过真实路径、审阅路由/参数或结构化 `deferred-native` 到达。4–6 是展示板默认核心屏数，**不是覆盖上限**；整机/多页面不得把其余页面压成「可到达」却不建模。局部迭代只渲染受影响屏，未改动屏复用已有渲染与截图。
5. **真实素材**：按 `materials.md` 的 T0/T1/T2 与 `image-generation.md` 生成/取得真实图片（首选 `zcode_image.py`，生成前 Prompt 共创、保留 meta/prompt、串行；缺能力时退一级并如实说明），登记 `asset-manifest.json`（来源、路径、sha256、消费者、许可/提示词）。不用灰块/色块/手画 SVG 顶替内容必需图；概念图/方向初稿的伪控件、编造数据、不可实现效果按真实产品修正并记录。
6. 真实交互与状态：tab 切换、按钮/卡片/开关、弹层开合、返回可达、关键流程走通；`P*`/`S*`/`X*` 逐项有去向：`rendered` / `deferred-native`(+理由+`native_verify`，且 `native` 不得为 `not-applicable`) / `not-applicable`(+理由)。**原型是否适用由任务范围决定**（`coverage.json` 的 `scope`）：`local-patch` 不建新原型（但省的是原型，不是受影响页面的验收）；`single-page` 看结构与交互是否变化；`multi-page` 至少一个 `rendered` 或代表性页面 `native-runtime` 的 action/reach 证据；`full-app` 必须覆盖核心页面与复杂交互并写 `design_validation`（medium + **`core` 必验核心页列表** + ≥2 个唯一 representative 页面 + evidence）；`action`/`reach` 证据要是 `check-ui.mjs` 机器记录（`allPass` + `ok` 断言），截图不算。
7. 缩放矩阵默认 `1.0 / 1.3 / 1.6 / 2.0`；**多列布局、label+value 同行、固定高度弹层/卡片必须在最大档渲染**；浏览器 zoom 不算，实现方式写 `prototype-notes.md`。
8. 机械验证：`check-ui.mjs`（`--click/--expect` 交互断言；`--reach` 断言关键控件滚动后完整入视口；`--structure` 只报结构事实；`--allow-static-expect` 只用于明确标记的静态断言）、`check-contrast.py`、`check-motion.py`、`polish.py shot`、`design_lint.py check`；退出码 1 即不得进评审。按目标视口截图作基准图，命名与 `P*`/`S*` 对齐。
9. **原生平台语法与动效**：导航/密度/触控反馈/表面层级按 `native-platform.md`；设备框只用现成组件；不出现网页套路；motion token + 基础动效（按压/选中/tab/弹层/加载/内容入场/结果）+ 必要转场/共享元素；可中断、可重复触发、减少动态有降级；动效矩阵写入 `prototype-notes.md`。
10. **完整体验状态**：数据态 + 交互态 + 转场态可演；乐观更新失败回滚；完成态有下一步；状态切换不改布局骨架。

**全 `deferred-native` 不再是自动豁免**：`deferred-native` 必须逐项写结构化 `defer`（具体页面 / 为什么不用原型 / 已有替代验证 / 风险 / 是否影响后续设计判断）。只有本次确实不产生新界面（纯原生实现、仅换 token、只改业务逻辑）才允许整册无原型；`multi-page`/`full-app` 全册推给原生会被 `check-deliverables.py` 挡下。`native-runtime` 路线必须提供真实运行/交互（action/reach）证据，静态截图不算；`full-app` 至少要有一个核心页 rendered，或有 `native: done` 页面项的 action/reach 证据。

**阶段 2 机械验证与视觉硬约束（补充）**：
- **页面地图有而原型没有的项不得静默消失。**
- `check-ui.mjs`：`--structure` 输出结构事实（卡片数、全宽实心按钮、胶囊、重复动作、首屏图片占比、固定栏位置与高度等），只定位不判决；不计算等权块分组与固定栏/内容实际重叠，这两项按 `native-composition.md` §6 人工核对；`--reach` 只对指定目标断言滚动后完整入视口且中心不被固定栏/弹层遮挡；`--click` 走真实指针事件，`--expect` 断言点击造成可观察状态变化（出现/文本/aria 与 data-state/URL；目标本可见且未变即失败），未捕获异常计入红灯。`--expect` 只证明「点击后有变化」不证明变化是对的：选择器要唯一代表目标业务状态，并保留变化后真实截图。`--allow-static-expect` 只用于明确标记的静态断言，不能代替状态变化。`check-contrast.py` 三档、`check-motion.py` 动效 token/减少动态/超长与布局属性动画事实；退出码 1 即不得进评审。
- 缩放矩阵实现方式二选一：`?fs=` 参数或根节点 CSS 变量，写进 `prototype-notes.md`；多列、label+value 同行、固定高度卡片/弹层、长中文文案必须在最大档单独渲染截图。
- 设备框只用 `assets/ios_frame.jsx` / `assets/android_frame.jsx`；禁止手写 Dynamic Island、状态栏、Home Indicator、设备外框。
- 原型可交互性按 `app-prototype.md`：真实路径优先，审阅路由次之，审阅面板不得代替真实路径；`coverage.json` 写 `rendered` 但实际到不了即虚假覆盖。
- 本阶段完成前不要求全套商店宣传图；如项目包含 App Store 截图，按 `appstore.md` 在界面定稿后另做（三方向门在这里表现为每方向前三张）。

### 3.2 覆盖矩阵模板（写入 `prototype-notes.md`）

| id | 类型 | 标题 | 去向 | 屏名/路由 | 已渲染档位 | 缺口与下一步 |
|---|---|---|---|---|---|---|
| P1 | page | 今日 | rendered | `?screen=today` | 1.0 / 1.6 | — |
| S4 | overlay | 目标选择 | rendered | `?screen=today&overlay=goal` | 1.0 / 1.6 / 2.0 | — |
| X6 | state | 激励视频不可用 | deferred-native | — | — | HTML 无法模拟广告回调；原生用假配额驱动，`native_verify: true` |
| X9 | state | 儿童模式 | not-applicable | — | — | 产品无此能力 |

同步到 `coverage.json`，两者 id 集合必须一致。

### 3.3 `prototype-notes.md` 模板

```markdown
# 原型说明

## 采用方向
- direction-approved.md 路径 / 方向 id / 状态 / 用户选择原话位置：

## Form 五问与设计系统
- 主屏形态 / 签名处 / 数据的形状 / 颜色回答什么 / 嗓音：
- 设计系统落点（HTML 注释或本节）：

## 屏幕与路由
| id | 屏名/路由 | 职责 | 入口 | 关键状态 |

## 展示板
- 布局（showboard hero/flow/closeup 或用户明确要求的特例）：
- 默认核心屏 4–6 屏列表与各自状态机：

## 覆盖矩阵
（见上表；与 coverage.json 一致）

## 缩放矩阵
| 结构 | 1.0 | 1.3 | 1.6 | 2.0 | 处理方式 |

## 动效矩阵
| 对象 | 按压/选中 | 导航/转场 | 加载 | 结果/成功 | 中断/降级 | 证据 |
|---|---|---|---|---|---|---|
| P1 | M01/M02 | M20 | M06 | M10 | 减少动态 | r1-p1.mp4 |

## 概念偏差修正
| 概念/初稿元素 | 实际实现 | 原因（伪控件/不可实现/对比度/业务规则） |

## 真实数据与文案来源
- P1 今日步数：`<file:line>`；…

## 已知限制与未覆盖
- <id>：<原因> / <原生验证义务>

## 设计评审与打磨
- 评审轮次记录见 polish-loop.md 格式；打磨日志见 polish-log.md
```

### 3.4 SG2 核对口径

按 `SKILL.md` §2 阶段 2 的证据门核对；**只为本次新增/修改的屏做原型**，未改动且不受全局 token/视觉语言变化影响的屏复用现有渲染与截图。**例外：全局 token / 字体 / 圆角 / 视觉语言变更会波及所有消费者**，这些屏都算受影响，必须重渲染并重新评审，不能以「没改这一屏」为由复用旧截图。

**不通过的高频原因**：只渲染正常态；只在 1.0 看；弹层只截弹出瞬间；覆盖矩阵写在笔记里但 coverage.json 没更新；没回答 Form 五问就套模板；只摆静态截图不能点。

### 3.5 Native Design Contract 草稿（4.1 起，SG2 必需）

HTML 原型不是原生设计的唯一基线。SG2 在原型旁同步建立/完善 `handoff/native-contract.json`（`schema: designwise-native-contract/v2`，`status: draft` 或 `reviewed`；v1 仅历史只读兼容），把 HTML 表达提炼成设计意图、不变量与可观察通过条件；不另建第二套设计账本，也不强迫逐页写长文档。

最小结构：
- `contract_version`、`status`、`platform`（android/ios/multi）、`direction_ref`、`scope`（P*/S*/X*）、`metadata.device_baseline`、`metadata.target_versions`、`references`。
- `shared_rules`：十类规范域 —— `page_component_mapping`（页面/组件映射）、`state_matrix`（状态矩阵，含关键任务前/中/后适用状态）、`interaction_behavior`（交互行为：按压/取消/重复/热区）、`navigation_back`（导航/返回/重进/上下文保留规则）、`motion_spec`（动效规格：影响理解的关键动效九项策略、平台默认理由/验证）、`haptic_spec`（触觉适用场景：确认/选择/完成/错误/静默/系统设置/无硬件）、`typography_a11y`（字体/无障碍）、`platform_adaptation`（系统栏/平台适配）、`custom_component_intent`（自定义组件设计意图）、`acceptance_evidence`（验收义务与证据要求）。**4.2 P1 可选结构化策略**：`motion_spec.policies[]` / `haptic_spec.policies[]` 只在需要机器检查时提供，字段见 `motion-design.md` §5.1/§8.1 与 `design-handoff.md` §3.6；默认字符串/对象仍合法，不强制逐动作建档。
- `intents[]`：每条含稳定 `id`、`core: true/false`、`scope`、`type`、`coverage_domains`、`task`（设计意图/用户任务）、`invariants`、`observable_pass`（可观察通过条件，后续证据 `targets[].observable` 必须逐字引用并全部覆盖）、`required_change`（structure/behavior/structure_and_behavior/visual/none）、`forbidden_substitutions`、`evidence_requirements`（声明 → 证据类型）、可选 `rule_refs`、`overrides`、`na`、`requires_motion_demo`（必须显式 true/false）。
- N/A 必须写成 `{"status":"not_applicable","reason":"具体原因"}`；只写「不适用/无/N/A」校验不通过。十域在 SG2/SG3 可以渐进补齐，**SG4 冻结前必须齐全**。

**职责边界**：DesignWise 定义设计意图、视觉规范、组件语义/禁用替代、状态与交互要求、验收义务；ZCode 自主决定 Android 工程架构、原生/自定义组件选型与实现机制，不被强制 Material Design 3 或特定控件库。契约是设计真源，HTML 原型是探索/表达/模拟；两者冲突时以产品意图与契约为准，HTML 发现更好表达则回写契约并留版本记录。

---

## 4. 阶段 3 · 设计评审与打磨（SG3）

### 4.1 执行清单

1. **评审基于当前版本真实截图**（含弹层、空/错/大字体）逐屏打开原图；不得用文字描述、HTML 源码或概念图代替。用 `python3 "$HD/scripts/polish.py" shot <html> --mobile` 按节出图或 check-ui 出原尺寸图，写入 `polish-log.md` 与 `polish/<stem>/round-N/`；截图轮次与评审轮次一一对应。
2. **先查结构层**：按 `native-composition.md` §6 逐屏回答模板味 12 项（首屏主角、主动作、重复入口、等权块、空态、底栏遮挡、网页 display 字号等）；3 项以上重要级为「是」→ 结构问题，回阶段 2 重搭骨架，不进入间距/阴影打磨。**P1-5 追加**：按 `native-composition.md` §0.5 核对任务→视觉关系→构图（读数—目标/控制—结果/地点—进度/身份—状态），做去色/去图/去装饰/缩略图/长值/大字体单变量诊断并记录；检查材质/暗色层级、字体数字、图标精修与装饰反误读（`visual-depth.md` §3.4/§4.4、`critique-guide.md` P1-5）。**再做读数与首眼事实检查**：按预先比例尺与容差核对柱高/总计/同口径加总，状态冗余贴在对象上；**数据屏按真实数据域与状态机选取存在的状态各看一次读数与主动作**；**多个独立状态同时成立时**按 `critique-guide.md`「组合状态走查」核对；环内/圆形/斜切等非矩形容器文字按 `typography.md` 实际内宽实测；3 秒测试做不到标 `NOT TESTED`。
3. 按 `polish-loop.md` 的 **App 十问**逐屏看：首屏三秒、主任务可达、每屏有没有事件、构图与层级、状态完整、大字号与适配、手艺、对照方向卡、原生质感、动效与深度；把最伤的三处写进 `prototype-notes.md`/`polish-log.md`，写清哪屏哪个元素怎么不对。
4. 按 `critique-guide.md` 六维 + App 三项附加检查 + **原生质感与动效附加检查**逐条给结论；视觉层级与细节执行必须落到「构成与视觉关系判据」十条，不能只写「清晰」「精致」。
5. 每条缺陷：位置（`P*`/`S*` + 屏名 + 元素）、现象、判据、严重度、改法；**客观缺陷与主观偏好分开写**。严重度：致命/重要/打磨；**致命清零**才可交接。构图/重心/视线路径妨碍理解或主任务按重要缺陷处理。
6. **打磨环**：一轮只改最伤的三处（致命项不受三处限制，全部修完）、通常 3–5 轮、≥5 轮仍在改结构回看结构/方向；**顺序固定为 构图与主角 → 层级与节奏 → 色彩/字体/材质关系 → 工艺细节**；改后重出受影响屏截图并复验；首末并排给用户。至少 **2 轮**（整机/多页面或高风险交互不得低于 2 轮；仅单屏/低风险赶时间可 1 轮但交付明说）。停止判据：逐屏看完找不出值得改的三处，不为凑轮次继续。
7. 机械验证：`design_lint.py check`（红灯必修、黄灯删掉/解释；量到的事实如空白比例、连续文字框、字号/对比度只作线索）、`check-ui.mjs` 点击与可达断言（真实状态变化）、`offline.py` 自包含交付检查（如需离线单文件）；机械通过不等于设计通过。
8. 素材按需：复用优先 → 需要才生成 → 登记 `asset-manifest.json`。素材生成后（用户明确要求或关键素材评审时必须参与）按 `gpt-cognition-loop.md` §3.6 用真实图片像素做 GPT 视觉诊断（判断页面使用效果时附真实渲染截图），逐条记录缺陷/可见证据/影响/优先级/改法、`visual_understanding_check` 与处置；迭代先分类问题再改 Prompt、局部编辑或重渲染页面，保留前后版本链。
9. **可选独立复核**：只读复核子代理查截图与记录，findings 写入笔记；复核不替代主 Agent 判断。可选审美咨询按旧三条件仅作补充，非审批。
10. **原生质感**：按 `native-platform.md` §9 十问查导航/密度/触控反馈/表面层级/反网页套路；**P1-6** 按 §4.5 逐关键任务走查前/中/后与触控/滚动/弹层/输入/恢复语义（交互规格写入 `states-interactions.md` 与契约，不要求在此阶段实现原生）；按 `visual-depth.md` §8 查图层、光源、材质、排版/图标与跨页一致性；视觉 DNA 必须已落盘（`visual-depth.md` §6.1），否则记证据不足。
11. **动效与状态**：按 `motion-design.md` §9 看录屏/连续帧，检查方向、时序、中断、重复触发、减少动态；**P1-7** 核对影响理解的关键动效九项策略、平台默认适用理由与触觉确认/静默/系统设置/无硬件策略（`motion-design.md` §5.1/§8.1），确保原型/文档/契约无冲突；按 `experience-states.md` 查转场、失败回滚与完成态。静态截图不能证明动效，动效也不能替代静态评审。
12. **外观账登记**：交付前 `python3 "$HD/scripts/design_lint.py" ledger add <最终交付文件> --project <名字>`，只此一本账；核对 `design_lint.py ledger` 防跨项目同质。

**阶段 3 证据补充**：
- **改善用证据证明**：复验受影响项并重出截图；交付给首末并排。同一基准前后对照用 `scripts/benchmark_packet.py --a <基线> --b <改后> --out-dir <目录>` 生成匿名左右包（可选）；**不编造分数趋势，不用「更漂亮了」当结论**。
- **素材三态**：参考图（输入）/ 方向初稿图（只比较）/ 正式素材（可进产品）；方向初稿图不得当正式素材。每张正式素材登记 id/路径/sha256/类型/来源/provenance/变体/消费者/许可/状态，清单唯一事实源。
- **跨页一致性必查**：按 `native-composition.md` §7 账本核对导航模型/动作位置/列表卡片政策/字号角色/形状圆角/图标/色彩语义/动效人格；逐页好看但拼不成一个系统按重要缺陷。
- **严重度**：动画锁输入、假进度、无减少动态降级属重要缺陷；用动效掩盖加载失败属致命缺陷。
- **GPT 视觉诊断**：用户明确要求或关键素材评审必须按 `gpt-cognition-loop.md` §3.6 提交真实像素；迭代按问题分类，保留前后版本链；诊断记录由 `design-cognition.json` 索引。
- **离线交付**：需要单文件交付时 `python3 "$HD/scripts/offline.py" <页面.html> --out <自包含.html>`，JSX 经 check-ui `--babel-compile` 编译、外部依赖内联、截图对比原始与离线；有 JS 错误/空白/显著像素差异即不得交付。

### 4.2 评审记录模板

```markdown
## 设计评审 · 第 N 轮（日期）
- 评审范围：P1 P3 P6 S4 @1.0/1.6/2.0（截图 rN-*；polish-log.md 轮次 N）
- 结论概览：致命 x / 重要 y / 打磨 z

| # | 位置 | 现象 | 判据 | 严重度 | 改法 | 状态 |
|---|---|---|---|---|---|---|
| 1 | P6 @1.6 | 三列摘要第三列换行后被裁 | 状态完整/大字体 | 致命 | 改 2 列 + 关键值单行 | 已修（r2 图） |
| 2 | S4 @2.0 | 确认按钮被键盘遮挡 | 交互真实性 | 致命 | 按钮固定 + 列表独立滚动 | 已修 |
| 3 | P3 | 主数字与按钮同色重 | 视觉层级 | 重要 | 数字升字重 / 按钮降饱和 | 已修 |
| 4 | P8 | 缩略图 1.0 偏小 | 细节执行 | 打磨 | 原生用真实地图 | 排期 |

## 复验
- 受影响项：1、2、3；复验截图：r2-p6-16.png / r2-s4-20.png / r2-p3.png
- 未复验项与原因：
```

### 4.3 SG3 核对口径

按 `SKILL.md` §2 阶段 3 的证据门核对；**已通过且未受影响的检查引用上次有效证据，不重复评审**。

**不通过的高频原因**：用总分代替缺陷清单；只截正常态；没看图就声称打磨；改了结构却只复验工艺；素材没有消费者记录；机械全绿就宣称设计通过。

### 4.4 SG3-A / SG3-B 双维评审（4.1 起，互不替代）

| 评审 | 对象 | 关注点 | 记录 |
|---|---|---|---|
| **SG3-A 视觉/产品设计评审** | 当前 HTML 原型真实截图/交互模拟 | 视觉层级、字体、配色、构图、产品目标、状态完整性、App 三项、原生质感附加检查 | `reviews.sg3_a`（status + evidence） |
| **SG3-B 原生体验与平台可行性评审** | `handoff/native-contract.json` 与 HTML 模拟对照 | 原生组件语义/自定义理由、状态矩阵、按压/滑动手势、导航与系统返回、动效规格、触感适用性、字体缩放/无障碍、系统栏/insets/键盘适配、禁用替代与平台可行性 | `reviews.sg3_b`（status + evidence） |

- 两个维度关联但**不得互相替代**：SG3-A `pass` 不能推出 SG3-B `pass`；HTML 通过不能代表 Android 原生质感通过。
- 尚未实现的原生行为只能记为「设计规格已定义」，不能记「真机通过」或以「可用 XML + Material 实现」自评替代原生质量结论。
- SG3-B 发现契约缺口（无理由 N/A、缺少状态/动效/触感/适配/禁用替代）必须回 SG2 补契约或修正原型；SG4 冻结前两维都须 `pass`。结论与证据写入 `handoff/native-contract.json` 的 `reviews`，不另建评审系统。

---

## 5. 阶段 4 · 设计验收与原生交接（SG4）

### 5.1 七件套 + baselines

```
handoff/
├── README.md               # 产物性质、技术栈、清单勾选、使用顺序
├── structure.md            # 页面/导航/状态入口/信息层级（按 P*/S*）
├── design-tokens.md        # 语义色/字号 sp/间距/圆角/阴影/动效
├── states-interactions.md  # 状态矩阵与交互行为（按 S*/X*）
├── copy-data.md            # 真实文案与数据口径（附出处）
├── assets.md               # 素材清单与引用关系
├── adaptation-a11y.md      # 字体缩放/深色/系统栏/触控/对比度
├── baselines/              # 关键页面与状态真实渲染 PNG，命名对齐 P*/S*
└── baselines/motion/       # 关键动效录屏或首/中/末帧（M* 命名）
```

完整逐项规格见 `design-handoff.md`。

### 5.2 四类等价契约（本阶段的核心，缺一不得进入实现）

**① 组件等价 + 禁用替代**

| HTML 组件 | 视觉/行为要点 | 目标平台等价实现 | 禁止的廉价替代 | 理由 |
|---|---|---|---|---|
| 分段 gauge（三段环路） | 三段独立进度、断点对齐 | Canvas `drawArc` ×3 + 文本层 | `CircularProgressIndicator` | 单值控件无法表达三段状态，用它会丢失信息 |
| 城市卡横向 pager | 相邻卡露出 24dp、吸附 | `RecyclerView` + `PagerSnapHelper` | 普通 `HorizontalScrollView` | 无吸附会破坏"一站一屏"节奏 |

**② 绘制层级与命中优先级**

```markdown
### 地图层（P8）
- z-order：底图 → 路线 → 站点标记 → 当前站高亮 → 城市卡浮层 → 顶部返回
- declutter：低 zoom 只保留当前站与前后各 1 站；悬停/点击优先扩展示意
- hit-test：当前站标记 > 相邻站标记 > 路线 > 底图；装饰元素不接收点击
```

**③ 滚动与可达**

| 区域 | 容器 | 最大字号风险 | 关闭/返回路径 |
|---|---|---|---|
| S9 城市详情 | 内容区独立滚动，头部固定 | 1.6 下正文挤压标题 | 右上关闭 + 系统返回 + 下滑关闭 |

**补充**：**滚动与可达**必须写清滚动容器与关闭路径；绘制层级写 `z-order` 与命中测试顺序。

**④ 业务规则出处**

| 展示项 | 规则 | 真实出处 | 备注 |
|---|---|---|---|
| 连续天数 | 按目标判定，不是固定 3000 | `StreakCalculator.kt:41` | 文档写 3000，与代码冲突 → 待决 |

### 5.3 token 与缩放

- 语义命名：`ui_color_surface` / `color_on_primary` / `color_text_secondary`；**不得把 `white`/`black` 这类绝对色当语义色**。
- 字号给 sp；间距给 4/8 网格；圆角按 shape scale；动效给 motion token（时长 + 缓动/弹簧）。
- 高风险结构清单：多列、同行 label+value、固定高度、长文案、图标+文字同行；给 `1.0/1.3/1.6/2.0` 替代形态。

### 5.4 动效与体验规格（`states-interactions.md` 必含）

| 内容 | 要求 |
|---|---|
| 状态矩阵 | `P*`/`S*`/`X*` × 数据状态；文案、主操作、视觉、动效 id |
| 关键任务前/中/后（P1-6） | 入口/上下文、按压/手势/取消/重复/中断、结果/恢复/返回保留；仅列任务适用异常 |
| 交互状态 | 按下/选中/禁用/提交中/拖拽/长按的视觉与行为；热区与视觉区、抬起触发/取消不提交 |
| 滚动与弹层/输入 | 滚动容器/固定区/位置恢复、遮罩/返回/拖拽关闭、键盘/焦点/校验错误/安全区 |
| 转场规格 | 进入/离开/弹层/tab；触发、起止、时长/缓动或平台默认理由、中断/取消/重复、前后台恢复、减少动态降级 |
| 触觉策略（P1-7） | 确认/选择/完成/错误/静默；尊重系统设置；无硬件降级；验证方式 |
| 反馈规格 | snackbar/banner/haptic/庆祝的触发、文案、持续与撤销 |
| 恢复路径 | 错误/离线/权限/额度/锁定/前后台的出口 |
| 平台等价 | 共享元素/拖拽 sheet/状态层/haptic 的平台实现与禁用替代 |

### 5.5 允许偏差 vs 缺陷

| 类别 | 例子 | 判定 |
|---|---|---|
| 允许偏差 | 系统栏高度、原生控件形态、字体渲染差异、平台动效曲线 | 记录，不算缺陷 |
| 缺陷 | 信息层级错、布局意图丢、关键状态缺失、业务数据错误、组件降级替换 | 必须修 |

**信息层级、布局意图、关键状态、业务数据错误属缺陷**；系统栏/原生控件差异等允许偏差记录不修。

### 5.6 Native Design Contract 冻结（4.1 起，正式交接依据）

SG4 以冻结的 `handoff/native-contract.json` 作为原生交接正式依据；`status` 必须为 `frozen`，并与七件套互相引用（七件套展开解释，JSON 是可机器检查的索引，不重复维护同一事实）。文件结构：

```json
{
  "schema": "designwise-native-contract/v2",
  "contract_version": "2.0.0",
  "status": "frozen",
  "platform": "android",
  "direction_ref": "direction-approved.md",
  "scope": ["P01", "P02"],
  "metadata": {
    "device_baseline": ["MI 6 1080x1920 Android 9"],
    "target_versions": ["Android 9+ API 28"]
  },
  "references": {"docs": ["handoff/README.md", "handoff/states-interactions.md"]},
  "shared_rules": {
    "page_component_mapping": {},
    "state_matrix": {},
    "interaction_behavior": {},
    "navigation_back": {},
    "motion_spec": {},
    "haptic_spec": {"status": "not_applicable", "reason": "无触觉反馈义务"},
    "typography_a11y": {},
    "platform_adaptation": {},
    "custom_component_intent": {},
    "acceptance_evidence": {}
  },
  "intents": [
    {
      "id": "I-P01-STRUCT",
      "core": true,
      "scope": ["P01"],
      "type": "page",
      "coverage_domains": ["page_component_mapping", "state_matrix", "typography_a11y"],
      "task": "首页以核心读数为主角",
      "invariants": ["首屏核心读数不被系统栏遮挡"],
      "observable_pass": ["默认态核心读数可见", "1.6 字号不截断"],
      "required_change": "structure",
      "forbidden_substitutions": ["不得用通用列表替代品牌读数组件"],
      "evidence_requirements": [
        {"claim": "原生结构成立", "required_types": ["device_screenshot"]}
      ],
      "overrides": {},
      "na": {},
      "requires_motion_demo": false
    }
  ],
  "reviews": {
    "sg3_a": {"status": "pass", "evidence": "prototype-notes.md#SG3-A"},
    "sg3_b": {"status": "pass", "evidence": "native review notes"}
  }
}
```

**SG4 阻断条件（`check-deliverables.py` 的 `native-contract-*` 错误）**：
- 阶段 2 起缺少 `handoff/native-contract.json`、schema/字段不合法、核心 Intent 缺少任务/不变量/可观察通过条件/证据要求、`requires_motion_demo` 未显式判定；
- **4.2 P1-7 可选策略声明不完整/冲突**：显式提供 `motion_spec.policies[]` 或 `haptic_spec.policies[]` 时，缺少 `motion-design.md` §5.1/§8.1 要求字段、非法枚举、重复 id、自定义时序缺时长/缓动、平台默认缺理由/验证、触觉未尊重系统设置或未写无硬件行为；未声明 `policies[]` 的普通共享规则仍合法；
- 阶段 4 十类规范域仍未覆盖或没有具体 N/A 理由（`native-contract-domain-missing`）；
- SG3-A 或 SG3-B 在冻结前不是 `pass`（`native-contract-sg3-a-not-pass` / `native-contract-sg3-b-not-pass`）；
- 声明 `requires_motion_demo=true` 但 `handoff/baselines/motion/` 缺失或为空（`native-contract-motion-demo-missing`）；
- 阶段 3 起缺少 `reviews.sg3_a` / `reviews.sg3_b` 或证据；SG4 任一评审不是 `pass`；
- SG4 `status != frozen`；`requires_motion_demo=true` 但 `handoff/baselines/motion/` 缺失或为空；
- 动效/触感/交互/适配等高影响域没有明确规格或合理 N/A；自定义组件意图没有禁止替代说明。

**允许的 N/A**：平台无该行为、产品范围确实不包含（例如无触觉反馈义务）、或平台默认行为无需演示；必须写具体理由，不能用「不适用/无」。**SG4 不要求先产出 APK**；原生实现代码在 SG5 才产生，避免循环依赖。

### 5.7 旧资源清理

列出本次替换掉的旧资源（插画、pager、旧字符串、旧 token），防止残留（防止"旧插画 pager 仍在运行"）。

### 5.8 SG4 核对口径

按 `SKILL.md` §2 阶段 4 的证据门核对；判定标准是实现端看完不需要回来问"这个状态长什么样、这个按钮能不能替换"。**局部修正不重做七件套**，只补受影响规格。**确实无原型产物的任务（`local-patch`，或经范围判定不产生新界面）不重造七件套**：说明原生工程内哪些既有 token/组件与验证报告的落地对照替代了哪一件，不凭空补文件凑数；`multi-page` / `full-app` 不能以「全册 deferred-native」为由跳过代表性设计与交接。

---

## 6. 阶段 5 · 原生实现（SG5）

### 6.1 执行清单

1. 按 `handoff/` 实现；允许重构结构，不以最小 diff 为目标。
2. token → 平台资源；dp/sp 不照抄 CSS px；触控 ≥48dp（iOS ≥44pt）；系统栏/安全区/键盘/字体缩放/深色按平台规范；图形优先矢量化；**禁止嵌入 HTML**。
3. **组件替换 diff**：逐项核对等价表与实际实现；任何系统默认控件替代自绘控件都要显式确认。
4. **自绘层级核对**：绘制顺序、半径/尺寸分级、命中优先级在代码里可读。
5. pre-device 自检（不通过不进真机）：主题/系统栏不被覆盖；深色语义色无反色；旧资源已清；动态列表/下拉/弹层有 smoke；最大字号有替代形态；**减少动态下无循环/位移动画残留**；`coverage.json` 中标 `native` 的项已实现。
6. 构建安装用项目既有工具链；真机装包只走宿主授权入口。
7. 建立三方对照表（本阶段开始，阶段 6 完成）。
8. **动效与触感落地**：按 `states-interactions.md` 核对转场/共享元素/sheet 拖拽/状态层/haptic/减少动态；录屏取证；返回保留上下文，完成态给下一步。

**阶段 5 补充**：
- **组件替换 diff（pre-device 自检，必做）**：逐个核对 `handoff/` 组件等价表与实际实现，任何用系统默认控件替代自绘控件都须显式确认等价，否则按缺陷修；**这一步是 D2 类缺陷的唯一拦截点。**。
- **自绘层级核对**：Canvas/自绘组件的绘制顺序、半径/尺寸状态分级、命中优先级按契约实现并在代码可读。
- **旧版基线缺失**：复用既有截图/记录；**不得为补基线擅自降级安装、清数据或恢复旧包**；缺证如实标注。
- **动效与体验落地**：转场方向、共享元素、sheet 拖拽、状态层、haptic、减少动态逐项核对；用录屏证明而非只截图；返回保留筛选/滚动/输入，完成态给下一步；只实现一半按缺陷处理。

### 6.2 落地映射表模板（`verification-report.md`）

| 页面/状态 | 原有问题或保留依据 | HTML 目标意图 | 原生实现方式 | 旧/HTML/新证据 | 结果与偏差 |
|---|---|---|---|---|---|
| P3 今日 | 旧版读数被装饰压住 | 读数为主角、操作下移 | 结构重写：单列读数带 + 底部主按钮 | old/p3.png · proto/p3.png · new/p3.png | 达成；状态栏高度差异（允许） |

**构建成功、token 替换、全局换圆角都不能替代这张表。**

### 6.3 Intent-to-Code 映射与偏差（4.1 起，写入契约）

SG5 把每条 `core: true` 的 Intent 映射到真实原生实现，写入 `handoff/native-contract.json` 的 `implementation`：

```json
{
  "implementation": {
    "candidate": "apk:sha256:<最终候选>",
    "project_root": "/path/to/real/app/project",
    "baseline_ref": "<git baseline commit/tag>",
    "mappings": [
      {
        "intent_id": "I-P01-STRUCT",
        "implementation_location": "app/src/main/res/layout/fragment_home.xml",
        "code_refs": [
          {"path": "app/src/main/res/layout/fragment_home.xml", "anchor": "HomeRoot", "line": 12},
          {"path": "app/src/main/java/com/example/ReadingCard.kt", "symbol": "ReadingCard"}
        ],
        "change_type": "new",
        "changed_scopes": ["layout", "component", "interaction"],
        "mechanism": "如何实现设计意图（说明结构/组件/交互真实变化，不是改了哪些文件）",
        "preservation": "preserved",
        "deviation_ids": []
      }
    ],
    "deviations": [
      {
        "id": "D-01",
        "intent_id": "I-P01-STRUCT",
        "description": "系统返回优先回到首页而非直接退出",
        "reason": "Android 返回习惯与状态保留",
        "disposition": "allowed_variation",
        "justification": "平台惯例且保留页面上下文"
      }
    ]
  }
}
```

- **ZCode 自主权**：原生架构、组件/自定义 View 选型、编码与工程测试由 ZCode 决定；可以因平台适配调整实现，但必须保留设计意图并记录重要偏差与理由。
- `change_type` ∈ `new|reused|adjusted`；`changed_scopes` ∈ `layout|component|interaction|motion|haptic|copy|token|color|radius|font|platform_adaptation`；`preservation` ∈ `preserved|adapted_with_deviation|not_preserved`。
- **旧结构复用**必须写 `reuse_justification`（产品/可读性/平台惯例理由及为何仍满足 Intent）；「最小改动/旧代码可复用」本身不是理由。
- **偏差**归属：`allowed_variation` 需 `justification`；`contract_revision` 需 `approved_basis`；其余为 `defect`（`open` 在 SG6 阻断，`resolved` 需 `resolution`，或 `accepted` 且有依据）。未记录的偏差按缺陷处理。
- **换皮识别（不靠行数/组件数）**：当核心 Intent 的 `required_change` 是 `structure` / `behavior` / `structure_and_behavior` 时，若映射只声明 `token/color/radius/font` 改动，或缺少对应 `layout/component`（结构）或 `interaction/motion/haptic/platform_adaptation/component`（行为）范围，校验报 `native-contract-token-only-change` / `native-contract-required-change-scope-missing`。`scripts/impl_crosscheck.py` 还会读取 `project_root`、按 `baseline_ref` 执行只读基线查询对比真实源码：`code_refs` 路径/行/符号/anchor 必须真实定位到非注释实现单元（XML anchor 展开容器块，symbol 展开声明块），`implementation_location` 须对应并显式声明共享/辅助变化；基线区分存在/确认不存在/读取未知，未知 fail closed。`new` 不得指向基线已存在同一单元（已有文件新单元可记 new）、`adjusted` 必须声明位置发生语义变化、`reused` 必须未变且有理由；核心结构/行为 Intent 需实际变化的非皮肤语义源码引用，只改皮肤资源、源码内样式参数、注释、文档或无关位置拒绝。页面文件未改但共享组件真实重建合法；缺工程现场/基线直接 fail closed，不能只凭 `implementation_location`/声明通过。**不得以布局文件修改行数、组件数量或代码量作为机械门槛**；必须根据实际页面结构与设计义务判断是否重建。**4.2 P1-6/P1-7** 行为映射须说明关键任务前/中/后与动效/触觉结果如何保留（如周期切换上下文、取消恢复、触觉确认与静默），不只列 token；但具体原生控件/架构仍由 ZCode 自主决定。
- `not_preserved` 不得标成实现完成；`adapted_with_deviation` 必须引用存在且属于同一 Intent 的偏差 id；偏差引用与映射均在契约内，不另建偏差台账。

### 6.4 SG5 核对口径

按 `SKILL.md` §2 阶段 5 的证据门核对。**构建成功、token 替换、全局换圆角都不能替代落地映射表。** 阶段 5 起 `check-deliverables.py` 校验契约 `implementation`：核心 Intent 映射齐全、偏差引用合法、旧结构复用有依据、换皮/token-only 被识别；`implementation.project_root`/`baseline_ref`/`code_refs[]` 由 `impl_crosscheck.py` 对照真实源码与 git 基线核验（缺现场/基线 fail closed，皮肤改动/不存在路径/声明变化但无真实变化报错）；`implementation.candidate` 须与 `coverage.json build.id` 一致。结构校验通过不代表设计意图已验真，仍须 SG6 真机证据。

---

## 7. 阶段 6 · 真机验收与持续迭代（SG6）

### 7.1 四态矩阵

每项只能是 **PASS / FAIL / NOT TESTED / N/A**，且必须有本轮真实证据（截图/录屏/日志/操作路径）。未测写 `NOT TESTED` 并说明缺什么条件。

**判据逐条见 `verification.md`「真机验收矩阵（SG6）」与 `SKILL.md` 阶段 6 的核心验收规则；本表只提供按档位记录的空白表。**

| 维度（按 `verification.md`「真机验收矩阵」取行） | 1.0 | 1.3 | 1.6 | 2.0 | 证据 |
|---|---|---|---|---|---|
| <本轮维度 1> | | | | | |
| <本轮维度 2> | | | | | |
| … | | | | | |

### 7.2 双验收

- **工程验收**：功能、业务规则、必要测试、构建与真实运行。
- **设计验收**：目标达成、覆盖完整、四原则落实、三方对照、真机体验。

两项都达标才整体 PASS。报告开头直接给两个结论，不合并成一个"基本没问题"。

### 7.3 修复循环

发现偏差 → **只改被点名项** → 复验受影响条件 → 更新矩阵与 `coverage.json`。不推倒重来，不顺手改无关内容。

**GPT 视觉判断与纠偏**（按 `gpt-cognition-loop.md` §2/§3.8；不设固定多轮）：三方对照出现**重要视觉偏差或设计意图损失**、样机与真机差异、网页感/模板感、用户不满或现有判据无法定性时，提交原目标/决策/参考/选定方向/原型/当前实现与真实截图/关键帧/录屏/运行观察，请 GPT 找根因与最高优先级最小结构修复并给可观察修复信号；常规还原、token 替换或无新关键证据不重复发起，意见由 ZCode 核实采纳，不改变真机 PASS 判定。

### 7.4 SG6 核对口径

按 `SKILL.md` §2 阶段 6 的证据门与 §6.3 自洽规则核对；**矩阵按本次改动范围取行与档位**，未受影响维度可引用上次有效证据并注明复用（复用不等于免检）。**最低一档 `pass` 不是充分条件**：任一适用档 `not-tested`、任一档 `fail`、有 `open` 缺陷或 `native` 未完成时整体都不得写 PASS（完整汇总条件见 `state-map.md` §7 与 `check-deliverables.py`）。**未观测到的项只能写 `NOT TESTED`，适用档位（除 `not-applicable` 外）没有一档 `pass` 只能收 `PARTIAL`**；全量 `native: done` 却没有真机截图/录屏，不得写成 PASS。**`device` 的 pass 只覆盖布局；交互/内容/平台缺陷必须进 `coverage.json` 的 `defects`**：`open` 不放行无保留 PASS，`fixed` 必须绑定最终产物版本复验，不能沿用修复前旧 PASS。

### 7.5 Native Craft Acceptance 七维与并行状态轴（4.1 起）

SG6 除上面的覆盖验证矩阵外，还要在 `handoff/native-contract.json` 的 `acceptance` 中完成原生七维验收。七维是审查视角，**不计算平均分、不允许一条缺陷因平均而消失**；允许同一验收义务关联多个维度，但结果与缺陷只登记一次，缺陷继续进入 `coverage.json` 的 defect ledger，不另建第二缺陷系统。

| 维度 | 关注点 | 典型原生证据 |
|---|---|---|
| **Visual Craft** | 视觉、字体、材质、空间层级 | `device_screenshot`（真实像素） |
| **Native Feel** | 原生组件、导航与系统行为（返回/系统栏/insets/键盘） | `runtime_observation` / `screen_recording` |
| **Interaction Craft** | 按压、滑动、手势与即时反馈 | `runtime_observation` / `screen_recording` / `motion_keyframes` |
| **Motion Craft** | 转场、展开、收起、滚动、减少动态 | `screen_recording` / `motion_keyframes` |
| **Component Craft** | 组件细节、比例、状态完备 | `device_screenshot` / `screen_recording` |
| **Accessibility** | 字体缩放、对比度、操作可达性 | 大字号/对比度/可达性真实观察 |
| **Device Adaptation** | 小屏、密度、系统环境 | 对应设备/档位真实截图/观察 |

**每条 Intent 的验收记录**（`acceptance.records[]`）必须分别记录四条并行事实轴与义务结果：

| 字段 | 取值 | 说明 |
|---|---|---|
| `design_spec_defined` | `defined` / `missing` / `not_applicable` | 契约是否已把规格/义务写清 |
| `html_prototype_verified` | `verified` / `not_verified` / `not_applicable` | HTML 原型/模拟是否验证；**不推出原生已完成或真机通过** |
| `native_implementation_completed` | `done` / `partial` / `not_started` / `not_applicable` | 原生实现是否完成 |
| `device_verified` | `verified` / `not_verified` / `not_tested` / `not_applicable` | 是否在授权入口的真机/真实运行环境验证 |
| `result` | `PASS` / `FAIL` / `NOT_VERIFIED` / `NOT_TESTED` / `BLOCKED` / `N/A` | 该义务的最终结果 |

- **允许真机已验证但结果 `FAIL`**：例如真机截图显示读数被系统栏遮挡，必须保留 `device_verified=verified`、`result=FAIL`、失败原因与真机证据；不得改写成 PASS 或 NOT_TESTED。`FAIL` 必须来自真机已验证；未测只能记 `NOT_TESTED` / `NOT_VERIFIED` 并写 reason 与缺口。
- `PASS` 需要 `design_spec_defined=defined`、`native_implementation_completed=done`、`device_verified=verified`，并有绑定最终候选的原生证据；未测/未验证/阻塞/N/A 均须具体理由。`device_verified=verified` 不能与 `NOT_VERIFIED` / `NOT_TESTED` / `BLOCKED` 并存。
- 每条 Intent（不仅是核心 Intent）都要有记录；核心 Intent 结果非 PASS 时 `coverage.conclusion` 不得为 `pass`（`native-contract-conclusion-unsupported`）。
- 七维必须被记录覆盖，或不适用时写入 `acceptance.dimension_na` 并写具体理由（不可只写「不适用」）；`dimension_na` 不能与验收记录中的同一维度冲突。

**证据类型与能力边界（机器校验）**：
- 只接受原生证据：`device_screenshot`、`screen_recording`、`motion_keyframes`、`runtime_observation`、`haptic_observation`。`html_render` / `html_screenshot` / `static_analysis` 一律拒绝（`native-contract-html-not-native-evidence`）。
- 每条证据必须有 `path`（真实存在、非空、位于任务目录内）、`state`（状态/场景/字体档）、`device`（设备/系统）、`candidate`（必须等于 `coverage.build.id`）与 `targets[]`（`scope`/`observable` 命中该 Intent 冻结的 `observable_pass` 并覆盖全部；缺目标/错页错状态拒绝，不允许首页证据充统计页）。媒体先做真实字节/容器预检再经受信解码/视频帧验证；`runtime_observation`、`motion_keyframes`、`haptic_observation` 必须使用对应结构化 schema 并验证目标对、操作/断言机械比较/前后变化/解码像素变化/实测触觉与策略，不能只有 `allPass:true` 或 `ok:true`；结构化单目标证据只证明自身目标对。单目标静态/录屏证据无需区域或帧拆分；同一证据文件跨 Intent/目标复用或单条静态/录屏声明多目标时，须按媒体类型逐目标给定位：截图 `region`，录屏 `time_range`/`segment`/`frame_range`/`keyframes`（合法且落在真实时长/帧数内、彼此不同），文本 locator 或类型错配拒绝；否则 `native-contract-evidence-locator-invalid` / `-evidence-reuse-unlocated`。
- 代码层强制能力矩阵：覆盖 `motion_spec` 或声明 `Motion Craft` PASS 需 `screen_recording`/`motion_keyframes`；覆盖 `haptic_spec` PASS 需 `haptic_observation`；覆盖交互/导航或声明 `Interaction Craft`/`Native Feel` PASS 需 `runtime_observation`/`screen_recording`/`motion_keyframes`；结构/状态/排版/适配/组件域 PASS 需 `device_screenshot` 或动态原生证据；**4.2 P1-8** 行为类 Intent（`required_change` 为 `behavior`/`structure_and_behavior`）的 PASS 还必须含至少一种动态原生证据（`screen_recording`/`motion_keyframes`/`runtime_observation`/`haptic_observation`），只有静态截图不能支撑行为 PASS；此外还要满足每条 Intent 自己声明的 `evidence_requirements`：可带 `targets`/`scope`/`observable` 绑定适用范围，按绑定目标逐项核销类型（跨目标/换类型不能抵销）；可带 `operation_targets`/`expected_state`/`state_change` 约束运行观察；Intent 可用 `target_pairs` 声明仅部分目标组合适用，否则要求完整目标对覆盖。**静态页面截图不能替代动态交互、动效与触觉验证**。
- **P1-8 同条件与专业评审**：按 `verification.md` §5.6 对齐设计义务/页面状态/可比数据/字体/设备/最终候选，再比较；截图只证帧，录屏/关键帧证过程，运行观察证断言操作，触觉观察证触感；不按截图数/差异% 判质量。按专业问题检查网页模板感、主视觉识别、空间层级/比例、字体数字图标精修、按压/返回/滚动/手势自然度、动效连续/时序/可理解、意图保留与“样机好真机粗糙”。发现“忠实履行契约仍网页化”回 SG1–SG3 重思视觉语言/交互范式，不在交接层加字段。

### 7.6 Native Polish Loop 与缺陷归因（4.2 六类根因）

沿用 `polish-loop.md` 与本节修复循环，不新增独立打磨系统或工具。每轮缺陷必须按以下六类归因并修复（与 `polish-loop.md` §8、`verification.md` §5.6 一致；`coverage.json` defects 可填 `root_cause`）：

| 根因 | 判定线索 | 修复侧 |
|---|---|---|
| `product_design` | 产品任务/信息架构/用户价值未定义清楚 | 回 SG0–SG1；重大取舍交用户 |
| `visual_language` | 任务关系成立但构图/材质/字体/颜色/图标语言模板化或难读 | 回 SG1–SG3 重做视觉语言与构图 |
| `interaction_design` | 关键任务前/中/后、手势/返回/滚动/弹层/状态连续性规格缺失或不合理 | 回 SG2/SG3 修正原型与契约 |
| `native_handoff` | 冻结契约/七件套矛盾、意图不可执行或漏关键约束 | 回 SG4 统一真源、更新并重冻契约 |
| `native_implementation` | 契约意图成立但原生结构/组件/交互/动效/触感/适配未按意图实现 | 原生工程修复；记录/更新映射与偏差 |
| `platform_device_adaptation` | 契约与实现按意图，但特定系统/ROM/字体/权限/硬件导致偏差 | 平台适配或记录允许偏差；不外推全设备 PASS |

- 修复后只复验受影响义务，并在新候选下重新采集对应原生证据；已有有效证据按候选/范围复用，不重复无意义测试。
- 因平台约束需偏离契约时，走偏差处置（`allowed_variation` / `contract_revision` / `defect`），未记录偏差按缺陷。
- **忠实实现仍网页化**按 `visual_language`/`product_design`/`interaction_design` 回 SG1–SG3，不在交接层加字段或让实现端堆装饰。
- 复验仍受 `coverage.json` 缺陷台账、`verification.md` 双验收与候选绑定约束；「修完」「重跑脚本」不等于原生体验 PASS，必须有最终候选的真机证据。

---

## 8. 证据格式与交付说明

| 证据 | 必须能回答 |
|---|---|
| 截图 | 哪一版、哪一屏、哪一档、什么时候 |
| 点击/交互 | 走了哪条路径、期望什么、实际什么 |
| 日志 | 哪次构建、哪个设备、什么错误 |
| 设计评审 | 依据哪条判据、什么严重度、改了什么 |
| 落地映射 | 旧版什么问题、目标是什么、实现怎么落、偏差在哪 |
| 覆盖矩阵 | 哪一项、什么去向、谁验证 |

**交付说明必须区分**：源码已改 / 已构建 / 已安装 / 已真机验收；HTML 原型已验证 / 原生已实现 / 已装机 / 已真机验收。四项不同状态不得混写。
