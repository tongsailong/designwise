# 验证：设计稿、HTML 原型与原生 App 的证据链

> **读这份文档的时机**：SG3 设计稿创作、SG4 还原基线、SG5/SG6 原生实现要判「这版能不能过」、或验证工具本身可疑时。
> **一句话立场**：**没跑过的不能叫通过；跑过但没断言的只能叫观察。** 核心验收规则以 `SKILL.md` SG6 为准；**完整真机验收矩阵以本文 §8 为准**，`app-visual-workflow.md` 只给空白表模板。本文给命令、判据与能力边界。

---

## 0. 先验证你的验证工具

**在相信任何渲染结果之前，先确认渲染器本身能正确渲染。**

- 截图必须来自真实渲染（`check-ui.mjs --shot` / 真机截图），**缩略图、设计稿预览、源码推断都不能当验收依据**。
- 怀疑是工具问题时做**对照实验**：拿一个已知正确的同类页面/同类设备截图过同一条链路，看是否同样异常。
- 渲染器骗得了眼睛，骗不过计数：文字逐字比对（`re.sub(r'\s+','')` 后相等）、元素数量比对，作为机械兜底。

---

## 1. UI 验收硬门（HTML 与 Android 分开判）

门槛来自项目规格（项目 `AGENTS.md` / design spec / `direction-approved.md`）。项目更严取更严；**执行方不得为了让测试通过而下调门槛**。

| 项 | HTML 原型（CSS px） | Android 原生（dp / 真机） |
|---|---|---|
| 触控目标 | `getBoundingClientRect` 覆盖 `button, a, input, textarea, select, summary, [role=button], [onclick]`；阈值按项目规格，无规格时按目标平台取 **Android 原型 ≥48 CSS px / iOS 原型 ≥44 CSS px** | `adb shell wm density` 取密度，`uiautomator dump` 读 bounds 换算 **dp**；实际可点区域 ≥ **48×48dp** |
| 字号 | 叶子文本节点 computed `font-size`：正文 ≥14、标签/注释 ≥12，两档分别跑（见下方命令）；`1.0 / 1.3 / 1.6 / 2.0` 各跑一次（项目有规定按项目，更严取更严） | `sp` + 系统 `fontScale`；真机调大字体后复看关键屏；设备只支持到 1.6 时 2.0 标 `NOT TESTED` 并说明 |
| 对比度 | `scripts/check-contrast.py` 三档（装饰项单独标注） | 同一 token 值；关键项用真机截图复核 |
| 横向溢出 | `scrollWidth <= clientWidth + 1` | 真机确认无截断、无被导航栏/键盘遮挡 |
| 交互 | 真实点击/输入 + 结果断言；控制台 0 error、0 未捕获异常 | 真机点击/返回/滚动；崩溃、ANR、回退栈证据 |
| 动效 | `check-motion.py` 静态事实（token/减少动态/超长/布局属性）+ 录屏/连续帧证明转场与反馈 | 真机录屏；减少动态设置下复看；帧率与卡顿记录 |
| 路由 | 每个入口到非空屏，返回路径可达 | 系统返回键与页面返回行为一致 |

🔴 **CSS px 不能直接证明 Android 48dp**：`check-ui.mjs` 报的是 CSS px；只有页面按设计宽度 1:1 渲染时数值才可作**近似**。密度、字体缩放、系统栏 inset 都会改变真实 dp。**HTML 检查通过不得写成「Android 48dp 合规」**；原生必须按右列验证并留真机证据。

```bash
# 页面级客观采集：触控/字号/对比度/溢出/破图
# ① 正文档（默认 14）：正文、列表项、说明文字都不得低于此值
node scripts/check-ui.mjs --url <file:///...> --tap 48
# ② 标签档（12）：只在 ① 报出 12–13px 的文本时复核，确认它确实是标签/注释而不是正文
node scripts/check-ui.mjs --url <file:///...> --tap 48 --font-min 12
# 非产品文本（设备状态栏/导航条，由设备框渲染）单独排除，命中项会写进 JSON 的 font.ignored
node scripts/check-ui.mjs --url <file:///...> --tap 48 --font-ignore '[data-dw-chrome]'
```

**两档的关系**：② 通过只证明「没有低于 12 的文本」，**不构成正文 ≥14 的证明**；① 报出的正文级失败不得用 ② 洗掉。**低于 12 一律不合格**，不存在「标签可以到 11」的档位。正文档与标签档的实际判定要在报告里分开写（`fontMin` 与报出的文本清单一起留档）。

🔴 **非产品文本不计入产品字号，但不得用「下调全局阈值」处理**：设备状态栏、电池百分比、导航条由 `assets/*_frame.jsx` 渲染，属于设备外框而不是产品文案（`batteryText` 本身就是 11px）。这类文本用 `--font-ignore <选择器>` 排除——脚本会拒绝 `--font-min < 12`，并把命中的选择器与文字回传到 `font.ignored`；报告里必须列出排除项，**只写「阈值 11 通过」不成立**，因为它同时也放过了 11px 的产品正文。

**边界**：只检查当前 URL 的可见状态；弹层、空态、错误态、折叠区要先导航/展开，或用项目交互脚本覆盖，不能只看首页。

**历史原型（本规则生效前产出）实测不通过时按发现记录**：写进报告并标注产出时间，不追认为通过，也不为消红下调阈值；只有该原型仍是当前任务的交付物时才做字号定向修复（直接改字号，不重跑整套流程）。

### 1.1 设计体检（客观项）

| 检查 | 结果形态 | 说明 |
|---|---|---|
| 图片加载失败 | 🔴 红灯（`images.broken`，退出码 1） | `complete && naturalWidth > 0` |
| 文字/背景计算对比度 | 🔴 红灯（`contrast.failures`） | WCAG 公式；正文 ≥4.5:1，大字 ≥3:1 |
| 对比度无法判定 | 🟡 黄灯（`contrast.unknown`） | 文字压在渐变/图片上——必须人工或 DevTools 读实测值 |
| 相对路径引图 | 🟡 黄灯（`relative-asset`） | 单文件交付会 404；多文件确认整目录一起交付 |
| 外观指纹撞族 | 🟡 黄灯（`design_lint.py ledger check`） | 只提示，见 `references/design-research.md` §5 |

**分工红线**：

- 脚本只出事实，不出结论——「焦点是否在核心任务」「视觉噪音是否过多」交 `references/critique-guide.md`。
- 黄灯不改变退出码，**不能为了全绿去改设计**。
- 图标/边框/分割线归「重要图形（≥3:1）」还是「纯装饰」，脚本不判，人工按 `content-guidelines.md` 三档归类。

### 1.2 业务断言必须独立推导

