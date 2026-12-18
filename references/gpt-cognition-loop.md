# GPT 全流程设计认知闭环

> **读这份文档的时机**：从需求入口开始设计任务、准备做方向判断、生成正式图片、需要真实视觉反馈或迭代时。
> **权威**：阶段、Gate、证据门与产物契约以 `SKILL.md` 为准；本文只展开 GPT 认知在 0–6 流程中的**调用时机、材料、输出、处置与追溯**，不新增阶段、不另立 Gate、不改变 `direction-approved.md` 的决策权。
> **一句话立场**：**GPT 负责设计认知建议，ZCode 负责现场判断、设计判断与工程执行，用户保留产品方向、方向选择与重大取舍权。** 认知意见不是设计裁决，不构成审批，也不替代真实生图、真实渲染或真机证据。
>
> **角色与两条能力链**：**GPT 认知能力**经正式 Copilot 咨询入口调用当前配置的 GPT 主模型，负责需求理解与问题发现、现场证据反馈后的认知修正、设计方向推演、图片生成 Prompt 共创、真实生成图片的视觉诊断与根据新证据的迭代建议；**Copilot 治理能力**负责工程任务合同与状态、证据登记与追溯、PARTIAL 推进与风险收口、必要的治理和审计。**设计认知 CONSULT 与工程治理是两条独立能力链**：设计认知咨询不需要额外建立治理任务合同，也不得因为不需要治理合同而跳过规定的 GPT 认知咨询。**DesignWise 定义 GPT 认知触发时机、材料和输出契约；ZCode 原生 Agent 在规定节点通过正式 Copilot 入口实际调用 GPT，并独立决定如何使用建议。** 不新增 Provider、模型路由、调用机制或第二套证据系统。

---

## 1. 边界：只用正式 Copilot，只做一次真实认知链

- **唯一通道**：当前正式 Copilot 的咨询入口（`copilot-integration.md` §4.0 的统一宿主适配）。不新建第二套 GPT 调用、Provider、路由、凭据、图片证据库、审计台账或模型身份核验机制；**不重新实现 Copilot 身份核验或审计台账**。
- **两类能力链分开**：GPT 认知咨询（本文件）与 Copilot 工程治理（合同/状态/证据/收口）相互独立；是否咨询按本文触发规则判断，不取决于是否建治理合同；进入治理本身不触发认知，规定场景的认知咨询也不需要治理合同。
- **规定触发优先**：本文规定必须参与的环节（阶段 0 规定场景、Prompt 共创、用户明确要求或关键素材的视觉诊断等）必须真实发起；`design-review-handoff.md` §1 的「影响面大 × 有真实产物 × 实质不确定」只用于规定场景之外的可选审美咨询，不能覆盖或减免规定触发。
- **CONSULT 与 REVIEW 分开**：需求理解、方向推演、Prompt 共创、图片缺陷诊断、新证据修正用 CONSULT；重大视觉方向的独立挑战、重要候选的阶段性审查、用户明确要求的独立评审才用 REVIEW。不得把每次 CONSULT 自动升级为 REVIEW；REVIEW 仍按 `design-review-handoff.md` 与宿主正式入口执行。
- **不重复调用**：同一问题、同一批像素/材料、同一决策不重复发起；只有新的实质证据、问题根因变化或原判断被推翻时才带增量重问。没有新证据时，ZCode 沿用已有记录并继续本地判断。
- **失败如实降级**：入口不可用、图片传不进去或记录无法通过 Copilot 正式有效性校验时，记录「未完成真实 GPT 认知」及原因（模型调用失败/身份或响应无法由官方校验确认时为「未完成真实主模型认知」，授权 fallback 经校验通过后按实际模型披露），继续本地设计与验收。**合法别名回显与 Copilot 授权的 fallback 是合法结果**：以 Copilot 正式校验接口为准接受并透明披露实际模型、`fallback_tier` 与尝试链，不冒充主模型；**GPT fallback：如实记录实际模型与 fallback 情况**；不得伪造调用、模型身份、图片理解或 fallback 状态。
- **不反客为主**：GPT 不执行工程、不改文件、不替 ZCode 做设计决策或工程决策；ZCode 保留设计判断、技术决策和工程执行权，逐条判断建议并记录 `ADOPTED` / `MODIFIED` / `REJECTED`。

