# GPT 全流程设计认知闭环

> **读这份文档的时机**：从需求入口开始设计任务、准备做方向判断、生成正式图片、需要真实视觉反馈或迭代时。
> **权威**：阶段、Gate、证据门与产物契约以 `SKILL.md` 为准；本文只展开 GPT 认知在 0–6 流程中的**调用时机、材料、输出、处置与追溯**，不新增阶段、不另立 Gate、不改变 `direction-approved.md` 的决策权。
> **一句话立场**：**GPT 负责设计认知，ZCode 负责现场判断、设计决策与工程执行，用户保留产品方向与重大取舍权。** 认知意见不是设计裁决，不构成审批，也不替代真实生图、真实渲染或真机证据。

---

## 1. 边界：只用正式 Copilot，只做一次真实认知链

- **唯一通道**：当前正式 Copilot 的咨询入口（`copilot-integration.md` §4.0 的统一宿主适配）。不新建第二套 GPT 调用、Provider、路由、凭据、图片证据库、审计台账或模型身份核验机制。
- **CONSULT 与 REVIEW 分开**：需求理解、方向推演、Prompt 共创、图片缺陷诊断、新证据修正用 CONSULT；重大视觉方向的独立挑战、重要候选的阶段性审查、用户明确要求的独立评审才用 REVIEW。不得把每次 CONSULT 自动升级为 REVIEW；REVIEW 仍按 `design-review-handoff.md` 与宿主正式入口执行。
- **不重复调用**：同一问题、同一批像素/材料、同一决策不重复发起；只有新的实质证据、问题根因变化或原判断被推翻时才带增量重问。没有新证据时，ZCode 沿用已有记录并继续本地判断。
- **失败如实降级**：入口不可用、图片传不进去、身份无法核验或发生 fallback 时，记录「未完成真实主模型认知」及原因，继续本地设计与验收；**不得伪造调用、模型身份、图片理解或 fallback=false**。
- **不反客为主**：GPT 不执行工程、不改文件、不替 ZCode 做工程决策；ZCode 逐条判断建议并记录 `ADOPTED` / `MODIFIED` / `REJECTED`。

---

## 2. 全流程调用点

| 环节 | 何时发起 | 材料 | 必须产出 | 何时可跳过（须写理由） |
|---|---|---|---|---|
| **0 需求认知** | 用户提出设计任务、进入阶段 0 时；新产品/整机/改版/方向未定默认必做 | 用户原话、已知产品事实与约束、已有 brief/产物索引（如有） | 问题与业务目的、目标用户与场景、痛点与体验诉求、期望视觉感受与使用效果、约束、可探索空间、待验证事项、成功标准；并严格区分**已确认事实 / GPT 推断 / 待验证假设 / 必须遵守约束 / 尚待用户决策**；主动指出隐含问题与设计机会 | 局部修正且已有有效 brief/方向记录，或用户已给出明确规格且不改变方向；在 `design-cognition.json` 与任务记录写明跳过理由 |
| **0→1 现场核实与认知修正** | ZCode 完成真实现场调查后，发现证据确认/推翻/补充了 GPT 认知或约束 | 项目结构/页面组件/设计规范/视觉资产/业务规则/运行环境证据（文件路径、`file:line`、sha256 或摘要） | 逐项标明哪些事实被证实、哪些推断被推翻、哪些约束新增/变化；有实质推翻时用 `--prior-consult` + `--feedback` 回传，让 GPT 修正认知 | 现场证据只补充无冲突的细节且不影响方向/约束时，可只写入 brief 与记录 |
| **1 设计方案共创** | 方向存在真实结构分歧、产品概念/视觉体系未定、或自评对策略/层级有实质不确定 | 需求认知、现场证据、约束、已有方向卡/参考素材；需要比较时给候选策略而非只给结论 | 设计策略推演、候选之间真实差异、信息层级/构图/视觉重心/交互方向、产品定位匹配、失败风险、比较与推荐意见 | 已有有效方向基线且本次不改结构/视觉体系、或单方向由现有体系唯一决定；写理由 |
| **Prompt 共创** | 首次真实生成正式方向图/素材前；或诊断后需要重写 Prompt 时 | 设计 Brief、初始 Prompt、硬约束、视觉上下文包（参考素材路径/用途；需要判断像素时附真实参考图） | 至少包含：设计意图、主体及构图、视觉风格和材质、色彩/光照/层次、图片比例及使用场景、必须保留的元素、必须避免的问题、完整优化版 Prompt、主要修改理由及生成风险 | 纯技术性局部编辑且不改提示词语义、复用已共创的系列块且仅做无意图变化的参数调整；写理由并绑定沿用的 Prompt |
| **6.1 生图后视觉诊断** | 生成后按任务价值触发：正式素材、方向关键图、主视觉、需要判断放入页面后的效果，或自评仍有实质视觉不确定；用户明确要求时必做 | **真实图片像素**（原始生成图；判断页面使用效果时再加目标位置说明与真实页面渲染截图），设计 Brief、Prompt、约束与问题 | 是否符合需求/Brief/Prompt；构图与视觉重心、色彩/质感/细节、明显生成缺陷、产品内适用性；逐条给缺陷、证据、影响、优先级（P0/P1/P2）与可执行修改建议 | 确定性处理、纯非视觉的格式/裁切调整、已有同批像素同问题结论且无新像素；写理由 |
| **迭代反馈** | 诊断发现需修改、或真实页面/新证据改变判断 | 新图片/新截图、执行结果、变化点、原诊断 | 先分类问题：方向 / 构图 / 主体 / 风格 / 局部瑕疵 / 使用效果；选择重新推演方向、改 Prompt、调主体比例、调材质色彩、局部编辑或重渲染页面；记录前后版本与新证据下的判断修正 | 问题已解决且无新证据；不得为固定轮次重复生成 |