- 测试从**规格 + fixture** 重算期望值，**不得复制 UI 里手写的顺序/数值/文案**当预期。
- 至少一条断言验证「DOM 顺序 / 数值 = 规格重算结果」，而不只是「两种排序不同」。
- **UI 自报的「通过」不能替代项目级断言**：等级、排序、金额、日期等业务结果必须独立重算。
- 门槛与规格冲突：先改规格或报告，**不静默降阈值**。

### 1.3 机械通过 ≠ 设计通过

`check-ui` / 对比度 / 动效静态检查全部绿灯，只说明「没有坏」，不说明「设计对了」。SG3 生成设计稿只按真实作品评审视觉创作与方向；SG5–SG6 必须用**当前原生候选的真实像素单屏与连续交互/设备证据**做同条件评审（`critique-guide.md`「设计稿与原生切片评审」），并用原版/竞品、选定设计稿/还原基线与新版真机三组真实证据判断落地。**不得把脚本退出码 0 写成设计验收通过。**

### 1.4 测试能力边界（哪些结论不能由哪类证据得出）

| 结论 | 单测/契约测试能证明吗 | 需要什么 |
|---|---|---|
| 业务结果（等级、金额、连续天数、排序） | **能**，且必须独立重算 | fixture + 规格重算的断言 |
| 渲染几何（溢出、错位、遮挡） | **不能** | 真实渲染截图（多档）或真机 |
| 绘制层级 / 谁盖住谁 | **不能** | Canvas/自定义 View 的层级核验 + 截图 |
| 裁切与可达性（关闭按钮、键盘遮挡） | **不能** | 最大字号渲染 + 点击路径 |
| 图标/文字颜色实际呈现 | **不能**（只能证明传了值） | 截图取色或 DevTools 实测 |
| 交互可用（能点、有结果、可返回） | **不能**（除非真跑 UI） | `check-ui.mjs --click/--expect` 或真机点击 + 断言 |
| 设计质量（层级、气质、方向一致性） | **不能** | 逐屏看图 + 判据评审 |

**这张表是 D10 类"2742 个测试全绿但几何仍错"的对策**：测试数量不能替代渲染证据；也不能用"契约测试锁住了"当设计不落地的理由。

---

## 2. HTML 原型验证清单

每次产出 HTML 后，按受影响范围执行（局部迭代只跑受影响屏/状态，阈值不变）。项目硬性验收更严时从项目要求。

### 2.1 渲染与控制台

```bash
node scripts/check-ui.mjs --url "file://$PWD/prototype/index.html"
```

用本机 Chrome/Chromium + Node ≥22（CDP）打开真实渲染，采集控制台错误、未捕获异常、溢出、触控、字号、图片完整性与对比度。**白屏必然有控制台错误**，先看错误再谈视觉。退出码 1 = 有阻塞项，0 = 本次采集全过（**不等于设计通过**）。

### 2.2 多视口

App 原型按目标机型宽度抓，不按桌面断点。`check-ui.mjs` 一次只跑一个视口，用循环逐档跑，每档留基准图：

```bash
for wh in 360x800 390x844 412x915 768x1024; do
  node scripts/check-ui.mjs --url "file://$PWD/prototype/index.html" \
    --width "${wh%x*}" --height "${wh#*x}" --shot "prototype/screenshots/$wh.png"
done
```

### 2.3 交互

静态截图看不到 Tab 切换、弹层、选中态。**每条关键交互都要「动作 + 结果断言」**：

```bash
node scripts/check-ui.mjs --url "file://$PWD/prototype/index.html" \
  --click "#tab-profile" --expect "#profile-panel" \
  --click "#tab-home" --expect "#home-panel" \
  --record prototype/motion-frames
```

- `--click` 用真实指针事件（CDP `Input.dispatchMouseEvent`）点元素中心；`--expect` 紧跟其后，断言**点击造成了可观察状态变化**：目标由不可见变可见，或文本 / aria 与 `data-*` 状态 / URL 发生变化。目标点击前已可见且状态未变即判失败（那只能证明元素在）；确需只断言存在时显式加 `--allow-static-expect`，JSON 里记 `change: "static"`。任一失败、或点击期间出现新异常/控制台 error，退出码为 1。
- `--record <dir>` 用 CDP screencast 落连续 JPEG 帧，取首/中/末帧作动效证据；不依赖 Playwright。**没有断言的录制不能作为「交互正常」的证明。**
- 录屏只作动态证据；功能结论仍以断言为准。
- `--reach <选择器>` 断言关键控件**滚动后真的够得着**：滚到视口中心后必须完整入视口，且中心点经 `elementFromPoint` 命中的是控件本身或其子节点（被固定底栏/悬浮按钮/弹层接走指针，或控件 `pointer-events:none` 由父节点接走，都算未命中）。用于长表单底部的提交按钮、最大缩放档（`?fs=2.0`）下的主操作、固定栏上方的控件。**元素在 DOM 里、截图里有，不等于用户点得到**；失败进阻塞项（`reach`），`error` 写明「未完整入视口 / 被遮挡（covering）」。默认不启用，按页面结构显式调用。

### 2.4 状态覆盖

至少覆盖：默认、加载、空、错误、数据不足；输入类页面加键盘弹出、校验错误、提交中、提交失败。只截首屏等于没验。

### 2.5 产物一致性自检（只读，不替代设计判断）

```bash
python3 scripts/check-deliverables.py --task-dir design-demos/<task> --stage 6
python3 scripts/check-deliverables.py --task-dir design-demos/<task> --stage 3 --skip-artifacts   # 局部迭代：只校验已存在记录
```

检查：阶段产物是否存在（`product-research.md`/`art-direction.md`/`design-system.md`；HTML 原型按需不强制）、`product-research.md`/`art-direction.md` 的具体可核来源引用（真实本地路径/合法 URL/`file:line`/摘要，拒绝仅时间或不存在路径）、`art-direction.md` 默认答案测试、`design-system.md` 逐项关键页/状态视觉还原基线（id + 路径 + 匹配 sha256，不被其他正常项掩盖）、`asset-manifest.json`（有素材才必需）、`directions.md` 候选设计与 Prompt/meta（`designwise-image-meta/v1`、status ok、request_id、prompt_sha256、model）/sha256 是否绑定真实成功生成、同作品不得跨方向复用、`direction-approved.md` 路径与 sha256 是否对应真实文件、是否记录了用户选择原话或合法豁免（局部复用只认可实施且自洽的采用/融合记录）、基线状态是否合法（实施基线唯一性**按当前任务判定**）、`asset-manifest.json`（复用 `asset_manifest.py verify`）、`prototype-notes.md` 记录的截图指纹、**`coverage.json` 结构与枚举**（id 唯一、`deferred-native` 有理由且 `native_verify=true`、`not-tested`/`fail` 有说明、`defects` 的条目合法且 `fixed` 带复验版本、地图与 coverage 的 id 集合一致、SG5 原生适用目标集合与代表切片证据）、SG6 是否分开给出双验收结论。退出码 0 只表示**机械一致**：一致 ≠ 设计通过，脚本不判断语义、不裁定对比度例外、不按修改时间猜「过期」；发现不一致由执行方改产物或记录，脚本不改任何文件。