---

## 2. 全流程调用点

| 环节 | 何时发起 | 材料 | 必须产出 | 何时可跳过（须写理由） |
|---|---|---|---|---|
| **0 需求认知** | 用户提出设计任务、进入阶段 0 时；**规定必须参与**：新产品设计、整机 UI/UX 重设计、全新视觉体系、尚无有效设计 Brief 或设计方向未确定的任务；须先于设计方向和方案投入 | 用户原话、已知产品事实与约束、已有 brief/产物索引（如有） | 必须输出 8 项：真正要解决的产品问题、目标用户及使用场景、核心痛点与体验诉求、产品与业务约束、可探索的设计空间、尚待验证的假设、可观察的成功标准、潜在设计机会与隐含问题（含期望视觉感受与使用效果）；并严格区分**已确认事实 / GPT 推断 / 待验证假设 / 必须遵守约束 / 尚待用户决策** | 已有有效 Brief、方向确定且只是局部修正；在 `design-cognition.json` 与任务记录写明跳过理由 |
| **0→1 现场核实与认知修正** | ZCode 完成真实现场调查后，发现重要事实推翻、修正或补充了 GPT 原有认知或约束 | 项目结构/页面组件/设计规范/视觉资产/业务规则/运行环境证据（文件路径、`file:line`、sha256 或摘要） | 保留原有认知记录；逐项标明哪些判断被证实、哪些推断被推翻、哪些产品约束新增/变化；用 `--prior-consult` + `--feedback` 回传，让 GPT 基于新证据修正认知 | 没有实质认知变化或现场证据只补充无冲突细节且不影响方向/约束时不重复调用，可只写入 brief 与记录 |
| **1 设计方向咨询（建议，非选择）** | 按 `directions.md` 形成 2–3 个机制差异候选（或单方向依据）、存在真实结构/信息架构/导航/交互/视觉分歧时；优先附候选真实渲染证据（原生单屏/关键操作；HTML 仅可选） | 需求认知、现场证据、约束、候选记录、参考素材与真实截图 | 候选方向的实质差异、信息组织与视觉重心、用户体验影响、各方向的优势/代价/风险、推荐意见与理由；ZCode 逐条 `ADOPTED/MODIFIED/REJECTED` | 已有有效方向基线且本次不改结构/视觉体系，或同项目已选方向后迭代；写理由；不为形式制造相似方向 |
| **Prompt 共创** | **首次正式生成方向图、主视觉或重要图片素材前必须参与**；或诊断后需要重写 Prompt 时 | 设计 Brief、初始 Prompt、硬约束、视觉上下文包（参考素材路径/用途；需要判断像素时附真实参考图） | 至少包含：设计意图、主体及构图、视觉风格和材质、色彩/光照/层次、图片比例及使用场景、必须保留的元素、必须避免的问题、完整优化版 Prompt、主要修改理由及生成风险 | 复用已共创的系列 Prompt、纯技术性局部编辑且不改提示词语义、仅调整参数且不改变设计意图；写理由并绑定沿用的 Prompt |
| **阶段 3 / 生图后视觉诊断** | 生成后**用户明确要求或关键素材评审时必须参与**；正式素材、方向关键图、主视觉、需要判断放入页面后的效果，或用户对生成图不满意、自评仍有实质视觉不确定时 | **真实图片像素**（原始生成图；判断页面使用效果时再加目标位置说明与真实页面渲染截图），设计 Brief、Prompt、约束与问题 | 是否符合需求/Brief/Prompt；构图、比例与视觉重心、色彩/材质/光照、主体细节与生成缺陷、与 App 视觉体系及页面使用问题；每项含缺陷描述、图片中的可见证据、对最终体验的影响、优先级（P0/P1/P2）与可执行修改建议 | 确定性处理、纯非视觉的格式/裁切调整、已有同批像素同问题结论且无新像素；写理由 |
| **SG2/SG3 原生代表任务切片诊断（V6 前移）** | 重大设计/新体系/已有原生工程重大改版在代表任务切片完成首轮真实渲染（或关键状态/交互有真实画面）时；在扩全应用之前**必须**结合真实画面诊断纠偏（若用户对生成图/画面不满意亦触发） | 真实原尺寸单屏、关键状态/交互证据、构建/设备信息、原目标/方向/约束/问题 | 可见的任务/层级/构图/原生质感/交互与状态问题清单、用户影响、根因与不确定性、最高优先级纠偏动作、可观察修复信号与同条件复验方式；每项带图片位置/状态，禁编造图中不可见的交互；ZCode 核实后记录处置 | 尚无真实画面/无新像素/同一证据同问题已有结论；写理由 |
| **迭代反馈** | 诊断发现需修改、或真实页面/新证据改变判断 | 新图片/新截图、执行结果、变化点、原诊断 | 先分类问题：方向 / 构图 / 主体 / 风格 / 局部瑕疵 / 使用效果 / 页面展示；按问题类型选择重新推演方向、改 Prompt、调主体比例、优化视觉描述、局部编辑、结合真实页面重诊或改页面重渲染；记录前后版本与新证据下的判断修正 | 问题已解决且无新证据；不得为固定轮次重复生成或重复 CONSULT |
| **全链路视觉判断与纠偏（5.0）** | 按需参与需求/产品洞察、竞品与方向研究、方向取舍、Prompt/图像计划、生成诊断、高保真原型评审、原生实现偏差与真机体验诊断、修复后判断；有真实像素/运行证据且存在视觉判断不确定、方向漂移、网页感/模板感、样机与真机偏差、用户不满或关键实现偏差时 | 原目标/用户决策/参考/选定方向/设计原型/当前实现/真实截图/交互关键帧/历史问题（有图给真实图，动态问题给关键帧/录屏/运行观察） | 证据化视觉/体验问题清单、UX 影响、根因与不确定性、最高优先级修复、可观察修复信号、后续复验方式；按 §3.8 输出 | 无新关键证据/仅机械参数调整/已有同证据同问题结论且无变化；写理由；不设固定多轮流程 |

