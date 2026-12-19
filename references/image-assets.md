# 素材管理 · 选择、复用、清单与溯源

> **读这份文档的时机**：判断视觉主角该用什么、决定某张图取真图/生成/程序化、登记或替换素材、跨 HTML 与原生复用同一批资产时。
> **一句话立场**：**先决定主角素材是什么，再决定怎么把它做出来；素材清单是唯一事实源。**
> **不重复的规则**：生图 prompt 与失败处理见 `references/image-generation.md`；原生交付包见 `references/design-handoff.md`。

---

## 1. 先选主角素材

一个界面通常只有一个视觉主角。先定它属于哪一类：

| 内容特征 | 主角素材 | 该用 | 反例 |
|---|---|---|---|
| 真实物体/人物/地点/产品 | **真实摄影** | 主体清晰、可裁切、许可可查 | stock「微笑握手」凑数；AI 图冒充真机 |
| 抽象概念/情绪/叙事背景 | **原创插画/场景/氛围图** | 生成即最优载体 | 硬找「大概相关」的 stock 图 |
| 数值/趋势/对比/结构 | **数据可视化** | 真实数据与明确刻度 | 装饰性 3D 球代替数据 |
| 材质/光泽/纹理 | **程序化材质**（CSS/SVG/Canvas） | 可调、可响应、零版权风险 | 大位图铺满导致体积暴涨 |
| 一句话/名字/数字 | **字即图**（排版主视觉） | 字号跨度、字重对比、留白服务那一句 | 给大字配一堆无关装饰 |
| 实体包装/卡片 | **实物仿制**（纸感/阴影/3D） | 材质线索真实 | 拿 mockup 模板截图当成品 |
| 使用情境 | **场景/人物** | 真实场景或明确标注为演示的合成 | 明显摆拍的商务图讲工程师故事 |

**顺序**：内容 → 主角素材 → 载体（真图/生成/程序化）→ 实现。主角定不下来，通常说明产品要传达什么还没想清，回 `references/product-value.md`。

### 1.5 视觉资产计划（整机/多页必做）

在 SG0 末尾列出范围内所有需要图像的槽位，写入 `design-brief.md` 或 manifest 的 `plan`：

| 位置 | 角色 | 内容职责 | 来源 | 尺寸/比例/裁切 | 主题变体 | 消费者 |
|---|---|---|---|---|---|---|
| P1 首页 hero | illustration | 建立产品气质与场景 | 生成 | 1080×720 cover / 焦点 0.5,0.35 | light/dark | prototype, android |
| X2 空态 | empty | 解释状态 + 引导添加 | 生成/矢量 | 800×800 contain / 透明 | light/dark | prototype |
| P4 背景纹理 | texture | 阅读氛围，不抢字 | 程序化/CSS | 1080×1920 tile | light/dark | prototype, android |

规则：
- **每个槽位先问去掉后信息是否损失**；无损的装饰不进入计划。
- 同一角色/场景只生成一次，用变体覆盖尺寸/主题；不重复生成相似图。
- 计划里没有的图像不临时加；确需新增先更新计划与范围。
- **尺寸列不要只写像素**：按 `image-generation.md` §4.6 落成槽位合同（容器/比例/裁切/焦点/安全区/输出像素/透明/图内文字），生成前用 `asset_slot.py check` 校验。计划阶段就要回答"这张图能不能活过裁切"，而不是生成后再试。

---

## 2. 内容必需 vs 装饰

沿用真图诚实性测试：

> **去掉这张图，信息是否有损？** 有损 → 内容必需；无损 → 装饰。

- 内容必需：必须取真图或生成；**绝不用 CSS 色块 / SVG 几何 / stock 氛围图糊弄**。
- 装饰：默认不生成；可以程序化，也可以不加。
- 拿不准：按内容必需处理。