### 2.6 动效与体验状态

```bash
python3 scripts/check-motion.py prototype/index.html            # 静态事实：token/减少动态/超长/布局属性
python3 scripts/check-motion.py prototype/index.html --strict   # 高风险：warning 也阻断
```

- **必须可演**：按压/选中反馈、tab 切换、弹层开合、加载、结果反馈、页面转场；每个关键交互都要有“动作 + 结果断言”。
- **必须看动态证据**：录屏或首/中/末连续帧；静态截图不能证明转场方向、可中断、时长与减少动态。
- **中断与重复**：转场中返回、快速连点、切 tab、下滑关闭；以最后一次操作为准，不叠加、不卡死。
- **减少动态**：模拟 `prefers-reduced-motion: reduce` 后复跑；位移动画与循环应消失或大幅减弱，功能仍可用。
- **状态叙事**：空/加载/错误/离线/权限/锁定/完成逐项可达；失败可重试/回滚；返回保留筛选、滚动与输入。
- **边界**：脚本只采集静态事实；动效是否服务体验、时长是否合适，由 `motion-design.md` 与真实录屏评审判断。

---

## 3. 截图与基准图

```bash
node scripts/check-ui.mjs --url "file://$PWD/prototype/index.html" --shot prototype/screenshots/p1.png
node scripts/check-ui.mjs --url "file://$PWD/prototype/index.html" --shot prototype/screenshots/p1-full.png --full
```

- `--shot` 截当前视口，`--full` 截整页；与 `--click` 同用时截点击后的状态，用于状态闭环证据。
- 单元素截图或 2x 图用 DevTools 或系统截图；**不得用源码推断代替真实渲染**。
- 基准图（`handoff/baselines/`）与页面/状态一一命名，来自真实渲染。
- 发给用户时用 Markdown 图片引用或绝对路径链接；远程协作者需要链接时由用户用自己的图床，**不上传非公开内容**。

---

## 4. 常见问题排查

| 现象 | 先查 |
|---|---|
| 白屏 | 控制台错误；React/Babel 版本与 integrity；`styles` 命名冲突；跨文件组件是否 export 到 `window`；JSX 语法（用非压缩 babel 复现） |
| 动效卡顿 | DevTools Performance；layout thrashing；动效优先 `transform` / `opacity` |
| 字体不对 | `@font-face` 可访问性、fallback、中文加载策略 |
| 布局错位 | `box-sizing`、reset、DevTools gridlines |
| 与基准图不一致 | 先确认截图尺寸/比例一致，再比对六项（`references/design-handoff.md` §6.1） |

---

## 5. 原生端验证

- **真机（尤其 MI 6）装包只用** `~/.zcode/skills/app-testing/runtime/mi6-verify/adb-auto-install.sh`；**禁止裸 `adb install`**；多台设备在线即停。模拟器不套用 MI 6 入口，用其受控安装方式，并在证据里写明是模拟器、系统版本与渲染条件。
- 证据：安装成功、冷启动、首屏截图、关键流程操作截图/录屏、`logcat` 无崩溃/ANR。
- 字体缩放、深色模式、系统返回、安全区（刘海/手势条/键盘）逐项在真机看。
- 设备不在线 → 标 `PARTIAL`/`BLOCKED`，**不写成通过**。
- **构建/安装/启动成功不等于设计落地**：必须逐页说明结构、层级、交互如何实现或有依据保留，并用原版/竞品、选定设计稿/还原基线（必要时的交互原型）与新版真机三组真实证据检查（`app-visual-workflow.md` SG5–SG6「Intent-to-Code 落地映射」）。只看首页不能推断次级页已落地。
- 旧版基线缺失先复用既有截图/记录；**不得为补基线擅自降级安装、清数据或恢复旧包**；仍缺证如实标注。

### 5.1 工程验收与设计验收分开

同一份 `verification-report.md` 给两条结论：工程验收（功能/业务规则/测试/构建/真实运行）与设计验收（产品目标/`P*`/`S*`/`X*` 完整/原则/原型意图/真机体验/四方对照）。**两项都达标才是整体 PASS**；一条未达标但可修 → `PARTIAL`。不得用代码修改量、视觉变化百分比、页面改动数量或测试数量替代设计结论。

**跨页一致性是设计验收的一行结论**（不新增评分）：引用 `native-composition.md` §7 八轴，列代表页面与状态、必须保持的意图、可适配项、实际差异及原因、证据；单页变更只查受影响的共享组件。逐页合格但拼不成一个系统按重要缺陷处理；有理由的平台差异不算缺陷。

### 5.2 四态定义（每一项只能落一个）

| 状态 | 含义 | 必须附 |
|---|---|---|
| **PASS** | 本轮真实证据证明条件成立 | 证据路径/操作路径/设备与构建信息 |
| **FAIL** | 证据证明不成立 | 现象、位置、严重度、修复方向 |
| **NOT TESTED** | 没有条件或没跑 | 缺什么（设备档位、权限、账号、数据） |
| **N/A** | 项目里不存在或不适用 | 为什么不存在 |

**禁止**：把 NOT TESTED 写成 PASS；把"应该没问题"补位；把上一轮的通过沿用为本轮；把静态截图当成交互验证。

### 5.3 `coverage.json` 交叉核对

验证报告、`coverage.json`、`handoff/` 三者必须一致：