**入口顺序不能跳**：需求认知先于方向投入，现场核实先于把推断当事实，Prompt 共创先于正式生成，视觉诊断先于把生成物当最终素材；规定场景必须真实调用（或诚实降级），不得以可选咨询口径跳过；每一步不等待外部批准，但必须留下真实材料、真实调用（或诚实降级）与 ZCode 处置。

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
- 把有价值的新证据反馈给 GPT：保留原有认知记录；确认的判断保留、推翻的推断重写、新增产品约束纳入约束清单；需要回传时使用 `--prior-consult` + `--feedback`，按 `EXECUTED` / `REPORTED` / `INFERENCE` / `ASSUMPTION` / `NOT_VERIFIED` 标注证据性质，让 GPT 基于新证据修正原判断。
- 没有实质认知变化不重复调用。GPT 的认知修正结果写回 `design-brief.md` 与 `design-cognition.json` 的 `requirement.site_evidence`；ZCode 仍是现场事实与工程决策的权威。

### 3.3 设计方向咨询（建议，非选择）

GPT 参与的是**结构层与策略层咨询**，不是替用户选方向：

- 推演可行设计策略；比较候选之间的**真实差异**（结构骨架、信息组织、导航/交互模型、视觉母题，而非换色/换圆角）。
- 判断信息层级、构图与视觉重心、主动作位置与交互方向；说明用户体验影响、各方向优势/代价/风险、推荐意见及理由，指出可能导致失败的风险。
- 方向候选按 `directions.md`：默认 2–3 个机制差异候选（用户指定/结构锁定时可 1 个并写「单方向依据」）→ 同数据/同设备/同初始态真实证据（原生代表任务切片优先，HTML 可选）→ **摆出来就停，由用户选择/融合/拒绝**，原话写入 `direction-approved.md`。GPT 咨询只作为建议材料（ZCode 逐条处置），**不得代替用户选择（不代替用户选择）、不得投票、不得作为方向批准**（不代替用户选择）。
- `direction-approved.md` 记录候选、截图路径+sha256、差异实测（`design_lint.py compare --screen`/`ref_card.py compare`）、八个决定的默认答案测试、机会成本与体验基调；方向选择门不因咨询结果被跳过。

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

