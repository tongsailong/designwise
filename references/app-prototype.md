# App 原型专属守则（iOS / Android）· 完整操作手册

> 继承 huashu-design `references/app-prototype.md`（MIT，上游作者 alchaincyf）的「form first、App 范式、展示板、设备框、商店图」方法，并与 DesignWise 4.0 的覆盖矩阵、状态闭合、缩放矩阵、点击断言、原生交接合并；冲突以 `SKILL.md` 为准。

> 从 SKILL.md 下沉的完整版：架构选型、取图渠道与代码、AppPhone JSX 骨架、ios_frame 三步用法、品位锚点全表。


做 iOS/Android/移动 app 原型时（触发：「app 原型」「iOS mockup」「移动应用」「做个 app」），下面这些守则**覆盖**通用 placeholder 原则——app 原型是 demo 现场，静态摆拍和米白占位卡没有说服力。

### 0.0 Form 先于屏幕（必先回答）

动手排屏之前先回答 `references/workflow.md` 的 Form 五问，并把答案写进 `design-brief.md` 或原型 HTML 开头注释：

1. **主屏形态**：首屏是哪种 App 范式？产品价值落在哪种数据/内容形状上？——从 `references/app-paradigms.md` 的 8 类范式与 45 个真实 App 范例里选型或有意偏离，不默认套「卡片列表＋底部 tab」。
2. **签名处**：哪一处交互、数据或视觉让用户记住它？
3. **数据的形状**：核心数字/列表/地图/时间/关系用什么形式承载，而不是拆成三张大数字卡？
4. **颜色回答什么**：每个颜色语义上代表什么，来自品牌/题材/真实素材哪里？
5. **嗓音**：App 对用户说话的语气是什么，文案与排版如何兑现？

先有产品形态与任务，再决定屏幕数量、导航与设计系统；先画屏后补产品理由会导致模板感。正式排版前可先想 3 个单屏结构草图，确认内容塞得下。


### 0. 架构选型（必先决定）

**默认单页 inline React**——所有屏组件/data/styles 直接写进主 HTML 的 `<script type="text/babel">...</script>` 标签，**不要**把屏代码拆成 `<script src="components.jsx">` 外部加载。React/Babel 这类第三方库可用本地 `vendor/` 副本（同样的库文件内联会让单个脚本超 500KB，Babel 会告警）。原因：`file://` 协议下浏览器把外部 JS 当跨 origin 拦截，强制用户起 HTTP server 违反「双击就能开」的原型直觉。引用本地图片必须 base64 内嵌 data URL，别假设有 server。

**拆外部文件只在两种情况**：
- (a) 单文件 >1000 行难维护 → 拆成 `components.jsx` + `data.js`，同时明确交付说明（`python3 -m http.server` 命令 + 访问 URL）
- (b) 需要多 subagent 并行写不同屏 → `index.html` + 每屏独立 HTML（`today.html`/`graph.html`...），iframe 聚合，每屏也都是自包含单文件

**选型速查**：

| 场景 | 架构 | 交付方式 |
|------|------|----------|
| 单人做常规多屏原型（常见） | 单页 inline（库可本地 vendor） | 一个 `.html` 双击开 |
| 单人做大型 App（>10 屏） | 多 jsx + server | 附启动命令 |
| 多 agent 并行 | 多 HTML + iframe | `index.html` 聚合，每屏独立可开 |

### 1. 内容必需的图用真图，装饰不放

**只有内容必需的图才主动取真实素材**；纯装饰图默认不加（`image-assets.md` §2 真图诚实性测试）。不要画 SVG、不要拿米白卡摆着、不要用 stock 氛围图凑数。能力分档、来源顺序与「图从哪来」见 `references/materials.md`：首选 DesignWise 真实图片网关 `scripts/zcode_image.py`（T1），无该能力时用 `scripts/fetch_images.py` 取开放许可真图（T0），程序化材质与数据即图像属 T0；缺能力不阻塞但必须在交付说明写明。常用渠道：

| 场景 | 首选渠道 |
|------|---------|
| 美术/博物馆/历史内容 | Wikimedia Commons（公共领域）、Met Museum Open Access、Art Institute of Chicago API |
| 通用生活/摄影 | Unsplash、Pexels（免版权） |
| 用户本地已有素材 | `~/Downloads`、项目 `_archive/` 或用户配置的素材库 |

Wikimedia 下载避坑（本机 curl 走代理 TLS 会炸，Python urllib 直接走得通）：

```python
# 合规 User-Agent 是硬性要求，否则 429
UA = 'ProjectName/0.1 (https://github.com/you; you@example.com)'
# 用 MediaWiki API 查真实 URL
api = 'https://commons.wikimedia.org/w/api.php'
# action=query&list=categorymembers 批量拿系列 / prop=imageinfo+iiurlwidth 取指定宽度 thumburl
```