- 每个 `P*`/`S*`/`X*` 在 `coverage.json` 有记录，且 `native` 状态与真机实际一致。
- `device.<scale>` 的取值与本轮矩阵逐项对应；**它只证明该档的布局事实**（裁切/重叠/溢出/字号/热区尺寸），不证明交互可达、内容口径或平台行为。`fail` 与 `not-tested` 必须有说明。
- **已知缺陷不能只藏在 `notes` 里**：交互/内容/平台/视觉缺陷写入 `coverage.json` 顶层 `defects`（`id/item/scale/kind/summary/status`）。`open` 缺陷意味着整体只能 `PARTIAL`，不得写无保留 PASS；`fixed` 必须带复验证据与 `verified_version`（APK sha256 / 构建号 / 提交 / 截图集版本），不能用修复前的旧 PASS 充当复验；`accepted-risk` 只在**确有风险接受决定**（谁接受、接受范围、理由）时使用，不是把未决问题改写成 pass 的通道：未决问题保持 `open`，范围受限或证据不足用 `partial`；`invalid` 表示有反证证明问题不成立、未改代码，必须写 `evidence` 与 `reason`（仅一次未复现不算）。同一 item 可以同时有「布局 pass」与「交互 open」，但报告必须把两者分开写。
- **证据与构建绑定**：`coverage.json` 顶层 `build.id` 指向被测产物；SG5 对标 `reviewed` / `native: done` 项的逐项最低证据存在性仍放宽（有任一真实文件即可），但原生适用目标的 SG5 门另行强制当前构建原生单屏图像 + 同目标 `runtime_observation`（目标集合见 `SKILL.md` §6.3；缺证据报 `coverage-native-review-image-missing`/`coverage-native-review-runtime-missing`，纯 HTML/静态图不能替代）；`device`/`native` 类型的具体验收矩阵证据从 SG6 起要求。**主动声明不享受放宽**：任何阶段把某档 `device` 记 `pass`，都必须有同档 `kind: device` 证据；`scale` 必须在本项 `device` 里声明过；声明 `proof` 的每类都有对应证据。SG6 的 `conclusion` 与缺陷/设备状态一致：`open`、设备 `fail`、`native` 未完成、范围内 `not-tested` 档位或适用设备档位没有一档 `pass` 时不能写 `pass`；**`device` 出现任一 `not-applicable` 档就必须有 `notes` 说明该档（或共同的）适用性依据**，另一档 `pass` 不能代替该理由；全部档位 `not-applicable` 即使有 `notes` 也只说明不适用，同样不能支撑 `pass`。`not-tested` 与 `not-applicable` 都不支撑 pass，但一个表示"本版没验"、一个表示"范围外"，报告要分别写。SG6 保持完整验收门：SG5 代表切片之外的页面、全部核心 Intent 映射与验收证据仍须补齐，不能以 SG5 代表切片通过代替完整验收。**缺陷级 `evidence`/`reason`/`verified_version` 与风险接受决定由人工核验内容，检查器只做字段与非空约束。**
- `deferred-native` 的项在交接里有 `native_verify` 义务，并在真机阶段被验证。
- **报告里的页数、截图数、测试数，必须能数出来**（红线条 12）。
- **SG6 状态自洽**（以 `SKILL.md` §6.3 为准，`check-deliverables.py` 会报错）：`native` 仍为 `todo` 时 SG6 不通过（如实保持 `todo` + 整体 `PARTIAL`，不得改标 `not-applicable`）；`native: done` 必须有非空 `device`；适用档位（除 `not-applicable` 外）没有一档 `pass` 只能支撑 `PARTIAL`，全部 `not-applicable` 需说明依据且不算已验收。

### 5.4 动效与体验真机验证

- **录屏**：进入/返回/弹层/tab/完成态各一段；首/中/末帧随报告归档。
- **减少动态**：系统设置开启后复看关键流程；不得出现位移动画、循环背景或无法操作的降级。
- **触感**：确认/选择/失败有区分；不每次点击都震；关闭触感后功能不受影响。
- **中断**：转场中按返回、快速连点、切后台再回前台；状态不丢、不重叠、不崩溃。
- **体验**：返回保留筛选/滚动/输入；失败可重试/回滚；完成态有下一步；庆祝只对真实成果。
- 设备缺失或无法录屏 → `NOT TESTED` + 缺什么条件，**不得写 PASS**。

### 5.5 Native Craft Acceptance 七维（4.1 起，SG6 必备）

DesignWise 4.1 在覆盖验证矩阵之外，按 **`handoff/native-contract.json` 的 `acceptance`** 对原生实现做七维验收；七维是审查视角，不设平均分，同一义务可关联多维度但缺陷只登记一次（归 `coverage.json` defect ledger）。每条 Intent 的义务结果使用 **`PASS / FAIL / NOT_VERIFIED / NOT_TESTED / BLOCKED / N/A`**；覆盖矩阵的每项仍按 §8 四态记录，两套口径分别服务覆盖项与契约义务。

| 维度 | 必须回答的问题 | 主要原生证据 |
|---|---|---|
| **Visual Craft** | 视觉层级、字体、材质、空间关系、真实像素是否成立 | 真机 `device_screenshot` |
| **Native Feel** | 原生组件、导航、系统返回、系统栏/键盘/insets 行为是否自然 | `runtime_observation` / `screen_recording` |
| **Interaction Craft** | 按压、滑动、手势与即时反馈是否真实可用 | `runtime_observation` / `screen_recording` / `motion_keyframes` |
| **Motion Craft** | 转场、展开、收起、滚动、减少动态是否正确 | `screen_recording` / `motion_keyframes` |
| **Component Craft** | 组件细节、比例、状态与禁用替代是否正确 | `device_screenshot` / `screen_recording` |
| **Accessibility** | 字体缩放、对比度、操作可达性是否达标 | 大字号/对比度/可达性真机观察 |
| **Device Adaptation** | 小屏、密度、系统环境与 insets 是否成立 | 对应设备/档位截图与观察 |

**并行状态轴（每条 Intent 分开记，不得合并成一句「已验证」）**：
- `design_spec_defined`：设计规格是否已定义；
- `html_prototype_verified`：HTML 原型/模拟是否验证（不推出原生已实现或真机通过）；
- `native_implementation_completed`：原生实现是否已完成；
- `device_verified`：是否在真机/真实运行环境验证（`verified` / `not_verified` / `not_tested` / `not_applicable`）；
- `result`：`PASS` / `FAIL` / `NOT_VERIFIED` / `NOT_TESTED` / `BLOCKED` / `N/A`。**允许 `device_verified=verified` 且 `result=FAIL`**（真机已看但质量不达标，保留失败证据与原因）；`FAIL` 必须来自真机已验证，未测不能记 `FAIL`，应记 `NOT_TESTED` / `NOT_VERIFIED` 并写缺口。

