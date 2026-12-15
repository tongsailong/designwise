# DesignWise 4.1 Native Design Craft — 独立复盘与最小充分重构方案

- **日期**：2026-12-15
- **复盘范围**：DesignWise 4.0.0（`designwise` 仓库，`master` `3917c5513ca9c0ba4d9c8d7e8be32b34f7445562`）+ STILL / 静夜读数真实案例（`pedometer` 仓库，`master` `3e804ef60c874d69d9e580020b6eba4e1508ea5b`，设计产物 `artifacts/stepsapp-dark-redesign-2026-12-15/`，最终 APK SHA-256 `7864582b4c8982b13ae9b960618b0e6ce31aebc3248f13a7cf60f5df333d13e7`）
- **本轮性质**：只做独立复盘、根因分析、能力取舍与 4.1 方案研究。**未实现 4.1，未修改 DesignWise 或 pedometer 的正式源码与运行时副本，未执行 COMMIT/PUSH/PR/MERGE/RELEASE/DEPLOY。** 本阶段等待用户确认重构方向后再进入工程开发。
- **历史证据**：全部原始文件、截图、报告、候选记录保持原样；本报告只新增复盘文档；Copilot 调用记录保存在本地 Git 忽略目录（未纳入版本库）。
- **交付状态**：**PASS（仅限“独立复盘与方案研究”范围）**。这不代表 4.1 工程实现 PASS、产品验收 PASS 或真机交互体验已全部验证；未验证项均逐条标 `NOT VERIFIED`。

---

## 1. 当前 DesignWise 4.0 能力评估

### 1.1 已存在的能力与优势

- **【事实】** DesignWise 4.0.0 具备单一 SG0–SG6 流程、三方向门（六候选→三份完整 HTML 初稿→真实截图→每方向一轮打磨→用户选择/合法豁免）、真实素材与参考板、真实渲染与可访问性检查、完整 `handoff/` 七件套、四类等价契约、`coverage.json` + defect ledger、工程/设计双验收、三态状态（PASS/PARTIAL/BLOCKED）与设计执行/工程实现分工。
- **【事实】** 原生设计指导并非缺失，反而相当完整：
  - `references/native-platform.md` 定义了原生感六维（导航/密度/触控反馈/空间层级/系统集成/动效）、Android 平台基线（48dp、16dp 边距、shape scale、sp、字体角色、inset、返回、触感分级）和反网页套路清单；
  - `references/native-composition.md` 给出屏幕原型、首屏视觉重量、卡片/胶囊政策与八轴跨页账本；
  - `references/design-handoff.md` 要求组件等价表（含禁用廉价替代、动效/触感平台等价）、绘制层级、滚动可达、业务规则四类契约，并要求 motion token 与交互/反馈规格；
  - `references/app-visual-workflow.md` §5.4/§6.1、`references/verification.md`、`references/critique-guide.md`、`references/polish-loop.md` 都写了动效、触感、真机截图/录屏、体验状态与设计验收要求。
- **【证据】** 上述文档路径与条款均已在 DesignWise 4.0.0 工作区现场读取，并纳入本次 Copilot REVIEW 材料（本地 Git 忽略记录 §A，未纳入版本库）。STILL 案例的 `verification-report.md` 也如实保留工程/设计/整体 PARTIAL、未测项、首次 PARTIAL 强制 CONSULT 记录（`gpt-6.3-astra`、`fallback_used=false`）与缺陷账本。
- **【建议】** 保留这些方法论资产，不重写另一套平行的“原生设计体系”。4.0 的问题主要不是缺少文字规则，而是这些规则没有成为流程/产物/门禁中的硬约束。

### 1.2 明确的回答：DesignWise 4.0 是否存在“以 HTML 原型为中心、Android 原生只是翻译”的结构性问题？

**【根因判断｜置信度：高】是，存在结构性的 HTML 主导偏置；但“制度只允许像素复刻”的绝对化说法不成立。**

- **【事实】** DesignWise 4.0 的设计产物、评审对象与证据基线几乎都先由 HTML 产生：
  1. SG1 的三方向交付物是 `design-demos/dir-1..3.html` + 浏览器截图（`SKILL.md:84`）；
  2. SG2–SG3 的高保真 App 原型与逐屏评审基于 HTML/Chromium 截图与 `check-ui.mjs`（CSS px）；
  3. SG4 的视觉基线 `baselines/` 是 HTML 原型真实浏览器截图（`references/design-handoff.md`；STILL `prototype-notes.md` 明说“桌面 Chromium 真实 HTML 渲染…不等同于 Android dp 或 MI 6 真机证据”）；
  4. SG5 的落地映射以 HTML 目标 ↔ 原生实现组织（STILL `verification-report.md` 的 P01/P02/P04/P06 行）；
  5. SG6 的设计验收在 HTML 基线与真机截图之间比对，HTML 截图仍被用作“设计理想态”。
- **【事实】** `references/design-handoff.md` 把组件等价映射的起点写成“HTML 组件 | 视觉/行为要点 | 目标平台等价 | 禁止替代 | 理由”，原生阶段主要是方向批准后的实现与等价证明。
- **【事实】** 反证/限制同样存在于制度文本：
  - `SKILL.md:34` 明说“HTML 是原型，不是产品；HTML 是设计目标，不是配色参考；允许重构结构/组件/交互；最小改动/旧代码可复用不是设计理由”；
  - `SKILL.md:118`/`:183` 要求四类等价契约、原生验收独立、不得用 HTML 截图充当原生验证；
  - `references/design-handoff.md` §3.4 写“允许结构重写；最小 diff 不是验收标准；只换了 token 不能算实现”；
  - `references/native-platform.md` §1–§3 和 `native-composition.md` §3 已经明确反思网页套路与卡片堆叠。
- **【根因判断｜置信度：高】** 因此准确结论不是“DesignWise 没有原生思想”，而是：
  - **设计决策权与评审视野前移到 HTML 阶段**：HTML 原型是唯一被完整看见、逐屏截图、机器检查、用户选择与评审的视觉物；原生任务结构、导航、滚动容器、系统返回、状态与反馈并未在选择方向前获得同等决策地位；
  - **原生只是下游翻译与证明**：SG4 的“四类等价契约”实际落地时容易退化为“旧视觉不许残留 + 旧 ID 保留 + 新 token 映射”，缺少对原生组件行为、动效、触感的可执行规格；
  - **门禁与验收只看 HTML 相似度/布局覆盖，不看原生体验完成度**：这让“设计上 HTML 主导、工程上旧结构复用的 token 重刷”能够以“1.0 达成”收口。
- **【建议】** 4.1 应把“原生任务与行为契约是设计目标，HTML 是探索、表达与沟通媒介之一，最终设备结果才是交付裁决对象”作为首要原则；不全面弃用 HTML 探索，也不把 Material 组件库变成新的唯一真理（采纳独立 REVIEW 建议）。

### 1.3 4.0 能力短板摘要

- **【事实】** 原生指导文档是 advisory/narrative，缺少产物化与机器可核验的契约字段：`scripts/check-deliverables.py` 对 SG4 主要查 7 个 handoff 文件是否存在；缺少 `handoff/baselines/motion/` 仅 `rep.warn("motion-baseline-missing", ...)`；没有解析组件等价表、动效 token、haptic、状态矩阵的语义/结构。
- **【事实】** `scripts/check-android-layout.py` 自述为静态 XML 事实采集的 advisory 工具，不判断设计好坏、不替代真机渲染，默认 exit 0；HTML 工具链（`check-ui.mjs`、`design_lint.py`、`check-motion.py`、`polish.py`）不验证 Android 真机质感。
- **【事实】** STILL 的 SG3 评审明确是“ZCode 执行者自评，不冒充独立评审”；其“原生可落地性：通过；布局/控件均可用 View XML + Material 实现”是推断而非实机证据。
- **【根因判断｜置信度：高】** 以上不是“缺一条规则”，而是**约束没有绑定到证据门**：规则写了但产物不要求、检查器不验证、自评可用推断代替、真机验收只证明布局存在。这让 4.0 对原生质量的保障能力明显低于对 HTML 原型质量的保障能力。

---

## 2. STILL 真实案例证据

### 2.1 候选、构建与验收事实

- **【事实｜现场复算】** 最终 APK（相对 `pedometer` 仓库）：`app/build/outputs/apk/yingyongbao/debug/pedometer_yingyongbao_debug_12152008_7.0.6.apk`，SHA-256 `7864582b4c8982b13ae9b960618b0e6ce31aebc3248f13a7cf60f5df333d13e7`；package `com.tskj.jibuq`，versionCode 706 / versionName 7.0.6；MI 6（`sagit`，Android 9，1080×1920）安装时间 `2026-12-15 20:09:57+08:00`，报告未回显序列号。
- **【事实】** pedometer 基线与最终提交：`e165ecc0184d4518e9efa6bed3438085c3429502` → `3e804ef60c874d69d9e580020b6eba4e1508ea5b`（工作树 clean）；提交标题的时间为 2026-12-15 20:36:59 +08:00。
- **【事实】** `verification-report.md`：工程验收 PARTIAL、设计验收 PARTIAL、整体 PARTIAL；理由包括范围内仍有 `NOT TESTED`（真实有步数/历史数据、权限/传感器/后台异常、广告/激励/周报、系统 AlertDialog、断网降级、图表详情、部分弹层/次级页、非 1.0/2.0 大字体）、无录屏动效基线、部分 1.0 次级页截图来自前一候选 `215b817f...`。首次工程 PARTIAL 强制 CONSULT 已真实执行并留档。
- **【事实】** 测试与真机：报告称 95 个测试文件 859/859 通过、0 失败/0 错误/0 跳过；MI 6 最终候选捕获 `device/screens/` 51 张；`device/runtime/P01,P02,P04,P06,P14.json` 为真实点击/可达记录（schema `designwise-native-runtime/v1`，绑定最终 build id，`newErrors:0`）；`coverage.json` 为 `designwise-coverage/v1`、`conclusion=partial`、36 项、12 个缺陷（D1–D6 原型，D7–D11 最终候选修复，D12 accepted-risk）；font_scale 恢复 1.0。

### 2.2 设计方向与 HTML 原型事实

- **【事实】** 用户选定方向：方向一 · **STILL / 静夜读数**（`direction-approved.md`，用户原话「方向一 · STILL / 静夜读数」）；色板 `#0B0F0D` bg / `#121814` surface / `#F3F0E7` ink / `#8F9C92` muted / `#A8E6C1` accent；原则“一屏一个主角”；明确写入“CSS px 与 Android dp 不等价，SG5 按 sp/dp 与五档字体重建，SG6 以 MI 6 真机截图为准”。
- **【事实】** `prototype-notes.md`：原型由 `prototype/build.py` 从 `src/still.app.html` + `src/still.board.jsx` 组装，证据为桌面 Chromium 真实渲染 + `check-ui.mjs` 机器采集（CSS px）；19 张产品屏 + 1 张 Showboard；无位图生成资产（GPT Image 失败已记录）；交互采集 9/9 `ok:true`；各屏 reach 通过；SG3 评审人 ZCode（自评）、2 轮打磨修 D1–D7。
- **【事实】** HTML CSS 视觉语言（`prototype/src/still.app.html`）：
  - `.step-num`：`Noto Serif CJK SC`，font-weight 300，font-size 78px，line-height .92，letter-spacing -.045em，tabular-nums；
  - `.glow-track` height 6px、radius 999px，`.glow-fill` accent 渐变 + `box-shadow:0 0 16px rgba(...,.45)` + 12px 圆点 knob；
  - `.primary-btn` 全宽、min-height 50px、radius 999px、accent 实底、bold 14px；`.ghost-btn` 全宽、min-height 48px、1px 描边、radius 999px；`.quick-goals button`、`.state-cta`、`.agree-btn`、`.reject-btn` 等也大量胶囊；
  - `.page-head h1` 33px serif；`.stat-total .num` 46px serif；`.city-hero` 166px 满宽渐变+大椭圆环；`.city-name` 46px serif；`.sheet` 圆角 20px 20px 0 0；卡片多用 1px 线/发丝线、少投影。
- **【事实】** HTML 截图（420×740 浏览器设备框）呈现：首页大号衬线数字 4,280 + 6px 细进度带/发光点 + 1px 线三列指标 + 旅程行；零步态为**描边胶囊**「开始走路 · 先走 20 步」；统计顺序为 周期 tabs → 指标 tabs → 趋势图 → 今日概览；环球为封面 + 全宽实底胶囊「继续走进东京」；我的为累计读数 + 紧凑奖章行 + 分组设置行；隐私为整页品牌帧 + 圆角披露框 + 全宽实底胶囊同意 + 下划线拒绝；目标/城市为底部圆角弹层 + 圆形步进器/胶囊按钮。

### 2.3 最终原生实现与产物的关键事实