ZCode 核实每条建议，记录 `ADOPTED` / `MODIFIED` / `REJECTED` 与理由，把最终 Prompt 单独落盘（不得只改内存或事后补写）；真实生成必须使用**最终 Prompt**，生成记录绑定其文件与 sha256。GPT 优化建议全文留在 Copilot 官方记录，设计侧记录引用该记录并保留初始/GPT 版/最终 Prompt 三条文件链。已共创的系列 Prompt 可以复用；仅调整参数且不改变设计意图时允许跳过，但必须在记录写明原因并绑定沿用的 Prompt。

### 3.5 生图与溯源强化

继续使用 `scripts/zcode_image.py` 现有链路，不另建生图适配器。正式生成必须保留并可互相校验：

- 原始 Prompt、GPT 优化建议（官方 consult 记录）及最终 Prompt（三份文本及其 sha256）；
- 实际生图模型、profile/complexity/quality/尺寸/格式等参数、`request_id`（本次生成任务 ID）、请求/生成/完成时间；
- 原始图片文件、图片 SHA-256、`status: ok` 的 `--meta-out` 记录；
- 资产版本（`asset_version`）与使用位置（`consumers`）及 `asset-manifest.json` 登记；
- 以上链路由 `design-cognition.json` 索引并由 `scripts/cognition_record.py verify` 校验。

### 3.6 视觉诊断（必须收到真实像素）

用 Copilot 当前正式视觉证据能力提交：`--image` + 逐图 `--image-note` + `--visual`（图片数量/格式/大小按宿主 `--help` 现场确认；最多 6 张，超限时选代表性图片并说明缺口）。**用户明确要求或关键素材评审时必须参与**，不得只让 ZCode 根据主观感觉反复生图；**必须提交真实生成图片像素**，确认图片确实传递给模型，不得用图片路径、文字描述或纯文字咨询冒充视觉分析。需要判断素材在 App 中的效果时同时提交真实页面渲染截图；没有图片时若必须问论证链，只用 `--allow-text-visual --reason` 并明确记录 `visual_review.satisfied=false`，不算视觉诊断。

- 至少提供生成图的真实文件；需要判断产品内实际使用效果时，再加目标位置说明与真实页面渲染截图（来自 `prototype/screenshots/` 或真实渲染工具），逐图写清场景/状态/版本；同时提供原始 Brief 与实际使用场景。
- GPT 必须分析：是否符合原始需求与设计 Brief、是否忠实执行 Prompt、构图/比例/视觉重心是否合理、色彩/材质/光照/层次是否协调、主体细节与明显生成缺陷、与 App 视觉体系是否协调、放入实际产品后是否适用；输出逐条**缺陷描述、图片中的可见证据、对最终体验的影响、优先级 P0/P1/P2、可执行修改建议**。
- **成功返回不等于理解像素**：要求模型指出可由原图核实的可见特征（文字/按钮/主体位置/状态等），ZCode 对照原图独立核对并把核对结果写入 `visual_understanding_check`；核不上则标记为未验证，不得宣称已基于画面诊断。
- 诊断记录引用 Copilot 官方记录的 `request_key`、`requested_model`、`actual_model`、`fallback`、`images_sha256` 与 `image_delivery.payload_attached.verified`，不复制第二套审计台账。

