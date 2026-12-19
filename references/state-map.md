# 页面-状态地图与覆盖闭合

> **读这份文档的时机**：SG0 建理解与状态地图、SG3 设计稿覆盖、SG4 契约草稿、SG5 原生代表切片覆盖、SG6 验收。
> **一句话立场**：页面清单不是理解，**每个页面在哪些状态下被建模、被渲染、被验证**才是理解。
> 权威流程在 `SKILL.md`；本文只给方法与格式。

---

## 0. 为什么需要它

两次真实改版的失败都出在这里，而不是出在提示词：

- brief 写了「锁定三态」，原型却假设"下一站永远可走"，真实 `JourneyNextStop` 会返回锁定站 → 原生阶段才发现，改动面扩散到四个 action。
- brief 写了「大字体」，原型只渲染 mine@1.45，没渲染 1.6 → 真机三列摘要错位。
- brief 声明 22 页全覆盖，原型只有 5 类页面 → 报告与实现各说各话。
- brief 抄了文档里的 streak 规则（昨日 ≥3000），UI 实际走 `computeStreakDays(goal)` → 文案与代码冲突。

**结论**：理解必须有出处，覆盖必须有去向，去向必须能被机器核对。

---

## 1. 什么时候建

| 任务 | 深度 |
|---|---|
| 整机 / 多页面系统级重设计 | 全量地图：所有 `P*`、`S*`、`X*` |
| 新增一个页面或一条核心流程 | 该页 + 出入页 + 相关全局状态 |
| 只改单页视觉 | 该页 + 它的空/错/大字体状态 |
| 只换 token / 圆角 / 字体 | 不建地图（但视觉回归照跑） |
| 只改业务逻辑、不动 UI | 不触发本流程 |

深度按**风险**，不按模板。地图写薄了会漏状态；写厚了没人看。标准是：实现端不用回来问"这个状态长什么样"。

---

## 2. id 方案

| 前缀 | 含义 | 例 |
|---|---|---|
| `P*` | 页面（可导航到的独立界面） | `P3 今日`、`P8 环球路线` |
| `S*` | 弹层 / 底部弹层 / 对话框 / 抽屉 | `S4 目标选择`、`S9 城市详情` |
| `X*` | 全局或跨页状态（不属于单一页面） | `X1 权限被拒`、`X4 离线`、`X6 激励视频不可用` |

规则：

- id **稳定**：一旦分配，后续 brief / coverage / 原型 / 交接 / 验收都用同一个 id，不改号。
- 一个界面只属于一个 id；同一页面的多状态写在状态集合里，不另开 id。
- Widget / 通知 / 快捷方式等外部入口，能进入 App 就记一条 `P*` 或 `X*`，不另建体系。
- 旧版有、本次要下线的页面也要列，标「下线」，避免实现端以为漏做。

---

## 3. 每项必填字段

| 字段 | 要写什么 | 不合格的样子 |
|---|---|---|
| `id` / `title` | 稳定编号与用户看得懂的名字 | "页面1" |
| **用户目标** | 用户在这一屏要完成什么 | "展示信息" |
| **入口 / 出口** | 从哪来、到哪去、返回去哪 | 只写"底部 tab" |
| **主要功能** | 能做什么、关键操作是什么 | 罗列控件 |
| **关键信息与优先级** | 第一眼必须看到什么、其次是什么 | 平铺全部字段 |
| **数据 / 规则出处** | 每个展示值与业务规则的**真实来源**：`file:line`、数据表、接口 | "见 AGENTS.md" |
| **状态集合** | 该页真实可能出现的状态（见 §4） | 只写"正常" |
| **平台约束** | 权限、系统栏、键盘、深色、缩放风险 | 空白 |
| **当前问题** | 这一屏现在哪里不好（可被用户感知） | "不够美观" |
| **保留依据** | 哪些成熟体验要留，为什么 | "保持原样" |
| **重构范围** | 确认要改的部分 | 空白 |
| **覆盖去向** | 原型 `rendered` / `deferred-native` / `not-applicable` | 不写 |

### 3.1 出处规则（硬）

