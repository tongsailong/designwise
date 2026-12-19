# 动效设计体系 · 从反馈到叙事

> **读这份文档的时机**：SG1–SG2 定体验基调与艺术指导、SG3 视觉创作、SG4 体系与还原基线、SG5 原生代表切片、SG6 实现与验收。
> **一句话立场**：**动效是信息的一部分**——它回答“我刚才做了什么、现在在哪、接下来会发生什么”。不能回答这三件事的动画就是装饰。
> 本文只展开 `SKILL.md`；阶段与证据门以 `SKILL.md` 为准。平台差异见 `native-platform.md`，状态语义见 `experience-states.md`。

---

## 1. 四条原则

| 原则 | 含义 | 反例 |
|---|---|---|
| **有目的** | 每个动画对应反馈、方向、连续、进度或叙事之一 | 所有内容入场都淡入、粒子背景、无意义的呼吸光 |
| **即时** | 按压反馈 ≤100ms 出现；导航转场 ≤400ms；不与用户抢控制 | 点击后等 800ms 才开始动 |
| **连续** | 元素从哪来、到哪去有空间关系；共享元素不瞬间消失 | 全屏 cross-fade 代替页面推入 |
| **可退出** | 可中断、可重复触发、可跳过；尊重减少动态 | 动画期间锁死输入；必须看完才能操作 |

**判断句**：删掉这个动画，用户会失去什么信息？答不出 → 删掉。

---

## 2. Motion tokens（统一，不逐页随写）

### 2.1 时长

| token | 值 | 用途 |
|---|---|---|
| `motion_duration_instant` | 0–50ms | 按压/选中着色，几乎即时 |
| `motion_duration_xs` | 100ms | 图标切换、状态层、微反馈 |
| `motion_duration_s` | 150ms | 按钮/开关/复选框、snackbar 出现 |
| `motion_duration_m` | 200ms | 内容入场、列表项插入、tab 指示 |
| `motion_duration_l` | 300ms | 底部弹层、dialog、较大区域展开 |
| `motion_duration_xl` | 350–400ms | 页面转场、共享元素 |
| `motion_duration_ambient` | 600–1200ms 循环 | 只用于有语义的氛围（如呼吸引导），必须有降级 |

**硬规则**：UI 响应类转场不得 >400ms；加载指示可 600–1200ms 循环（须有真实进度语义与减少动态降级）；叙事/氛围 >600ms 必须可跳过。

### 2.2 缓动

| token | 曲线 | 用途 |
|---|---|---|
| `motion_easing_standard` | `cubic-bezier(0.2, 0, 0, 1)` | 进入/移动的默认 |
| `motion_easing_decelerate` | `cubic-bezier(0, 0, 0, 1)` | 元素进入、展开 |
| `motion_easing_accelerate` | `cubic-bezier(0.3, 0, 1, 1)` | 元素退出、收起 |
| `motion_easing_emphasized` | `cubic-bezier(0.05, 0.7, 0.1, 1)` | 关键转场、共享元素 |
| `motion_spring_standard` | 刚度≈380 / 阻尼≈32 | 手势驱动的 sheet/卡片 |
| `motion_spring_gentle` | 刚度≈220 / 阻尼≈26 | 大幅位移、有机感 |

**不要**给每个页面随意写 `ease-in-out` 或 `cubic-bezier(.4,0,.2,1)`；token 之外的曲线必须写理由。

### 2.3 距离、缩放与透明度

- 页面推入位移：屏宽的 20–30%；返回反向；不横跨整屏飞入。
- 缩放：0.96–1.04 足够表达按压/弹出；不要 0.5 弹到 1。
- 透明度：内容入场从 0→1 可以，但结构位移必须同时存在，否则只是“闪一下”。
- 阴影/模糊不做逐帧动画（性能与观感都差）。

---

## 3. 基础交互动效清单（每个 App 必查）