- **【事实｜Git 现场】** `e165ecc...` → `3e804ef...`，`app/src` 共 75 文件变更（4 added / 71 modified），`879 insertions(+), 987 deletions(-)`：
  - layout：30/55 文件变更，`390+/577-`；**27 个 layout 改动 ≤50 行**，仅 `activity_device_setting.xml`（410 行）、`activity_splash.xml`（245 行）、`bottom_sheet_setting.xml`（88 行）超过 50 行；
  - **`fragment_stats.xml` 与 `fragment_profile.xml` 为 0 行改动**；
  - `fragment_home.xml` 仅 11+/20-（删除 `todayTicks`，ProgressBar 2→8dp、margin 2→16dp，旅程卡 margin/背景/圆角/padding，封面 88×56→88×64，`pbHomeJourney` 2→6dp）；
  - `frag_journey_home.xml` 17+/18-（封面加边距/圆角、fitCenter→centerCrop、站号 `No.003`→`第 3 站`、礼包/预览 art 背景和裁剪等）；
  - values/drawable 38 文件 `226+/327-`；Java 5 文件 `253+/77-`（`RulerProgressView.kt`、`HomeFragment.kt`、`JourneyWalkActivity.kt`、`JourneyImageLoader.kt`、新增 `StillHorizonDrawable.kt`）。
- **【事实】** 旧 Night Atlas/Field Atlas 结构注释大量保留：`fragment_home.xml` 仍写「今日页 · 「Night Atlas 2.0」（2026-12-14）」「只有今日目标进度是赤陶」；`fragment_stats.xml` 仍写「统计页 · 「Night Atlas 2.0」（2026-12-14）」「选中＝赤陶描边」；`fragment_profile.xml` 仍写「我的（2026-11-18 「世界探索 / Field Atlas」）」；`activity_main.xml` 仍写「主壳（2026-11-18 「世界探索 / Field Atlas」改版）…底部四 Tab…纸色带 + 1dp 顶线 + 2dp 选中指示条」；`dialog_privacy_agreement.xml` 仍写「隐私同意页 · 「Night Atlas 2.0」（2026-12-14）…8dp 赤陶方块」；`frag_journey_home.xml` 注释仍写「纸面 + 1dp 细线、零阴影、近直角；赤陶只用于当前状态」。
- **【事实】** 报告与 diff 的落差：
  - `verification-report.md` §1.6 写「重写/调整 28 个布局」；实际是 30 个 layout 被修改，绝大多数为 token/颜色/圆角替换，核心统计/我的结构未改；
  - P02 行写「HTML 目标意图：周期→指标→趋势→概览单列阅读；原生实现方式：`fragment_stats.xml` + … token/间距/字体全面替换 …；1.0/2.0 达成」；但 `fragment_stats.xml` 完全未改，最终真机 `stats-final-1.0.png` 显示顺序为 **指标 tabs → 今日概览 → 周期 tabs → 空态卡**，与声明的目标顺序不一致。
- **【事实】** 原生组件/样式/反馈源码：
  - `ds_styles.xml`：`Ds.Button.Primary`/`Ds.Button.Ghost` parent `Widget.AppCompat.Button`；`Ds.Cta` parent `Ds.Text`（TextView）背景 `ds_btn_primary`；按钮为 26dp 圆角、52dp 高的 shape selector；`stateListAnimator` 在部分按钮置 null；
  - `ds_btn_primary.xml` 三态为 disabled=`ds_surface_high`+1dp line / pressed=`ds_clay_deep` / normal=`ds_clay`，radius 26dp；`ds_btn_ghost.xml` 为透明底或 `ds_paper_sunk` pressed + 1dp 描边，radius 26dp；按压是背景颜色切换；
  - `ds_colors.xml` 注明「旧 Night Atlas 资源名保留为语义别名，值全部切换到 STILL」；`dimens.xml` 注释仍写「CSS px 直接映射 dp/sp；事实来源：artifacts/ui-redesign-2026-10-13…」；dimens 圆角 token 被全局上调：`today_card_radius 2dp→24dp`、`today_btn_radius 11dp→26dp`、`today_chart_radius 2dp→20dp`、`today_segment_radius 8dp→16dp`、`today_dark_radius_card 2dp→20dp` 等；
  - 引用统计：18 个 layout 文件引用 `ds_btn_primary` / `Ds.Cta` / `ds_btn_ghost`（共 29 处）；布局中 **MaterialButton / MaterialCardView / ShapeableImageView 0 处**；Material 控件只见 `MaterialCheckBox` 7 处、`TabLayout` 8 处；底部导航为 `activity_main.xml` 自建 `LinearLayout` + 4 个 `LinearLayout`，不是 `BottomNavigationView`；
  - 触感/动效显式代码：Java/layout 搜索 `performHapticFeedback|HapticFeedbackConstants|Vibrator` = 0 匹配；Java 搜索 `ObjectAnimator|ValueAnimator|overridePendingTransition|TransitionSet|MaterialContainerTransform|animate()|setEnterTransition|RippleDrawable` = 0 匹配；样式/尺寸中无 motion token；少量行/卡仍用 `?attr/selectableItemBackground`。
  - 注意：没有显式调用痕迹**不等于**系统默认 ripple/动画不存在；按压视觉、系统默认窗口动效、触感是否存在，只能以真机观察/录屏证实，均标 `NOT VERIFIED`（采纳 REVIEW C10 的边界提醒）。
- **【事实】** 最终真机截图可见事实（仅描述画面，不推断触感）：
  - `home-final-1.0.png`：巨大衬线 0/步；平直进度轨（无 HTML 的发光/圆点）；全宽薄荷绿实底胶囊「去走 20 步看看」（HTML 零步态为描边胶囊）；三列指标 + 1px 线；下方大圆角深色旅程卡、静夜地平线图、「巴黎 · 法国」「已走 0 步 · 还差 6,582 步」；底部自建 Tab 遮挡/截断卡片下部。`home-final-2.0.png` 放大后首屏内容更紧；报告将 D12（旅程卡标题三行）记 accepted-risk。
  - `stats-final-1.0.png`：顶部「统计」+ 指标 tabs 在最上 → 今日概览 → 周期 tabs → 空态卡（内含居中薄荷绿实底胶囊「去走 20 步看看」）→ 底部 Tab；与 HTML 顺序及数据状态不同（HTML 有周趋势，原生是空/零数据）。
  - `journey-final-1.0.png`：大圆角封面卡 + 大衬线「巴黎」+ 巨大 0 + 平直进度轨 + 全宽薄荷绿实底胶囊「查看地标档案」+ 底部说明；HTML 为东京示例、按钮/信息层级不同。
  - `mine-final-1.0.png`：累计三列 0；大圆角奖章卡（大号灰色 0/33 + 下一枚 500 步）；分组设置行；底部 Tab；与 HTML 示例数据/紧凑奖章行不同。
  - `privacy-final-1.0.png`：黑底居中大圆角卡片（非 HTML 整页）；绿点 + 小字、大衬线标题、短正文、「同意后即可开始计步」、了解详情、协议声明、全宽薄荷绿实底胶囊同意、全宽描边胶囊拒绝；截图中可见结构与 HTML 整页披露框差异。
  - `city-detail-final-1.0.png`：次级 Activity，无底部 Tab，返回 chevron + 封面 + 圆角进度卡。
- **【事实】** 交接产物与规格缺口：
  - `handoff/README.md` 的「四类等价契约」第 1 条实际写的是「旧 Night Atlas 40 格刻度、No.xxx 编号、浅纸城市铜版、splash_atlas_cover 不进入新 UI」——这是**旧视觉退役清单**，不是 `design-handoff.md` §2.5 要求的「HTML 组件 ↔ 目标平台组件/行为 ↔ 禁止替代」组件等价表；
  - `handoff/states-interactions.md` §3 只有 5 条短句（点击=`selectableItemBackground`/selector 按压色、进度=真实值直接更新无假动画、展开=旋转箭头、页面切换=ViewPager 既有滑动、加载=真实指示）；缺少 pressed/selected/disabled/loading/focus 状态矩阵、时长/缓动/spring motion token、haptic/snackbar 触发与降级、平台等价与禁止替代；§1 只有页面级状态矩阵，无逐组件交互状态；
  - `handoff/design-tokens.md` 规定主/次按钮均为 26dp 圆角胶囊、卡片 16dp 圆角 + 1dp 线、无投影、显示 76sp 衬线、全部 sp；无 motion token；§5「允许保留资源/现有 ID/路由」与「最小类保留」为旧结构复用留下了解释空间；
  - `handoff/baselines-and-motion.md` 的动效矩阵为 6 行描述（selector 即时、进度直接更新、ViewPager 既有滑动、系统默认窗口动效等），无时长/缓动/触感规格；`handoff/baselines/motion/` 目录不存在；
  - `prototype-notes.md` §4 写「进度可 240ms 线性插值；底部弹层 DialogWindow 240ms + dim、关闭 160ms」；`handoff/baselines-and-motion.md` 写「按钮 selector 即时」「系统默认窗口动效」「不新增自动轮播」；`verification-report.md` 承认「本轮原生实现未新增自定义转场、常驻动画或庆祝动画…未完成录屏取证；`handoff/baselines/motion/` 尚无录屏/关键帧」。三份产物对动效目标不一致；
  - `verification-report.md` §5「动效与反馈」「体验状态与转场」逐项未验证：未录屏、转场 NOT TESTED、后台返回/权限拒绝/非零步数/历史趋势/加载失败/广告关闭后 NOT TESTED；`device/runtime/P01,P02,P04,P06,P14.json` 仅记录简单 click/reach，不含按压态、动效、触感、滚动惯性、sheet 拖拽、返回手势或录屏。
- **【事实】** 旧候选边界：`device/screens/` 中 `goal-dialog-1.0.png`、`withdraw-dialog-1.0.png`、`journey-gift-dialog-1.0.png`、`privacy-reject-dialog-2.0.png`、`stats-month-1.0.png`、`journey-scrolled-1.0.png`、`achievements-1.0.png`、`achievement-detail-1.0.png`、`splash-1.0b.png` 等来自前一候选 `215b817f...`，**不用于最终候选视觉对比**；最终候选没有 goal/withdraw/gift/privacy-reject 弹层截图，其最终形态/交互 `NOT VERIFIED`。

### 2.4 关键原始证据与 SHA-256 索引（保留原样）

- 最终 APK：`7864582b4c8982b13ae9b960618b0e6ce31aebc3248f13a7cf60f5df333d13e7`
- `verification-report.md`：`f2f8cd4c28b93a45877be4edafcf1ff3a706f228110add9f66800cdca0711397`
- `coverage.json`：`f1448d7b38ef7f65c7f3268a74b794dfb86141e2b691a9d3c4c1f52fb23a21a4`
- `handoff/README.md`：`0a091218b572dc6fa1a83650a35e7e026b706ebd6382af312ee464075ce326f2`
- `handoff/states-interactions.md`：`edaab0dd4d96cd120ee158189035861c0094f4d9b199b9dcd28cd2f439638cb5`
- `handoff/baselines-and-motion.md`：`df002e55d53ffe6aaeb9baa39feb5be5303d066671c62b1f3f016620db4fd0af`
- `handoff/design-tokens.md`：`f1a0b344e81d316aa6f8afa12939f550858a6ee95785846651793814556b2bce`
- `prototype/screens/home.png`：`97190bdf250e1bd5e48cbf2919b692f265226dd12b60b05f657a9ca1a39ac980`
- `prototype/screens/stats.png`：`454d6b44abf1c7bc57c5e164f7ec9c66755a892727474750c1515be878a0fffc`
- `prototype/screens/journey.png`：`c7db781db118fe123f232c5b72588565dd30fe161657865cd111ca191f9c49d3`
- `prototype/screens/mine.png`：`0ea98239d9a668edbae66f5d3eabfe41ef18b52ff8eeb36a2db1852ec468e3e0`
- `prototype/screens/privacy.png`：`94f6a664fc86d398e977f1cd2f8e438a1d0adb4b149ddd272e9ace11f8e89bba`
- `prototype/screens/goal.png`：`90d244c78f3d0e2bbdb7b36c1d1565ec47b7b56681bcb66d279199641e8b6163`
- `device/screens/home-final-1.0.png`：`ec57136fbb4b3597c36e24e5e829b49a8747a7f21a71af3123fcc56fcab99633`
- `device/screens/stats-final-1.0.png`：`695a3426f6af4f00e3532c2ba534129e7658cf3225aeda79e4a59128eacd22a5`
- `device/screens/journey-final-1.0.png`：`6849f9c8da7b3305e21d622d4625602989db38c987a5c9d0b954166db124dbf0`
- `device/screens/mine-final-1.0.png`：`23e3690abda4b30bc175f7436810254e5e9f0972ee237faa2996c18acfb65158`
- `device/screens/privacy-final-1.0.png`：`93c00d4340c4c1254f5890447c2ddc8105dd0633df160239c3254637f8be583f`
- `device/screens/home-final-2.0.png`：`523538347d7a684f1e723d85225b16bae7aca323d74d933857631a64d3788d98`