**4.2 P1 最小视觉咨询契约（原型/真机像素）**：

- **最小输入**：一个核心任务与不可变业务规则、少量 Intent/约束摘录、需要判断的编号图片（真实原型渲染或真机原图）、每张图的页面/数据状态/字体档/内容视口/平台/候选（以及同条件关系）。动态问题另交操作起始/事件/录屏/运行观察；没有同条件对应图时只做单图诊断，不比较优劣。
- **问法（不先给总评）**：① 逐图先描述你实际看到的像素事实；② 在可比范围内，什么最阻碍用户完成核心任务：设计本身、契约冲突还是实现偏差？③ 只给一个最小结构改动（可合并/重排/改变反馈位置），不要一串装饰建议；④ 哪一处必须保留？⑤ 改后要在什么同条件场景复验，什么反例会证明改错？⑥ 哪些不能从图片确认？动态/触控/触觉问题必须标证据缺口。
- **输出每条 Finding**：`图像/区域 → 可见事实 → 用户影响推断 → 根因与置信度 → 具体动作（合并/重排/反馈/层级） → 保留项 → 同条件复验场景与反例`；最后列证据缺口。禁止用“更高级/更现代”等形容词代替动作，禁止编造图片里看不到的交互/焦点/手势失败，禁止让 GPT 做审批或最终裁决。
- **ZCode 处置**：对照原图核验可见事实（`visual_understanding_check`）；模型自报“已理解”不算核验。无法从图确认的交互/动效/触感推断标为假设并补运行/录屏/触觉证据；只有“提升高级感”或发明交互的建议按 `REJECTED/MODIFIED` 记录，不照单全收。
- **有效但不替代验证**：CONSULT 不构成独立 REVIEW 或真机验收；建议须由 ZCode 实做、复渲染/真机复验后才算落地。

### 3.7 反馈驱动的迭代

先归类，再动作，不盲目重复生成：

| 问题类型 | 优先考虑的处理方式 | 证据要求 |
|---|---|---|
| 设计方向错误 | 重新推演方向/结构假设（回 SG1，按方向选择门重新出可比较候选并交用户选） | 候选机制说明、新证据/截图或结构修正说明 |
| 构图不合理 | 修改构图 Prompt 的构图/层级/视觉重心，必要时重生成 | 新最终 Prompt + 新图 + 前后关联 |
| 主体比例不正确 | 调整主体、比例、裁切或参考意图 | 新图/编辑记录 + sha256 |
| 材质和色彩不协调 | 优化材质、色彩、光照、表现手法的视觉描述；必要时先定系列锚点 | 新 Prompt + 新图 + 对照 |
| 局部生成瑕疵 | 优先局部编辑 `--markup`，不重生成整图 | 编辑前图/标记/后图 + `edit_quality.py` 量测 |
| 素材与页面不协调 | 结合真实页面渲染截图重新诊断，必要时改原型/槽位/构图 | 页面渲染截图前后对照与槽位核对 |
| 页面展示问题 | 修改页面并重新渲染 | 真实渲染截图前后 sha256（`page_recheck`） |

- 每次迭代保留前后版本、Prompt 哈希、图片哈希、GPT 咨询记录与 ZCode 处置结果；迭代后用新图片/新证据回传（`--prior-consult` + `--feedback`）让 GPT 修正原判断，ZCode 自主决定采纳/修改/拒绝。
- 每次迭代必须关联前一版本（parent image sha256 / 资产版本 / meta 文件），保留优化前后真实结果供比较；不人为设定固定迭代次数，以设计质量与验收判据达标为停止条件。只改页面、未换生成图的 `page_recheck` 用真实渲染截图的前后 sha256 记录（同一 generation 可复用），不为了凑版本链重生成图片。

### 3.8 全链路视觉判断与主动纠偏（5.0）