1. 界面上展示的**每个数值**与**每条业务规则**，都要能指到真实 UI 代码路径或数据源。
2. 只能找到文档/注释里的规则时，必须同时记录「文档规则」与「UI 实际路径」，并标明是否一致。
3. **不一致时列为待决**：写清两处出处、影响哪屏、需要谁拍板。**不得静默选一个**，也不得把文档规则当成 UI 事实。
4. 查不到就标 `ASSUMPTION` 并说明影响；不要让假设悄悄变成界面文案。
5. 不从截图反推业务规则：截图只能证明"长什么样"，不能证明"为什么这样算"。

### 3.2 组合状态记录（条件性）

页面存在可独立变化的状态维度（已有结果 × 当前采集/权限/离线/更新能力），且组合会改变主任务答案时，在原条目的「状态集合」里补一个**真实高风险组合**，写清三件事；不另建状态机、第二张表或第二套验收账本：

1. **必须保留的主任务答案**：例如「今日已有 6,632 步 + 当前采集受阻」时，仍保留已记录步数与距目标 368 步；
2. **阻断的作用范围**：说明是「现在没有继续采集」而不是「今天没有记录」；
3. **可用动作**：按已确认的阻断原因给等待自动恢复 / 重试 / 去授权中的一个，不猜未确认的恢复承诺。

组合记录沿用本项原有 `coverage` 证据，不新增必填大表；数据有效性、权限路径或恢复条件没有出处时标 `ASSUMPTION` / 待确认并写影响，不自行选择业务规则。评审时按 `critique-guide.md`「组合状态走查」核对。

---

## 4. 状态枚举库（按需取，不强制全填）

**页面级**：默认 / 加载 / 空数据 / 数据不足 / 取数失败 / 部分失败 / 首次使用 / 进行中 / 已暂停 / 已完成 / 锁定 / 未解锁 / 解锁中 / 额度用尽 / 完成终态（全部完成后）。

**权限与系统**：未授权 / 授权中 / 拒绝（可再问）/ **永久拒绝**（需去设置）/ 后台权限缺失 / 通知权限缺失 / 电池优化限制 / 定位或健康数据不可用。

**网络与外部**：离线 / 弱网 / 超时 / 外部依赖不可用（广告、视频、支付、地图）。

**平台适配**：最大字号 `2.0` / 深色模式 / 小屏 / 大屏 / 横屏（若支持）/ 键盘弹出 / 系统栏与手势条 / 动态列表与中文长文案。

**商业化与合规**：广告位展示 / 广告加载失败 / 激励视频不可用 / 免费额度边界 / 隐私同意 / 协议版本失效 / 儿童或特殊用户限制（若项目有）。

**不要为了凑齐而编造状态**：项目里不存在的能力不列；列了就要有真实呈现或明确 `not-applicable` 理由。

### 4.1 交互态与转场态（不新增 id）

数据状态之外，每个关键对象还要在 `prototype-notes.md` 的动效矩阵里覆盖：

- **交互态**：默认 / 按下 / 选中 / 聚焦 / 禁用 / 提交中 / 拖拽 / 长按（`experience-states.md` §4）。
- **转场态**：进入 / 离开 / 弹层开合 / tab 切换 / 中断 / 失败回滚（`experience-states.md` §5）。
- 这两类不建 `P*`/`S*`/`X*` 新 id，也不改 `coverage.json` 的 id 集合；**没写进原型说明就等于没设计**。

---

## 5. 跨页关系

除了单页字段，地图还要能回答：

- **导航结构**：tab / stack / drawer / 手势，层级深度，返回行为。
- **关键任务路径**：跨页主流程（如「今日 → 目标选择 → 保存 → 返回」），每步的成功/失败/取消出口。
- **共享状态**：哪些状态跨页影响（权限、额度、锁定、选中城市），改一处要同步哪些屏。
- **唯一入口约束**：某功能在多个页面都有入口时，写清哪一个是主入口，其余是快捷方式，避免实现出两套行为。

---

## 6. 覆盖闭合（SG2 的核心）

原型不是"画了几台手机"，而是**地图里每一项都有去向**。

| 去向 | 含义 | 必须附 |
|---|---|---|
| `rendered` | 原型里真实渲染且可交互 | 屏名/查询参数 |
| `deferred-native` | 本次不渲染，留到原生实现 | 理由 + `native_verify: true` |
| `not-applicable` | 项目里不存在或本次明确不做 | 理由 |