**入口顺序不能跳**：需求认知先于方向投入，现场核实先于把推断当事实，Prompt 共创先于正式生成，视觉诊断先于把生成物当最终素材；每一步不等待外部批准，但必须留下真实材料、真实调用（或诚实降级）与 ZCode 处置。

---

## 3. 各环节输出契约

### 3.1 需求认知

GPT 不能只复述用户原话。输出必须包含：

1. **问题与业务目的**：真正要解决的问题、设计目标、业务目的。
2. **目标用户与场景**：谁、在什么时刻、完成什么任务、当前阻碍。
3. **痛点与体验诉求**：真实痛点、体验目标、希望产生的视觉感受与使用效果。
4. **必须遵守的约束**：产品/业务/品牌/平台/隐私/安全/技术边界，注明来源或标为推断。
5. **可自由探索的设计空间**：哪些可以改变、哪些不能改变。
6. **尚不明确、需要验证的事项**：写清缺什么证据、会改变什么决策。
7. **成功标准**：设计结果怎样才算成功，可观察/可判定。
8. **主动发现**：材料范围内可见的隐含问题与设计机会（没有就不编造）。

并逐项区分：**已确认事实 / GPT 推断 / 待验证假设 / 必须遵守约束 / 尚待用户决策**。GPT 不应为了完善文档反复追问；只有缺失信息会影响设计方向、重大业务规则或用户拍板时才提问（写入 `user_decision` / 待决），其余按假设推进并标明验证方式。

### 3.2 现场核实与认知修正

ZCode 必须读真实项目，而不是把 GPT 的推断直接变成设计输入：

- 调查现有产品结构与功能、页面与组件现状、现有设计规范/视觉资产、业务规则与不可破坏行为、实际运行环境与技术限制。
- 把有价值的新证据反馈给 GPT：确认的保留、推翻的重写、新增约束纳入约束清单；需要回传时使用 `--prior-consult` + `--feedback`，按 `EXECUTED` / `REPORTED` / `INFERENCE` / `ASSUMPTION` / `NOT_VERIFIED` 标注证据性质。
- GPT 的认知修正结果写回 `design-brief.md` 与 `design-cognition.json` 的 `requirement.site_evidence`；ZCode 仍是现场事实与工程决策的权威。

### 3.3 设计方案共创

GPT 参与的是**结构层与策略层判断**，不是替 ZCode 选方向：

- 推演可行设计策略；比较候选之间的**真实差异**（结构骨架、信息组织、导航/交互模型、视觉母题，而非换色/换圆角）。
- 判断信息层级、构图与视觉重心、主动作位置与交互方向；结合产品定位给建议；指出可能导致失败的风险；比较后给出推荐意见及代价。
- 方向数量仍按 `SKILL.md` 阶段 1 与 `direction-strategy.md` 的规则自适应，不为形式制造多个相似方案。
- 方向卡、共用任务块/原则转译块、真实 GPT 生图、差异实测、`direction-approved.md` 三出口和 SG1 不变；GPT 推荐只是输入，三出口与最终决策由 ZCode 记录。