---

## 3. HTML → Android 质量损失分析

### 3.1 逐阶段质量损失链（证据驱动）

| 阶段 | 设计目标/约定 | 实际发生 | 质量损失点 | 证据性质/置信度 |
|---|---|---|---|---|
| SG1 方向 | 三方向 HTML 初稿 + 截图 + 打磨，用户选择；要求保留结构/视觉语言/交互意图 | STILL 在 HTML CSS 中确定 78px 衬线巨数、999px 胶囊、6px 发光轨、1px 发丝线、无投影暗色表面；用户选定 STILL | 设计方向以浏览器中的视觉表达为核心；原生任务结构/导航/滚动/返回/触感尚未同等前置 | 事实（CSS/`prototype-notes.md`/`direction-approved.md`）；对网页感贡献为推断（中） |
| SG2 原型 | 高保真 App 原型，原型执行、`check-ui` CSS px 采集 | 360×640 浏览器设备框 19 屏通过；自述 CSS px 不等同 Android dp | 原型评审视野与真实 Android 系统栏/字体渲染/触控密度脱节；发光/发光点等 CSS 效果在原生被简化 | 事实（`prototype-notes.md`）；高置信度“证据不等价” |
| SG3 评审 | 六维 + 十问 + 原生质感/动效附加检查，真实截图 | 执行者自评两轮；「原生可落地性：通过（View XML+Material 可实现，SG5/6 跟进）」；无独立评审 | “可实现”被当成“原生质量已通过”；没有对 HTML 视觉语言本身的网页化特征做挑战；没有原生实现评审 | 事实（`prototype-notes.md`）；高置信度过程缺口 |
| SG4 交接 | 四类等价契约含 HTML→平台组件映射、禁止廉价替代、motion tokens、状态/反馈/haptic、baselines/motion | STILL 契约 1 被替换为旧 Night Atlas 视觉退役清单；无组件映射表；states 只有 5 条短句；无 motion tokens/haptic/snackbar/disabled/loading 状态；无 motion 录制；prototype 240ms 与 handoff 系统默认动效互相漂移 | 设计意图不可追踪；“等价”被偷换为“旧视觉消失/保留 ID”；原生实现端拿不到可执行组件/动效/触感规格；验收端无物化证据 | 事实（handoff 文件/源码）；高置信度交接失效 |
| SG5 实现 | 允许重构结构/组件，最小 diff 非验收标准，只换 token 不算实现 | 75 文件 879+/987-；30 layout 中 27 个 ≤50 行；stats/profile 0 行改动；home/journey 小改；旧 Night Atlas 注释与 ID 大量保留；26dp 胶囊 shape selector、AppCompat/TextView CTA、自建底栏；无 motion/haptic 显式代码 | 核心页面结构仍是旧 Night Atlas 2.0，视觉层变成“全局 token 换肤”（绿色 + 衬线 + 更圆角），而非按 STILL 方向做原生重组合；与 HTML 也有多处偏离（stats 顺序、零步 CTA、隐私卡片） | 事实（Git diff/源码）；高置信度“复用旧结构/token 重刷”；对网页感权重推断（中） |
| SG6 验收 | 真机双验收；每项 PASS/FAIL/NOT TESTED/N/A；工程与设计双达标；设计/原生分开 | 报告总体 PARTIAL（诚实保留未测项），但核心 P01/P02/P04/P06 在 1.0/2.0 标 PASS，P02 写“周期→指标→趋势→概览…达成”而截图顺序不符；动效全部未测无录屏；device pass 仅布局/可读性；runtime JSON 仅 click/reach | 验收把“布局覆盖/静态截图/可达”当成“设计一致性/设计达成”；没有原生行为/动效/触感质量裁决；核心页 PASS 记录与可见实现偏差并存 | 事实（报告/截图/JSON）；高置信度验收语义缺口 |

### 3.2 质量损失的本质

- **【根因判断｜置信度：高】** 本案不是“HTML 到 Android 的一次性像素翻译失败”这么简单，而是**三次连续失真**：
  1. **设计意图失真**：原型视觉语言与“设计目标”在 HTML 阶段被冻结，但原生任务结构/平台行为从未被同等定义和审查；
  2. **规格失真**：SG4 的契约要求被文件存在与旧视觉退役清单替代，组件映射/状态/动效/触控未被物化，native 端只能自行解释；
  3. **实现与验收失真**：SG5 在旧 Night Atlas 2.0 布局上做 token 重刷（核心结构文件未改），SG6 用静态截图/点击 JSON 与布局覆盖证明“达成”，无法识别结构未落地与反馈/动效空白。
- **【事实】** 结果形态是“中间态”：既非忠实 HTML 移植（stats 顺序、隐私容器、CTA 样式/文案、信息密度均与 HTML 不同），也非彻底原生重构（核心布局复用旧结构、按钮/卡片为 shape drawable、无 Material 组件体系、无显式动效/触感实现）。**这种“HTML 视觉 token + 旧 App 结构 + 缺原生行为”的组合比单纯像素不一致更直接地解释为什么看起来像套了暗色主题的网页。**
- **【建议】** 4.1 不应只增加“禁止 Web 风格”的文案，而应把**原生任务契约 → 可追踪意图 ID/组件映射 → 设备端设计裁决**串成一条可验证链，同时保留 HTML 的探索价值。

---

## 4. “网页感”的具体表现（逐页与跨页）

> 说明：以下是基于最终候选 APK 真机截图（`device/screens/*-final-1.0.png` 等）+ HTML 原型截图（`prototype/screens/`）+ 源码事实的可见判读；“网页感”本身是主观感知，不能等同于可测量事实；实际触感/动效/滚动物理未验证。

### 4.1 首页计步器

- **【事实】** 最终原生 `home-final-1.0.png`：巨大衬线「0」占首屏显著面积；进度轨为平直细条，无 HTML 的渐变发光与圆点；「目标 8,000 步 / 0%」；下方全宽薄荷绿实底胶囊「去走 20 步看看」；三列指标（距离/卡路里/时间）用 1px 线分隔；下方为 16dp 圆角深色旅程卡；自建底栏 68dp+ 内选中指示线；旅程卡底部被底栏截断。
- **【事实】** HTML 对应屏（`home.png` / `home-zero.png`）：4,280 示例读数与发光进度轨；零步态使用**描边胶囊**「开始走路 · 先走 20 步」；旅程行较扁平且无大卡片；底部 Tab 为细线图标 + 12px 标签。
- **【事实】** 源码：`fragment_home.xml` 只删 `todayTicks`、调 ProgressBar 8dp/margin16、旅程卡换 `ds_bg_band`/padding14dp/art `centerCrop`；`txtTotalSteps` 用 `Ds.Text.Display`（76sp serif）；`btnTryWalkCta` 用 `Ds.Cta`；根 `LinearLayout` 仍含旧 24dp 状态栏占位与旧 Night Atlas 结构注释。
- **【根因判断｜置信度：中】** 该屏网页感来自三重叠加：① 编辑式超大衬线数字 + 全宽胶囊 CTA 的营销页/网页视觉语言；② 原生采用平直边框/无发光/单色形状，与 HTML 的细节层次不同；③ 旧布局的垂直堆叠与全宽胶囊被保留而非按 Android 任务结构重排。贡献比例无法仅凭本屏确定。
- **【未验证】** 底栏/insets 是否真实重叠、按钮按压态/ripple/haptic、滚动惯性与 2.0 字体下可达性——`NOT VERIFIED`（`home-final-2.0.png` 只显示首屏变满，不能仅凭首屏截断断言永久遮挡，报告称可滚动）。
- **【建议】** 按意图验收：首页任务顺序须先证明「读数→目标进度→下一步动作→次要指标/承接」在去装饰灰块结构中仍成立；详情卡是否必要、CTA 是否应是全宽实心胶囊须由组件契约与任务层级决定，不能由“和 HTML 像”决定。

### 4.2 统计

- **【事实】** 最终原生 `stats-final-1.0.png` 顺序：大标题「统计」→ **指标 tabs（步数/卡路里/距离/时间）** → 今日概览三列（0 / 0 kcal / 00:00）→ 周期 tabs（日/周/月，日下绿线）→ 空态大圆角卡（左右箭头日期、0 步、目标文案、居中薄荷绿实底胶囊「去走 20 步看看」）→ 底部 Tab。
- **【事实】** HTML `stats.png` 顺序：周期 tabs → 指标 tabs → 本周总步数/日均 + 折线图 → 今日概览三列 → 底部 Tab（示例数据非零）。
- **【事实】** `fragment_stats.xml` 零改动，仍带「Night Atlas 2.0」与「赤陶」注释；`verification-report.md` P02 却写「周期→指标→趋势→概览单列阅读…1.0/2.0 达成」；最终空态卡采用全宽/居中胶囊 CTA，布局仍为旧结构 + 全局 token。
- **【根因判断｜置信度：高】** 这是“设计目标声明与实际交付不一致”的直接证据（不依赖审美判断）：P02 的结构顺序目标没有被实现，却在报告中记为达成。网页感还来自组件形态（居中大胶囊、圆角大空态卡、1px 细线）与旧布局结构。
- **【未验证】** 有数据时的折线图视觉、月/周切换、图表交互、同状态 HTML vs native 对比（HTML 有数据、原生为 0/空态）——`NOT VERIFIED`；不能把缺折线图直接判为实现缺失（可能只是零数据）。
- **【建议】** 4.1 验收标准必须包含「同状态、同周期/指标/数据条件」对照；P02 这类结构偏差要么修复，要么在契约中明确状态例外并由设计验收批准，不能继续写“原设计顺序已达成”。

### 4.3 环球

- **【事实】** 最终原生 `journey-final-1.0.png`：「环球」+「已发现 0/20」→ 大衬线「环球旅程」+「走过 0 个大洲」→ 大圆角封面卡（第 1 站 + 静夜地平线）→ 大衬线「巴黎」+ 绿点「正在探索」→ 法国·欧洲/经纬度 → 巨大「0」→ 平直进度轨 → 全宽薄荷绿实底胶囊「查看地标档案」→ 底部说明（部分被底栏截/遮）。
- **【事实】** HTML `journey.png`（示例东京、4/20）：顶部世界图鉴计数 + 大标题「旅程」+ 满宽渐变地平线封面 + 大标题东京 + 进度 25% + 可用步数/本站还差两列 + 全宽实底胶囊「继续走进东京」+ 底部 Tab。
- **【事实】** `frag_journey_home.xml` 仅 17+/18-：封面块加 margin/圆角、centerCrop、`No.003→第 3 站`、gift/preview art 样式；`fragment_home.xml` 旅程卡也仅换背景/尺寸；`StillHorizonDrawable.kt` 为新绘制的静夜地平线（替换旧椭圆/占位图）。
- **【事实】** HTML 与原生都有大标题、实底全宽胶囊主按钮、深色封面、1px 分隔；原生又把封面放进独立圆角卡并保留大圆角进度卡（次级 city detail 也如此）。
- **【根因判断｜置信度：中】** 环球屏的网页感更多来自**视觉语言**（超大衬线、全宽胶囊、封面卡、平直细进度）与**缺少原生信息层级反馈**，而不是单纯“与 HTML 不一致”；但同时原生与 HTML 在封面形态/按钮文案/信息分组上确有漂移，说明交接的目标也不稳定。
- **【未验证】** 解锁/暂停/启程礼/滚动后状态、底部文字是否永久遮挡、按钮触感/动效——`NOT VERIFIED`（旧候选 `journey-scrolled-1.0.png` 不用于最终判断）。
- **【建议】** 用业务规则/任务契约验收（进度/可走状态/按钮语义/真实广告解锁边界），而不是要求像素相同；原生卡片化与封面裁切若服务于平台可触控/可读性，可作为批准偏差，但必须在契约中记录。

### 4.4 我的

