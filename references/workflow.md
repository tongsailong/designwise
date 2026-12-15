# Workflow：从接到任务到交付（App UI 单一主干）

> 本文是 `SKILL.md` 0–6 阶段表的展开，不是第二套流程；冲突以 `SKILL.md` 为准。
> 继承自 huashu-design `references/workflow.md`（MIT，上游作者 alchaincyf），按 DesignWise 4.1 Native-first App UI 单一范围与 SG0–SG6 适配。

对齐发生在两个地方：开工前的一轮提问，和 SG1 三方向的选择。用户看着真实初稿选定方向之后，方向就对齐完了——接下来一口气做到交付，不在每一步停下等确认。只有用户明确跳过三方向的任务，才需要下面的「早对齐」。

## 标准流程（对应 SG0–SG6）

1. **SG0 理解需求**：涉及具体产品、技术、事件时，先核实存在性、发布状态、版本、规格，写进 `product-facts.md`——在问问题之前。再读 `design-context.md` 做设计情境调查，走 `brand-asset-protocol.md` 核验品牌资产并写入 `brand-spec.md`；形成 `design-brief.md`、页面-状态地图与 `coverage.json` 初始骨架。问题一轮问完（最多 3 个＋一次问全参考材料），推得出来的自己定并标假设。
2. **SG1 探索方向**：按 `directions.md` 六候选→三方向→三份完整 HTML 初稿（`design-demos/dir-1..3.html` + 真实截图）→各一轮打磨→摆出来交给用户选；用户选定或明确豁免记入 `direction-approved.md`。真实图片素材按 `materials.md` 取（T0/T1/T2），能用真实图片网关时先出探针图/主视觉。GPT 认知咨询只能按节点触发提供意见，不能替代用户选择。
3. **SG2 选定方向做成完整 App 原型与 Native Design Contract 草稿**：先答 form 五问（见下），按 `app-prototype.md` 做完整多屏可交互原型、真实图片素材与 `asset-manifest.json`、体验状态与覆盖闭合。默认 4–6 个平铺且各自可交互的主屏幕（展示板 `assets/showboard.jsx`，设备框用 `assets/ios_frame.jsx`/`android_frame.jsx`），覆盖矩阵决定其余页面/弹层/状态的可达方式。**HTML 只作探索/表达/模拟媒介；同步建立/完善 `handoff/native-contract.json`（SG2 draft）**，提炼组件/状态/交互/导航/动效/触觉/字体无障碍/平台适配/自定义组件意图，不机械翻译 HTML。
4. **SG3-A/B 双维专业评审与打磨**：按 `app-visual-workflow.md` 与 `polish-loop.md` 逐屏出原尺寸截图、写诊断、一轮三处（致命项全修）改后复验；`polish.py shot` / `design_lint.py check` / `check-ui.mjs` 真实点击与可达性、离线自包含 `offline.py`。至少两轮，直到逐屏看不出值得改的三处。真实像素诊断按 `gpt-cognition-loop.md` 走。**SG3-A 看 HTML 视觉/产品设计，SG3-B 独立看原生体验与平台可行性并写入契约 `reviews`；A 通过不能替代 B。**
5. **SG4 设计验收与冻结原生交接**：按 `critique-guide.md` 六维与 App 附加检查验收，`design_lint.py ledger add` 记外观账，产出交接七件套与四类等价契约（`design-handoff.md`）。**4.1 起正式交接依据是冻结的 `native-contract.json`**：`status=frozen`、十域完整、SG3-A/B 均 pass、核心 Intent 可检查、N/A 有具体理由；缺失强制内容阻止交接 PASS（不要求先有 APK）。
6. **SG5 原生实现与 Intent-to-Code 映射**：ZCode 自主选择 Android 架构与原生/自定义控件，按 `android-implementation.md` / `native-composition.md` / `native-platform.md` 实现设计意图；在契约 `implementation` 记录核心 Intent 映射、偏差理由与保留结论；识别只改 token/颜色/圆角/字体的换皮——不得以布局改动行数或组件数量作为机械门槛。
7. **SG6 真机验收与持续迭代**：真实构建、授权入口安装、真机运行，完成覆盖四态双验收与 **Native Craft Acceptance 七维**（`acceptance` 四条事实轴 + 六类义务结果，允许真机已验证但 FAIL；HTML/静态截图不能替代动态与触觉证据，所有证据绑定最终候选）；缺陷按 `polish-loop.md` 归因设计缺陷/原生实现缺陷并复验；最后 `learn.py harvest` 沉淀偏好与经验（`evolution.md`）。

**检查点原则**：必须停的地方只有 `SKILL.md` 写明的几处（SG1 三方向摆出来等用户选、门禁要求的确认、缺授权/缺决策）。停的时候说清「我做了 X，下一步打算 Y」，然后真的等。「继续」授权的是进入下一步，不是跳过该步的 gate。其余时候往前做，把你替用户定的事写成假设，交付时列出来。