**只有**当所有渠道都失败 / 版权不清 / 用户明确要求时，才退回诚实 placeholder（仍然不画烂 SVG）。

**真图诚实性测试**（关键）：取图之前先问自己——「如果去掉这张图，信息是否有损？」

| 场景 | 判断 | 动作 |
|------|------|------|
| 文章/Essay 列表的封面、Profile 页的风景头图、设置页的装饰 banner | 装饰，与内容无内在关联 | **不要加**。加了就是 AI slop，等同紫色渐变 |
| 博物馆/人物内容的肖像、产品详情的实物、地图卡片的地点 | 内容本身，有内在关联 | **必须加** |
| 图谱/可视化背景的极淡纹理 | 氛围，服从内容不抢戏 | 加，但 opacity ≤ 0.08 |

**反例**：给文字 Essay 配 Unsplash「灵感图」、给笔记 App 配 stock photo 模特——都是 AI slop。取真图的许可不等于滥用真图的通行证。

### 2. 交付形态：默认「平铺 + 可操作」，不要问用户

App 原型的**默认交付形态就一种，不要再问用户「要平铺还是可操作」**：**平铺多个主界面，且每一台都能交互**。一眼看全貌（多台目标平台设备并排），又每台都能点 tab 切换、在界面上做基本操作（展开、切换、选中、打开弹层）。两个好处一次给齐，别让用户二选一。**这是整机/多页面重设计的默认形态；局部迭代只渲染本次新增/修改的屏，未改动屏复用已有渲染与截图，不为了凑平铺重建。**

| 维度 | 默认做法 |
|------|---------|
| **屏数** | 按覆盖矩阵决定：`coverage.json` 里每个 `rendered` 的 `P*`/`S*`/`X*` 都要有真实屏。整机/多页面重设计**不得先压成 4–6 个，再用「其余可通过 tab/导航到达」代替覆盖**；也不得把未渲染项写成已覆盖。屏数少（如 4–6 个）只在页面地图确实只有这么多，或其余已写 `deferred-native` + 理由 + 原生验证义务时成立。**局部迭代只要求本次受影响项真实渲染；未改动屏复用既有渲染与截图，不因本条重建。** |
| **布局** | 多屏/多候选不要用展示板冒充单屏：V7 用单屏独立渲染或 `check-ui.mjs --screen <selector>` 采单屏证据；需要展示时 `assets/showboard.jsx` 仅作展示、不作单屏量测对象；每屏用 `assets/ios_frame.jsx` / `assets/android_frame.jsx` 独立设备框（按目标平台），上方一行小字标签说明这是哪个界面 |
| **每台交互** | 每台都是独立的迷你状态机：tab bar 可切、界面内按钮/卡片/开关可点、能弹 modal——不是静态摆拍；点击与可达断言用 `check-ui.mjs` |

**平铺只是展示方式，不是覆盖口径**：哪些页面/弹层/全局状态被真实渲染，以 `prototype-notes.md` 与 `coverage.json` 为准（`SKILL.md` SG5 覆盖与 §6.3）。

**只有两种特例才偏离默认**（用户明确说了才走，否则一律默认）：
- 用户明确「只要静态截图 / 不用能点 / 就看 layout」→ 退回纯静态 overview（每台只渲染 `ScreenComponent`，不挂状态机）
- 用户明确「只演示一条流程 / 走一遍 onboarding / 单机 demo」→ 单台 `AppPhone` 走完整 flow

**默认骨架**（平铺多台，每台各自一个带 state 的 AppPhone）：

```jsx
// 每台 = 一个独立状态机，初始落在自己负责的主界面
function AppPhone({ initial }) {
  const [screen, setScreen] = React.useState(initial);
  const [modal, setModal] = React.useState(null);
  // 按 screen 渲染对应 ScreenComponent，传入 onTabChange/onOpen/onClose/onToggle 等 callback
  return (
    <IosFrame>
      <ScreenComponent
        screen={screen}
        onTabChange={setScreen}
        onOpen={setModal}
        onClose={() => setModal(null)}
      />
    </IosFrame>
  );
}

// 平铺：每台 initial 落在不同主界面，台数由覆盖矩阵决定
<div style={{display: 'flex', gap: 32, flexWrap: 'wrap', padding: 48, alignItems: 'flex-start'}}>
  {mainScreens.map(s => (
    <div key={s.id}>
      <div style={{fontSize: 13, color: '#666', marginBottom: 8, fontStyle: 'italic'}}>{s.label}</div>
      <AppPhone initial={s.id} />
    </div>
  ))}
</div>
```

Screen 组件接 callback props（`onTabChange`、`onOpen`、`onClose`、`onToggle`、`onAnnotation`），不硬编码状态。TabBar、按钮、作品卡、开关加 `cursor: pointer` + hover 反馈。每台落在不同主界面，但 tab 切换后能到达彼此——平铺给全貌，点击给纵深。