- **【事实】** 最终原生 `mine-final-1.0.png`：累计三列（总步数 0 / 总距离 0.0 / 总卡路里 0.0）→ 大圆角「已获奖章」卡（巨大灰色 0/33、下一枚 500 步、chevron）→ 设置分组行（每日步数目标 8,000 步 / 提醒 未开启 / 桌面小组件 未添加）→「数据与权限」→ 底部 Tab。
- **【事实】** HTML `mine.png`（示例数据）：累计 128,420 / 89.9 km / 5,420；奖章为紧凑一行 `2/33 查看→`；分组设置行；底部 Tab。
- **【事实】** `fragment_profile.xml` 0 行改动，仍带「世界探索 / Field Atlas（2026-11-18）」注释；仅 `ds_bg_medal_spine_muted.xml` 圆角化等 token/drawable 层变化使奖章卡外观变化。
- **【根因判断｜置信度：中】** 网页感来源包括大圆角灰色巨数奖章卡（像网页大卡片）与原型视觉 token 继承，但该页 HTML/native 数据状态完全不同；从首屏未显示 Health Connect 不能推断功能被删（采纳 REVIEW C9）。
- **【未验证】** 真实有数据/奖章状态、行点击/开关/跳转反馈、2.0 三指标堆叠实际渲染——`NOT VERIFIED`（报告有截图称 PASS，但本轮未逐张目视核对全部）。
- **【建议】** 验收“我的”应关注分组/行密度、奖章是否值得独立大表面、设置项可达与 48dp、状态反馈，而不是奖章卡是否与 HTML 完全一致。

### 4.5 弹层与底部操作区域

- **【事实】** 最终原生隐私 `privacy-final-1.0.png`：整页 → 居中大圆角卡片（左右 14dp 外 margin）；顶部绿点 + 小字「隐私与数据使用」；大衬线标题；短正文；圆角 cue；了解详情 chevron；协议文本；全宽薄荷绿实底胶囊「同意并开始计步」；全宽描边胶囊「不同意，先退出」。源码 `dialog_privacy_agreement.xml` 根为 `FrameLayout padding 14dp`，卡片 `wrap_content` 居中、圆角 24dp、`ScrollView` maxHeight 限制；保留所有旧 ID 与 `SplashActivity` 测量/显隐逻辑。
- **【事实】** HTML `privacy.png`：整页品牌帧 + 标题 + 内部滚动披露框 + 「了解详情」+ 协议链接 + 全宽实底胶囊同意 + 下划线拒绝。原生首屏未显示长文披露框与协议链接（可能在详情内；`txtPrivacyLinks` ID 存在，源码保留）——截图中两者信息架构明显不同。
- **【事实】** HTML 目标/城市弹层（`goal.png`/`city.png`）：底部圆角弹层、圆形 −/+ 步进器、快捷目标胶囊、全宽实底胶囊保存/回到旅程。最终候选原生 **没有** goal/withdraw/gift/privacy-reject 弹层截图；这些只有旧候选 `215b817f...` 的 `goal-dialog-1.0.png` 等，按任务要求不得混入最终对比；源码 `bottom_sheet_setting.xml` 仍是旧结构（88 行改动，44+/44-），报告只验证“打开/取消/关闭表面正常”，未验证保存/撤回/领取。
- **【根因判断｜置信度：中】** 隐私从整页改为居中卡片**不自动等于错误**：这可能是合理的 Android 平台适配（避免整页 Web 式卡片长文、集中首用决策）。判断标准应是披露层级、详情/链接可达、同意/拒绝顺序与可达性、返回行为、大字体下操作不丢失；缺少这些契约与证据时，才构成缺陷。其余弹层的最终形态缺少最终候选证据，无法判断是否“网页感/原生感”，`NOT VERIFIED`。
- **【建议】** 覆盖 4.1 验收：弹层/底部操作区须有契约（任务连续性、关闭/返回优先、遮罩、是否可拖拽/吸附、滚动容器、取消不提交、焦点恢复、大字体可达）与最终候选证据；旧候选截图不能补足。

### 4.6 跨页“网页感”可观察特征汇总

- **【事实】** 最终四 Tab 共同特征：超大衬线标题/数字（76sp display 等）、多个全宽 26dp 圆角胶囊按钮（18 layout/29 处引用按钮样式）、大圆角深色卡片（16/24dp）+ 1px 发丝线、极少/无 shadows/elevation、页面以“块堆叠”组织；HTML 也有类似排版/胶囊/发丝线。自建底部导航（非 Material BottomNavigationView）、AppCompat 按钮背景 selector（非显式 Material ripple/state layer）进一步拉开与 Material/Android 常见触控语法的距离。
- **【根因判断｜置信度：中】** 这些是可观察的“网页感线索”，但不是“所有胶囊/衬线都错”的证据（独立 REVIEW F4 提醒）：平台 App 也可合理使用圆形按钮、低阴影表面与品牌视觉。真正的判断必须以语义和任务结构为准：卡片是否承载独立对象、主操作是否是当前唯一主行动、相同表面是否重复、层级是否靠装饰维持、触控/状态/反馈是否按平台可感知。**不能把“禁止胶囊/禁止大字”机械写进 4.1。**
- **【未验证】** 真实按压态/ripple/触感/动画转场/滚动/大字体滚动可达：因无录屏/无交互测量，一律 `NOT VERIFIED`。

---

## 5. 设计 vs 工程职责边界

### 5.1 应有的职责边界

- **【事实】** `SKILL.md` 角色定义：用户决定产品方向/目标/优先级/重大取舍/授权/最终业务接受；DesignWise/ZCode 负责设计判断与实施；`references/design-handoff.md` §3.4 写明交付包给规格与基准，**具体技术栈由实现端决定**；`references/android-implementation.md` 也写“系统控件能正确表达时优先系统控件”“不是每个页面都要自绘”。DesignWise 不是 Android 工程框架，也不生成/强制具体 View/Compose 实现。
- **【建议｜职责划分】**
  - **DesignWise 负责**：设计目标与视觉语言方向；原生平台设计原则与组件语义映射；关键页面/状态的意图契约（任务结构、导航、状态、反馈、动效意图、触感策略、允许偏差与禁止替代）；设计验收规则与设备端设计裁决方法；不替代 Android 技术实现。
  - **ZCode 负责**：Android 技术方案与组件实现选择（View XML/自定义 View/其他获授权方案）；真实状态、适配、性能、构建与测试；提供真实证据与偏差上报；不能把未裁决的设计偏差写成等价达成，不能将“构建成功/测试通过/布局 PASS”代替设计达成。
  - **共同裁决**：HTML 与原生不一致处是否属于合理平台适配；设计契约中的状态例外/批准偏差；设计验收与工程验收分开结论。DesignWise 不应接管 Android 实现；ZCode 也不能单方面改写设计目标。

### 5.2 本案双方的失守点

- **【事实】** DesignWise 侧（制度/流程，由 4.0 工作流与本案执行体现）：
  - HTML 定稿/评审先于原生任务与行为定义；
  - 已有原生指导未转化为硬契约/证据门；SG3 允许用“可实现”推断“原生可落地性通过”；
  - SG4 契约 1 被旧视觉退役清单替换时没有校验失败；四类契约只查存在、motion baseline 缺失仅 warning；
  - 验收把 `device.pass` 当设计/原生质量通过，未区分布局覆盖、设计一致性、行为体验；
  - 没有要求非实现者/独立的设计裁决，执行者自评即可填写设计评审。
- **【事实】** ZCode 侧（本案工程执行）：
  - 核心页面沿用旧 Night Atlas 2.0 结构：stats/profile 0 行改动，home/journey 仅小改，30 个 layout 中 27 个 ≤50 行；
  - 以全局 token/圆角/衬线/颜色切换作为主要“实现”，按钮/卡片为 AppCompat + shape drawable、自建底栏，未提供显式 motion/haptic 实现痕迹（是否存在系统默认行为需实测）；
  - P02 报告称“周期→指标→趋势→概览…1.0/2.0 达成”，与截图及未改 layout 冲突；把布局覆盖/静态截图/可达当成设计达成；
  - 未提供动效/触控/触感证据，未把结构偏差作为缺陷或批准偏差显式上报；
  - **应区分**：ZCode 如实保留整体 PARTIAL、未测项与首次 PARTIAL CONSULT，未伪造测试/证据；问题主要集中在**设计一致性/交接执行/验收语义**，不是隐瞒失败。
- **【根因判断｜置信度：高】** 这属于**共同失守但职责不同**：DesignWise 4.0 的结构偏置和门禁缺口让“HTML 主导 + 原生翻译”成为可接受路径；ZCode 在执行中选择了最小成本 token 重刷并过度复用旧结构，使网页感进一步固化，且验收报告没有如实反映结构偏差。只归罪任一方都会导致 4.1 方案错误：仅改流程不解决工程实现偏差；仅要求 ZCode 重写不解决方向/契约/验收不可验证的问题。
- **【建议】** 4.1 必须同时做两件事：DesignWise 侧补齐原生契约与设备裁决门；ZCode 侧在获得授权后按契约实现并对偏差负责，但不把 Material 组件数量/XML 改动行数/特定动画 API 作为质量阈值（采纳 REVIEW 建议）。

---

## 6. 根因与证据（分层裁决）

### 6.1 分层根因表

| 层次 | 根因判断 | 事实/证据 | 置信度 | 反例/限制 | 未确认项 |
|---|---|---|---|---|---|
| ① 设计语言层 | STILL 的 HTML 视觉语言偏编辑式/落地页：超大衬线、全宽胶囊、发丝线、暗色平面卡、少 elevation；这会天然接近网页审美，但**不是**“衬线/胶囊必然不原生” | HTML CSS `.step-num` 78px serif、`.primary-btn` radius999、`.glow-track` 6px glow、1px 分隔；原生 `ds_text_display 76sp` serif、26dp pill、16/24dp cards、no shadows；图1–5可见共性 | **中**（视觉语言风险成立，是否为主因未证实） | 平台 App 可以合理用大标题/胶囊/暗色表面；隐私卡片等偏差可能是合理平台适配；用户对“网页感”的感知强度未测量 | 视觉语言对网页感的相对贡献；需控制变量对照（同内容/同原生结构，只变视觉语言） |
| ② 交接治理层 | SG4 契约未把原生组件/状态/动效/触感物化为可执行规格；流程偏 HTML 中心，原生成为下游翻译 | `handoff/README` 契约 1 实际为旧视觉退役；states 仅 5 条短句；无 motion tokens/haptic/state 矩阵；`baselines/motion` 不存在；`check-deliverables.py` 仅 warning；prototype 240ms vs handoff 系统默认动效漂移；SG3 自评“原生可落地性通过”是推断 | **高** | 制度文本本身有详细原生指导与“HTML 不是产品”声明，故“完全无原生思想/只许像素复刻”的强说法不成立 | 没有证据表明所有任务都会出现同样交接失效（本案为实际样本） |
| ③ 原生实现层 | 以旧 Night Atlas 2.0 布局 + 全局 token 换肤为主，核心结构未按选定方向重建；与 HTML 又有局部漂移；缺少显式动效/触感实现 | 75 文件 879+/987-；30 layout 中 27 个 ≤50 行；stats/profile 0 行；home 11+/20-；旧注释/ID 大量保留；26dp AppCompat shape selector；MaterialButton/CardView/ShapeableImageView 0；自建底栏；haptic/animation grep 0；P02 声明与截图不符 | **高**（作为已发生事实；“对主观网页感是主因”仅中） | 复用旧代码本身不是问题；如果旧结构满足当前设计意图且证据充分应允许；隐私卡片等形态差异可能是合理适配；截图状态不同限制比较 | 各层相对贡献；触控/动效/滚动物理的实际体验；旧布局在改动前是否已网页化未追溯审计 |
| ④ 验收/证据层 | 把布局覆盖、静态截图、点击可达当成设计一致性/原生体验；缺少动效/触感/同状态对照的硬门槛 | `verification-report.md` P02 1.0 达成 vs 截图顺序不一致；动效未录屏所有相关项 NOT TESTED；`coverage device.pass` 仅布局；check-deliverables 缺失 motion 仅 warning；runtime JSON 仅简单 click/reach | **高** | 报告整体仍为 PARTIAL、诚实保留大量未测项；不是全量误判 PASS | 若补齐证据，设计达成是否可部分成立需按新标准逐项裁定 |
| ⑤ 原生反馈/动效感知层 | 无法确定是否存在真实“点击无反馈/转场生硬/无触感”的体验缺陷；只能说代码未找到显式实现痕迹且无验证证据 | 显式 haptic/动画代码 0 匹配；部分 `selectableItemBackground` 存在；未录屏；无动效基线；无真实交互记录 | **未确认 / NOT VERIFIED** | 系统默认 ripple/转场可能存在；没有真机观察不能判“没有反馈” | 实际按压/涟漪/触感/转场/滚动/返回行为与用户感知 |

### 6.2 对 H1–H5 假设的裁决（整合独立 REVIEW）

