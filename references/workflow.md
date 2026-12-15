# 工作流 · 从接到任务到真机收口

> **读这份文档的时机**：准备开工、需要问用户问题、需要写假设或组织任务目录时。
> **权威**：阶段、Gate 与红线以 `SKILL.md` 为准；Reference 按需加载以 `routing-table.md` 为唯一路由权威；阶段执行清单与模板见 `app-visual-workflow.md`。本文只补「怎么问、怎么想、怎么组织现场」。

---

## 1. 开工前的思考顺序

**阶段入口与通过条件以 `SKILL.md` §2 与 §2.1 为准；按需加载哪些 Reference 以 `routing-table.md` 为唯一权威。** 本文不维护第二套入口表、阶段表或 Reference 列表。

开工时只做三件事：
1. **按 `routing-table.md` 判场景与成熟度**：确认载体在范围内，选定进入阶段与本次要加载的 Reference 集合（A–E 场景与 SG0–SG6 阶段加载表）；
2. **按 `SKILL.md` 阶段 0 与 `app-visual-workflow.md` §1 执行**：读现场与已有有效证据、页面-状态地图、产品模型卡/屏幕原型、原生可行性、目标与范围、视觉定位与资产计划、体验基调；已有产物直接复用，不重复建设；
3. **按规定触发 GPT 设计认知闭环**：按 `gpt-cognition-loop.md` 与 `SKILL.md` §1 的规定场景执行需求认知、现场修正、方向/Prompt 共创、真实像素视觉诊断；具体材料与记录以 `gpt-cognition-loop.md` 为唯一权威，每步 ZCode 处置写入 `design-cognition.json`；没有新证据不重复调用。

**治理接口不在开工顺序里**：是否需要 Copilot 治理，按 `copilot-integration.md` 的准入两问判断；它不改变阶段深度，也不新增确认环节；进入治理不触发认知，规定认知咨询不以入管为前提。

---

## 2. 怎么问用户

### 2.1 只问影响决策的缺口

不设问题数量下限；已知信息不重复问。优先一次列出关键问题让用户批量答；宿主限制时只问阻塞项，其余记为 `ASSUMPTION`。

### 2.2 缺口检查清单

| 类别 | 要确认什么 | 没答案时 |
|---|---|---|
| **设计上下文** | 有没有 design system / UI kit / 代码 / Figma / 截图 / 参考站 | 去项目里找；找不到按可探索约束处理 |
| **品牌资产** | logo、产品图、UI 截图、色板、字体、禁区 | 走 `brand-asset-protocol.md` 取官方资产 |
| **目标用户与场景** | 谁、什么场景、什么任务 | 按合理假设并标注 |
| **业务规则** | 必须保留的页面/流程、数据口径、权限、商业化边界 | **必须问或从代码取证**；不能自行发明 |
| **平台** | iOS / Android / 双端、最低版本 | 按项目现状判断；不确定问 |
| **交付形态** | HTML 原型 + 原生实现？只做原型？只做方向？ | 默认到原生实现；用户明确只做原型则在阶段 3 收口（不建 `handoff/`）；只做方向则在阶段 1 收口 |
| **成功标准** | 怎么算完成 | 与用户确认或按产品三问推导，写进 brief |

### 2.3 不要问的

- 不要问「你想要几个方向」：**数量是设计判断**，按场景与实质分歧定（`SKILL.md` 阶段 1、`direction-strategy.md` §1）。
- 不要问「要平铺还是可操作」：App 原型默认可交互。
- 不要问「要不要用 GPT 生图」：方向阶段必须真实生图；不可用则报告暂停。
- 不要用问题替代自己该做的调查（代码里能查到的规则不要问用户）。
- 不要问「要不要加这个功能」：业务取舍归用户，但你没被要求的功能不要提案成默认范围。

---

## 3. 假设与对齐

- 在 `design-brief.md` 写清 `ASSUMPTION`，说明影响范围与验证方式；不要让假设悄悄进入设计或文案。
- **对齐不是停轮仪式**：阶段 0–2 可以连续推进；需要用户拍板的只有业务规则冲突、范围变化、授权边界、关键业务取舍。
- **早期展示**：HTML 原型可以先给结构 + 标签，让用户尽早看到信息架构；但方向阶段必须给真实概念图，不能只给文字。
- **理解错了早改比晚改便宜**：但不要用「等确认」拖住整个流程。

---

## 4. 任务目录组织