### 3. 交付前跑真实点击测试

静态截图只能看 layout，交互 bug 要点过才发现。用 `check-ui.mjs` 跑 3 项最小点击测试：进入详情 / 关键标注点 / tab 切换——每条「动作 + 结果断言」，异常为 0 再交付：

```bash
node scripts/check-ui.mjs --url "file://$PWD/prototype/index.html" \
  --click "[data-go='detail']" --expect "#detail-panel" \
  --click "#marker-1" --expect "#marker-sheet" \
  --click "#tab-home" --expect "#home-panel"
```

`--click` 用真实指针事件，`--expect` 断言**点击造成了可观察状态变化**（出现 / 文本 / aria 与 `data-state` / URL）；目标本来就可见且什么都没变一律判失败——要断言状态变化，而不是断言元素在。失败或点击期间出现新异常即退出码 1。**不要用 `sleep` 后截图冒充点击验证。**

有固定底栏、长表单或最大缩放档时，再补一条可达性断言：`--reach "#submit"` 会滚动到控件并检查它完整入视口、中心点命中的是控件本身（被固定栏/弹层接走指针，或控件自己不接收指针，都算遮挡）——**截图里有 ≠ 用户点得到**，被盖住即退出码 1。

### 3.1 平铺是展示形态，不是覆盖上限

**平铺 4–6 台只解决"一眼看全貌"，不解决"每个 `P*`/`S*`/`X*` 都被建模"。** 多页面重设计里，其余页面与状态必须可到达，方式按优先级：

1. **真实路径**：tab / 导航 / 按钮点进去（首选，最接近用户）。
2. **审阅路由**：`?screen=<id>` 直达，用于平铺里没摆出来的页面；路由名与 `P*` 对得上。
3. **状态/弹层参数**：`?overlay=<S*>`、`?state=<X*>`，用于空/错/锁定/未授权/额度用尽等无法从正常路径自然到达的状态。
4. **审阅面板**（最后手段）：一个只用于评审的开发者切换器，明确标注"非产品 UI"，不进 `baselines/`、不参与设计评审。**不得用它代替真实路径**——如果用户在产品里到不了这个状态，说明状态设计本身有问题。

**判定**：说不清"这个 `S*`/`X*` 怎么到达"，就等于没建模；`coverage.json` 里写 `rendered` 但实际到不了，是虚假覆盖。

### 3.2 状态覆盖闭合

- 每个 `P*` 至少有：默认态；存在数据时加空/加载/错误（可放在同一屏的审阅路由里）。
- 每个 `S*` 能开能关，关闭路径（按钮/返回/下滑）至少一种在最大字号下可达。
- 每个 `X*` 要么有真实呈现，要么 `deferred-native` + 理由 + `native_verify: true`，要么 `not-applicable` + 理由。
- 状态切换只改**数据与状态**，不改布局骨架——否则评审时无法判断"这是状态设计还是另一版设计"。
- 状态命名和 `state-map.md` 的枚举一致，不临时造同义词。

### 3.3 缩放矩阵

- 默认 `1.0 / 1.3 / 1.6 / 2.0`（项目有规定按项目，更严取更严）。
- 实现方式二选一：`?fs=` 参数或根节点 CSS 变量；把方式写进 `prototype-notes.md`。
- **多列、label+value 同行、固定高度卡片/弹层、长中文文案**必须在最大档单独渲染并截图；这些结构是 1.6 错位的高发区。
- 缩放档位是设计变量，不是浏览器缩放：浏览器 zoom 不会触发重排，不能替代 `?fs=`。

### 4. 品位锚点（pursue list，fallback 首选）

没有 design system 时默认往这些方向走，避免撞 AI slop：

| 维度 | 首选 | 避免 |
|------|------|------|
| **字体** | 衬线 display（Newsreader/Source Serif/EB Garamond）+ `-apple-system` body | 全场 SF Pro 或 Inter——太像系统默认，没风格 |
| **色彩** | 一个有温度的底色 + **单个** accent 贯穿全场（rust 橙/墨绿/深红）| 多色聚类（除非数据真的有 ≥3 个分类维度） |
| **信息密度·克制型**（默认）| 少一层容器、少一个 border、少一个**装饰性** icon——给内容留气口 | 每条卡片都配无意义的 icon + tag + status dot |
| **信息密度·高密度型**（例外）| 当产品核心卖点是「智能 / 数据 / 上下文感知」时（AI 工具、Dashboard、Tracker、Copilot、番茄钟、健康监测、记账类），每屏需**至少 3 处可见的产品差异化信息**：非装饰性数据、对话/推理片段、状态推断、上下文关联 | 只放一个按钮一个时钟——AI 的智能感没表达出来，跟普通 App 没区别 |
| **细节签名** | 留一处「值得截图」的质感：极淡油画底纹 / serif 斜体引语 / 全屏黑底录音波形 | 到处平均用力，结果处处平淡 |