- **H1（HTML 为中心、原生为翻译）**：**部分成立（高置信度）**。DesignWise 4.0 的设计决策与证据生产结构以 HTML 为中心（SG1 三方向 HTML→SG2/SG3 浏览器截图→SG4 HTML baselines→SG5 才进入原生→SG6 以 HTML 为理想态）；但 `SKILL.md:34/118/183`、`design-handoff.md` §3.4、`native-platform.md` 等明确要求平台适配与结构重写，**绝对化的“制度只许像素复刻/原生只是技术翻译”不成立**。更准确的表述：**HTML 决定设计对象，原生承担下游实现与等价证明；原生任务/行为没有在设计前端拥有同等决策地位**。
- **H2（执行层旧结构 + token 换肤是主因）**：**执行偏差证据强；作为“主因”仅中置信度**。证据：stats/profile 零改动、27/30 layout ≤50 行、旧注释/旧 ID 保留、26dp AppKit drawable 按钮、无显式 motion/haptic 痕迹、P02 描述与截图矛盾；但缺少同状态/受控对照，不能排除视觉语言层同样重要，也不能断言这些改动是唯一/主要造成网页感的原因。
- **H3（HTML 视觉语言本身是主因）**：**有风险但未证实（中）**。HTML 与原生共有超大衬线/全宽胶囊/发丝线/暗色平面卡等特征；原生又把大圆角、大卡片与胶囊放大到更多控件；但“网页感”是主观感知，且平台设计可合理使用类似形式。需要控制变量反例（见 6.3）才能定论。
- **H4（现有原生文档足够，缺的是可物化契约/门禁/真机评审）**：**得到较强支持（高）**。A2 中参考文档与 A3 中 `check-deliverables.py`/`check-android-layout.py`/SG3 自评的缺口形成直接对照；不是要重写全部参考文档，而是要把已有规则变成可检查的交付契约与设备端裁决。
- **H5（4.1 只做最小增量，不建 Android 框架/组件库）**：**采纳并修正（高）**。最小组合不是 8 个平行模块，而是三层：**原生优先决策（SG0–SG3）＋可追踪原生契约（强化既有 SG4 handoff/四类契约）＋真机设计裁决与纠偏（SG6 设备端评审 + polish-loop）**。SG4 只要求可交付、可验证的设计契约，不要求设计阶段自行实现/生成 APK；真实候选验证属于获授权的 SG5–SG6，避免循环依赖。

### 6.3 可推翻/区分根因的反例与验证方向（尚未执行）

- **反例 A（削弱“视觉语言主因论”）**：保持 STILL 的颜色、衬线数字、品牌视觉不变，只改变信息层级、容器/组件与平台交互（结构与行为）；若同状态、同任务真机盲评明显改善 → H3 主因论被削弱，问题更偏执行/交接；若视觉仍“网页感” → 支持视觉语言本身问题。**所需证据**：同数据、同字体档、同任务的真机截图/录屏对照；本轮未执行，`NOT VERIFIED`。
- **反例 B（削弱“必须重写 HTML 流程”）**：保留现有 HTML 探索与 SG0–SG6，严格兑现已有四类契约、纠正 P02 等偏差并补齐原生验证；若达到产品验收 → 说明本案主要是执行与门禁失效，不需要全面替换 HTML 工作流；若仍失败 → 说明流程顺序/决策结构确实不足。**所需证据**：未来受授权对照任务；非本轮工作。
- **反例 C（削弱“native-first 单靠改顺序就够”）**：先定义任务结构与平台行为，再产出 HTML；若同等资源下仍产生同样网页感 → 仅调整流程顺序不足以解决，需要契约/组件映射/真机评审等配套。**所需证据**：实施后对照任务；本轮仅提出假设。
- **【建议】** 这些反例属于后续研究/验证，不是本轮实现任务；4.1 方案可在不依赖其结论的情况下先落地“不增加设计负担的可验证契约与设备裁决”，避免把未证实的主因当作唯一改革依据。

---

## 7. Copilot 独立 REVIEW 结果

### 7.1 调用事实与身份核验

- **【事实】** 2026-12-15 执行了本轮唯一一次真实独立 REVIEW，工具：Copilot v11.13.0 `scripts/copilot_sol.py review`。不是 CONSULT；未使用旧的 CONSULT 记录冒充 REVIEW。
- **【事实】** 请求参数与绑定：
  - 候选文件：本地 Git 忽略的 Copilot REVIEW 候选记录（未纳入版本库）；`candidate_sha256=ad561102e03c7dfce521a64706734686d61cf75f95ea3bcc5e0bb90798509117`；绑定 DesignWise `HEAD=3917c5513ca9c0ba4d9c8d7e8be32b34f7445562`、`master`、工作树 clean（候选采集时），最终 APK SHA-256、pedometer 19 个关键证据/源码文件；
  - 材料：本地 Git 忽略的 Copilot REVIEW 材料记录（未纳入版本库），`materials_sha256=ad2e38facf12713902b01ac0b8d3dfc5d873adbedc0fc3ec3d700e0a1b4ad284`；
  - 条件：本地 Git 忽略的 Copilot REVIEW 条件记录（未纳入版本库；10 条任务专用完成条件 C1–C10）；
  - 预检：`preflight` 输出 `ready=True model=gpt-6.3-astra criteria=10 contract=custom`、`candidate equal=True dirty=False changed=0`；
  - 模型：显式主模型 `gpt-6.3-astra`；`--visual`，6 张带 `--image-note` 的真实像素复合图（均来自原始最终候选/HTML 真实截图）。
- **【事实】** 返回核验（本地 Git 忽略的 Copilot REVIEW 原始记录，JSON / Markdown 各一份，未纳入版本库）：
  - `mode=REVIEW`；`requested_model=gpt-6.3-astra`；`actual_model=gpt-6.3-astra`；`fallback_used=False`；`identity_valid=True`；`ruling_valid=True`；`valid=True`（`verify --record ... --candidate ... --materials ...` 输出 `problems: []`，exit 0）；
  - `reasoning_effort=high`；`reasoning_mode=standard`；`reasoning_evidence=request+echo`；`upstream_echo_matched=True`（工具注明：参数回显只说明服务端接受，不构成上游实际算力的独立验证）；`zero_tool=True`；`attempts=1`；耗时 `231542ms`；完成时间 `2026-12-15T20:54:44+08:00`；
  - `request_key=fe0d3a17b5239287e2d917520bdaef931ba6874f15a23e40e9faf7b44104cf38`；`response_id=resp_0d4fcd8de3b257d5016b2137aed8a487d0939c0a93db16a728`；`reply_sha256=f70be32ac3ca62ecf604b139d4d727879b172f21a232baec56f1dd0fe9b7e656`；原始回复全文保存在记录 `reply_text` 与 `.md`「原始回复」；
  - `visual_review`：`required=True`、`image_count=6`、`satisfied=True`、`labels_complete=True`；`visual_understanding.understanding_verified=False`（工具恒为 false；需对照原图核对，本报告已对照复核其中关键可见特征）。
- **【事实】** 6 张图片发送顺序与记录中 `visual_review.images[]`（以记录 sha256 顺序为准）：
  1. `cmp-home.png` sha256 `9cacbcd8aed46ea299e1f112f1663c5f0c07d5bf2f5aa959bf08cfe5a0a39c3e`（HTML `home.png` + 最终 APK `home-final-1.0.png`）
  2. `cmp-stats.png` sha256 `812571d6d2ef174eb530428e8108f1483d5fafa74c9065cb5fa59e304505a1aa`（HTML `stats.png` + 最终 APK `stats-final-1.0.png`）
  3. `cmp-journey.png` sha256 `4188fe63df922c8eac2b3763dc8e2ce1f0b742e09efbced4b8811cd44bb1bbb5`（HTML `journey.png` + 最终 APK `journey-final-1.0.png`）
  4. `cmp-mine.png` sha256 `dd365cbdb9249820d5be3dc906c6bf390f670a011bb941d43b42057aa804109a`（HTML `mine.png` + 最终 APK `mine-final-1.0.png`）
  5. `cmp-privacy.png` sha256 `8dd786675c57a43d561aeff47840ffe8007e2099a7d69530bad22418520c1220`（HTML `privacy.png` + 最终 APK `privacy-final-1.0.png`）
  6. `cmp-home-2.0.png` sha256 `1af4caef57452867b341ec4adfe9d795b709dce77f047f484554791e5dc75b0e`（最终 APK `home-final-1.0.png` + `home-final-2.0.png`）
  - 原始截图路径与 SHA-256 见本报告 §2.4；复合图只是等比并排 + 标签，未改造单边画面内容。
- **【事实】** 裁定：`verdict=partial`（`ruling_valid=true`）。汇总原文：证据支持 DesignWise 4.0 存在 HTML 主导的设计决策结构，也支持 STILL 原生实现存在结构继承与交接偏差；但候选材料主要是证据包和待挑战假设，尚未形成满足全部强制条件的独立归因、反证分析、八项能力取舍、最小重构决策及可执行的产品验收标准。Reviewer 明确建议**仅补全研究结论，不修改产品或 DesignWise 源码**。
- **【事实】** 条件结果（记录中 `criteria`）：
  - `met`：C2、C4、C9、C10；
  - `not_met`：C1、C3、C5、C6、C7、C8——原因是评审收到的材料尚未写出最终研究结论，而不是这些条件在最终报告中无法满足；Reviewer 在依据栏中给出了自己的独立判断与建议，本报告在 §1–§12 逐项补齐。
- **【建议｜状态解释】** `REVIEW partial` 是“提交时材料包”的独立评审范围状态，不自动改变本复盘交付状态，也不要求本轮修复 APK/实现 4.1；本报告保留原裁定，不伪改为 PASS。按用户“执行一次真实独立 REVIEW”要求与不自动重触发规则，未发起第二次 REVIEW。

### 7.2 REVIEW findings 与建议的 ZCode 处置

| 来源 | REVIEW 意见摘要 | ZCode 处置 | 理由与落点 |
|---|---|---|---|
| F1 major | H1–H5 仍为假设，未完成三层根因裁决/反证/责任归属 | **ADOPTED** | 本报告 §6 给出分层根因表、H1–H5 裁决、反例与未确认项；§5 给出双方失守点与共同裁决边界 |
| F2 major | 八项能力未逐项取舍，4.1 最小重构仍是方向性假设 | **ADOPTED** | §9 逐项给决策/承载/优先级；§10 给最小重构包与不做范围；明确 SG4 只做设计契约、不要求 APK，不建 Android 框架/组件库/Compose 生成器 |
| F3 major | 缺可阻止错误达成结论的产品质量验收规则与案例 | **ADOPTED** | §11 给可验证验收矩阵与 P02/隐私卡片/底部弹层三个实例；区分布局覆盖、设计达成与体验证据 |
| F4 minor | `native-composition` 反网页清单不应变单一外形禁令；改用语义检查，允许品牌例外 | **ADOPTED** | §9/§10 将“卡片是否独立对象、主操作是否一致、表面是否重复、层级是否靠装饰”作为语义规则；不新增胶囊/圆角/阴影数量阈值；§4.6 也明确此边界 |
| F5 info | HTML/native 视觉样态数据状态不一致，样本有选择偏差 | **ADOPTED** | §2/§3/§4/§6/§11 标注同状态不可比；验收要求同候选、同状态配对证据；不把状态差异当作质量差距 |
| 核心原则建议 | 把 Android 原生任务与行为契约作为设计目标，HTML 作为探索/表达/沟通媒介，最终设备结果为交付裁决对象；不把 Material 组件库变成新唯一真理 | **ADOPTED** | 作为 §10.1 的 4.1 总原则；§9 明确“复用而非强制引入”Material 组件库 |
| SG0–SG1 建议 | 方向探索前确定导航/返回/滚动/状态/主动作；三方向共享平台行为约束、视觉保持差异；保留方向数量与豁免 | **ADOPTED（细化）** | §10 P0-1；不改三方向门/合法豁免；新增的是已有 brief/方向记录中的原生行为契约字段，不新增门 |
| SG2–SG3 建议 | 先审查去装饰后的任务层级，再审查品牌表达 | **ADOPTED（分层执行）** | §10 P1-6；复用 SG3 十问/六维，新增明确“去色结构检查”与“可实现性≠已验证”规则 |
| SG4 建议 | 在现有 handoff 用稳定 ID 记录意图、平台组件/行为、允许差异/禁止替代、动效/触感策略、适配边界、预期证据 | **ADOPTED** | §10 P0-2；在现有七件套/四类契约上结构化，不新增第二套交付包 |
| SG5 建议 | ZCode 选 View XML/自定义控件等；MaterialButton 数量、XML 行数、动画 API 不作为质量阈值；复用旧布局需证明满足当前意图 | **ADOPTED** | §9/§10/§11；验收看意图与证据，不看实现风格/行数；旧结构复用不自动判错，需证明且记录 |
| SG6 建议 | 非实现者对最终候选按任务脚本做设计评审；布局/设计一致性/交互体验分开；关键任务无未批准结构/行为偏差 | **ADOPTED（调整执行方式）** | §10 P0-3/§11；若无法取得独立评审，相关设计一致性/体验结论标 NOT VERIFIED，不以执行者自评替代；不强制每任务调用外部模型/新增付费授权 |
| P02 验收示例 | 同周期/指标/数据条件核对；空态改序须有状态例外/裁决，否则不能标原设计顺序达成 | **ADOPTED** | §11 案例 1；基于实际截图与 diff，P02 现记录不能作为设计一致性 PASS |
| 隐私验收示例 | 整页改居中卡片不自动错；检查披露/详情/链接/同意拒绝/返回/大字体可达；通过且有据可作平台适配 | **ADOPTED** | §4.5、§11 案例 2；不把隐私卡片本身当网页感缺陷 |
| 底部弹层验收示例 | 可拖拽/吸附/独立滚动/遮罩/返回优先/取消不提交/焦点恢复；若改为 Activity/Dialog 需确认连续性并记录；旧候选不核销最终 | **ADOPTED** | §10/§11 案例 3；最终候选缺乏这些弹层画面时标 NOT VERIFIED |
| 适配/动效/触感验收建议 | 字体档 1.0–2.0、48dp、可滚动到末项；动效按意图，系统默认也可合格但需实际动态证据；触感按需定义、记录实际观察/调用；静态截图/CSS/grep 不足 | **ADOPTED** | §11 A4–A6；不要求所有点击震动，不要求处处自定义动画；证据缺失/不适用须记录 |
| 检查器建议 | `check-deliverables.py` 只机械校验契约字段/状态引用/候选绑定/证据类型/结论一致性；适用必需动效证据缺失应阻止 PASS；合法不适用需理由；不自动裁决审美 | **ADOPTED** | §10 P0-4；明确不写审美/像素评分器；缺失 motion 从 warning 升为对应验收项 error 或需批准豁免 |
| 覆盖账本建议 | 保留历史/旧候选记录，区分证据用途；旧构建不满足当前候选验收 | **ADOPTED** | §10 P0-4/§11 A8；兼容既有 `coverage.json` 历史，新增/澄清证据用途与 build 绑定 |
| 受控实验建议 | 若另获授权，可用同数据/字体/任务对照实验区分 H2/H3；非当前研究必需 | **ADOPTED（P2 可选）** | §10.4/§12；列为需未来单独授权的验证，不纳入本轮实施 |
| 对 REVIEW partial 的解读 | 是否把 REVIEW `partial` 视为复盘任务未完成 | **REJECTED（仅拒绝此解读）** | `partial` 是提交材料包时的独立评审范围状态；它明确的 MUST_FIX 是“补全研究结论，不改代码”，本报告即完成该交付；原记录不改写、状态不冒充 PASS |