**允许 deferred 的典型理由**：状态依赖无法在 HTML 中造出的真实数据（如需已解锁成就）、平台专有 UI（Widget）、依赖真实硬件（传感器）、触发条件不可控（广告回调）。

**不允许用 deferred 掩盖**：能做而没做、忘了做、懒得做。differential 判据是"HTML 里造得出吗"——造得出就必须渲染。

**页面地图有而设计稿/原型/原生切片没有的项不得静默消失**：SG3 设计稿与 SG5 原生代表切片逐项核对，覆盖缺口不得写成通过；最终以 SG6 `coverage.json` 与真实证据为准。

---

## 7. `coverage.json`

机器可核对的单一事实源。整机/多页面重设计必需；局部迭代可选。

```json
{
  "schema": "designwise-coverage/v1",
  "scope": "multi-page",
  "scales": ["1.0", "1.3", "1.6", "2.0"],
  "build": {"id": "apk:sha256:9b44bbb4…（本版被测产物）"},
  "conclusion": "partial",
  "items": [
    {"id": "P1", "kind": "page", "title": "今日",
     "prototype": "rendered", "screens": ["today"], "scales_rendered": ["1.0", "1.6"],
     "review": "reviewed",
     "native": "done", "device": {"1.0": "pass", "1.6": "pass", "2.0": "not-tested"},
     "evidence": [
       {"kind": "render", "path": "prototype/today-1.0.png"},
       {"kind": "render", "path": "prototype/today-1.6.png"},
       {"kind": "action", "path": "prototype/today-action.json",
        "build": "apk:sha256:9b44bbb4…（本版被测产物）"},
       {"kind": "device", "path": "verification/today-device-1.0.png", "scale": "1.0"},
       {"kind": "device", "path": "verification/today-device-1.6.png", "scale": "1.6"}
     ],
     "proof": ["render", "action", "device"],
     "notes": "2.0 未在真机验证：设备最大 1.6，因此整体只能 partial"}
  ],
  "defects": [
    {"id": "D1", "item": "P1", "scale": "1.0", "kind": "interaction",
     "summary": "成就奖章格被外层卡片拦截，点不到", "status": "fixed",
     "evidence": "followup-closure.md §F2", "verified_version": "9b44bbb4 / after/achievements-1.0.png"}
  ]
}
```

枚举：

| 字段 | 允许值 |
|---|---|
| `scope`（顶层） | `local-patch` / `single-page` / `multi-page` / `full-app`；有页面地图的任务**从 SG2 起**必填（`coverage-scope-missing`），缺省不算「未定」；`local-patch`/`single-page` 带 `design_validation`，或出现 ≥2 个 `kind: page` 的 `rendered` 项，都是冲突（`coverage-scope-conflict`）——多页原型已属 multi-page/full-app，降 `scope` 或删 `design_validation` 都去不掉验证要求 |
| `kind` | `page` / `overlay` / `state` |
| `prototype` | `rendered` / `deferred-native` / `not-applicable` |
| `review` | `reviewed` / `not-reviewed` / `not-applicable` |
| `native` | `todo` / `done` / `not-applicable` |
| `device.<scale>` | `pass` / `fail` / `not-tested` / `not-applicable` |
| `evidence[].kind` | `render` / `action` / `reach` / `device` / `native` |
| `evidence[].scale` | `device` 证据必填：它证明的档位（多档 pass 各需一条，不能共用） |
| `evidence[].build` | 证据所属 `build.id`；SG5 起的 `action`/`reach` **必填**（缺 `coverage-evidence-candidate-unbound`，不一致 `coverage-evidence-candidate-stale`）；其他 kind 可选但标注即须一致 |
| `evidence[].assertion`（可选，action/reach 用） | 该页那条断言目标；必须**逐字等于**记录里的 `click`/`expect`/`selector`，找不到即不算通过 |
| `defer`（多页/整机必填） | `pages` / `why` / `alternative_evidence` / `risk` 非空字符串 + `affects_design` 布尔 |
| `design_validation`（full-app 从 SG5 起必填；SG2–SG4 已声明时只验形状） | `medium` ∈ `html-prototype|native-runtime|mixed`；`core` 必验核心页 id 列表（非空且被 `representative` 覆盖，`core` 缺失/漏列即不通过）；`representative` ≥2 个**唯一页面** id（同一页列两次不算；状态/弹层可额外列入但不替代页面）；`evidence[]` 含 `item/kind/path`（action/reach 同样要绑本版 `build`） |
| `proof[]`（可选） | 声明本项结论依赖的证明类型；**只描述已声明的证明，不等于「未声明的证明无需做」**——交互/设备/可达性是否必测由任务范围决定，由设计评审判断，不由本字段豁免 |
| `conclusion`（顶层） | `pass` / `partial` / `blocked` |