| id | 动效 | 触发 | 起 → 止 | 时长 / 缓动 | 中断与重复 | 减少动态 |
|---|---|---|---|---|---|---|
| M01 | 按压反馈 | touch down | 缩放 1→0.97 + 状态层 0→12% | 100ms / standard | 抬起立即回弹；快速连点不叠加 | 只保留状态层变化 |
| M02 | 选中/切换 | 点选 | 指示器位移 + 着色 | 150–200ms / emphasized | 连点跟随最后一次 | 直接切换 |
| M03 | Tab 切换 | 点底部导航 | 内容淡入 + 8dp 上移；保留各 tab 栈 | 200ms / decelerate | 快速切换以最后一次为准 | 直接显示 |
| M04 | 弹层出现 | 点开 | 遮罩 0→40%；面板 y+24→0 | 250–300ms / emphasized | 手势可拖拽中断；重复触发不堆叠 | 直接出现 |
| M05 | 弹层关闭 | 返回/下滑/按钮 | 面板 y→+24；遮罩→0 | 200ms / accelerate | 下滑超过阈值即关闭；未过阈值回弹 | 直接消失 |
| M06 | 加载出现 | 数据请求 | 骨架屏淡入；>300ms 才显示 | 150ms / standard | 数据到达立即替换，不播完 | 静态占位 |
| M07 | 内容入场 | 首屏/列表加载 | 8dp 上移 + 0→1，按 30–50ms 错峰 | 200ms / decelerate | 只播一次；刷新不重播全部 | 不位移，只显示 |
| M08 | 列表插入/删除 | 数据变化 | 高度展开/收起 + 淡入淡出 | 200ms / standard | 连续操作合并；不阻塞滚动 | 直接增删 |
| M09 | 错误出现 | 校验/请求失败 | 行内文案淡入 + 输入框描边 | 150ms / standard | 同字段错误替换，不抖动整页 | 直接显示 |
| M10 | 成功确认 | 保存/完成 | 勾选描边 + 轻微 scale 1→1.06→1 | 250ms / emphasized | 一次操作只播一次 | 静态勾选 |
| M11 | Snackbar | 操作结果 | 底部 y+16→0 + 淡入 | 150ms / decelerate | 新消息替换旧消息；可撤销 | 直接出现 |
| M12 | 下拉刷新 | 下拉过阈值 | 指示器跟随手指；释放后转圈 | 手势驱动 / spring | 未过阈值回弹；刷新中再拉不叠加 | 静态进度 |

**最低要求**：每个可点控件有按压/选中反馈；每次导航有方向性转场；每次数据变化有加载或结果反馈；每个弹层可开可关可中断。

---

## 4. 高级体验动效（按产品需要，不强加）

| id | 动效 | 适用 | 设计要求 |
|---|---|---|---|
| M20 | 页面转场 | 所有多页 App | 方向 = 层级（push 从右/下方进入，pop 反向）；返回保持滚动位置 |
| M21 | 共享元素/容器变换 | 列表 → 详情、卡片 → 全屏 | 同一元素从原位连续放大到目标位；中途不换图；不可实现时用方向性转场，不用全屏淡入 |
| M22 | 数字变化 | 步数、金额、计时、进度 | 等宽数字；滚动/计数按真实值；不做假增长 |
| M23 | 数据可视化 | 图表、进度环 | 从 0 或上一状态生长；坐标轴/刻度先出现；不逐点乱跳 |
| M24 | 阶段完成 | 目标达成、任务完成 | 只对真实成果庆祝；一次；可跳过；不阻塞下一步 |
| M25 | 成长/解锁 | 确有成长机制的产品 | 动画对应真实解锁条件；不制造虚假稀缺；不做无限奖励循环 |
| M26 | 插画/场景动效 | 首页 hero、空态、引导 | 极轻（视差 2–6dp、光点/粒子少量）；不抢文字；可暂停 |
| M27 | 手势反馈 | 拖拽、滑动、缩放 | 跟手优先；松手用 spring 归位；阈值与方向可感知 |

**边界**：产品没有真实成果/解锁机制时，不得为了动效新增积分、徽章、任务或庆祝流程（`SKILL.md` §3 产品原则）。

---

## 5. 动效规格模板（交接与评审共用）

每个重要动效写一条，写入 `prototype-notes.md` 的动效矩阵，并同步 `handoff/states-interactions.md`：

```markdown
### M21 列表卡 → 阅读页（共享元素）
- 触发：点击待读卡
- 起始：卡片封面 rect (x,y,w,h)、圆角 12
- 结束：阅读页头图 rect、圆角 0
- 属性：transform（位置/缩放）+ border-radius；不透明度保持 1
- 时长/缓动：380ms / motion_easing_emphasized
- 中断：转场中返回 → 反向播回；快速连点只响应第一次
- 重复：返回列表后再次进入可重播
- 减少动态：直接切换页面，保留 120ms 淡入
- 平台：Android sharedTransitionLayout；iOS matchedGeometryEffect
- 证据：录屏 motion-m21.mp4 + 首/中/末三帧
```