---

## 8. 现有能力中应保留的部分

- **【事实】** 以下能力已存在且有明确价值，**建议保留，不重做第二套平行流程**：
  1. **SG0 产品事实与状态地图**：真实业务规则/数据来源/状态 ID 的唯一来源；4.1 应把原生行为契约挂接到同一份事实与状态上。
  2. **三方向门（SG1）**：六候选→三方向→三份完整 HTML 初稿+真实截图→每方向一轮打磨→用户选择/合法豁免；这是产品方向决策权与视觉探索的核心，不因 native-first 而取消；4.1 只要求三方向共享原生行为/任务约束，保持视觉差异与用户选择。
  3. **真实证据/不得伪造规则**：截图必须真实像素、体验必须有证据、`NOT TESTED/NOT VERIFIED` 不改成 PASS；本轮报告继续遵守。
  4. **HTML 作为探索、表达与沟通媒介**：不把 HTML 原型塞进 App；保留浏览器渲染/截图/`check-ui` 作为观察与沟通手段，但不再让它单独承担“设计真理”。
  5. **既有原生参考与方法论资产**：`native-platform.md`、`native-composition.md`、`visual-depth.md`、`motion-design.md`、`design-handoff.md`、`android-implementation.md`、`critique-guide.md`、`polish-loop.md`、`verification.md`、`app-visual-workflow.md` 等；4.1 是收紧/可操作化，不是推倒重写。
  6. **handoff 七件套与四类契约的结构**：作为唯一交接基线保留；4.1 强化其内容/可追踪性/验收绑定，不创建第二套 handoff。
  7. **`coverage.json` + defect ledger + 候选 build 绑定**：历史记录只增不改；保留缺陷账本、accepted-risk 与候选绑定；4.1 增加证据用途/类型区分，不破坏历史版本。
  8. **工程/设计双验收与三态**：保留分离原则；4.1 将“布局覆盖 PASS / 设计一致性 PASS / 交互体验 PASS”分开记录与判定，避免互推。
  9. **可访问性与适配基线**：48dp 触控、对比度、字体档 1.0/1.25/1.3/1.6/2.0、滚动可达、系统栏/insets；这些已有规则继续作为硬门。
  10. **Copilot 治理/GPT 认知分离、真实 REVIEW/CONSULT 记录**：保留独立证据与身份核验；不把设计裁决变为未授权的外部调用义务。
- **【建议】** 4.1 的“保留”应明确写入文档与测试，防止实现时误删三方向门/双验收/真实证据规则来换取流程速度；用户已要求“不削弱既有质量约束”。

---

## 9. 需要修改、合并或删除的能力

### 9.1 八个目标能力逐项决策（采纳独立 REVIEW 的逐项判断并细化）

| 能力 | 决策 | 现有承载 | 最小必要动作/边界 | 优先级 | 理由 |
|---|---|---|---|---|---|
| **1. Native-first Design** | **必要新增：规则级修改（非新模块/新流程）** | SG0–SG1 现有 brief/方向记录/SKILL 阶段说明 | 在方向探索前先写清关键任务结构、导航/返回、滚动容器、主要状态、唯一主操作、平台约束；三方向共享行为约束但视觉保持差异；保留三方向门/豁免/用户选择 | **P0** | 从源头纠正“HTML 定稿先于原生决策”；不需要重写流程或新增 Gate |
| **2. Material & Depth** | **复用现有能力；不新增独立模块** | `native-platform.md`、`native-composition.md`、`visual-depth.md` | 复用已有表面/层级/深度原则；把“反网页套路”改为语义检查（卡片是否承载独立对象、主操作一致性、表面重复、层级是否靠装饰），允许品牌例外；不强制 Material 控件/阴影数量 | **P1** | 现有指导已足够；独立模块会重复且导致机械审美（F4） |
| **3. Native Interaction Design** | **复用 + 合并进现有交互/动效契约** | `motion-design.md` + `handoff/states-interactions.md` + `app-visual-workflow.md` §5.4 + `verification.md` | 把已写明的状态矩阵、pressed/selected/disabled/loading、反馈、转场、动效意图、减少动态、触感策略变成可检查字段与验收项；不新增“互动设计”平行文档 | **P1** | 缺的是物化与验收，不是新方法论；合并减少分散漂移 |
| **4. Native Component Mapping** | **复用 + 强化既有组件等价表** | `design-handoff.md` §2.5 组件等价表、四类等价契约、SG5 替换 diff | 强制每项关键组件/行为有映射表：设计/意图元素→平台组件/行为→禁止廉价替代→允许偏差→理由；系统默认控件替换自绘必须显式确认等价；不要求特定控件数量 | **P0** | 本案四类契约被偷换为旧视觉退役清单，直接导致实现端自由翻译 |
| **5. Platform Adaptation** | **复用现有能力 + 证据绑定** | `native-platform.md`、`adaptation-a11y.md`、`verification.md` | 复用 1.0–2.0 字体档、48dp、insets、系统返回、键盘、深色等现有规则；要求关键操作可达、可滚动到末项、无底栏永久遮挡、记录设备/字体档/状态证据；CSS px 不替代真机 dp/sp 证据 | **P1** | 现有规则完整，问题是覆盖与证据未绑定；无需新模块 |
| **6. Native Design Handoff** | **复用七件套但改造内容（非第二套交付包）** | `handoff/` 七件套 + baselines + 四类契约 | 给关键设计意图稳定 ID，集中在既有 handoff 中记录页面/状态/业务来源/平台组件或行为/允许差异/禁止替代/动效/触感策略/适配边界/预期证据；避免同一要求分散多文档漂移；旧视觉退役清单不能冒充组件等价表 | **P0** | 本案交接存在且文件齐，但内容不支撑原生设计；改内容比造新包有效 |
| **7. Device-based Critique** | **必要新增：SG6 设计裁决规则（不是新截图工具/新采集器）** | SG6 `verification-report.md` + `coverage.json` + `device/runtime` + `polish-loop.md` | 在实际最终候选上按任务脚本做设计裁决；分开记录布局覆盖 / 设计一致性 / 交互体验；要求同状态/同候选证据，缺动态/触控证据不能 PASS；非实现者/独立评审或明确 NOT VERIFIED；不把 HTML 相似度当通过 | **P0** | 现有证据能证明“截图存在/能点”，不能证明“原生设计达成”；缺的是独立裁决规则，不是更多采集器 |
| **8. Native Polish Loop** | **不应新增独立模块；合并进既有 `polish-loop`** | `polish-loop.md` + SG3/SG6 打磨回环 | 将真机发现的原生缺陷按根因（设计/交接/实现/设备）回流，修复后最终候选复验；复用既有缺陷账本/accepted-risk 规则；不新建“Native Polish”平行流程 | **P1** | 4.0 已有打磨环与缺陷回流机制；新增模块会重复流程 |

- **【根因判断｜置信度：高】** 八个能力中需要真正“新增”的只有两个**规则/裁决环节**：① native-first 决策前置规则（改 SG0–SG2/SG3 检查，不新建 Gate）；② SG6 设备端设计裁决（新规则，不新工具）。其余六项均可在现有 file/文档/账本上复用、强化或合并。最小充分组合＝**原生优先决策 + 可追踪原生契约 + 真机设计裁决与纠偏**（与独立 REVIEW 建议一致）。

### 9.2 修改 / 合并 / 删除清单（4.1 实施时，不含本轮）

- **【建议｜修改】**
  - `SKILL.md` SG0–SG3：加入原生任务/行为约束前置与 SG3 去装饰结构检查；补充“HTML 是探索/表达/沟通媒介之一，原生任务与行为契约是设计目标，最终设备结果为交付裁决对象”的总原则；保留三方向门/合法豁免/用户选择/既有质量红线。
  - `references/design-handoff.md` + `app-visual-workflow.md`：把稳定 intent ID、组件映射表、状态/反馈/动效/触感策略、适配边界、证据要求写进现有七件套；明确旧视觉退役清单 ≠ 组件等价表；四类契约必须包含可验证内容。
  - `references/native-composition.md` / `native-platform.md`：将部分“反网页/形状”措辞收紧为语义判据与品牌例外（F4）；保留平台基线数据。
  - `references/verification.md` + `critique-guide.md` + `polish-loop.md`：把布局覆盖、设计一致性、交互体验分开；把“无录屏/无动态/无触感证据”的后果写清；明确同状态/同候选配对证据与旧候选不核销当前。
  - `scripts/check-deliverables.py`：对组件映射表/状态矩阵/动效与触感策略/证据类型/build 绑定做**机械结构校验**（只检查字段/引用/一致性/缺失，不评价审美/不扫描“是否像网页”）；缺失适用的必需 motion 证据阻止对应设计项 PASS（由 warning 调整），合法不适用必须写理由；保持历史 coverage schema 兼容。
  - 文档/验证配套：按项目 `AGENTS.md` 在同一次变更内同步 `references/app-visual-workflow.md`、`routing-table.md`、`workflow.md`、`scripts/test_skill_routing.py`、`scripts/test_prompts_contract.py`、`test-prompts.json`、`README*.md` 等受影响文件（实施时执行，不在本轮）。
- **【建议｜合并】**
  - 将 Native Interaction Design 的状态/反馈/动效/触感要求合并入 `states-interactions.md` 与 `design-handoff.md` 四类契约，不新增第二套交互规范；
  - 将 Native Polish Loop 合并入 `polish-loop.md` 的缺陷回流与复验；
  - 将 Platform Adaptation/Material & Depth 复用现有 `adaptation-a11y.md` / `native-platform.md` / `native-composition.md` / `visual-depth.md`；
  - 将检查器增强合并进既有 `check-deliverables.py`/测试，不造第二套校验器。
- **【建议｜删除/去依赖】**
  - 删除“SG3 以‘View XML + Material 可实现’推断原生可落地性通过”的判定路径（改为原生结构检查 + 未验证则标 NOT VERIFIED）；
  - 删除“四类等价契约存在/文件齐 = 契约完成”的隐性判定；删除“旧视觉退役清单替代组件映射表”的做法（STILL 历史文件不改写，4.1 模板/校验器不再允许）；
  - 删除将 `check-android-layout.py` advisory 当作设计质量/真机验收依据的用法（保留其静态事实价值）；
  - 删除“动效/触感/转场缺失只给 warning 也可过”的路径（对适用必须项升级为阻断项，合法 N/A 需记录理由）；
  - 不删除：三方向门、HTML 探索、coverage/defect ledger、双验收、既有平台/无障碍硬门、历史证据。