**证据绑定与类型限制（5.0 契约 v2，`check-deliverables.py` 机器校验）**：
- 契约 schema 为 `designwise-native-contract/v2`；`designwise-native-contract/v1` 只在显式 `legacy_v1=True`/CLI `--legacy-v1` 下做历史只读解释，不作为新验收依据，也不得把弱旧证据自动升级为 v2 事实。
- 只接受原生证据：`device_screenshot`、`screen_recording`、`motion_keyframes`、`runtime_observation`、`haptic_observation`；`html_render` / `html_screenshot` / `static_analysis` 一律拒绝。
- 每条证据必须绑定 `targets[]`（`{scope, observable}`），其中 `observable` 必须命中该 Intent 冻结的 `observable_pass`；PASS 的 Intent 必须按冻结目标对 `scope::observable` 全覆盖。`scope` 必须属于该 Intent 的 `scope`，否则拒绝（`native-contract-evidence-target-missing` / `-target-mismatch` / `-observable-uncovered`），不能用首页材料证明统计页义务，同一 observable 文本在不同 scope 下也不能互代。结构化单目标证据（`runtime_observation`/`motion_keyframes`/`haptic_observation`）只证明其记录内 `target_scope::observable`，声明多个目标会被拒绝；其余证据声明多个目标时须逐目标给出可解析定位。
- 每条证据还需有任务目录内真实存在且非空的 `path`、`state`（状态/场景/字体档）、`device`（设备/系统）、`candidate`（必须等于 `coverage.json build.id`）。媒体先做内容头/容器预检，再经受信解码（Pillow/ffmpeg/ffprobe）实际读取：截图须可解码为像素，录屏须有视频轨、有效尺寸、可解码帧及所引用时间范围；缺解码能力返回 `capability_missing` 并保持未验证，不退回头部或文件哈希判通过。
- **动态与触觉证据必须是目标绑定的真实观察**：
  - `runtime_observation` 使用 `designwise-runtime-observation/v1` JSON：`candidate`、`device`、`scenario`（含 `target_scope` 独立 token）、`target_scope`、`observable`、`operation`（对象，含 `type` 与具体 `target`/`selector`）、`expected`、`observed`、`before`/`after`（默认要求实际变化，显式 `expect_state_change:false` 才可表达不变）、`assertions[]`（每项 `target` 属目标 scope、`expected`/`observed`/`passed`）；不能只有 `allPass/pass/ok=true`。布尔/数字或相同文本及带 `comparator` 的断言会机械比较，`passed` 与比较结果冲突即拒绝；自由文本主观断言保留人工/GPT。存在任一失败断言却写成功、整体失败与局部成功矛盾或同目标存在成功+失败证据冲突，均拒绝（`native-contract-evidence-outcome-conflict`）；真实未变化 + 明确 FAIL 可作结构有效 FAIL 保存但不能通过。
  - `screen_recording` 必须写 `trigger`；作为过程证据时写 `time_range`（`start_ms < end_ms`），其区间与逐目标 `targets[].time_range` 必须落在实际时长内且端点可解码。
  - `motion_keyframes` 使用 `designwise-motion-keyframes/v1`：`candidate`/`device`/`trigger`/`target_scope`/`observable`/`before_state`/`after_state`（必须不同）/`motion_observed:true`/可选 `motion_type`（transition/transient/rebound/pulse，默认 transition）/`frames[]`（至少 2 帧、有效图片且可信解码、sha256 匹配、`at_ms` 非递减、比较解码像素而非文件哈希）。默认 transition 要求 `before_state != after_state` 且首尾像素不同（同状态过渡须明确声明 transient/rebound/pulse）；transient/rebound/pulse 允许首尾相同但中间帧须有可观察变化；相同像素不同编码拒绝，越界 region、缺解码能力或缺失 `motion_observed` 都不得通过。`motion_observed:false` 是结构有效的“未观察到动效”事实：可作为 FAIL 证据保存，但 `passed=false`，不能支撑 PASS，PASS 记录中出现会触发结果冲突。
  - `haptic_observation` 使用 `designwise-haptic-observation/v1`：真实设备（拒绝模拟器/AVD/simulator 字符串）、`scenario`/`trigger`/`target_scope`/`observable`/`expected`/`observed{perceived,method,system_setting}`/`passed`，可按冻结 `policies[]` 用 `policy_id` 指定策略；按策略 kind 与 `respects_system_setting` + 系统设置推导应触发/应抑制，并与记录 `expected`/`perceived`/`passed` 交叉核对（触发场景和期望值须可解析并与策略对应，未知期望/设置/不可观察方法拒绝）；应触发而未见、应抑制而触发分别形成有效 FAIL，结构/观察未知或模拟器不得通过；截图、录屏、代码调用日志不能证明触觉。
- **合法复用需逐目标定位（按媒体类型）**：单目标证据无需区域/帧拆分；同一证据文件被多个 Intent/目标复用，或单条静态/录屏证据声明多个目标时，每个目标必须有与媒体类型匹配且彼此不同的可解析定位：截图用 `region`（`{x,y,w,h}` 或 `[x,y,w,h]`，整数、不可越出真实像素尺寸，不能用时间/文本 locator）；录屏用 `time_range`（`start_ms < end_ms` 且落在实际时长内、端点可解码）、`segment`/`clip`（含合法时间或帧区间）、`frame_range`（整数/起止对象/非空整数列表，落在实际帧数内）或 `keyframes`（非空整数帧索引列表，落在实际帧数内）。文本 locator、类型错配、空值、越界或未区分定位拒绝（`native-contract-evidence-locator-invalid` / `-evidence-reuse-unlocated`）。同一真实录屏按不同时间段/帧范围合法证明多个目标时允许，不机械要求每个义务独立文件。
- **义务要求按冻结目标绑定**：每条 Intent 的 `evidence_requirements[]` 可带 `targets:[{scope,observable}]`（或 `scope`/`observable` 筛选）限定适用目标；工具按绑定目标逐个核销 `required_types`，缺任一项拒绝（`native-contract-required-evidence-missing`），非法/空/不属于该 Intent 的目标拒绝（`native-contract-required-evidence-target-invalid`），不能用其他目标已有的同类型证据或互换类型抵销。`operation_targets`/`expected_state`/`state_change` 进一步绑定运行观察必须操作的对象、结局状态与前后变化（默认 required，可选 `unchanged`/`not_required`），运行观察需满足对应约束。Intent 可显式声明 `target_pairs` 表示只有部分 `scope × observable_pass` 组合适用；未声明时按完整笛卡尔积要求覆盖，不能用多余目标替代义务。
- **静态截图不能替代动态交互和触觉验证**：Motion Craft / `motion_spec` 需要录屏或关键帧；`haptic_spec` 需要 `haptic_observation`；Interaction / Native Feel / 交互导航域需要运行观察、录屏或关键帧（行为类 Intent 的 PASS 需至少一种动态原生证据）；结构/状态/排版/适配/组件域需要真机截图或动态原生证据；每条 Intent 自己的 `evidence_requirements` 也必须满足。
- `PASS` 必须同时满足：设计规格已定义、原生实现已完成、真机已验证，并有绑定最终候选与目标的原生证据；`NOT_VERIFIED` / `NOT_TESTED` / `BLOCKED` / `N/A` 必须写 reason；`coverage.conclusion=pass` 时任一核心 Intent 非 PASS 即阻断。
- **语义完整性仍由真实评审判断**：结构校验通过、文件存在、截图好看、点击 JSON 成功都不等于原生体验 PASS；不可机械化的视觉/体验事实交给真实图片评审与人工/GPT 判断，证据不足保持 `NOT_VERIFIED` / `NOT_TESTED`。

### 5.6 同条件视觉/交互验收与根因（4.2 P1-8）

**目标**：把“真机看过了”变成可比较、可归因、可复核的专业判断。每项结论必须能回答：评的是哪个设计义务、哪页/状态、哪份候选、什么设备/字体条件、什么证据类型、能证明到哪。