**两条原则同时生效**：
1. 品位 = 一个细节做到 120%，其它做到 80%——不是所有地方都精致，而是在合适的地方足够精致
2. 减法是 fallback，不是普适律——产品核心卖点需要信息密度支撑时（AI / 数据 / 上下文感知类），加法优先于克制。详见下文「信息密度分型」

### 5. iOS 设备框必须用 `assets/ios_frame.jsx`——禁止手写 Dynamic Island / status bar

做 iPhone mockup 时**硬性绑定** `assets/ios_frame.jsx`。这是已经对齐过 iPhone 15 Pro 精确规格的标准外壳：bezel、Dynamic Island（124×36、top:12、居中）、status bar（时间/信号/电池、两侧避让岛、vertical center 对齐岛中线）、Home Indicator、content 区 top padding 都处理好了。

**禁止在你的 HTML 里自己写**以下任何一项：
- `.dynamic-island` / `.island` / `position: absolute; top: 11/12px; width: ~120; 居中的黑圆角矩形`
- `.status-bar` with 手写的时间/信号/电池图标
- `.home-indicator` / 底部 home bar
- iPhone bezel 的圆角外框 + 黑描边 + shadow

自己写 99% 会撞位置 bug——status bar 的时间/电池被岛挤压、或 content top padding 算错导致第一行内容盖在岛下。iPhone 15 Pro 的刘海是**固定 124×36 像素**，留给 status bar 两侧的可用宽度很窄，不是你凭空估的。

**用法（严格三步）**：

```jsx
// 步骤 1: Read 本 skill 的 assets/ios_frame.jsx（相对本 SKILL.md 的路径）
// 步骤 2: 把整个 iosFrameStyles 常量 + IosFrame 组件贴进你的 <script type="text/babel">
// 步骤 3: 你自己的屏组件包在 <IosFrame>...</IosFrame> 里，不碰 island/status bar/home indicator
<IosFrame time="9:41" battery={85}>
  <YourScreen />  {/* 内容从 top 54 开始渲染，下边留给 home indicator，你不用管 */}
</IosFrame>
```

**例外**：只有用户明确要求「假装是 iPhone 14 非 Pro 的刘海」「做 Android 不是 iOS」「自定义设备形态」时才绕过——此时读对应 `android_frame.jsx` 或修改 `ios_frame.jsx` 的常量，**不要**在项目 HTML 里另起一套 island/status bar。


---

### 5.1 打磨、离线与商店图

- 逐屏原尺寸截图与空白/文字框检测：`python3 "$HD/scripts/polish.py" shot <页面.html> --mobile`（写入 `polish/<stem>/round-N/` 与 `polish-log.md`），配合 `design_lint.py check` 与 `polish-loop.md`。
- 交付前自包含检查：`python3 "$HD/scripts/offline.py" <页面.html> --out <自包含.html>`（JSX 经 check-ui `--babel-compile` 编译、外部脚本/字体/图片内联、对比原始与离线截图；只适用于需要离线交付的单文件）。
- App Store 商店截图：界面定稿后走 `references/appstore.md`（`appstore_shots.py` 研究竞品、`assets/appstore/template.html` 起手、`appstore_render.py` 出 1320×2868 图与 `search-preview.jpg`/`sheet.jpg`）；只放真实 UI 与可查证信息，概念稿须注明。

## 6. 失败处理

| 情况 | 处理 |
|---|---|
| 原型覆盖不闭合 | 不得进入评审；补渲染或写 `deferred-native` + 结构化 `defer`（页面/原因/替代验证/风险/是否影响设计判断） |
| 整机/多页任务全册 `deferred-native` | 按 `scope` 在 SG3/SG4 补代表性设计稿、SG5 补原生运行切片证据；不能把「直接改原生」当默认深度 |
| 原型只有静态截图 | 补 `check-ui.mjs` 的 action/reach 真实交互证据；只有静态 render 时结论只能 `partial`，不得宣称 `pass` |
| 原型仍像网页 | 回 SG1–SG3/SG5 按 `native-composition.md` 先重搭任务结构与视觉配重（首屏主角/查看即完成/等权块/空态/底栏），再按 `native-platform.md` 改导航/密度/触控/表面层级；不靠渐变/阴影解决 |
| 最大字号下结构崩（原型侧） | 按缺陷修结构（改同行/多列为分行、去固定高度），不用缩小字号或裁剪掩盖；原生侧见 `android-implementation.md` |
| 概念图含伪控件/编造数据/不可实现效果 | 按真实产品与平台规范修正，并把修正点写进 `prototype-notes.md` |
