# Android 落地深度 · 从设计意图到可运行的 View 树

> **定位**：`design-handoff.md` 回答「用什么组件、契约是什么」，本文回答「这个结构在 Android 上
> 为什么会坏、成本在哪、怎么提前发现、渲染后怎么判定偏差」。不重复组件映射表，不写平台入门。
> **原则**：先保信息层级与可读性，再谈视觉还原；任何为静态效果牺牲滚动/字号/性能的做法按缺陷处理。

## 1. 布局与测量成本

| 结构 | 风险 | 判断与替代 |
|---|---|---|
| 多层 `LinearLayout` 嵌套 `layout_weight` | 每层权重都要二次测量，深度每加一层成本近似翻倍 | 扁平化；一屏内权重嵌套 ≤2 层；复杂对齐用 `ConstraintLayout` |
| `ScrollView` 内嵌 `RecyclerView`/`ListView`（同轴） | 内部列表测高为 0 或全量测量，滚动冲突、卡顿 | 改成单一 `RecyclerView` + 多 viewType；或固定高度 + 独立滚动，并说明理由 |
| 固定 `layout_height` 的文本容器 | 大字体裁切（见 `design-lessons.md` L2） | `wrap_content` + `minHeight`；必要时 `maxLines` + 省略但要给完整值入口 |
| 深层 `include`/自定义 View | 首帧测量慢、`requestLayout` 连锁 | 首屏只保留必要层级；自绘 View 自己实现 `onMeasure` 且考虑 fontScale |
| 大面积半透明/模糊/阴影叠加 | GPU overdraw，滚动掉帧 | 用色调分层替代模糊；阴影用 elevation/tonal，不叠多层 drawable |

**自检**：Layout Inspector 的 measure/layout 时间、overdraw 区域；没有设备时至少静态检查层级深度与同轴嵌套。

## 2. 字体与缩放

- **单位**：字号一律 `sp`，间距/尺寸 `dp`；`px` 只允许出现在自绘 View 的测量换算里。
- **非线性缩放**：Android 14+ 大字号不是简单 `fontScale` 乘数，最大档可能到 200%；不要用
  `textSize * 1.6` 估算，必须实拍。`scaledDensity` 只对自绘文本有效，且要跟着 `onConfigurationChanged` 更新。
- **autosize 不是大字体方案**：`app:autoSizeTextType` 会把字缩回去，抵消系统字号。只允许在
  「数值必须单行且容器确实窄」时使用，并设下限不低于该角色最小字号；正文/标签禁用。
- **固定高度 + 大字体**是最高发组合雷区；多列、`label + value` 同行、图标+文字同行在 1.6 档必须有替代形态。
- **CJK 差异**：中文行高与西文不同，`includeFontPadding=false` 后要留足行距；避免用固定
  `lineHeight` 卡死；中英混排时数字用 `tnum`，单位用较小字号时用 `Span` 而不是另起一行。
- **最长值**：五位/六位步数、`99,999`、带小数距离、负值/零值各测一遍；不要只测设计稿里的短数字。

## 3. 系统区域、返回与键盘

- **edge-to-edge**：内容绘制到系统栏下时，用 `WindowInsets` 给可滚动内容加 padding；
  固定底栏要消费 `navigationBars` + `ime`，否则最后一项被挡（L1）。
- **预测性返回**（Android 13+）：自定义返回拦截用 `OnBackPressedDispatcher`/`OnBackInvokedCallback`，
  不要吞掉系统手势；有未保存内容时给确认，不要静默丢。
- **键盘**：`adjustResize` + `ime` inset；输入框不能被键盘遮；提交按钮随键盘上移或可滚动可达。
- **深色/浅色**：语义 token 驱动，不在布局里写死颜色；深色不用纯黑 + 纯白卡片，用 tonal surface
  拉开层级；强调色面积 ≤10%，正文对比度 ≥4.5:1。

## 4. 数据状态与动态内容

- **缺失 ≠ 零 ≠ 加载中**：三者视觉必须可区分（L4）。数据层要保留 `hasRecord`/`isLoading`/`error`，
  不能只在视图层用 `0` 兜底。
- **数据不足**：单点不画趋势、不算日均（L5）；给「再记录 N 天可见趋势」一类中性提示，不编造历史。
- **动态变化**：数字变化用轻量过渡（透明度/位移），不要整页重排；列表用稳定 id + `DiffUtil`，
  避免刷新时闪烁/丢滚动位置。
- **空/错/权限**：空态给下一步动作，错误给重试，权限拒绝给去设置的路径；不要用插画掩盖状态。
- **本地化**：日期/数字走 `Locale` formatter；RTL 用 start/end；时区按本地自然日，不按 UTC 切日。

## 5. 动效与性能