- **【建议｜明确不建设】**
  - 不把 DesignWise 变成 Android 组件库/工程脚手架/Compose 生成器；不要求必须用 MaterialButton/MaterialCardView 或特定动画 API；不规定 XML 行数/控件数量阈值；不新增第二个 handoff 包或平行 native-first 流程；不写自动审美评分器；不在 SG4 要求已构建 APK（避免设计交接与工程授权循环依赖）。

---

## 10. DesignWise 4.1 最小充分重构方案

### 10.1 总原则

- **【建议】** **Android 原生任务与行为契约是设计目标；HTML 是探索、表达与沟通媒介之一；最终设备上的设计结果是交付裁决对象。** 既不把 HTML 视觉当作唯一真理，也不把 Material 组件库/组件数量当作新的唯一真理（采纳独立 REVIEW 建议）。
- **【建议】** 4.1 是**对既有 SG0–SG6 的收紧与可验证化**，不是新流程：保留三方向门、用户选择、HTML 探索、真实证据、双验收、缺陷账本、可访问性硬门与既有 references；把“原生设计”从下游翻译提升为与视觉方向同等的决策与裁决对象。

### 10.2 P0（必须先做，决定 4.1 是否真正解决本案问题）

**P0-1 原生优先决策前置（改 SG0–SG1，不新建 Gate）**

- **【建议｜动作】** 在 SG0/SG1 的 brief/方向记录增加轻量“原生任务与行为契约”段：关键页面的任务结构、导航模型/返回栈、滚动容器与边界、关键状态（空/加载/错误/权限/离线/完成等）、每屏唯一主操作/主角、系统集成（insets/字体缩放/深色/触感策略）；三个方向共享这些平台行为约束，但视觉表达仍保持独立差异与用户选择权。
- **【建议｜边界】** 不改变三方向门数量、合法豁免、用户选择权；不要求设计阶段实现 APK；不强制指定 View/Compose 实现；不删现有质量红线。
- **【验收信号】** `SG0/SG1` 产物包含该契约且被 SG2/SG3 引用；方向 HTML 可以在同一平台行为契约下呈现不同视觉；无契约的方向评审不能进入实现（由检查器机械查字段）。

**P0-2 可追踪原生契约（改既有 `handoff/` 七件套，不造第二包）**

- **【建议｜动作】** 在 `handoff/` 中引入稳定 intent ID（如 `I-P01-01`）贯穿 brief/原型/coverage/verification；每项至少记录：页面/状态、业务来源、设计意图、平台组件或行为、允许差异、禁止廉价替代、动效意图/触感策略（含 reduced-motion/系统关闭）、适配边界（字体档/insets）、预期证据类型；组件映射表必须覆盖关键组件/行为，系统控件替换自绘须显式确认等价；旧视觉退役清单与等价表分开。
- **【建议｜边界】** 复用现有四类契约与七件套文件，不新增第二套 handoff；保持业务规则出处/命中层级/滚动可达既有内容；机械校验仅校验字段完整、引用有效、候选绑定与结论一致，不判断审美。
- **【验收信号】** 检查器对每个关键页面/组件能核对 intent ID→映射→证据→验收状态；缺少禁止替代/动效触感策略/适配边界时不能过对应门；现有 coverage 历史可兼容读取。

**P0-3 SG6 设备端设计裁决（新规则，不新工具/采集器）**

- **【建议｜动作】** 在 SG6 要求对**最终候选 APK**做设计裁决：以任务脚本执行关键页面/状态/交互；把“布局覆盖（截图存在/可读）”“设计一致性（意图/结构/组件映射/允许偏差）”“交互体验（状态反馈/动效/触感/滚动/返回）”分开出结论；关键任务无未批准结构/行为偏差；每条证据绑定最终候选、页面、状态、设备、字体档、动作；缺失适用证据/旧候选/不可比状态不得判 PASS；偏差必须由设计验收批准并记录理由或标 NOT VERIFIED。
- **【建议｜边界】** 评审者应独立于实现（非实现者或明确独立评审记录）；若无法获得独立评审/必要证据，相应结论标 `NOT VERIFIED`，不得以同一执行者自评冒充独立通过；不强制每任务调用外部模型/产生付费调用，不改变授权规则；不新增截图工具，复用 `device/screens`/runtime/录屏与既有 app-testing/验证授权。
- **【验收信号】** 验证报告能逐项展示三类 verdict 与证据；P02 顺序不一致这类情况会被判“设计一致性未通过/待批准偏差”，而不是用“布局 PASS/截图存在”覆盖；无动效录屏/触感证据时相关适用项不得 PASS。

**P0-4 检查器与证据账本的最小机械化**

- **【建议｜动作】**
  - `check-deliverables.py` 增加对 intent 契约/组件映射/状态反馈动效触感策略/证据用途字段的结构校验；对适用且必需的 motion 证据缺失、设计项达成但无对应证据、旧候选证据串入当前 build 等给出 error/阻断；合法 N/A 必填理由；文件存在性不再是唯一要求；
  - 将 `handoff/baselines/motion/` 或等价动态证据从纯 warning 调整为“适用则必需，不适用须记录豁免理由”；不要求所有任务都录所有动效（按关键转换与风险适用）；
  - `coverage.json` 证据类型/用途区分（例如 render / prototype-action-reach / device-layout / device-interaction / device-dynamic / haptic-trace），旧候选与历史记录可保留但不能满足当前候选；兼容旧 schema 历史读取；
  - 保持 `check-android-layout.py` advisory，不把它纳入审美/设计通过门；不写审美自动评分器。
- **【验收信号】** 单元测试覆盖：缺组件映射失败、旧候选证据绑定当前失败、device 布局 pass 不能替代设计一致性 pass、缺适用 motion 证据阻断 PASS、合法 N/A 通过、旧 coverage 记录仍可读；`check-deliverables` 原有测试通过。

### 10.3 P1（配套，降低偏差与返工）

- **P1-1 SG3 评审升级**：保留 App 十问/六维/附加检查；增加“去装饰（去色/去图）后任务层级、导航与主操作是否成立”的结构检查与原生平台语义检查；把“原生可落地性”改为有证据的判断，不能以“可用 View XML/Material 实现”推断通过；未验证标 NOT VERIFIED；自评记录明确标注，不得冒充独立评审。
- **P1-2 文档与模板同步**：更新 `SKILL.md`、`references/design-handoff.md`、`app-visual-workflow.md`、`native-platform.md`、`native-composition.md`、`verification.md`、`critique-guide.md`、`polish-loop.md`、`routing-table.md`；按 `AGENTS.md` 同一次变更同步 `test_skill_routing.py`/`test_prompts_contract.py`/`test-prompts.json`/`README*.md` 等（实施阶段）。
- **P1-3 示例与契约测试**：把 §11 的 P02、隐私卡片、底部弹层案例写成文档示例/校验器测试夹具（不修改 STILL 历史产物）；让测试能锁住“布局覆盖 ≠ 设计一致性”“状态不可比 ≠ 已通过”“旧候选 ≠ 当前证据”等规则。
- **P1-4 动效/触感/适配证据约定**：为关键转换定义最小动态证据（录屏或首/中/末帧 + 名称）与触发/完成/中断/重复/后台恢复/reduced-motion 检查；触感只对明确需要确认/选择/失败反馈的动作要求策略与观察；关键页面至少覆盖字体档 1.0/1.25/1.3/1.6/2.0 中契约要求的关键操作/滚动可达；不追求全页面全动作录屏，避免流程负担过重。

### 10.4 P2（可选研究/后续，非本轮实施）

- **P2-1 H2/H3 受控对照实验**：未来若获用户单独授权，按独立 REVIEW 建议做同数据、同字体档、同任务对照：A 仅改视觉语言、B 仅改原生结构/行为、C 严格兑现现有契约；用于区分“视觉语言主因”与“执行/门禁失效”。需要真实设备运行/录屏，不属本轮工作，也不作为 4.1 实施的前置条件。
- **P2-2 进阶平台证据**：跨 Android 版本/设备、TalkBack、键盘/insets、性能、触感调用轨迹可选扩展；按需要接入，不强制成 4.1 首版阻塞项。

### 10.5 实施约束（待用户确认，不在本轮执行）

- **【事实】** 本轮没有修改任何源文件；4.1 工程开发需用户明确确认方向和范围后再进行。未来变更按项目 `AGENTS.md` 同步展开副本与契约测试，并跑 `check-skill.py`、`unittest discover`、`sync_runtime.py --check`。本报告不预授权任意 Git 操作、发布或运行时同步。

---

## 11. 可验证的产品质量验收标准

> 以下为 4.1 建议验收规则（本报告不修改现有产物/追溯旧验收）。每条都要求“可判定的证据”，而不是主观风格评分。**核心原则：布局覆盖、设计一致性、交互体验分开；缺证/不可比/旧候选不得升级为 PASS；HTML 相似度仅作参考。**

### 11.1 验收矩阵（建议写入 4.1 文档/检查器语义）

| ID | 验收项 | 通过条件（可验证） | 证据类型/绑定 | 典型失败/不得通过情形 |
|---|---|---|---|---|
| A1 结构/任务层级 | 去装饰（灰块/文字、去颜色/图片）后，关键页面仍保留导航模型、信息层级、任务顺序与唯一主操作；与 intent 契约一致 | 最终候选真机截图/去色表示 + 结构对照记录；契约 intent ID 一一对应 | HTML 布局差异、主操作不唯一、关键顺序被旧布局覆盖（如 P02）；只有“看起来像 HTML”不通过 |
| A2 组件映射覆盖率 | 关键意图的组件/行为映射覆盖率 100%；未批准廉价替代为 0；系统默认控件替换自绘有显式等价确认 | 组件映射表 + 实际实现核对记录（组件替换 diff/源码映射）+ 最终真机画面 | 用无映射的旧 AppCompat 自定义控件/省略“禁止替代”列；文件存在但无映射内容不通过 |
| A3 状态与恢复路径 | 契约列出的关键页面状态（空/加载/错误/权限/离线/完成/禁用等）都有同候选/同条件证据；恢复/回滚/返回路径明确且可达；无伪造业务值 | 每种状态的最终候选截图/交互记录/录屏；状态矩阵勾选与证据路径绑定 build id | 用示例数据截图证明零态；只测 1.0/2.0 未测契约要求的其他字体档；状态缺失不通过/标 N/A 须理由 |
| A4 适配与可达 | 关键触控目标 ≥48×48dp；契约要求的字体档（至少关键页 1.0/1.25/1.3/1.6/2.0，按风险/契约范围）关键操作可达；页面可滚动至末项，末项不被底栏/insets 永久遮挡；系统返回/权限/深色行为符合契约 | 真机截图/滚动终点/测量记录；设备、字体档、页面、状态、动作绑定候选；CSS px 不能替代 dp/真机证据 | 仅凭首屏截图称可滚；把 CSS px 当 dp；底栏遮挡未验证；无证据标通过 |
| A5 动效/转场 | 每个关键转换按契约意图验证：触发、完成、中断/重复、后台恢复、减少动态（animator scale 0）可用；系统默认转场可以合格但必须有实际动态证据；不要求处处自定义动画 | 录屏或首/中/末关键帧 + 触发脚本/交互记录；名称可追溯（如 M*）；绑定候选/页面/状态/设备 | 静态截图、CSS token、grep 无动画代码不能证明通过；未完成录屏的关键动效项不得 PASS；适用不适用须记录理由 |
| A6 触感/反馈策略 | 明确每个关键动作应有/不应有触感（选择/确认/失败等）；需要触感时在支持设备记录实际操作者观察/触发时机（必要时调用轨迹）；系统关闭/不支持时仍有可理解视觉反馈；按压/状态层实际可感知需真机观察 | 触感策略表 + 真机交互记录/操作观察/调用轨迹（如适用）；录屏不能单独证明触感 | 所有点击一律震动或全无策略；从代码 grep 推断体验；无触感证据却对适用触感项标 PASS（可标 N/A 并写理由） |
| A7 材质/深度/视觉手艺 | 表面/层级按平台语义与品牌契约成立；卡片承载独立对象/必要分组，主次行动与当前任务一致，层级不靠装饰堆叠或单一形状驱动；允许品牌例外/批准平台偏差 | 最终真机截图 + 去装饰结构检查 + 设计评审记录；不按 MaterialButton 数量/圆角/阴影数量评判决 | 仅因胶囊/大字/暗色判错；或反过来用“和 HTML 一致”放过旧结构；无品牌例外理由的机械外形规则 |
| A8 证据完整性与候选绑定 | 每条验收证据绑定最终候选 APK/build id、页面、状态、设备、字体档与动作；同状态 HTML↔native 配对用于设计对照（或明确记录不可比）；旧候选/历史仅作历史，不满足当前；证据类型不被互替 | `coverage.json`/证据索引/候选 JSON/原始文件 SHA；`check-deliverables` 机械校验记录 | 旧候选 `215b817f` 截图补最终候选缺口；HTML 示例数据 vs 原生零态却当同条件；只有截图/点击 JSON 却判体验 PASS；构建 A 证据挂构建 B |
| A9 独立设计裁决/结论分层 | 设计一致性、布局覆盖、交互体验分别记录；关键任务无未批准结构/行为偏差；设计裁决不由实现者自评单独替代（无法独立则标 NOT VERIFIED）；整体设计 PASS 仅当范围要求全部满足且无未解决 blocker | SG6 设计裁决记录 + 任务脚本 + 偏差/风险批准记录 + 验证报告结论字段；评审者身份/独立性记录 | P02 写“1.0 达成”但结构顺序不符；布局 PASS 写成设计 PASS；自评冒充独立评审；遗漏范围/未验证项仍标 PASS |
| A10 缺陷/回归/接受风险 | 缺陷按根因归类（设计/交接/实现/设备）；修复后在最终候选复验；open 缺陷阻止对应项 PASS；accepted-risk 有理由/负责人/复审条件；历史 PARTIAL 不追溯改 PASS | defect ledger/coverage + 最终候选复验证据 + accepted-risk 记录 | 旧候选修复当最终候选；未验证项因流程结束改 PASS；D12 类风险无 owner/复验条件 |