**缺任何一栏都不算规格**；只写“淡入淡出 300ms”不足以交接。

### 5.1 动效策略最小规格（4.2 P1-7）

不是每个动作都要自定义动画；只对**影响理解的关键动效**定义策略，其余跟随平台默认或保持安静。适用时写清九项：

| 项 | 要回答什么 |
|---|---|
| **为什么** | 该动效帮助理解什么（反馈/方向/连续/进度/状态变化/图表更新/手势同步）？删掉会失去什么信息？ |
| **触发** | 什么用户动作/系统状态变化触发；重复/连点语义 |
| **起止状态** | 动画开始与结束的可观察状态（位置/尺寸/透明度/数值/选中态） |
| **时序意图** | 自定义 token（时长/缓动/弹簧）或**显式平台默认**及理由；写“平台默认”需说明为何适用，不能把 HTML 示例时长自动当原生要求 |
| **中断/取消/重复** | 转场中返回、拖拽取消、快速切换、重复触发；最后有效选择或取消防重 |
| **前后台/恢复** | 切后台再回前台、重进页面、进程恢复后的行为（续播/直接终态/重置） |
| **减少动态/无障碍** | 系统减少动态时的静态替代或即时状态变化；保留语义与可操作性 |
| **平台默认适用性** | 哪些由平台系统转场/控件默认承担，哪些必须自绘/自定义；允许平台默认必须能验证行为与意图 |
| **验证方式** | 录屏/关键帧/运行观察/设备设置验证；触觉需独立观察（见 §8.1） |

**策略正反例**：

- **正例**：Stats 切换周期时图表保持同一空间锚点、旧数据淡出/新数据生长，快速连点以最后一次有效选择为准，减少动态直接替换不位移；BottomSheet 展开/关闭采用平台默认并说明理由，可被返回/拖拽中断，回前台保持最终态；Home 进度只对真实步数变化，不做 0→某个假值的“开场增长”。
- **反例**：所有页面都给 300ms 自定义入场；原型写了 240ms 但交接/契约写“平台默认”，却未说明哪个是冻结义务或改单一真源；0 步时仍播放进度增长/发光扫描制造假进度；阅读/连续数据更新每次触发震动；只交 HTML 动效录屏当作原生动效证明。

**冲突处理（单一真源）**：原型示例、`design-tokens.md`、`states-interactions.md` 与 `native-contract.json` 对同一动作的动效意图必须一致。原型中的 240ms 仅是示意还是冻结义务，要在 SG5-A/SG5-B 与 SG4 体系/还原基线明确：若属设计义务则写入契约并统一产物；若由平台默认承担则在契约写清理由、原型标注示意、不要以 HTML 数字要求原生。不得保留互斥描述又声称验收通过。

---

## 6. 动效覆盖矩阵（SG3 设计稿/SG5 原生切片必填）

在 `prototype-notes.md` 维护：行 = 页面/弹层/关键状态，列 = 反馈/导航/加载/结果/转场。

| 对象 | 按压/选中 | 导航/转场 | 加载 | 结果/成功 | 中断/降级 | 证据 |
|---|---|---|---|---|---|---|
| P1 待读 | M01/M02 | M20 进阅读 | M06 | M10 | 减少动态 | r1-p1.mp4 |
| S1 筛选 | M01/M04 | — | — | M11 | 下滑关闭 | r1-s1.mp4 |

- 每格填动效 id 或 `N/A` + 理由；空格 = 未设计。
- 静态截图不能证明动效；证据用录屏、连续帧或可重放的交互脚本。
- 动效数量不是指标：一个页面 2–4 个有目的的动效通常足够。

---

## 7. HTML 原型实现要点

### 7.1 Token 与结构

```css
:root {
  --motion-duration-instant: 50ms;
  --motion-duration-xs: 100ms;
  --motion-duration-s: 150ms;
  --motion-duration-m: 200ms;
  --motion-duration-l: 300ms;
  --motion-duration-xl: 380ms;
  --motion-easing-standard: cubic-bezier(.2, 0, 0, 1);
  --motion-easing-emphasized: cubic-bezier(.05, .7, .1, 1);
  --motion-easing-decelerate: cubic-bezier(0, 0, 0, 1);
  --motion-easing-accelerate: cubic-bezier(.3, 0, 1, 1);
}
```