### 3.4 Prompt 共创

DesignWise 先按 `image-generation.md` 生成**初始 Prompt** 并落盘，再交给 Copilot 咨询（材料至少包含设计 Brief、初始 Prompt、硬约束、参考素材及其用途/路径；需要判断参考图本身时附真实图片并逐图写 `--image-note`）。GPT 必须做实质性视觉设计判断，不能只做翻译或文字润色；输出至少包含：

1. 设计意图
2. 主体及构图
3. 视觉风格和材质
4. 色彩、光照和层次
5. 图片比例及使用场景
6. 必须保留的元素
7. 必须避免的问题
8. 完整优化版 Prompt（可直接进入生图）
9. 主要修改理由及生成风险

ZCode 核实每条建议，记录 `ADOPTED` / `MODIFIED` / `REJECTED` 与理由，把最终 Prompt 单独落盘（不得只改内存或事后补写）；真实生成必须使用**最终 Prompt**，生成记录绑定其文件与 sha256。GPT 优化建议全文留在 Copilot 官方记录，设计侧记录引用该记录并保留初始/GPT 版/最终 Prompt 三条文件链。

### 3.5 生图与溯源强化

继续使用 `scripts/zcode_image.py` 现有链路，不另建生图适配器。正式生成必须保留并可互相校验：

- 原始 Prompt、GPT 优化建议（官方 consult 记录）及最终 Prompt（三份文本及其 sha256）；
- 实际生图模型、profile/complexity/quality/尺寸/格式等参数、`request_id`（本次生成任务 ID）、请求/生成/完成时间；
- 原始图片文件、图片 SHA-256、`status: ok` 的 `--meta-out` 记录；
- 资产版本（`asset_version`）与使用位置（`consumers`）及 `asset-manifest.json` 登记；
- 以上链路由 `design-cognition.json` 索引并由 `scripts/cognition_record.py verify` 校验。

### 3.6 视觉诊断（必须收到真实像素）

用 Copilot 当前正式视觉证据能力提交：`--image` + 逐图 `--image-note` + `--visual`（图片数量/格式/大小按宿主 `--help` 现场确认；最多 6 张，超限时选代表性图片并说明缺口）。**不得用路径、文字描述或纯文字咨询冒充看像素**；没有图片时若必须问论证链，只用 `--allow-text-visual --reason` 并明确记录 `visual_review.satisfied=false`，不算视觉诊断。

- 至少提供生成图的真实文件；需要判断产品内实际使用效果时，再加目标位置说明与真实页面渲染截图（来自 `prototype/screenshots/` 或真实渲染工具），逐图写清场景/状态/版本。
- GPT 必须分析：是否符合原始需求与设计 Brief、是否忠实执行 Prompt、构图/视觉重心是否合理、色彩/质感/细节是否协调、是否有明显生成缺陷、放入实际产品后是否适用；输出逐条**缺陷、证据（可见位置/特征）、影响、优先级 P0/P1/P2、可执行修改建议**。
- **成功返回不等于理解像素**：要求模型指出可由原图核实的可见特征（文字/按钮/主体位置/状态等），ZCode 对照原图独立核对并把核对结果写入 `visual_understanding_check`；核不上则标记为未验证，不得宣称已基于画面诊断。
- 诊断记录引用 Copilot 官方记录的 `request_key`、`requested_model`、`actual_model`、`fallback`、`images_sha256` 与 `image_delivery.payload_attached.verified`，不复制第二套审计台账。

### 3.7 反馈驱动的迭代

先归类，再动作，不盲目重复生成：

| 问题类型 | ZCode 动作 | 证据要求 |
|---|---|---|
| 设计方向错误 | 回阶段 1 重新推演方向/结构假设 | 方向卡、新方向图或结构修正说明 |
| 构图问题 | 修改 Prompt 的构图/层级/视觉重心，必要时重生成 | 新最终 Prompt + 新图 + 前后关联 |
| 主体问题 | 调整主体、比例、裁切或参考意图 | 新图/编辑记录 + sha256 |
| 风格问题 | 调整材质、色彩、光照、表现手法；必要时先定系列锚点 | 新 Prompt + 新图 + 对照 |
| 局部瑕疵 | 优先 `--markup` 局部编辑，不重生成整图 | 编辑前图/标记/后图 + `edit_quality.py` 量测 |
| 使用效果问题 | 结合真实页面渲染截图重新判断，必要时改原型/槽位/构图 | 页面渲染截图前后对照与槽位核对 |