约束：

- `rendered` 项从 SG3 起必须有 `review`；SG6 只能是 `reviewed`。`not-reviewed` 必须有 `notes` 说明还差哪一屏/哪一档；**「已渲染、未评审」不得被当成完成覆盖**。
- `deferred-native` 必须有 `defer_reason` 且 `native_verify: true`，并指向真实原生实现（`native` 为 `todo`/`done`）；与 `native: not-applicable` 同置是自相矛盾（`coverage-defer-native-contradiction`）——不实现原生就该按产品事实标 N/A 并写 `notes`，「改原生」不能当跳过原型的理由。`multi-page` / `full-app` 还要有结构化 `defer`（`pages` / `why` / `alternative_evidence` / `risk` 非空 + 布尔 `affects_design`）；**全册 `deferred-native` 不再自动豁免**。
- **范围决定深度（时点分开）**：SG2–SG4 只检查 `scope`、地图、`defer` 结构与已声明的 `design_validation` 形状，不要求提前产生运行证据；从 SG5 起 `full-app` 必须有 `design_validation`（至少 2 个不同页面代表 + 非空 `core` 且被 representative 覆盖 + 代表项各自真实运行证据）、`multi-page` 至少一个 `rendered` 或核心/原生代表切片证据，全部页面项都 `deferred-native` 且无代表证据会被拒绝。`design_validation.evidence` 不能替 item 声明可达性：它只证明那次验证真实发生，原生路线必须把证据绑在目标项/`native: done` 项上。`representative` 中**每一项**（页面、状态、弹层）都要各自带真实证据：`rendered` 项须 action/reach 且证据写明 `assertion`；SG5 原生代表须当前构建原生单屏图像与同目标运行观察；SG6 原生项须 `native: done` + action/reach/assertion；只列 id、把证据指向别处会触发 `coverage-design-validation-unbacked`。`core` 里的非页面项（状态/弹层）也要有自己的运行证据（SG5 非 rendered 原生项可用当前构建原生图像+同目标运行观察），否则 `coverage-design-validation-core-unproven`——不能靠把核心页改建成状态项省掉验证。
- **原生适用目标集合（SG5 共用口径）**：`prototype=deferred-native` 或 `native=done` 且 `native != not-applicable` 的项（页面/状态/弹层同等）。显式 `representative` 时，目标为其内全部适用原生目标；声明代表项但无任何适用原生目标报 `coverage-native-review-target-missing`（纯 HTML 代表项不能替代）；未声明时优先全部适用原生页面项，否则全部适用项；纯表达任务无适用项时不强制原生门。SG5 每个目标必须同时具备绑定当前 `build.id` 的原生单屏图像（`kind: device|native`）与该目标自身的 `native` 运行观察（`runtime_observation`，`candidate`/`target_scope` 校验通过），缺图像/运行分别报 `coverage-native-review-image-missing`/`coverage-native-review-runtime-missing`；`native-contract.json` 的 SG5 Intent 映射/源码核验与 coverage 使用同一目标集合，SG6 保留全部核心 Intent 与完整验收。SG6 不能因 SG5 代表切片已通过而放行其余 native todo/未验收项。
- **`rendered` 只有静态截图**（无 action/reach）时只能支撑 `PARTIAL`；宣称 `pass` 会失败。
- **`action`/`reach` 证据必须是机器运行记录**：`check-ui.mjs` 输出的 JSON（`allPass`/`pass: true` 且含 `ok: true` 的 `interactions[]`/`reach[]`），或原生同形状记录；截图、日志、手写清单不算。记录里的成功项必须有可定位目标（`click`/`expect`/`selector`），只有 `ok` 的空目标不算；写 `assertion` 时，记录里必须有一项 `click`/`expect`/`selector` 与它逐字相同且通过；子串命中不算。SG5 起还要求证据标注本版 `build`。
- `not-tested` / `fail` 必须有 `notes` 说明缺什么条件或怎么修。
- `scales_rendered` 是实际渲染过的档位，不是打算渲染的档位；`rendered` 项至少记录一档，高风险结构必须包含最大档。
- **地图与 coverage 的 id 集合必须一致**；不得新增未登记的 id，也不得让已登记 id 消失。
- **SG6 自洽**：`native` 不得仍为 `todo`；`native: done` 必须有非空 `device`；**适用档位**（除 `not-applicable` 外）没有一档 `pass` 时只能支撑 `PARTIAL`；**`device` 出现任一 `not-applicable` 档就必须有 `notes` 说明该档（或共同的）适用性依据**，另一档 `pass` 不能代替该理由，否则可把未测改写成 N/A 绕过汇总；N/A 不能算已验收（口径见 `SKILL.md` §6.3）。
- **证据绑定（SG5 起必填 `build.id`）**：`build.id` 是被测产物标识（APK sha256 / 构建号 / 提交）；标 `reviewed` 或 `native: done` 的项必须给 `evidence`，每条含 `kind`、**真实存在的文件** `path`（相对任务目录或绝对路径；目录不算）与 `scale`（仅 `device` 必填，写它证明的档位）。SG5 放宽的只是这两类项的**最低证据存在性**；原生适用目标在 SG5 的机械门另行强制绑定当前 `build.id` 的原生单屏图像与该目标自身的 `runtime_observation`（集合与缺证口径见上文/SKILL §6.3），`device`/`native` 类型的具体验收矩阵证据从 SG6 起要求，但只要某档 `device` 记 `pass`（任何阶段），就必须有同档 `kind: device` 证据，一条证据只算它标注的那一档，`scale` 必须在本项 `device` 里声明过，同一文件不能声明为两个档位（跨 item 共用同档截图允许）；声明了 `proof` 的，每类证明都要有对应 kind 的证据。**静态 `render` 不能替代 `action`（点击后状态变化），布局 pass 不能替代 `reach` 或原生交互证据。**
- **汇总结论（SG6 必填）**：`conclusion: pass` 不得与 `open` 缺陷、设备 `fail`、`native` 未完成、**范围内有 `not-tested` 档位**、**适用设备档位没有一档 `pass`** 同时成立，且每个 `kind: page` 项必须有自己的验收路径——`rendered` 且有通过校验的 `action`/`reach`，或 `native: done` 且有 `device`/`native` 证据（`coverage-conclusion-unsupported`）。**只改 `scope`（含 `local-patch` 的 native-first 豁免）、改 `deferred-native` 或清空证据都不降低这条硬条件**：`local-patch` 省的是原型，不是受影响页面的验收。`partial` / `blocked` 如实写。`not-tested` 是"本版没验"、`not-applicable` 是"范围外"，两者都不支撑 `pass`。索引结构合法只证明记录自洽，不等于设计验收成立。
- **缺陷状态**：`open` / `fixed` / `accepted-risk` / `invalid`。`invalid` 表示**有反证证明问题不成立、未改代码**，必须写 `evidence` 与 `reason`；仅一次未复现不算 `invalid`，仍记 `open` 并在 `notes` 写复现条件。
- 文件由 `scripts/check-deliverables.py` 校验结构、枚举、证据存在性与汇总结论；**结构合法不等于覆盖合理**，语义仍由设计判断。