- 只动画 `transform` / `opacity`；共享元素的 `border-radius` 可随 transform 一起过渡（绘制型、短时长）；不要动画 `width/height/top/left/filter/box-shadow`。
- 共享元素用 FLIP：先量起始 rect，再量结束 rect，用 `transform` 补间；或用 `document.startViewTransition`（不可用时降级为方向性转场）。
- 手势动效用 `pointerdown/move/up` + `requestAnimationFrame`；松手用 spring 近似（CSS `linear()` 或 JS 弹簧）。
- React 中用状态驱动 class，不在渲染函数里直接写 `setTimeout` 串联；清理定时器与监听。

### 7.2 减少动态

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 1ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 1ms !important;
    scroll-behavior: auto !important;
  }
}
```

- 减少动态不是“全部消失”：保留即时状态变化与必要的方向提示，去掉位移、缩放、循环与庆祝。
- 原型要提供可切换的演示开关（评审用，标注“非产品 UI”），或至少能在系统设置下验证。

### 7.3 性能

- 60fps 预算：一帧 16.6ms；同屏同时动画不超过 3–4 组。
- 列表入场只对首屏可见项；长列表滚动时不播放入场。
- 页面隐藏 (`visibilitychange`) 暂停循环动画；离开视口停止。
- 低端设备降级：减少错峰、去掉模糊/粒子、缩短位移。

---

## 8. 原生实现映射

| 动效 | Android | iOS |
|---|---|---|
| 按压/状态层 | `Modifier.clickable` indication / ripple | `UIButton` 高亮 / 自定义 state layer |
| 显隐 | `AnimatedVisibility` | `UIView.animate` / SwiftUI `.transition` |
| 属性动画 | `animate*AsState` | `withAnimation` / `UIViewPropertyAnimator` |
| 手势弹簧 | `Animatable` + `spring()` | `.spring(response:dampingFraction:)` |
| 页面转场 | Navigation Compose transitions / `sharedTransitionLayout` | `UINavigationController` 转场 / `matchedGeometryEffect` |
| 列表增删 | `LazyColumn` `animateItem()` | `List` / Diffable + 动画 |
| 触感 | `HapticFeedback` / `Vibrator` 常量 | `UIImpactFeedbackGenerator` / `UINotificationFeedbackGenerator` |

**交接必须写**：哪些动效由平台默认承担、哪些需要自绘、哪些允许降级；禁用“用系统默认转场替代共享元素”这类廉价替代，除非用户/项目接受。

### 8.1 触觉规范（4.2 P1-7）

触觉是反馈语义，不是“每个按钮都震”。只对需要确认的关键动作定义，并尊重系统设置与设备能力：

| 场景 | 策略 | 正例 | 反例 |
|---|---|---|---|
| **确认/完成** | 明确完成或破坏性确认可给一次轻/明确触感 | 手动保存完成、确认结束一次轻震 | 每次点击/每次滚动都震 |
| **离散选择** | 明确切换档位/选中可给选择触感，避免连续重复 | 切换日/周/月一次轻选择触感 | 连续滑动每帧震动 |
| **错误** | 失败/校验错误可给区分于成功的错误触感，且不替代视觉文案 | 保存失败一次错误触感 + 行内说明 | 只靠震动提示错误，无文案 |
| **保持安静** | 阅读、滚动、连续数据刷新、加载进度、非关键跳转不震动 | 数据更新/滚动保持安静 | 强调“精致”给所有交互加震感 |
| **系统设置** | 尊重系统触感/振动开关；关闭后功能、反馈与语义完整 | 关闭后仍靠视觉/状态层完成确认 | 关闭仍震动，或关闭后不知操作是否生效 |
| **无触觉硬件/不支持** | 无硬件或 API 不可用时静默跳过，视觉/文案/状态语义完整 | 低端机无马达也清楚显示保存成功 | 依赖震动作为唯一成功信号 |

- **不所有动作都动**：触觉只增强已理解的反馈，不制造新仪式；不把“震动更多”当高级感。
- **证据**：静态截图、HTML 模拟、调用触觉 API 的代码或日志都不能证明真实触感；需要 `haptic_observation`（设备具备触觉能力/设置、操作、观察结果），无设备/无触觉硬件时保持 `NOT_VERIFIED`/`NOT_TESTED` 并写缺口，不冒充通过。
- **4.2 契约可选结构化策略**：若 `haptic_spec` 显式提供 `policies[]`，每个策略至少包含 `id`、`trigger`、`kind`（`confirmation`/`selection`/`completion`/`error`/`quiet`）、`respects_system_setting: true`、`no_hardware_behavior`、`verification`；不强制每个动作建策略，合理静默或平台默认也合法，但需与人读文档一致。

---

## 9. 验证与证据

| 结论 | 静态截图能证明吗 | 需要什么 |
|---|---|---|
| 有按压/选中反馈 | 不能 | 录屏或前后帧对比 |
| 转场方向与连续性 | 不能 | 录屏 + 首/中/末帧 |
| 动效时长与曲线 | 不能 | 录屏逐帧或 DevTools/性能面板 |
| 可中断/重复触发 | 不能 | 交互脚本：转场中返回、连点、切 tab |
| 减少动态生效 | 不能 | 系统设置/模拟媒体特性下复跑 |
| 性能 | 不能 | 帧率记录或性能面板；卡顿有记录 |

**机械检查**：`python3 scripts/check-motion.py <prototype/index.html>` 只做静态事实采集（是否有 motion token、减少动态、超长/无限/布局属性动画），不判断动效是否好看；语义仍由 ZCode 看录屏判断。

**验收口径**：动效项只能是 PASS / FAIL / NOT TESTED / N/A，并附证据路径；没有录屏或连续帧的动效不得写 PASS。

**4.1/4.2 Native Design Contract 检查口径**：动效与触感规格必须进入 `handoff/native-contract.json` 的 `shared_rules.motion_spec` / `haptic_spec`（或 Intent overrides/N/A+理由），每段关键动效写清触发、起止、时长/缓动来源（平台默认或自定义及理由）、中断/重复、减少动态降级与证据要求；`requires_motion_demo` 必须显式判定，需要参考演示时 `handoff/baselines/motion/` 不能为空。**4.2 可选结构化策略**：`motion_spec.policies[]` 若提供则每项至少包含 `id`、`purpose`、`trigger`、`from_state`、`to_state`、`timing`（`mode` 为 `platform_default` 或 `custom`；custom 需 `duration`+`easing`，platform_default 需 `reason`）、`interrupt`、`lifecycle`、`reduced_motion`、`platform_default_applicability`、`verification`；不强制每个动作建策略，普通共享规则文档/对象仍合法。校验只检查显式声明的字段与冲突，不用自然语言正则判断“动效等价”。SG6 中覆盖 Motion Craft / `motion_spec` 的 PASS 需要 `screen_recording` 或 `motion_keyframes`；触觉需要 `haptic_observation`（N/A 须具体理由）；行为类 Intent 的 PASS 还需至少一种动态原生证据（`screen_recording`/`motion_keyframes`/`runtime_observation`/`haptic_observation`），静态截图不足以证明行为变化。静态截图、HTML 动效录屏或点击 JSON 不能替代原生真机动态证据；动效修复按 `polish-loop.md` §8 区分六类根因并绑定新候选复验。

---

## 10. 反模式

1. 为动画而动画：每个元素都淡入、每个按钮都弹跳。
2. 全屏 cross-fade 代替方向性转场，空间关系丢失。
3. 动画锁输入：用户必须看完才能继续。
4. 1s 以上的 UI 转场；用慢动画伪装性能差。
5. 无限循环装饰动画（光晕、粒子、渐变流动）抢注意力。
6. 用动画掩盖加载失败或假进度。
7. 共享元素中途换图/换尺寸，产生跳变。
8. 忽略 `prefers-reduced-motion`；或把“减少动态”做成整个 App 不可用。
9. 动画 `box-shadow`/`filter`/`width` 导致掉帧。
10. 一次操作触发多层庆祝（震动 + 粒子 + 音效 + 全屏遮罩），把反馈变成打断。


## 11. 失败处理

| 情况 | 处理 |
|---|---|
| 动效缺失或只有全屏淡入 | 按本文补反馈/方向/共享元素；静态截图不能补证，必须重录/重验 |
| 减少动态未实现 | 按无障碍缺陷修；不把「关掉所有动效」当作降级完成 |
| 动画锁输入 / 假进度 | 按重要缺陷修；用动效掩盖加载失败属致命缺陷 |
| 只有静态截图证明动效 | 不得写 PASS；补录屏或连续帧，并记录首/中/末帧 |