- 迭代后用新图片/新证据回传（`--prior-consult` + `--feedback`）让 GPT 修正原判断；ZCode 自主决定采纳/修改/拒绝。
- 每次迭代必须关联前一版本（parent image sha256 / 资产版本 / meta 文件），保留优化前后真实结果供比较；不人为设定固定迭代次数，以设计质量与验收判据达标为停止条件。只改页面、未换生成图的 `page_recheck` 用真实渲染截图的前后 sha256 记录（同一 generation 可复用），不为了凑版本链重生成图片。

---

## 4. ZCode 处置与设计追溯记录

每条重要建议（需求认知修正、方向推荐、Prompt 修改、视觉缺陷）都要有明确处置：

- `ADOPTED`：按建议执行，引用落地文件/版本/证据；
- `MODIFIED`：部分采纳或换实现，写清改法与理由；
- `REJECTED`：不采纳并写理由（与产品规则/约束/真实证据冲突，或代价不成立）。

建议、处置与模型调用记录写入任务目录 `design-cognition.json`（schema `designwise-design-cognition/v1`），并在 `design-brief.md` / `direction-approved.md` / `prototype-notes.md` / `generation-log.md` 的对应段落引用。该文件是**设计决策与产物追溯索引**：

- 引用 Copilot 官方 consult 记录路径与关键摘要；不复制原始回复、完整材料、身份核验台账或图片证据库；
- 记录需求认知结构化结果与现场修正、方向共创、Prompt 三版本链与处置、每次生成与视觉诊断、迭代前后链；
- 用 `python3 scripts/cognition_record.py verify --task-dir <任务目录> --record design-cognition.json` 校验路径、sha256、prompt/生成绑定、图片与 consult 记录的对应关系；模型身份与 fallback 以官方记录字段和宿主核验为准。

**降级记录**：任一环节跳过或 Copilot 不可用时，写 `status: "skipped"` 或 `"unavailable"` 与 `reason`，不得伪造 consult 记录或把未做写成已做。不影响阶段内本地工作继续，但最终交付必须如实列出未完成项。

### 4.1 `design-cognition.json` 顶层字段

| 字段 | 必填 | 内容 |
|---|---|---|
| `schema` | 是 | `designwise-design-cognition/v1` |
| `task` | 是 | 任务标识 |
| `asset_manifest` | 建议 | 任务内 `asset-manifest.json` 相对路径；提供后校验 generation 的资产 id/文件/sha256/consumers |
| `requirement` | 是 | `status`（`done`/`skipped`/`unavailable`）；`done` 时含 `consult_record`、`cognition`（12 字段：`problem_and_purpose`、`target_user_scenarios`、`pain_points_needs`、`desired_visual_feel`、`confirmed_facts`、`gpt_inferences`、`assumptions_to_verify`、`constraints`、`user_decisions`、`design_space`、`design_opportunities`、`success_criteria`）与 `site_evidence`（`sources`、`confirms`/`overturns`、`feedback_summary`；有 `overturns` 时必须有有效 `feedback_consult`）；跳过/不可用写 `reason` |
| `direction` | 是 | `status`；`done` 时含 `consult_record`、`summary`、`dispositions` |
| `prompts[]` | 是 | 每项 `id`、`status`、`initial_prompt`、`gpt_prompt`、`final_prompt`（各可带 `*_sha256`）、`consult_record`、`dispositions`；有 `ADOPTED`/`MODIFIED` 时 `final_prompt` 不得仍等于初始 Prompt |
| `generations[]` | 是（至少一条） | 每项 `id`、`asset_id`、`version`、`prompt_id`、`image`、`sha256`、`meta`、`request_id`、`action`（`generate`/`regenerate`/`local_edit`）、`parent`（非首次生成必填）、`consumers`、`diagnosis`；`meta` 须 `status: ok` 且 `request.prompt_file`/`prompt_sha256` 绑定 Prompt 最终版 |
| `generations[].diagnosis` | 是 | `status`；`done` 时含 `issue_type`（六类或 `none`）、`consult_record`、`images[]`（`path`/`sha256`/`note`，sha256 必须出现在官方记录 `images[]`）、`dispositions`、`findings[]`（`defect`/`evidence`/`impact`/`priority`/`action`）与 `visual_understanding_check`（`features`/`verified`/`method`） |
| `generations[].diagnosis_history` | 否 | 同一生成图在修订/页面复验前的早先视觉诊断列表；每项结构与 `diagnosis` 相同，同样校验真实图片、官方 consult 记录、视觉准入与 `visual_understanding_check`；最新诊断留在 `diagnosis` |
| `iterations[]` | 否（有迭代则必填） | `issue_type`、`action`（`direction_rethink`/`prompt_revise`/`regenerate`/`local_edit`/`page_recheck`）、`rationale`、`from_generation`、`to_generation`；图片迭代用 `before_sha256`/`after_sha256` 绑定前后生成图，目标生成必须有 `parent` 且 action 不能是 `generate`；`page_recheck` 可复用同一 generation，必须提供 `before_screenshot`/`after_screenshot`（对象，含 `path`/`sha256`，前后哈希不得相同） |