正文相对路径（`prototype/`、`assets/`、`asset-manifest.json`、`handoff/`…）都相对**任务工作根**。
默认 `design-demos/<task>/`；项目已有设计目录时用项目目录，但内部结构不变。

```
design-demos/<task>/
├── design-brief.md                  # 产品理解、P*/S*/X* 地图与出处、目标映射、约束、假设
├── design-cognition.json            # GPT 设计认知、Prompt 三版本链、生图/诊断/迭代追溯索引（schema: designwise-design-cognition/v1）
├── cognition-records/               # Copilot 官方咨询/视觉咨询记录（原样保存，不复制第二套审计台账）
├── coverage.json                    # 覆盖与验证单一事实源（schema: designwise-coverage/v1）
├── concept-prompts.md               # 方向卡 + 共用块 + 方向块（逐字一致可校验）
├── concept-index.json               # id / 文件 / sha256 / prompt_file / prompt_sha256 / 落盘与生成时间 / 模型 / 尺寸
├── concepts/
│   ├── A.png / B.png / C.png        # 按实际方向数
│   ├── merged.png                   # 可选：融合改变结构时的真实整合图
│   └── prompts/A.md B.md C.md
├── direction-divergence.json        # 多方向差异实测
├── direction-approved.md            # ZCode 设计决策记录；决策形成前不得创建
├── prototype/
│   ├── index.html
│   ├── vendor/                      # 可选：本地库副本
│   └── screenshots/                 # r1-*/r2-* 按轮次，命名对齐 P*/S*
├── prototype-notes.md               # 覆盖矩阵、缩放矩阵、动效矩阵、概念偏差、评审与打磨记录
├── assets/
│   ├── images/  icons/
│   ├── prompts/                     # art-direction.md、initial/gpt/final Prompt 版本链、局部编辑标记
├── asset-manifest.json
├── generation-log.md                # 真实出图、处理、检查命令与结果
├── handoff/
│   ├── README.md  structure.md  design-tokens.md  states-interactions.md
│   ├── copy-data.md  assets.md  adaptation-a11y.md
│   └── baselines/  baselines/motion/
├── native/                          # 原生工程，或记录项目内既有工程路径
├── design-state.md                  # 可选：跨回合/跨会话交接卡（≤30 行，只引用证据）
└── verification-report.md           # 落地映射、三方对照、四态矩阵、双验收
```

**规则**：

- 不把临时验证素材路径写进 `handoff/`；交付引用 `assets/` 下的最终素材。
- 不把 API key、Cookie、内部链接、真实用户隐私写进任何文件。
- 单文件 HTML 的图片 base64 内嵌；多文件才用相对路径 + 启动说明。
- 素材路径必须是**交付时仍可访问的真实路径**，不能是"先放临时目录、交付前删除"。

---

## 5. 各阶段的心态

理解先于假设，方向先写卡，原型还原意图（含平台语法与动效），评审看真实截图与录屏，交接写规格，落地不换皮，验收分开判。**深度按改动范围**：局部修正只做受影响项，不把完整流程当仪式。

---

## 6. 什么时候停

**需要停**（只停受影响动作，其余继续）：

- 业务规则冲突需用户拍板；
- 范围/目标实质变化；
- 需要新授权（生产数据、部署、付费、对外发布）；
- 生图接口不可用且无法在授权内解决；
- 真机/工具链不可用；
- 关键事实查不到且影响方向判断。

**不需要停**：

- 常规设计自由度内的选择（IA、布局、组件形态、素材处理）；
- 方向数量与取舍；
- 是否融合；
- 原型实现细节与打磨轮次。

**不停不等于不报告**：每个 Gate 的证据要在交付说明里能查到；评审与落地对照的缺口要如实写。

---

## 7. 异常处理

通用失败与降级原则以 `SKILL.md` §9 为唯一原则清单，具体故障处置以各领域 Reference（`image-generation.md`、`gpt-cognition-loop.md`、`app-prototype.md`、`direction-strategy.md`、`android-implementation.md`、`verification.md` 等）为唯一细则权威，本文不重复。只补两条与「用户交互」有关的：

| 异常 | 处理 |
|---|---|
| 用户赶时间 | 可压缩文档长度与打磨轮次，**不压缩真实证据与致命项判断**；**整机/高风险任务不因此省掉方向证据、覆盖矩阵与真机矩阵**；交付时说明哪些步骤被压缩 |
| 用户要求跳过方向探索 | 若已有有效方向记录可复用；没有则说明这会让方向变成单一假设，仍要写方向卡与记录 |