---

### 7.1 逐条判定的补充口径（原 SKILL.md §6.3 的操作细节）

上面「约束」给的是规则，本节只补判定时容易含糊、且不写清就会被误用的几处：

- **`not-applicable` 的 notes**：item 级和 `device` 档级都必须在 `notes` 写清该页/状态/档位在产品里为什么本来就不存在或不适用；它是「本来就没有」，不是跳过必需状态的通道，也不能当已验收。
- **缺陷账本的字段语义**：`defects[]` 字段为 `id/item/scale/kind/summary/status`，无已知缺陷时可整段省略。`fixed` 必带 `evidence` 与 `verified_version`（APK sha256 / 构建号 / 提交 / 截图集版本），**修复前的旧 PASS 不算复验**；`accepted-risk` 必带 `reason` 并写清接受主体、范围与理由；`invalid` 必带反证 `evidence` 与 `reason`，仅一次未复现不算 `invalid`（仍记 `open` 并在 `notes` 写复现条件）。**「未成立」不得记成「已修复」。** 4.2 起可选字段 `root_cause` 取 `product_design/visual_language/interaction_design/native_handoff/native_implementation/platform_device_adaptation`，用于与 `verification.md` §5.6 / `polish-loop.md` §8 六类归因对齐；不填不报错，填了非法值报错；根因不清先补证，不猜。
- **旧证据不自动继承**：旧版本证据即使文件仍在，也不自动适用于新 `build`；复用必须写明依据，不靠文件时间推断。SG6 的 `verification-report.md` 必须引用本版 `build.id`；顶层 `review.candidate` 必须等于 `build.id` 且 `review.record` 文件存在；单条 `evidence.build` 如标注也必须一致。
- **检查器的核验边界**：`evidence`/`reason`/`verified_version` 允许引用验证报告章节，检查器只做非空与字段约束；反证是否成立、风险是否获准仍由人工核验，字段非空不等于事实已核实。
- **动效与转场不新增 id**：写入 `prototype-notes.md` 的动效矩阵与 `handoff/states-interactions.md`；`coverage.json` 的 id 集合仍是 `P*`/`S*`/`X*`。
- **4.1 Native Design Contract 与 coverage 分工（4.2 延续）**：`coverage.json` 仍是页面/状态覆盖、布局档、缺陷台账与最终候选身份的唯一事实源；`handoff/native-contract.json` 负责设计义务、组件/交互/动效/触感规格、Intent-to-Code 映射与偏差、七维验收。两者不重复记账，通过候选身份 `coverage.build.id = implementation.candidate = 每条原生证据 candidate` 交叉绑定；`coverage.conclusion=pass` 必须与契约核心 Intent 的验收结果一致（核心义务 FAIL/未验证时阻断）。证据文件与类型（原生截图/录屏/关键帧/运行观察/触觉观察）以 `verification.md` §5.5–§5.6 和 `check-deliverables.py` 为准；HTML 截图、静态分析不能作为 contract 原生验收证据。**同条件比较与证明边界**：静态截图只证明该帧视觉/布局，动态交互需运行观察/录屏/关键帧，触感需独立观察；自然滚动截断与永久不可达须区分，旧候选/不一致条件不能冒充当前真机结论。**状态轴独立**：页面、今日/累计、权限/授权等独立轴按各自覆盖状态记录，不按“页面+0 值”强行配成同条件，也不新增完整笛卡尔矩阵。