**同条件比较清单（缺项只能作局部参考，不能归因）**：

| 条件 | 必须一致/记录 | 不一致怎么办 |
|---|---|---|
| 设计义务 | 同一 Intent/设计目标与不可变约束 | 不同义务不直接比优劣 |
| 页面与状态 | 同一 `P*`/`S*`/`X*`、同一数据/交互状态；状态轴独立，不按“页面+0 值”强配 | 状态不同改同条件重拍；不可比项分开报告 |
| 数据 | 可比口径与量级；空/0/非零/长值明确标注；不把今日与累计混比 | 说明数据差异，不同数据不作视觉优劣结论 |
| 字体/主题/内容视口 | 字号档（1.0/1.3/1.6/2.0）、深浅色、语言、内容量、视口/设备/密度 | 不同档成对分别比，不跨档推断 |
| 最终候选 | 证据绑定 `coverage.build.id` 与最终 APK/构建 | 旧候选/旧 APK/HTML 只作历史或设计参考，不证明当前真机 |
| 变化变量 | 归因时一次只改一个变量；多区域改动按区域裁切/分别说明 | 同时改数据/字体/设备/内容时报告“不可归因”，重做受控对照 |

**证据类型与证明边界**：

| 证据 | 能证明 | 不能证明 |
|---|---|---|
| 原生 `device_screenshot`（最终候选） | 该帧真实渲染、视觉/布局/层级/字体/适配事实 | 手势、滚动惯性、转场、触感、输入延迟、其他状态 |
| `screen_recording` 真实操作录屏 | 具体操作路径、状态变化、过程、可中断性 | 触感、精确输入延迟、未覆盖状态；仍需绑定候选与场景 |
| `motion_keyframes` 关键帧 | 动画起止/中间状态、方向、连续性 | 完整交互语义、触感、性能；需注明采样与设备 |
| `runtime_observation` 运行观察 JSON | 目标/操作/期望/观察/前后状态与断言的可定位运行结果 | 视觉质量、未断言行为、触感；只有 success 布尔或目标不匹配不算证明 |
| `haptic_observation` | 真实设备上有/无/类型触感、系统设置或无硬件行为（注明设备能力与设置） | 视觉/层级/动效质量；模拟器/截图/录屏/代码日志不能证明触觉；无触觉硬件时保持未验证 |
| 平台/设备信息 | 系统版本、密度/字号、权限/设置、测量条件 | 其他机型/系统版本普适 |

- **不把推断当事实**：单帧看到底部内容被栏遮住，不能断言永久遮挡/滚动 bug；必须有滚到底/连续滚动或可达性证据。截图看到统计顺序，不证明统计逻辑错；需真实数据/切换观察。看到 0% 轨迹发光点只能证明装饰位置，是否被误读需用户/行为证据或标为推断。
- **不按数量判质量**：截图数、录屏时长、差异百分比、测试数不能替代设计结论；七维是观察角度不是 7×N 评分表。
- **不通过假 PASS**：旧候选、HTML 渲染、静态截图证明动态/触感、点击 JSON 证明触觉、缺条件写“应该没问题”都不允许；缺失保持 `NOT_VERIFIED`/`NOT_TESTED`，有失败证据记 `FAIL`。

**专业原生评审问题（SG6 Visual Craft / Native Feel / Interaction/Motion Craft）**：

1. 是否仍有网页/模板感（营销 hero、等权卡片墙、桌面 dashboard、全屏胶囊堆叠、无意义装饰）？
2. 主视觉/核心对象是否一眼可识别？读数、目标、控制、结果、地点/进度的空间关系是否成立？
3. 空间层级、容器语义、组件比例是否服务任务？首屏主角与主动作是否清楚？
4. 字体/数字/图标是否精修（中英基线、单位从属、等宽数字、0/长值/大字体、网格/线宽/光学居中）？
5. 按压/抬起/取消/长按/滑动/返回/滚动是否自然？热区与视觉区、重复触发、上下文保留是否有运行证据？
6. 动效是否连续、时序可理解、可中断/取消/重复、尊重减少动态？前后台恢复是否正确？
7. 设计意图是否保留，是否出现“样机好看、真机粗糙”？
8. 是否真实改善了旧版/目标问题，还是只换 token/装饰？

**根因六类与路由（同一缺陷只登记一次，写入 `coverage.json` defect ledger 的 `root_cause` 可选字段）**：

| 根因 | 判定线索 | 路由 |
|---|---|---|
| `product_design` | 产品任务/信息架构/用户价值本身未定义清楚 | 回 SG0–SG1 澄清产品事实与任务关系；交用户决定重大取舍 |
| `visual_language` | 任务关系成立但构图/材质/字体/颜色/图标语言仍模板化或难读 | 回 SG1–SG3 重做视觉语言与构图，不在 SG5 堆装饰 |
| `interaction_design` | 前/中/后、手势/返回/滚动/弹层/状态连续性规格缺失或设计不合理 | 回 SG2/SG3 修正交互与契约，重验受影响义务 |
| `native_handoff` | 冻结契约/七件套自相矛盾、意图不可执行或遗漏关键约束 | 回 SG4 统一真源并更新契约/交接，旧冻结版本失效 |
| `native_implementation` | 契约意图成立，但原生结构/组件/交互/动效/触感/适配未实现或实现错误 | SG5 在原生工程修复（ZCode 自主选型），新候选真机复验 |
| `platform_device_adaptation` | 契约成立且实现按意图，但特定系统版本/ROM/字体/权限/硬件行为导致偏差 | 做平台适配或记录允许偏差；影响范围外的不得冒充通过 |

**关键分流**：如果原生实现**忠实履行了冻结契约**，真机仍明显网页化/模板化/缺乏产品表达，不得在交接层再加字段或要求实现端“美化”；按 `visual_language` / `product_design` / `interaction_design` 回 **SG1–SG3 重新思考视觉语言或交互范式**，产出新设计再进入交接与复验。缺证只补证，不猜根因。

### 5.7 统一证据事实与工程交叉核验（5.0）

**统一证据事实**（`scripts/evidence_facts.py`，被 `native_contract.py` 与 `check-deliverables.py` 共用；不另建追踪报告）：
- 媒体事实分层：头/容器只做格式预检；验收媒体验证经 Pillow/ffmpeg/ffprobe 实际解码，图片/录屏头部合法但不可读、录屏无视频轨/无可解码帧、关键帧仅改编码同像素均拒绝；缺解码器显式报告能力缺失而非通过。
- 旧 `check-ui.mjs`/`coverage` 运行记录也走同一事实校验：必须显式给出布尔总体 `allPass` 或 `pass`（只有 `ok:true` 不推断总体成功），存在任一失败断言、无可定位目标、整体 `pass:false`/`not ok`、总体与局部字段矛盾均拒绝；`allPass:true` 但没有可定位断言不算证明。旧 v1 只读解释不能提升为新 v2 验收通过。
- 新原生动态证据使用上面的结构化 JSON，不靠单一 success 布尔；`evidence_facts` 与契约校验共用同一目标/状态/断言判定。
- 证据文件、候选、设备、页面/状态、目标、断言、时间范围与最终结论形成可追溯链：`原目标 → Intent → 页面/状态/交互 → observable_pass → 工程实现 → 真实证据 → 最终候选/设备 → 验收结论`；同一事实只保留一处底层校验，不新增平行报表。