**取图来源**：Wikimedia Commons、Met/AIC Open Access（公共领域/免版权）；Unsplash/Pexels（免版权）；用户自己的产品/品牌走 `references/brand-asset-protocol.md`；具名产品/品牌必须取官方 logo。

---

## 3. 素材三态

| 状态 | 定义 | 能否进产品 | 去哪 |
|---|---|---|---|
| **参考图** | 判断输入，可作 `--ref` | 否 | `.designwise/refs/` 或项目 `refs/` |
| **方向候选图/探针图** | 方向比较，探索态（`directions.md` 方向选择门） | **否** | 项目 `design-demos/shots/` 或 `assets/explore/`（随任务记录） |
| **正式素材** | 最终产品资产 | 是 | `assets/`，登记 manifest |

**方向初稿图/探针图不是正式素材**：图内文字可能是幻觉、控件是伪的、效果可能不可实现。只能提取视觉语言，不能直接切片交付。

---

## 4. 复用优先

### 4.1 复用顺序

1. 查 `asset-manifest.json`：是否已有同用途/同视觉语言的资产
2. 查项目已有素材、设计系统、品牌资产
3. 查原型里已经使用的资产（可能只是没登记）
4. 能矢量化/程序化实现的，不生成位图
5. 确认没有可复用项，才生成

### 4.2 跨阶段复用

方向初稿/探针图（SG1）→ HTML 高保真（SG2–SG3）→ 原生（SG5）应尽量复用同一素材或同一矢量化实现：

- 方向初稿/探针图里可提取的纹理/背景/插画语言 → 生成或矢量化成正式素材
- HTML/设计稿里验证过的素材 → SG6 直接按原生密度导出，不重新设计
- 同一素材的 HTML/CSS 版本与原生 drawable/Asset Catalog 版本登记为同一 id 的变体

### 4.3 不重复生成

- 同一素材只差尺寸/裁切/格式 → 用转换生成变体，不重新生图
- 只差主题色 → 程序化调色优先
- 已有合格素材 → 不因「想再看看」重复生成

---

## 5. `asset-manifest.json` 契约

### 5.1 结构

```json
{
  "version": 1,
  "task": "<项目>-<功能>",
  "updated_at": "2026-11-09T00:00:00+08:00",
  "visual_identity": {
    "file": "docs/design/visual-identity.md",
    "version": "<derived_at>",
    "campaign": "<本批次名，可空>",
    "invariants_used": ["I1", "I3"]
  },
  "assets": [
    {
      "id": "bg-home-hero",
      "file": "assets/images/<asset-id>.png",
      "sha256": "<64 hex>",
      "type": "background",
      "source": "generated",
      "provenance": {
        "model": "gpt-image-2.6-sunburst",
        "api": "/images/generations",
        "profile": "premium",
        "complexity": "high",
        "quality": "xhigh",
        "requested_size": "1024x1536",
        "output_format": "webp",
        "compression": 82,
        "background": null,
        "prompt_file": "assets/prompts/<asset-id>.md",
        "prompt_sha256": "<64 hex>",
        "ref": null,
        "refs": [],
        "created_at": "...",
        "usage": {"output_tokens": 601},
        "purpose": "核心主题插画"
      },
      "variants": [
        {"file": "assets/images/<asset-id>@2x.png", "size": "2160x3840", "crop": "center", "format": "png", "theme": "light"},
        {"file": "assets/images/<asset-id>-dark.webp", "size": "1080x1920", "crop": "center", "format": "webp", "theme": "dark"}
      ],
      "consumers": ["prototype/index.html", "android:home", "ios:HomeView"],
      "slot": {"id": "home-hero", "contract": "assets/<project>-slots.json"},
      "routing": {"decision": "gpt-image", "reason": "复杂夜景场景，需要模型理解城市结构"},
      "crop": {"focus": [0.5, 0.35], "safe_area": "center 60%"},
      "license": "generated-for-project",
      "attribution": null,
      "status": "final"
    }
  ]
}
```

### 5.2 字段纪律