---

## 8. 常见失败（都真实发生过）

| 失败 | 症状 | 防法 |
|---|---|---|
| 只写正常态 | 实现端自己发明空/错态 | 状态枚举库逐项过；空/错必须渲染 |
| 状态写在 brief 却不进原型 | 锁定态、额度用尽、永久拒绝 | 覆盖矩阵强制每项有去向 |
| 只验证一个缩放档 | 1.6 才错位 | `scales_rendered` 记录实际档位；高风险结构必须在最大档 |
| 规则抄文档 | streak 与代码冲突 | 出处规则 + 冲突列待决 |
| 页数声明大于原型 | 报告说 22 页，原型 5 类 | coverage 与地图 id 集合一致 + 报告数字可数 |
| 弹层只画 1.0 | 最大字号裁切、关闭不可达 | 弹层必须在最大档渲染并声明滚动容器 |

---

## 9. 交付前自检

1. 地图里每个 id 都有 `coverage.json` 记录吗？
2. 每条 `deferred-native` 的理由是否成立（HTML 真的造不出）？
3. 每个展示值与业务规则的出处，能点开看到吗？
4. 存在「文档规则 ≠ UI 路径」的项吗？是否已列为待决？
5. 多列 / 同行 label+value / 固定高度结构，是否在最大缩放档渲染过？
6. 弹层的关闭路径在最大档可达吗？
7. 报告里的页数、截图数、测试数，能在文件里数出来吗？
8. `handoff/native-contract.json` 是否在 SG4 起草、SG5 两视角评审并冻结、SG5 有原生代表切片 Intent-to-Code 映射与偏差、SG6 有七维验收与绑定最终候选的原生证据？`coverage.build.id` 与契约候选是否一致？