**Intent→工程交叉核验**（`scripts/impl_crosscheck.py`，SG5/SG6 实际源码检查）：
- 工程侧必须给出 `implementation.project_root`（或 CLI `--impl-root`）与 `implementation.baseline_ref`（或 `--impl-base-ref`）；缺现场/基线时 fail closed（`native-contract-engineering-site-missing` / `-engineering-baseline-missing`），不能只凭执行者声明通过，也不能伪造成功。
- 每条核心 Intent 的 mapping 需有 `code_refs[]`：`path`（相对 project_root，真实存在、非空、非文档/媒体文件）、`line`（有效行号，行区间不能只覆盖注释/空行）和/或 `symbol`/`anchor`（非注释源码中的完整 token，XML anchor 展开容器块，symbol 展开声明块）；多定位字段须相互重叠；`implementation_location` 须给出与 `code_refs` 对应的真实路径，共享/辅助实现变化须显式列入。支持 XML、Compose、自定义 View、共享组件、资源继承与动态布局，不强制每个页面文件都改。
- 基线查询区分三态：存在且可读 / 确认不存在 / 未知或读取失败；Git 超时、OSError、非零返回均为未知，`native-contract-baseline-read-failed` 且不得计入 changed/new，`facts.verified` 与整体错误一致。
- `change_type` 与 git 基线事实交叉：
  - `new`：基线中确认不存在该文件，或已有文件中声明位置/实现单元在基线不存在（`unit_new`）；已存在同一单元声明 new 拒绝；
  - `adjusted`：基线存在且声明位置相对基线发生语义变化（同文件其他位置变化、纯注释/内联样式/样式资源变化都不算声明位置修改）；
  - `reused`：基线存在且声明位置未变，需 `reuse_justification`；结构/行为 Intent 要求变化时复用未变实现拒绝（`native-contract-change-not-observed-in-source`）。
- 核心 Intent 的 `required_change` 为 `structure`/`behavior`/`structure_and_behavior` 时，至少有一条实际变化的非皮肤语义源码/资源引用；只改 `colors.xml`/`themes`/`dimens`/`styles`/字体/tokens 等皮肤路径、源码内颜色/字号等样式参数、注释或文档而宣称结构重建会报 `native-contract-skin-only-source-change`、`native-contract-code-ref-not-implementation` 或 `native-contract-required-change-not-observed`。**不以 diff 行数、组件数量或代码量判断设计完成**；页面未改但共享组件真实重建可合法通过，但须在 `implementation_location`/`code_refs`/`mechanism` 显式声明共享实现与页面关联。
- 平台差异/允许偏差需有 `deviations` 依据；真实结果 `FAIL` 合法保留（`device_verified=verified` + `result=FAIL` + 证据），不因实现不达标伪造成 PASS。

---

## 6. 验证=设计师的第二双眼

AI 生成的界面经常：看起来对但交互有 bug；静态截图好但滚动错位；宽屏好看但窄屏崩；深色模式忘了测；改了一处没测其他状态。

**最后 1 分钟的验证可以省 1 小时的返工**；但验证也不是无限循环——定向修复后按缺陷影响面复验，不重跑整个设计流程。

---

## 7. 受控前后对照（改版必须能归因）

**目标**：证明「差异来自本次改动」，而不是设备、字号、主题、数据或滚动位置变了。

### 7.1 条件清单（前后各一份，逐项相同）

| 条件 | 记录内容 | 不同怎么办 |
|---|---|---|
| 设备/渲染环境 | 型号或模拟器 AVD、Android/API、构建指纹 | 不同 → 不能直接归因，改同条件重拍 |
| 构建 | APK/产物 sha256、versionName、构建类型 | 必须不同（这是自变量）；记录清楚 |
| 分辨率/密度 | `wm size` / `wm density` | 不同 → 无效对照 |
| 字体比例 | `font_scale`（1.0/1.3/1.6/2.0） | 每档单独成对 |
| 主题/语言 | 深/浅色、locale | 不同 → 无效对照 |
| 数据 | 同一批步数/记录状态；注入方式与命令 | 不同 → 无效对照 |
| 页面状态 | 滚动锚点、弹层开合、计步开关、加载完成 | 不同 → 无效对照 |
| 动效 | 动画已停（或固定首/中/末帧） | 抓拍时机不同 → 重拍 |

把清单写进 `verification-report.md` 或 `baselines/manifest.md`，不要只写在聊天里。

### 7.2 基线先于改动

- **改动前**保存同条件基线：截图 + sha256 + 条件清单 + 取图命令。
- 需要确认「基线本身可复现」时，用未改动产物再渲染一次并比对哈希；**状态栏时间、通知图标等非确定区域
  先遮罩或裁掉**，不把整图哈希当唯一门槛。
- 基线缺失时先复用既有真实截图，并注明其条件；**不得为补基线降级安装、清数据或恢复旧包**。

### 7.3 一次只改一个变量

- 一个缺陷 = 一个改动 + 一组前后对照；同时改周区、首屏环和文案会让归因失效。
- 若一次构建包含多个区域改动，按**区域分别裁切**对照，并各自写「预期变化 / 实际变化 / 其他区域未变」。
- 先写预期（例如「柱区高度减少 40dp，今日数字不变」），再看图；避免看图后编解释。

### 7.4 证据能证明什么

| 证据 | 能证明 | 不能证明 |
|---|---|---|
| 同条件前后截图 | 该状态下的视觉表达与布局事实 | 交互可用、性能、其他字号/机型 |
| 录屏/连续帧 | 动效方向、时长、中断 | 长时稳定性、真实用户理解 |
| `uiautomator` bounds | 控件位置/尺寸/可达性 | 视觉质量、遮挡的视觉严重度 |
| 模拟器截图 | 真实 Android 渲染与布局 | 厂商 ROM 差异、真机性能、传感器行为 |
| 真机截图 | 目标设备上的真实渲染 | 其他机型/系统版本普适 |

**模拟器、原型、真机三种证据不得混称**；报告里分别写清环境与结论边界。

### 7.5 复验与收口

- 修复后重渲染**同一条件**，与基线并排；差异必须能指认到改动。
- 回归检查：未改区域与基线一致（允许系统栏时间等非确定差异）；不一致就说明原因。
- 复验通过才把缺陷标 `fixed`，并写 `verified_version`（APK sha256/构建号）与截图路径。