复用现有 Copilot 咨询/图片传输/GPT 链路，不另建视觉模型、固定多轮评审流程或第二套证据系统。GPT 作为设计认知顾问，按任务需要在以下节点参与（触发见 §2 与 §5；普通机械修改不强制）：需求/产品洞察与痛点—爽点—痒点转译（§3.1）、竞品/参考研究与方向取舍（§3.3，素材由 ZCode 提供）、Prompt/图像计划优化（§3.4/§3.5）、生成图诊断（§3.6）、高保真原型评审、原生实现偏差、真机体验诊断与修复后判断（§3.7/§3.8）。

**材料**：原目标与用户最新决定、参考/竞品观察、选定方向、设计原型/契约、当前实现与 git 基线信息（如适用）、真实截图/交互关键帧/录屏/运行观察、历史问题与已处置记录。没有真实图片/关键证据时必须标 `NOT VERIFIED` 或 `--allow-text-visual --reason`，不得用路径/文字描述冒充视觉判断；`image_delivery.payload_attached.verified=true` 只证明交付，不等于理解画面，仍须 ZCode 对照原图做 `visual_understanding_check`。

**重点找什么**（每项必须给可见/可观察证据，不凭形容词）：
- 网页感/模板感/廉价感：营销 hero、等权卡片墙、桌面 Dashboard、胶囊堆、通用渐变/玻璃、装饰堆叠；
- 信息层级混乱、首屏主角不明确、主动作弱或与装饰竞争、无意义留白/过密；
- 过度卡片化、装饰干扰语义（如进度/位置/控件被误读）、材质/层级逻辑空洞；
- 字体/数字/单位/图标/组件质量：单位缺失或从属错误、对齐/字重/等宽数字、图标线宽/尺寸、组件状态与比例；
- 缺乏产品个性/方向漂移、参考只借外观没借机制、产品事实被模板替代；
- 原型→原生失真、非原生平台习惯（网页控件、hover 依赖、假手势）、契约与实现矛盾、忠实实现仍网页化或实现缺陷误归因；
- 根因与不确定性：区分产品设计/视觉语言/交互设计/原生交接/原生实现/平台适配；证据不足处标 `UNKNOWN`，不编造交互/触控/触觉失败。

**建议输出格式（优先，不强迫固定 JSON 之外的新台账）**：每条问题写 `证据（图/区域/状态/关键帧）→ 可见事实 → 用户体验影响 → 根因与不确定性 → 最高优先级修复（最小结构改动）→ 可观察修复信号 → 后续验证方式`；另列需保留项与证据缺口。禁止用“更高级/更现代”代替动作，禁止请 GPT 审批或代替用户决策。ZCode 对照现场证据逐条处置（`ADOPTED/MODIFIED/REJECTED`），执行修改并复验；结论与原始记录仍进入 Copilot 官方记录与 `design-cognition.json`，不另建台账。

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

**降级记录**：任一环节跳过或 Copilot 不可用时，写 `status: "skipped"` 或 `"unavailable"` 与 `reason`，不得伪造 consult 记录或把未做写成已做。不影响阶段内本地工作继续，但最终交付必须如实列出未完成项。所有实际调用复用 Copilot 官方记录与 `design-cognition.json` 追溯机制，**不另建第二套调用台账**。

### 4.1 `design-cognition.json` 顶层字段