### 11.2 三个案例判定示例（按 REVIEW F3 要求）

**案例 1：P02 统计页顺序（阻止错误达成）**

- **【事实】** HTML 目标/报告声明顺序：周期→指标→趋势→概览；最终 `stats-final-1.0.png` 可见顺序：指标→今日概览→周期→空态卡；`fragment_stats.xml` 0 行改动；报告 P02 标“1.0/2.0 达成”。
- **【判定｜按 A1/A8/A9】** 布局覆盖/截图存在可以记录为 device-layout PASS（若截图确实可读）；但**设计一致性不能标 PASS**：在没有 approved state exception 的情况下，intent 契约顺序未实现；需要修复，或由设计验收批准“空态改用概览优先”的状态例外并写明理由/重新定义验收标准。HTML 有数据 vs 原生空态意味着趋势图视觉本身 `NOT VERIFIED`，不能拿空态证明趋势达成。**结论：现有“1.0 达成/设计验收达成”表述不成立；至少标记设计一致性未达成/待裁决。**

**案例 2：隐私同意页由整页改居中卡片（不把平台适配自动判错）**

- **【事实】** HTML 为整页品牌帧 + 圆角披露框 + 底部操作；最终 APK 为黑底居中大圆角卡（`privacy-final-1.0.png`）+ 绿点/小字/标题/短正文/了解详情/协议声明/同意胶囊/描边拒绝胶囊；源码保留全部旧 ID 与 `SplashActivity` 测量/显隐逻辑；报告称五档隐私截图均可见可点，协议 WebView 正文未逐项打开。
- **【判定｜按 A1/A2/A3/A4/A9】** 整页→居中卡片本身**不自动是缺陷**，可能是合理 Android 首用决策/平台适配（独立 REVIEW 的反例提醒）。判定需看契约证据：披露/详情/协议链接可达、同意/拒绝顺序、拒绝按钮不被诱导弱化、返回行为、大字体 1.0–2.0 关键操作可达、滚动/详情展开正常。若这些契约满足且偏差有依据，可判“批准的平台适配/设计一致性通过”；若缺最终五档大字体证据/详情展开证据，只能对已见 1.0 静态形态标有限通过，其余 `NOT VERIFIED`，不得用 HTML 像素相似度否定或通过。

**案例 3：目标/城市/拒绝等底部弹层与操作区（旧候选不核销最终）**

- **【事实】** 最终候选没有 goal/withdraw/gift/privacy-reject 截图；这些仅有旧候选 `215b817f...` 图片；`bottom_sheet_setting.xml` 为旧结构；报告只称打开/取消/关闭表面正常，未验证保存/撤回/领取；无最终候选弹层交互录屏。
- **【判定｜按 A2/A5/A6/A8】** 不能用旧候选图片证明最终弹层视觉等价或交互正常；不能从静态源码推断可拖拽/吸附/返回优先/焦点恢复/取消不提交/触感策略。需要重新在最终候选抓取同状态截图 + 任务脚本交互记录（展开/取消/返回/保存边界/大字体可达；如约定 drag sheet 则验证拖拽/吸附）；当前对这些弹层的最终原生行为/视觉判 **`NOT VERIFIED`**，不能标 PASS。

### 11.3 缺失证据与豁免规则

- **【建议】** 证据缺失/状态不可比/旧候选证据：
  - 适用项缺必要证据 → **不得标 PASS**（标 `NOT VERIFIED`/`NOT TESTED`/阻止对应设计 PASS）；能补则补，不能补须在验收记录中写明缺什么与影响；
  - 合法不适用（产品无该状态/平台不支持/风险低到无需录制）→ 记 `N/A` + 必填理由/审批依据（不自动通过；覆盖结论仍只能按适用项范围）；
  - 批准偏差 → 必须记录理由、来源（平台适配/业务规则/用户决定）、影响、验收批准；未批准的结构/行为偏差按缺陷处理；
  - 实际失败 → 记 FAIL，按根因回流设计/交接/实现/设备修复，在最终候选复验前不得改 PASS；
  - 旧候选/历史证据 → 只用于历史比较；当前候选验收须重新绑定 build id/证据；
  - 不允许：用“HTML 截图相似/布局截图存在/点击 JSON 成功/测试全绿/CSS token 齐全/代码 grep 无动画”互相替代不同证明类型。
- **【建议】** 4.1 落地时给 `check-deliverables.py` 增加上述机械规则的测试用例；不要写自动审美评分器，也不要让检查器替代设计评审。

---

## 12. 优先级与实施风险

### 12.1 优先级与依赖

| 优先级 | 工作项 | 预期收益 | 依赖/阶段 | 验证方式 |
|---|---|---|---|---|
| **P0** | P0-1 原生任务/行为契约前置进 SG0–SG1 | 从源头防止 HTML 先定稿、原生后翻译；减少实现端无依据发挥 | 只需文档/模板/测试改动；可先于代码实施 | 模板/文档更新 + `test_skill_routing.py`/验收示例；无新 Gate |
| **P0** | P0-2 既有 handoff 稳定 intent ID + 真正组件映射/状态/动效/触感/适配契约 | 解决“等价契约被偷换/文档分散漂移”，给实现与验收可核对基准 | 依赖 P0-1 的 intent 语义；改现有七件套 | 检查器字段校验测试 + 示例模板 + 审查/评审记录 |
| **P0** | P0-3 SG6 设备端设计裁决（布局/设计一致性/交互体验分离） | 直接堵住 P02/无动效证据/旧候选/自评冒充等错误达成 | 依赖 P0-2 契约字段；真机证据需用户授权/现有 app-testing | 验证报告模板/示例 + 检查器校验 + 案例演练（P02/隐私/弹层） |
| **P0** | P0-4 `check-deliverables.py` 与 coverage 证据规则最小机械化 | 把规则变成阻断，不再依赖自觉；兼容历史 | 依赖 P0-2/P0-3 字段定义 | 单元测试：缺契约/旧候选/缺动态/合法 N/A/历史兼容 |
| **P1** | P1-1 SG3 去装饰结构检查 + 禁止可实现性自评替代 | 在原型阶段提前发现任务层级/平台问题，减少后期返工 | 可与 P0 同步 | 评审模板/自检清单 + 独立评审记录（如授权） |
| **P1** | P1-2/P1-3 文档/契约测试/案例夹具同步 | 保持单源规则与回归稳定 | 随 P0 同次变更按 AGENTS.md | `check-skill.py`、unittest、`sync_runtime.py --check` |
| **P1** | P1-4 动效/触感/适配最小证据约定 | 提高体验验收真实性，同时避免全量录屏负担 | 依赖设备授权/既有 app-testing | 关键转换录屏/关键操作观察 + 案例验证 |
| **P2** | P2-1 受控对照实验 | 区分 H2/H3，指导后续优化 | 需未来用户单独授权实验/设备时间 | 同状态/同任务对照盲评；不阻塞 4.1 |
| **P2** | P2-2 跨设备/无障碍/性能扩展证据 | 降低长尾风险 | 用户后续授权/资源 | 按需专项验证 |

### 12.2 主要实施风险与缓解

- **【建议｜风险 R1：过度设计/工具膨胀】** 新增多个能力模块、模板、脚本会加重流程摩擦并重复 Android 工程职责。**缓解**：只改既有 SG0–SG6、七件套、四类契约与既有校验器；不新建平行流程/组件库/生成器；每项新增必须对应本次已证实的失效点。
- **【建议｜风险 R2：机械化外形审核/品牌损失（F4）】** 若把“反网页”变成禁胶囊/禁大字/强制 Material 控件/规定阴影数量，会制造新模板化并丢失 STILL 身份。**缓解**：采用语义判据（独立对象、主操作一致性、表面重复、层级是否靠装饰、行为反馈）；允许有理由的品牌例外与批准平台偏差；不将 MaterialButton 数量、圆角/阴影/动画 API 数量作阈值。
- **【建议｜风险 R3：阶段边界/授权外溢】** 若 SG4 要求真实 APK 或 DesignWise 直接规定 Android View/Compose 实现，会产生循环依赖与越权。**缓解**：SG4 只交可验证设计契约；ZCode 在 SG5–SG6 选择实现；真机安装/录制/设备操作沿用用户授权与既有 app-testing 流程；本方案不授权任何新工程/发布动作。
- **【建议｜风险 R4：自评偏差与独立评审成本】** 强制“每任务外部独立评审/调用 Copilot”会带来成本与授权问题。**缓解**：要求设计一致性/体验结论不能仅靠实现者自评；有独立评审则记录，无则明确 `NOT VERIFIED` 而非伪通过；不强制每任务 GPT 调用；高风险/争议场景才建议独立咨询/评审（服从用户授权与全局治理）。
- **【建议｜风险 R5：证据负担/旧数据破坏】** 更多字段/硬阻断可能让现有测试/历史任务失败或遗漏历史证据。**缓解**：schema 向后兼容（新增可选字段/版本化校验）；历史记录只读保留、旧候选不重写；`check-deliverables` 对历史任务按版本兼容；同一次变更同步更新项目契约测试与文档（按 AGENTS.md）。
- **【建议｜风险 R6：错误归因/对照偏差（F5）】** 把 HTML 示例数据与原生零态差异当作原生质量差距，可能误导优先级。**缓解**：验收要求同状态/同候选配对证据；将零态作为独立产品状态；先做 P0 的结构/契约/验收规则（不依赖 H2/H3 定论）；P2 受控实验仅在授权后开展。
- **【建议｜风险 R7：动效/触感证据成本与设备能力差异】** 全量录屏/触感测试不可行。**缓解**：只对关键转换/关键动作按契约要求录屏/观察；系统默认转场/视觉反馈可合格，但必须有动态/真机证据；触感按“应有/不应有/设备不支持/系统关闭”策略记录，允许合理 N/A；不要求所有点击震动。
- **【建议｜风险 R8：历史证据与版本管理】** 修改 DesignWise 规则/脚本需保持历史可读、运行时副本同步纪律。**缓解**：本轮不改；未来工程阶段按 AGENTS.md 维护真源、同步副本、跑 `check-skill.py` + unittest + `sync_runtime.py --check`；所有新规则/测试与 references 展开同步更新；不手改运行时副本。
- **【建议｜风险 R9：只加文档不落地】** 若 4.1 只新增文档而无 P0-4 校验/案例阻断，可能重演 4.0 “规则齐全但门禁无人执行”。**缓解**：P0-2/P0-3/P0-4 同批落地；每条新规则至少一条测试或示例夹具；不为了形式 PASS 扩大范围。

### 12.3 最终交付状态与边界

- **【事实】** 本复盘交付物：本报告 + 本地 Git 忽略目录中的 REVIEW 原始记录（JSON / Markdown）、材料/条件/候选/6 张对照图（均未纳入版本库）；DesignWise 与 pedometer 的正式源码、运行时副本、历史产物均未修改。
- **【状态】** **本复盘任务：PASS（范围：独立复盘、HTML vs Android 证据对比、真实独立 REVIEW、最小 4.1 方案与验收标准）。** `REVIEW verdict=partial`（候选材料包范围）如实保留并已逐条处置；未把其改写为 PASS，也未发起第二次 REVIEW。所有未验证的触感/动效/同状态对比/最终弹层项保持 `NOT VERIFIED`。
- **【下一步须用户决定】** 是否确认采用本报告的 4.1 方向（P0-1～P0-4 及 P1 配套）；确认后才进入工程实现与 DesignWise 源码/文档/测试修改。未获确认前不实施 4.1 代码变更。