## Form 五问（每个新屏/新方向开工前）

对应 `product-understanding.md` 与 `app-prototype.md`，在写屏之前先回答，并把答案写进 HTML 开头注释或 `design-brief.md`：

- **主屏形态**：这个 App 的第一屏应该是哪种 App 范式？产品价值落在哪种数据/内容形状上？
- **签名处**：用户为什么记住它？哪一处交互、数据或视觉是它独有的？
- **数据的形状**：核心数字/列表/地图/时间/关系应该用什么形式承载，而不是套默认卡片？
- **颜色回答什么**：每个颜色语义上代表什么，来自品牌/题材/真实素材哪里？
- **嗓音**：App 对用户说话的语气是什么（安静/鼓励/冷静/权威/温柔），文案与排版如何兑现？

答完再定设计系统（色彩、字型、版式节奏、组件模式）；系统服务于答案。走过三方向的任务不在这里停：方向卡和用户的选择已经定了系统。没走三方向的任务（合法豁免），把五问答案和系统说出来，等用户点头再写代码。交付时写一句「form 来自产品的哪里」。

## 异常处理

| 场景 | 处理 |
|---|---|
| 需求模糊到无法着手 | 列 3 个可能的产品/界面形态（如「记录型 / 陪伴型 / 工具型」）让用户选，不要直接问 10 个问题 |
| 用户说「不要问了，直接做」 | 问题可以不问（自己补 assumption），三方向照走；只有用户明说「别出三版 / 一版就行」才降为 1 主＋1 变体，并在 `direction-approved.md` 记原话 |
| 参考图和品牌规范打架 | 停下，指出具体矛盾（「截图是衬线，规范写的是无衬线」），让用户选 |
| 起手组件加载失败 | 先查 `references/react-setup.md` 的报错表；还不行就降级纯 HTML+CSS |
| 时间紧，「30 分钟内要」 | 跳过对齐 pass 直接 full pass，只做 1 个方案，交付时标注「未经早期确认」；三方向门不因赶时间静默跳过，豁免需用户原话 |
| 单个 HTML >1000 行 | 按 `references/react-setup.md` 拆成多个 jsx，末尾 `Object.assign(window, …)` 共享 |
| 克制原则和产品需要的信息密度冲突 | 产品卖点是 AI、数据、上下文感知（Dashboard、Tracker、Copilot、健康、记账）时走高密度：每屏 ≥3 处有内容的差异化信息；装饰性 icon 照样不要 |
| 生图/取图能力不可用 | 按 `materials.md` 往下退一级；全部不可用就诚实暂停并告知缺哪几张图，不得用 emoji/SVG/灰块冒充 |
| 装置/原生链路不可用 | 原型结论与真机结论分开如实记录，不拿 HTML 截图充当原生真机验证 |

异常时先用一句话告诉用户发生了什么，再按表处理，不要静默决策。

## 问问题的艺术

整个项目只问一轮：走三方向的任务在 SG0 / `directions.md` Phase 1 问（最多 3 个问题＋一次问全参考材料），下面的清单是题库，从里面挑最影响结果的，不是每题都问。不是走过场，是真的要把需求摸清；但别为了凑数问——推得出来的自己定，标注依据。用户不回应就按最佳判断补齐假设往下做，用看得见的东西代替追问。

**什么时候要问**：新任务、模糊任务、没有 design context、用户只说了一句模糊的要求。

**什么时候可以不问**：小修小补、follow-up 任务、用户已经给了明确 PRD＋截图＋上下文。

**怎么问**：在对话里用 markdown 清单一次列完让用户批量答，不要一问一答浪费用户时间。

## 题库（从里面挑最影响结果的，一次最多 3 个）

### 1. Design Context（最重要）

- 有没有现成的 design system、UI kit、组件库？在哪？
- 有没有品牌指南、色彩规范、字体规范？
- 有没有可以参考的现有产品/页面截图？
- 有没有 codebase 可以读？

**如果用户说「没有」**：帮他找——翻项目目录、看有没有参考品牌；还没有就明确说明「会基于通用直觉做，但通常做不出符合你品牌的作品」，按 `references/design-context.md` 的 fallback 策略办。

### 2. Variations 维度

- 三方向之外，用户还想在哪些维度上看变体？App 的结构性分歧（导航、首屏形态、主任务承载）才是方向差异，不靠换色凑数。

### 3. Fidelity 和 Scope

- 多高保真？线框图 / 半成品 / 真实 data 的 full hi-fi？
- 覆盖多少 flow？一屏 / 一个 flow / 整个产品？
- 有没有具体的「必须包含」元素？

### 4. Tweaks