| 字段 | 必填 | 内容 |
|---|---|---|
| `schema` | 是 | `designwise-design-cognition/v1` |
| `task` | 是 | 任务标识 |
| `asset_manifest` | 建议 | 任务内 `asset-manifest.json` 相对路径；提供后校验 generation 的资产 id/文件/sha256/consumers |
| `requirement` | 是 | `status`（`done`/`skipped`/`unavailable`）；`done` 时含 `consult_record`、`cognition`（12 字段：`problem_and_purpose`、`target_user_scenarios`、`pain_points_needs`、`desired_visual_feel`、`confirmed_facts`、`gpt_inferences`、`assumptions_to_verify`、`constraints`、`user_decisions`、`design_space`、`design_opportunities`、`success_criteria`）与 `site_evidence`（`sources`、`confirms`/`overturns`、`feedback_summary`；有 `overturns` 时必须有有效 `feedback_consult`）；跳过/不可用写 `reason` |
| `direction` | 是 | `status`；`done` 时含 `consult_record`、`summary`、`dispositions` |
| `prompts[]` | 是 | 每项 `id`、`status`、`initial_prompt`、`gpt_prompt`、`final_prompt`（各可带 `*_sha256`）、`consult_record`、`dispositions`；有 `ADOPTED`/`MODIFIED` 时 `final_prompt` 不得仍等于初始 Prompt |
| `generations[]` | 是（至少有 `generations[]` 或 `native_diagnoses[]` 之一） | 每项 `id`、`asset_id`、`version`、`prompt_id`、`image`、`sha256`、`meta`、`request_id`、`action`（`generate`/`regenerate`/`local_edit`）、`parent`（非首次生成必填）、`consumers`、`diagnosis`；`meta` 须 `status: ok` 且 `request.prompt_file`/`prompt_sha256` 绑定 Prompt 最终版 |
| `generations[].diagnosis` | 是 | `status`；`done` 时含 `issue_type`（六类或 `none`）、`consult_record`、`images[]`（`path`/`sha256`/`note`，sha256 必须出现在官方记录 `images[]`）、`dispositions`、`findings[]`（`defect`/`evidence`/`impact`/`priority`/`action`）与 `visual_understanding_check`（`features`/`verified`/`method`） |
| `generations[].diagnosis_history` | 否 | 同一生成图在修订/页面复验前的早先视觉诊断列表；每项结构与 `diagnosis` 相同，同样校验真实图片、官方 consult 记录、视觉准入与 `visual_understanding_check`；最新诊断留在 `diagnosis` |
| `native_diagnoses[]` | 否（原生代表页/真机截图诊断使用；无生图任务可与空 `generations` 并存） | 每项 `id` + 与 `generations[].diagnosis` 相同的结构（`status`/`issue_type`/`consult_record`/`images[]`/`dispositions`/`findings[]`/`visual_understanding_check`）；`images[]` 指向真实原生单屏/关键状态截图，不冒充 AI 生成图，sha256 必须出现在官方记录 `images[]` |
| `iterations[]` | 否（有迭代则必填） | `issue_type`、`action`（`direction_rethink`/`prompt_revise`/`regenerate`/`local_edit`/`page_recheck`）、`rationale`、`from_generation`、`to_generation`；图片迭代用 `before_sha256`/`after_sha256` 绑定前后生成图，目标生成必须有 `parent` 且 action 不能是 `generate`；`page_recheck` 可复用同一 generation，必须提供 `before_screenshot`/`after_screenshot`（对象，含 `path`/`sha256`，前后哈希不得相同） |

`consult_record` 指向官方 `consult` 记录（宿主当前正式输出）：模型身份、合法别名、授权 fallback、响应与原始记录有效性由 Copilot 官方 `consult_result_validity` 判定，DesignWise 在隔离适配器 `scripts/copilot_verify_adapter.py` 中调用该正式接口，不复制身份算法、不写死模型名单、不信任可编辑布尔字段；适配器不可用或官方判定无效时 fail closed。记录须可消费（`schema=copilot-sol-consult/v2`、`mode=CONSULT`、`reply_text` 非空）；诊断还要求 `visual_review.satisfied=true`、`image_delivery.payload_attached.verified=true` 且证据图 sha256 确实出现在官方记录 `images[]`。授权 fallback 通过校验后保留 `fallback_used/fallback_tier/model_attempt_order/actual_model` 原值并透明披露；`scripts/cognition_record.py` 只做上述结构与文件/哈希绑定校验，不另建审计台账。

---

## 5. 宿主入口与调用纪律