| 字段 | 规则 |
|---|---|
| `id` | 稳定、语义化、唯一；变体共用同一 id |
| `file` | 工程可直接引用的路径；不写临时目录 |
| `sha256` | **主文件**的指纹；变体各自在 `variants[].sha256` 记录（可选但推荐） |
| `type` | background / illustration / icon / texture / photo / logo / decoration / mask |
| `source` | real / generated / vector / css / user-provided |
| `provenance` | 生成物必须有模型 + prompt 文件；真实图必须有来源 URL/作者/许可 |
| `provenance.model` | 生成物必填；正式素材默认 `gpt-image-2.6-sunburst`，探索可用 `gpt-image-2.6-flare` |
| `provenance.profile` / `complexity` / `quality` | 请求档位与参数；与 `--meta-out` 一致，不能只写「high」而不写是哪一个 |
| `provenance.requested_size` / `output_format` / `compression` / `background` | 请求值；最终像素/格式以文件回读为准，`output_format` 必须与实际文件一致 |
| `provenance.prompt_sha256` / `refs` / `usage` | prompt 指纹、参考图摘要与 usage；不写 prompt 正文中的敏感内容 |
| `variants` | 尺寸/裁切/格式/主题变体；记录转换方式 |
| `consumers` | 谁在用；删除/替换前必须核对 |
| `crop` | 焦点与安全区；CSS `cover` 与原生 `CENTER_CROP` 的差异在此说明 |
| `slot` | 指向槽位合同：`id` 必填；`contract` 可指向 JSON 文件（须存在）或设计简报片段名；与 `crop` 并存时以合同为准 |
| `routing` | 为什么走这条路：`decision` ∈ `gpt-image` / `native-vector` / `native-ui` / `deterministic` / `hybrid`，`reason` 必填；AI 反复失败改原生时，理由写清失败现象 |
| `license` | real-license / generated-for-project / brand-asset / unknown |
| `status` | temp / final；**temp 不得进交付包** |
| `visual_identity` | 本批素材依据的产品身份档案：路径、版本（`derived_at`）、本次 Campaign 名、实现了哪几条不变量。**对外素材（商店图/宣传图）必填**；纯内部装饰图可省，省了要在交付说明里写一句理由 |
| `visual_identity.invariants_used` | 写编号或短名，能与身份档案逐条对上；对不上说明卡是事后补的，要回头改卡 |

**设计认知链（GPT 认知闭环）**：生成素材的 `design-cognition.json` 记录 `asset_id` / `version` / `consumers` / `request_id` / 图片 sha256 与 Prompt 最终版，并以 `asset_manifest` 路径绑定本清单；清单仍是素材唯一事实源（文件、sha256、provenance、消费者、变体）。素材更版本时新增 generation 记录与 `parent` 关联，不覆盖旧图；`scripts/cognition_record.py verify` 只校验设计认知与版本链闭合，不复制清单、身份核验或图片证据库。口径见 `gpt-cognition-loop.md` §3.5–§3.7。

### 5.3 一致性校验

```bash
# 登记：直接用生成脚本的元数据写入 provenance（模型/参数/尺寸/格式/时间/prompt 指纹）
python3 scripts/asset_manifest.py register --manifest asset-manifest.json \
  --file assets/images/<asset-id>.webp --id <asset-id> --type illustration \
  --source generated --license generated-for-project --status final \
  --meta assets/images/<asset-id>.meta.json \
  --prompt-file assets/prompts/<asset-id>.md \
  --crop '{"focus": [0.5, 0.35], "safe_area": "center 60%"}' \
  --slot '{"id": "home-hero", "contract": "assets/<project>-slots.json"}' \
  --routing '{"decision": "gpt-image", "reason": "复杂夜景场景"}' \
  --visual-identity '{"file": "docs/design/visual-identity.md", "version": "<derived_at>", "campaign": "<本批次>", "invariants_used": ["I1"]}' \
  --consumer prototype/index.html

# 校验清单：文件存在、sha256 匹配、消费者存在、无 temp 残留、格式一致、无凭据字段、
# 槽位与路由字段合法（routing.decision 越界 / 缺 reason / 指向的 contract 文件不存在均阻断）
python3 scripts/asset_manifest.py verify --manifest asset-manifest.json
# 严格模式：生成物缺 model/created_at/prompt_file 也视为错误
python3 scripts/asset_manifest.py verify --manifest asset-manifest.json --strict-provenance
```