---

## 8. 真机验收矩阵（SG6）

每项只能是 **PASS / FAIL / NOT TESTED / N/A**，且必须有本轮真实证据（截图/录屏/日志/操作路径）；未测写 `NOT TESTED` 并说明缺什么条件。**范围内仍有 NOT TESTED 项时整体结论只能是 PARTIAL，不得写 PASS；不得把没验的场景写进 PASS。**

| 维度 | 判据 |
|---|---|
| 方向一致性 | 真机画面继承 `direction-approved.md` 的视觉意图，不只继承结构 |
| 布局与信息层级 | 首屏主角、导航、区块比例与基准图一致；无溢出/遮挡/错位 |
| 字体与排版 | 字号层级成立；`1.0/1.3/1.6/2.0` 各档不截断不重叠（项目更严取更严） |
| 色彩与对比度 | 正文 ≥4.5:1、重要图标/图形 ≥3:1；逐对实测 |
| 素材 | 与清单一致；无拉伸/错图/低清；裁切焦点正确 |
| 状态 | `P*`/`S*`/`X*` 每项有真实呈现；空/加载/错误/数据不足齐全；**核心任务状态闭环走通，失败有恢复路径** |
| 真实业务数据 | 数值与文案等于产品真实口径（含出处一致）；幻觉数据为 0 |
| 触控与交互 | 触控目标达标；关键操作可完成；无死控件 |
| 平台规范 | 系统栏、返回、权限、深色模式、首次启动、权限拒绝/永久拒绝 |
| 原生平台语法 | 导航模型、密度、触控反馈、组件行为符合平台；无网页式卡片堆/胶囊堆/桌面布局 |
| 视觉深度与跨页一致性 | 表面层级、材质逻辑、光影方向成立；页头/间距/强调色/图形语言跨页一致 |
| 动效与反馈 | 关键交互有反馈；转场方向正确；可中断；时长/缓动符合 token；减少动态生效 |
| 体验状态与转场 | 数据/交互/转场状态完整；失败可回滚与重试；完成态有下一步；无假成功 |
| 体验叙事 | 跨页上下文保留；完成态有去向；庆祝只对真实成果；节奏不每页高潮 |
| 性能与稳定性 | 启动与关键流程无崩溃/ANR；可测卡顿有记录 |
| 设计意图落地 | 核心信息层级、布局、视觉语言、交互意图按 `handoff/` 实现；平台适配有据；brief 的信息优先级与原则转译在真机上可指认 |
| 旧版对照与改善 | 相对旧版有实质改善；缩水、结构回退、视觉失真已判定；保留项有依据 |

**矩阵按本次改动范围取行与档位**：未受影响的维度可引用上次有效证据并注明复用；受影响与新增项必须有本轮真实证据，复用不等于免检。**不得用代码修改量、视觉变化百分比、页面改动数量、测试数量替代设计成功。** 结论只能是 **PASS / PARTIAL / BLOCKED**。发现偏差 → 定向修复（只改被点名项）→ 复验受影响条件，不推倒重来。重要视觉偏差且现有判据无法定性时，可按 `design-review-handoff.md` 做可选认知咨询，咨询不改变真机 PASS 判定。

---

## 9. 失败处理与验收缺口

| 情况 | 处理 |
|---|---|
| 评审不可用（无真实设计稿/无原生像素与运行证据） | 不得声称 SG3/SG5 通过；先补真实作品或原生证据，或如实标注缺口并保持 `PARTIAL` |
| 候选已变但沿用旧评审/旧证据 | 旧记录标注历史或重新评审；`review.candidate` / `evidence.build` 必须等于本版 `build.id` |
| 旧版基线缺失 | 复用既有截图/记录；**不得为补基线擅自降级安装、清数据或恢复旧包**；缺证如实标注 |
| 原生工具链/真机不可用 | 设计交付照常，原生实现与真机验收标 `PARTIAL` / `BLOCKED`，写明缺什么 |
| 未测试项留在范围内 | 写 `NOT TESTED` 与缺什么条件；整体不得写 `PASS`，只能 `PARTIAL` |
| 只凭源码/静态图宣称通过 | 按红线条 1 判缺陷；补真实渲染/真机/录屏证据，不能用推断补位 |
| `native-contract.json` 缺失/未冻结/缺核心 Intent/无理由 N/A | SG4 起缺失或 SG5 未冻结直接阻断交接；补契约并重跑 `check-deliverables.py`，不得用 HTML/展示板占位 |
| 真机已验证但原生体验不达标 | 如实记 `device_verified=verified` + `result=FAIL` + 失败证据/原因，不改成 PASS；按 `polish-loop.md` 归因修复并绑定新候选复验 |
| 只有静态截图、HTML 截图或点击 JSON 想证明动效/触感/交互 | 机器拒绝（`native-contract-required-evidence-missing` / `native-contract-html-not-native-evidence`）；补录屏、关键帧、运行观察或触觉观察 |
| 同条件不一致却宣称“新版更好” | 对齐设计义务/页面状态/数据/字体/设备/最终候选；不可比部分标局部参考或重拍，不归因 |
| 真机忠实履行契约仍明显网页化 | 记 `visual_language`/`product_design`/`interaction_design`，回 SG1–SG3 重思构图/交互范式，不在交接层加字段或让实现堆装饰 |
| 单帧滚动截断被断言为永久遮挡 | 补滚到底/连续滚动可达性证据；自然截断不算缺陷，最后一项不可达或主操作被盖才是 |
| 首页/统计页证据目标错配，或只写 `allPass:true`/无可定位断言 | 统一目标绑定与结构化运行观察校验拒绝；按真实页面/状态补带 `targets[]` 与断言/操作/前后状态的证据，不用成功布尔代替 |
| 跨多个义务复用同一录屏/运行观察 | 提供 `time_range`/`segment`/`locator`/`assertion`/`keyframes` 定位；无定位拒绝，有定位且目标匹配允许 |
| 契约声明结构/行为重建但实际只改颜色/圆角/字体 | 工程交叉核验查真实源码与基线，报 `native-contract-skin-only-source-change` / `required-change-not-observed`；按意图真实重构或记录合法复用/偏差 |
| 工程现场或 git 基线不可用 | `implementation.project_root`/`baseline_ref` 与 `code_refs` 必须可核验；缺现场 fail closed，不伪造完成 |
| 无效/空媒体或 contradictory runtime 记录 | 轻量容器/PNG/JPEG/WebP/MP4/WebM 校验与断言一致性拒绝；补真实最终候选媒体与真实观察 |
| 旧 v1 契约用于新验收 | 只在显式 legacy 只读模式解释历史；新交付升级 v2（目标绑定、结构化证据、工程 code_refs），不把弱旧证据自动升级为验证事实 |