- 每次使用前现场确认入口与参数（宿主 Copilot skill 目录、`--help`、`doctor`），入口、默认/兜底模型与图片限制以 `copilot-integration.md` §4.0 和现场输出为准，不把本文件示例当契约。
- 当前正式入口形态（示例，按现场替换）：`copilot_sol.py consult --materials <材料> --question <问题> --out <任务记录目录> --json`；视觉咨询加 `--image <真实图片> --image-note <场景说明> --visual`；执行反馈修订用 `--prior-consult <父记录> --feedback <反馈文件>`。
- **有效调用**：以 Copilot 官方 `consult_result_validity(record)` 为权威——正常主模型、严格白名单别名回显（如 `requested_model` 与 canonical `actual_model` 不同）与 Copilot 授权 fallback（按记录版本与有序尝试链校验）均可消费；未授权模型、非法/乱序 fallback、无效响应、被篡改记录与绑定失败拒绝。ZCode 消费时原样保留 `requested_model/actual_model/fallback_used/fallback_tier/model_attempt_order/request_key/reply_sha256/reply_text` 与图片数量/哈希、验证器/记录哈希等事实；`cognition_record.validate()` 通过 `summary.consult_disclosures` 输出每条 consult 的请求/实际模型、fallback 状态与层级、request_key、reply 哈希来源、图片数量/哈希及官方验证是否有效，在报告与记录中透明披露实际模型和 fallback，不把 fallback 冒充主模型，也不把合法 fallback 误判为失败。
- 材料最小充分：只给判断本次问题所需的 brief、约束、初始 Prompt/图片、页面说明与证据，不把整个仓库或历史对话倒进去；不发送凭据、隐私或任务外内容；外部披露边界与任务成本按全局授权规则。
- **统一失败处理**：
  - Copilot 不可用：记录真实调用失败（`status: "unavailable"` 与原因），继续其余授权工作；
  - GPT 授权 fallback：经 Copilot 正式校验通过后可使用，如实记录实际模型、fallback 层级与尝试链，不冒充主模型；
  - 模型身份无法核验：不得声称正式主模型调用成功；
  - 图片未成功传递：不得声称完成视觉诊断；
  - Copilot 正式校验无效或适配器不可用：不得声称完成有效 GPT 认知；
  - 视觉诊断未完成：对应项目保持 `NOT VERIFIED`；
  - GPT 建议不合理：ZCode 可以拒绝，并记录 `REJECTED` 与理由；
  - 全部实际调用复用 Copilot 官方记录与现有 `design-cognition.json` 追溯机制，不再建第二套调用台账。
- `SKILL.md` §11 的宿主适配与 `copilot-integration.md` §4.0 仍是入口/模型/图片能力的唯一维护点；本文只规定设计认知闭环的材料、输出与处置。

---

## 6. 与现有文档的关系

- 阶段与 SG 门：`app-visual-workflow.md` 展开；本文在各阶段补充 GPT 认知步骤与模板。
- 补充审美咨询/评审交接包：`design-review-handoff.md`（只用于规定触发之外的补充；其 §1 三条件不能减免本文规定触发）；本文的常态化认知闭环与它共用同一条 Copilot 咨询入口，不新增第二套咨询机制。
- 生图规则与视觉上下文包：`image-generation.md`；本文的 Prompt 共创在其初始 Prompt 与五件套之后、真实生成之前执行。
- 素材清单与版本/消费者：`image-assets.md` 与 `asset-manifest.json`；`design-cognition.json` 只补设计认知与 Prompt/版本链路，不替代素材清单。
- 视觉诊断方法与缺陷库：`visual-diagnosis.md`；本文规定何时把真实像素交给 GPT、如何记录诊断与处置，方法判据仍由 DesignWise 负责。

**反模式**：把 GPT 推荐当设计裁决或审批；把规定场景的认知咨询当可选跳过；因不建治理合同而跳过认知咨询；只拿文字描述让 GPT 评价画面；生成后才补 Prompt 或伪造型号/时间；同一批图同问题反复调用；忽略现场证据照搬 GPT 早期推断；为固定轮次重复生成；把 `visual_understanding_check` 自述当独立验证；绕开官方 Copilot 记录另建调用/台账。