重新登记同一 `id` 时，未显式传参的 `crop`、`visual_identity`、变体 `theme`/`crop`、`prompt_file` 沿用旧值（不会被静默清空）；要清除必须显式给出空值/改写清单。**`--meta` 若来自 `zcode_image.py --meta-out`，`request.prompt_file` 会自动带入 `provenance.prompt_file`；只有 `status: ok`（或旧记录未写 status）才能登记，`requested`/`failed` 记录会被拒绝。**

`sha256` 只证明「文件没变」，**不证明许可正确、视觉正确或裁切正确**；这三件事分别记录。生成物缺 `provenance.model`/`created_at` 默认告警，`--strict-provenance` 下阻断；`output_format` 与实际文件格式不一致、manifest 中出现 `api_key`/`token`/`password` 等字段直接阻断。

**矢量主资产**：`source: vector` 时 `file` 可以直接是 `.svg` 或 Android VectorDrawable `.xml`，格式由后缀判定，**不填伪造的像素尺寸**；同样校验 `sha256` 与根元素（`<svg>` / `<vector>`），空文件或无根元素阻断。实际交付的矢量就登记为主文件，**不要把它的预览 PNG 当主文件、把真正上线的 XML 藏进 `variants`**。`output_format` 对矢量写 `svg`/`xml`，与后缀不一致即阻断；栅格资产的尺寸/格式回读规则不变。

---

## 6. 变体、裁切与单位

### 6.1 变体

| 变体类型 | 做法 | 注意 |
|---|---|---|
| 尺寸 | 从同一母版导出；Android density buckets；iOS @2x/@3x | 不反复有损放大 |
| 裁切 | 记录焦点/安全区；按端分别导出 | CSS cover 不等于原生 CENTER_CROP |
| 格式 | PNG（透明/无损）/ WebP（体积）/ JPEG（照片） | 透明与压缩会改变观感，需复验 |
| 主题 | 亮/暗两套；或程序化调色 | 暗色不是简单反相 |
| 状态 | 空/加载/错误占位图 | 占位图也要登记 |
| 派生 | 确定性后处理：改色、抠图、合成、缩放 | 必须记 `op` / 源文件 sha256 / 影响像素数；**不是一次生成**，不得记为模型产物 |

### 6.1.1 非栅格格式与派生素材（2026-12-12 实测口径）

- **svg**：只在拿到真实矢量 XML 时才算素材（`<svg>` 根、≥1 形状、无 script/foreignObject/外链/内嵌位图）。
  网关把 svg 请求归一成 PNG 时必须失败关闭——**改扩展名 = 伪造格式**。当前 CPA 通道不支持 svg。
- **gif**：只认真实动画 GIF（≥2 帧、帧间隔为正、trailer 完整）；单帧 GIF 按静态图处理或拒绝。
  本仓库尚无真实 GIF 产物证据，文档不得写成已验证。
- **透明 PNG**：验收看 alpha 分布（完全透明占比、四角/中心采样、透明像素下是否残留纯白 RGB），
  不看"有没有 alpha 通道"。深底 App 还要把素材实际合成到目标底色上看一眼：近黑主体在深底上会消失。
- **派生件作交付件时**：manifest 的 `file` 指向实际交付的派生文件，原始生成图放 `variants` 并标 `role=raw-generation`；
  `provenance` 仍记录生成参数，另加 `derivation`（op、from/to、pixels、source_sha256、log）。