- 动效只改 `translation/scale/alpha/rotation`，避免 `layout_*` 属性动画触发重排。
- 主线程预算 16.6ms/帧；列表滚动、首帧、页面转场是三个高发卡顿点，动效不得与数据加载抢主线程。
- 时长/缓动用 `motion-design.md` 的 token；超过 400ms 的进入动画要有可中断路径。
- 减少动态：读 `Settings.Global.ANIMATOR_DURATION_SCALE`/`isReducedMotion`，关闭位移与循环动画，
  保留必要的状态反馈。
- 触感只用于确认/完成/错误，不用于每次点击；与视觉反馈同向。

## 6. 设计稿与渲染偏差

**先定义什么算偏差**：

| 类别 | 允许偏差 | 缺陷 |
|---|---|---|
| 字体渲染/行高/字重 | 系统字体差异、±1–2dp 行高 | 字号角色错、层级丢失、文字被裁 |
| 系统栏/圆角/阴影 | 厂商 ROM 差异 | 内容被系统栏遮挡、点击区不可达 |
| 图标/插画 | 矢量渲染细微差异 | 拉伸、糊、语义错、48dp 不可辨 |
| 间距/比例 | ±4dp 或 ±2% 页宽 | 首屏主角位移、区块比例失衡、对齐破坏 |
| 颜色 | 色彩管理差异 | 语义色用错、对比度不达标、深色反色 |

**测量方法**：
1. 同条件截图（设备/分辨率/密度/字体比例/主题/数据/滚动锚点，见 `verification.md` §7）。
2. `uiautomator dump` 取控件 bounds，与基准图/设计稿的关键矩形比对；记录差值，不靠目测。
3. 差异归因：先排除状态栏时间、滚动位置、加载完成度，再判断是实现偏差还是设计问题。
4. 只改被点名项，复验同一条件；不顺手重排其他区块。

## 7. pre-device 清单（不通过不进真机）

- [ ] 首屏层级深度与权重嵌套已检查；无同轴滚动嵌套（或已说明理由）。
- [ ] 所有文本 `sp`、无固定高度文本容器；1.0/1.6/2.0 三档有替代形态。
- [ ] insets/键盘/返回路径已处理；最后一项可达。
- [ ] 深色语义色无黑白写死；强调色面积与对比度达标。
- [ ] 缺失/零/加载/错误/权限五态有真实呈现。
- [ ] 动效只用 transform/alpha，减少动态有降级。
- [ ] `coverage.json` 中 `native` 项已实现，旧资源已清理。

## 7.1 SG5 Intent-to-Code 映射与防换皮（4.1 起）

- 实现前读取冻结的 `handoff/native-contract.json`；每条核心 Intent 在 `implementation.mappings` 写实现位置、`change_type`、`changed_scopes`、机制与 `preservation`。ZCode 自主决定 Android 架构、Compose/View 方案、自定义控件与性能策略，不强制 Material Design 3；平台调整需保留 Intent，偏离契约记录 `deviations`（allowed_variation / contract_revision / defect）与理由，不得静默改设计。
- 复用旧布局（`change_type: reused`）必须写 `reuse_justification` 并证明仍满足 Intent；仅把旧 Night Atlas / token 名称映射到新色板、只换颜色/圆角/字体不能满足 `required_change: structure|behavior|structure_and_behavior` 的核心 Intent，检查器报 `native-contract-token-only-change` / `native-contract-required-change-scope-missing`。
- **不得以布局文件修改行数、组件数量或代码量作为机械门槛**：按实际页面结构、状态/交互行为与设计义务判断。构建成功、测试全绿、全局换 token 都不能证明设计重建完成；`fragment_stats.xml` / `fragment_profile.xml` 等旧页面 0 改动不能被报告成新设计完成。
- 完成后按 `verification.md` §5.5 进入 SG6 七维真机验收：静态截图不能证明交互/动效/触感；证据绑定最终候选（`coverage.json build.id`）；真机已验但不达标记 `FAIL` 并回 `polish-loop.md` §8 修复复验。

## 8. 不要过度套用

- 不是每个页面都要自绘；系统控件能正确表达时优先系统控件。
- 静态检查只给线索：固定高度可能是有意约束，`ScrollView` 内嵌列表可能有明确产品理由；
  必须看代码意图与真实渲染再判缺陷。
- 层级深度/权重数量不是评分；只在它造成测量、滚动或适配问题时才算成本。


## 9. 失败处理

| 情况 | 处理 |
|---|---|
| 原生只换了皮 | 回 SG6 按 Intent-to-Code 落地映射重构关键结构；不以「构建成功、测试通过」收口 |
| 组件被降级替换 | 按缺陷修回等价实现；「平台适配」不成立，除非交接里已写明且用户/项目接受 |
| 最大字号下结构崩 | 按缺陷修结构（改同行/多列为分行、去固定高度），不用缩小字号或裁剪掩盖 |
| 减少动态未实现 | 按无障碍缺陷修；不以「关掉所有动效」当作降级完成；详见 `motion-design.md` |
| 原生工具链/真机不可用 | 设计交付照常，原生实现与真机验收标 `PARTIAL` / `BLOCKED`，写明缺什么；不编造真机证据 |