- 希望能实时调整哪些参数？（颜色/字号/间距/layout/文案/feature flag）
- 用户自己要不要在做完后继续调？

### 5. 任务专属

- **做 App 新功能/改版**：主任务是什么？哪些状态必须覆盖（空/加载/错/锁定/未授权）？目标平台与最低系统版本？现有代码栈与设计规范？谁会实现原生落地？
- **做 onboarding**：几步？需要用户做什么？跳过路径？目标留存率？
- **做 App Store 宣传图**：目标类目、前三张要说什么、有哪些真实界面可截？

## 问题模板示例

遇到新任务时，从题库里挑最多 3 个问题，一次问完：

```markdown
开始前想跟你对齐三件事，一次回我就行；不方便回我就按括号里的假设先做：

1. 这个 App 最想让人完成的一个任务是什么？（我先假设是记录并回看）
2. 有没有你喜欢的参考、现成的 logo 或品牌色？（没有的话我从题材里定）
3. 目标平台和现有代码栈是什么？（我先按 Android 原生、无现有 design system 假设）
```

## 早对齐模式（仅合法豁免三方向的任务）

用于用户明确跳过三版的任务和页面多、流程长的大项目。步骤：

### Pass 1：Assumptions + Placeholders（5–15 分钟）

HTML 文件头部先写 assumptions + reasoning comments，像设计师把草图摊给客户：

```html
<!--
我的假设：
- 这是给 XX 受众看的
- 整体 tone 我理解为 XX（基于用户说的"专业但不严肃"）
- 主要 flow 是 A→B→C
- 色彩想用品牌蓝+暖灰，不确定你想不想要 accent 色

未解的问题：
- 第 3 步的数据从哪里来？先用 placeholder
- 背景图用抽象几何还是真照片？先占位

如果你看到这里觉得方向不对，现在是成本最低的时候改。
-->
```

保存 → 给用户看 → 等反馈再走下一步。原生占位须标 `status=temp`，不得混入最终素材。

### Pass 2：真实组件 + Variations（主力工作量）

用户批准方向后开始填充：写 React 组件替换 placeholder，做 variations，按 `app-prototype.md` 建多屏状态机与真实素材。做到一半再 show 一次——不要等全做完。

### Pass 3：细节打磨

用户满意整体后，按 `polish-loop.md` 打磨：构图、字级、间距、对比度、微交互、边界状态、大字号适配。

### Pass 4：验证 + 交付

- 真实渲染与截图、真实点击断言（`check-ui.mjs`）、`design_lint.py check`、`offline.py` 自包含检查
- 逐屏打开原尺寸图确认；交付总结**极简**：只说 caveats 和下一步

## Variations 的深度逻辑

给 variations 不是给用户制造选择困难，是探索可能性空间。三方向本身必须是结构假设（见 `directions.md`），不是换皮：骨架上至少两项不同。

- **维度明确**：每个 variation 在不同维度上变（A vs B 只换配色是打磨变体，不是方向）
- **有梯度**：从「by-the-book 保守版」到「大胆 novel 版」逐级递进
- **有记号**：每个 variation 有短 label 说明它在探索什么

实现方式：纯视觉对比用网格/展示板并排；多选项/交互差异做完整原型用 Tweaks 切换（见 `tweaks-system.md`）。

探索维度（挑 2–3 个形成真实分歧）：

- 视觉：minimal / editorial / brutalist / organic / futuristic / retro
- 色彩：monochrome / dual-tone / vibrant / pastel / high-contrast
- 字型：sans-only / sans+serif 对比 / 全衬线 / 等宽
- Layout：对称 / 非对称 / 不规则 grid / full-bleed / 窄栏
- Density：稀疏呼吸 / 中等 / 信息密集
- 交互：极简 / 丰富 micro-interaction / 夸张大动画
- 材质：flat / 阴影层次 / 纹理 / noise / 渐变

## 遇到不确定的情况

- **不知道怎么做**：坦白说不确定，问用户，或先做 placeholder 继续。**不要编**。
- **用户的描述矛盾**：指出矛盾，让用户选一个方向。
- **任务太大一次吃不下**：拆成 steps，先做第一步让用户看，再推进。
- **用户要求的效果技术上很难**：说清技术边界，提供替代方案。
- **产品事实查不到**：标 `NOT VERIFIED` 与假设，不把推断写成事实。

## 总结规则

交付时，summary **极短**：

```markdown
✅ 已完成（4–6 屏可交互原型 + Android 原生实现 + 真机验收）。

注意：
- 第 2 屏的示例数据是 placeholder，等你提供真数据我替换
- 动效用了 CSS transition，真机低端机帧率尚未测

下一步建议：打开原型点一遍，有问题告诉我哪屏哪处。
```

不要罗列每一屏内容、重复技术细节、夸自己设计好。Caveats + next steps，结束。