### 6.2 px 与 dp/sp

- HTML 的 CSS px **不能直接当** Android dp 或 iOS pt。
- 换算按目标设备密度与设计基准（如 360dp 宽基准）计算，并在真机核对。
- 触控目标：Android ≥48dp，iOS ≥44pt；图标视觉尺寸小不代表触控区小。
- 字体：Android `sp`（跟随系统缩放），iOS Dynamic Type；不要用固定 px 锁死。

### 6.3 深层链接与路径

- 单文件 HTML 交付：图片 base64 内嵌，避免挪目录裂图。
- 多文件/原生：相对路径或资源引用；manifest 里写工程可解析的路径。
- 不把 `prototype/assets/img/` 的验证态路径直接写进原生交付清单。

### 6.4 素材进入设计（生成后的硬检查）

生成/取图完成必须确认四件事，缺一不算完成：

1. **真实引用**：原型或原生实际引用该文件；只在 `assets/` 里躺着、原型仍用灰块 → 未集成。
2. **槽位正确**：尺寸/比例/裁切与计划一致；焦点不丢主体；透明/满底符合用途。
3. **视觉一致**：与艺术方向卡和同批素材的色板/光照/线宽一致；不像素材拼贴。
4. **可交付**：manifest 状态为 `final`，消费者存在，变体已导出，无 temp 残留；`provenance.output_format` 与实际文件一致，`verify` 不报告凭据字段。

**不得**：用生成图冒充真实产品/品牌/用户照片；把方向初稿/探针图直接当正式素材；只交 prompt 不交文件；用一张图硬塞到多个语义不同的槽位。

### 6.5 素材验收三档（技术 / 视觉 / 产品契合）

三档分别判定、分别记录；**技术通过 ≠ 视觉通过 ≠ 能进产品**。

| 档 | 查什么 | 工具/证据 |
|---|---|---|
| **技术** | 真实格式（不是改扩展名）、尺寸与比例、alpha 与透明边缘、字节数是否超预算、文件是否可解码、是否与既有素材重复、命名、sha256 | `zcode_image.py` 回读、`asset_manifest.py verify`、`series_check.py` 重复检测；事实类证据 |
| **视觉** | 主体是否清晰可辨、槽位裁切后构图是否成立、有无图内文字/水印/伪控件、色板是否属于本系列、有无多余元素、有无生成缺陷、缩略尺寸下是否可读 | `asset_slot.py preview` 的真实裁切图 + `series_check.py` 指标 + **人看**；必须有真实预览 |
| **产品契合** | 在真实深浅底色上是否可见、放进真实容器（不是设计稿）是否成立、与原生文字/组件并排是否协调、体积与加载是否可接受 | 真实页面/真机截图；合成到实际底色的预览；包体积检查 |

规则：
- **自动指标不能单独判 PASS**：技术档可以脚本全过，视觉档必须在真实裁切/缩略图上人看；只有两档都过、产品契合有真实页面证据，才算素材通过。
- 生成缺陷（多指、错透视、断裂线条、文字糊）按视觉档缺陷处理，不靠"看起来还行"放行。
- 验收记录绑定真实文件 sha256 与预览图路径；**没有真实预览就写 NOT VERIFIED**，不拿源图想象裁切结果。
- 同一素材用于多个槽位时，每个槽位各自验收裁切与底色，不能用一个槽位的 PASS 覆盖另一个。

---

## 7. 许可与溯源

| 素材来源 | 许可记录 | 交付注意 |
|---|---|---|
| 公共领域/免版权 | 来源 URL、作者、许可名、获取日期 | 保留署名（若要求） |
| 用户提供 | 用户授权范围 | 不超出授权使用 |
| 品牌官方资产 | 官方来源、使用边界 | 不冒充、不改 logo |
| 生成物 | 模型、prompt、生成日期 | 标 generated；不声称是真实产品图 |
| 矢量化/程序化 | 原创说明 | 不复制他人矢量资产 |