`consult_record` 指向官方 `consult` 记录（宿主 `copilot_sol.py` 的正式输出）：`ok=true`、`identity_valid=true`、`requested_model == actual_model`、`fallback`/`fallback_used=false`、`request_key`/`reply_sha256`/`reply_text` 存在；诊断还要求 `visual_review.satisfied=true` 与 `image_delivery.payload_attached.verified=true`。`scripts/cognition_record.py` 只做上述结构与文件/哈希绑定校验，不重新实现 Copilot 身份核验或审计台账。

---

## 5. 宿主入口与调用纪律

- 每次使用前现场确认入口与参数（宿主 Copilot skill 目录、`--help`、`doctor`），入口、默认/兜底模型与图片限制以 `copilot-integration.md` §4.0 和现场输出为准，不把本文件示例当契约。
- 当前正式入口形态（示例，按现场替换）：`copilot_sol.py consult --materials <材料> --question <问题> --out <任务记录目录> --json`；视觉咨询加 `--image <真实图片> --image-note <场景说明> --visual`；执行反馈修订用 `--prior-consult <父记录> --feedback <反馈文件>`。
- **有效主模型调用**：`requested_model == actual_model == 宿主当前主模型` 且 `fallback`/`fallback_used == false`；fallback 结果按宿主退出码与记录处理，不当作主模型履约，不用它冒充建议。身份核验由宿主记录机制承担，设计侧只引用并核对结果。
- 材料最小充分：只给判断本次问题所需的 brief、约束、初始 Prompt/图片、页面说明与证据，不把整个仓库或历史对话倒进去；不发送凭据、隐私或任务外内容；外部披露边界与任务成本按全局授权规则。
- `SKILL.md` §11 的宿主适配与 `copilot-integration.md` §4.0 仍是入口/模型/图片能力的唯一维护点；本文只规定设计认知闭环的材料、输出与处置。

---

## 6. 与现有文档的关系

- 阶段与 SG 门：`app-visual-workflow.md` 展开；本文在各阶段补充 GPT 认知步骤与模板。
- 可选审美咨询/评审交接包：`design-review-handoff.md`；本文的常态化认知闭环与它共用同一条 Copilot 咨询入口，不新增第二套咨询机制。
- 生图规则与视觉上下文包：`image-generation.md`；本文的 Prompt 共创在其初始 Prompt 与五件套之后、真实生成之前执行。
- 素材清单与版本/消费者：`image-assets.md` 与 `asset-manifest.json`；`design-cognition.json` 只补设计认知与 Prompt/版本链路，不替代素材清单。
- 视觉诊断方法与缺陷库：`visual-diagnosis.md`；本文规定何时把真实像素交给 GPT、如何记录诊断与处置，方法判据仍由 DesignWise 负责。

**反模式**：把 GPT 推荐当设计裁决；只拿文字描述让 GPT 评价画面；生成后才补 Prompt 或伪造型号/时间；同一批图同问题反复调用；忽略现场证据照搬 GPT 早期推断；为固定轮次重复生成；把 `visual_understanding_check` 自述当独立验证；绕开官方 Copilot 记录另建调用/台账。