**MIT 边界**：本仓库保留的 MIT 代码与版权声明必须保留；**生成素材不自动继承 MIT**，其许可按项目与生成服务条款记录。不要把「仓库是 MIT」误写成「所有生成素材都是 MIT」。

**跨项目来源（易漏）**：另一个产品的成品、中间产物、参考图、prompt 块都算**他人任务材料**，
不得直接进本项目的素材目录或 manifest。确实要借某一维时，在 `provenance` 里写明
「borrowed_from / borrowed_dimension」，并在交付说明里重复一句；只借尺度、不借版式。
判定与处置见 `cross-product-differentiation.md` §5、§7。**查不到不等于没有**——按本次任务
真实留下的材料逐项核对，零命中也要写「零命中」。

**秘密**：prompt 日志、manifest、证据包不得包含 API key、Cookie、内部链接、真实用户隐私数据。

---

## 8. 失败模式

| 症状 | 根因 | 修正 |
|---|---|---|
| 页面「图很多」但主角不明 | 没做主角选择 | 先定主角，删装饰图 |
| 内容必需的图用色块顶着 | 把「默认不生图」误解成「不许有图」 | 回诚实性测试，取真图/生成 |
| AI 图冒充真实产品/品牌 | 跳过品牌资产协议 | 取官方图；生成物标注 |
| 大图铺满导致体积巨大 | 位图做本可程序化的材质 | CSS/SVG 渐变/噪点/光效 |
| 挪目录就裂图 | 相对路径 | 单文件改 base64 内嵌 |
| 同一素材多个孤儿副本 | 复制后改一版不登记 | 变体登记 + 消费者 |
| 删除素材后界面裂图 | 没查消费者 | 删除前 `asset_manifest.py verify` |
| 两个产品的素材像同一家的 | 没读身份档案，方向卡跨项目复用 | 回 `visual-identity.md` 各推一份；结构层至少两项不同，不靠换色 |
| 原生裁切丢主体 | 只按 CSS cover 居中 | 记录焦点/安全区，逐端核对 |
| 暗色模式素材发灰 | 简单反相 | 单独生成/调色并复验 |
| 缩略图里主体只剩一块色 | 只按大图验收，没做槽位裁切 | `asset_slot.py preview` 看中心 1:1；主体不成立就重构图 |
| 技术全过但页面里很突兀 | 只做了技术验收 | 补视觉档与产品契合档：真实底色合成、真实容器并排 |
| 同一结构错误生成多次 | 没做路由判断 | 按 `image-generation.md` §4.8 换路，登记 `routing.reason` |
| 交付包混入 temp 图 | 没跑清单校验 | `status=temp` 阻断交付 |

| 素材生成了但没进原型 | 只生成未集成 | 视为未完成：接进原型、登记消费者、按真实尺寸验收；只交 prompt 不算 |
| 系列越出越多张不像一套 | 没定锚点或后续没逐张带锚点 | 按 `image-generation.md` §4.7 逐张 `--ref` + `--ref-intent`，`series_check.py` 查漂移，只重出失败项 |
| 裁切后主体没了 / 放大糊 | 没做槽位预演 | 生成前槽位合同 + `asset_slot.py preview` 看真实裁切；不够重构图 |
---

## 9. 与其他文档的分工

| 问题 | 去哪 |
|---|---|
| prompt 怎么写/模型能力/失败树 | `references/image-generation.md` |
| 品牌官方资产取用 | `references/brand-asset-protocol.md` |
| 原生交付包素材清单 | `references/design-handoff.md` |
| 对比度/可读性 | `references/content-guidelines.md` |
| 参考板与外观账本 | `references/design-research.md` |
| GPT 需求/方向/Prompt 共创、生图后视觉诊断与版本迭代 | `references/gpt-cognition-loop.md`；追溯校验 `scripts/cognition_record.py` |
