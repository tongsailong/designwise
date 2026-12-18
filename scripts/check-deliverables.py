#!/usr/bin/env python3
"""DesignWise 产物一致性自检（只读）。

只检查**机器可读的声明与绑定**：阶段产物是否存在、指纹是否与真实文件一致、
方向记录的决策出口与状态是否合法（实施基线唯一性按当前任务判定，不跨任务比较）、
`coverage.json` 的结构、id 集合、证据绑定与汇总结论、素材清单是否可验、
报告是否给出双验收结论。
不判断设计好坏，不改任何文件，不产生第二套质量结论。

明确不做：自然语言语义判断、文案与像素比较、对比度豁免裁定、
按修改时间推断「过期」、判断覆盖去向是否合理、把一致等同于设计通过。
证据只做存在性与类型绑定：截图内容是否来自该构建、是否覆盖该状态仍由设计评审判断。

用法：
    python3 scripts/check-deliverables.py --task-dir design-demos/<task>
    python3 scripts/check-deliverables.py --task-dir design-demos/<task> --stage 6
    python3 scripts/check-deliverables.py --task-dir design-demos/<task> --stage 4 --skip-artifacts
    python3 scripts/check-deliverables.py --task-dir design-demos/<task> --json --strict

退出码：0 = 无不一致（warning 不影响）；1 = 有不一致；2 = 用法/环境错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import native_contract  # noqa: E402  4.1 Native Design Contract 结构/阶段校验
import evidence_facts as ef  # noqa: E402  5.0 统一证据事实/轻量媒体校验

STAGE_ARTIFACTS = {
    0: ["design-brief.md"],
    1: ["directions.md"],
    # 阶段 1 的 direction-approved.md 在用户选择/合法豁免前不得存在，由 check_direction 在阶段 2 起强制
    2: ["prototype/index.html", "prototype-notes.md"],
    # 阶段 3 的评审与打磨记录写在 prototype-notes.md 内；asset-manifest.json「有素材才必需」
    4: ["handoff/README.md", "handoff/structure.md", "handoff/design-tokens.md",
        "handoff/states-interactions.md", "handoff/copy-data.md",
        "handoff/assets.md", "handoff/adaptation-a11y.md"],
    # 阶段 5 的原生工程无固定路径；verification-report.md 由阶段 5 起笔、阶段 6 定稿
    6: ["verification-report.md"],
}

# 只有存在 HTML 原型项时才成立的产物：原生优先任务（既有产品直接改原生）没有可交的原型与装订。
HTML_ONLY_ARTIFACTS = frozenset(STAGE_ARTIFACTS[2] + STAGE_ARTIFACTS[4])

COVERAGE_SCHEMA = "designwise-coverage/v1"
COVERAGE_KINDS = ("page", "overlay", "state")
COVERAGE_PROTOTYPE = ("rendered", "deferred-native", "not-applicable")
COVERAGE_REVIEW = ("reviewed", "not-reviewed", "not-applicable")
COVERAGE_NATIVE = ("todo", "done", "not-applicable")
COVERAGE_DEVICE = ("pass", "fail", "not-tested", "not-applicable")
COVERAGE_EVIDENCE_KINDS = ("render", "action", "reach", "device", "native")
COVERAGE_CONCLUSIONS = ("pass", "partial", "blocked")
COVERAGE_SCOPES = ("local-patch", "single-page", "multi-page", "full-app")
# 全应用/多页任务里，deferred-native 的跳过必须写清这五项，而不是一句「直接改原生」。
DEFER_FIELDS = ("pages", "why", "alternative_evidence", "risk")
DESIGN_VALIDATION_MEDIA = ("html-prototype", "native-runtime", "mixed")
COVERAGE_DEFECT_KINDS = ("interaction", "content", "platform", "visual", "other")
COVERAGE_DEFECT_STATUS = ("open", "fixed", "accepted-risk", "invalid")
COVERAGE_DEFECT_ROOT_CAUSES = (
    "product_design", "visual_language", "interaction_design",
    "native_handoff", "native_implementation", "platform_device_adaptation",
)
MAP_ID_RE = re.compile(r"(?<![A-Za-z0-9])([PSX]\d{1,3})(?![0-9])")

EXIT_CHOICES = ("采用", "融合", "全部拒绝")
STATUS_CHOICES = ("实施基线", "实验推荐")
SHA_RE = re.compile(r"\b[0-9a-f]{64}\b")
# 默认答案测试的四个问题各算一类；同义表达归到同一类，避免把同一个问题的两种写法
# 计成"覆盖了两类"。只核这一节是否逐类回答，不判断答案是否成立（语义判断留给评审）。
DEFAULT_ANSWER_HEADING = "默认答案"
DEFAULT_ANSWER_CATEGORIES = {
    "换到同类产品是否仍成立": ("换到同类", "换产品名", "同类产品", "同类另一个产品"),
    "能否被截图检验": ("截图检验", "能否被截图", "能被截图", "截图可", "可截图"),
    "去掉是否变差": ("去掉", "删掉", "移除"),
    "是否只是更贵的默认值": ("更贵的默认值", "更贵", "默认值"),
}
# 结论词只认「回答」，不认问题：结论词要落在结论位置（整段就是结论词、句子以它收尾、
# 或它在冒号/分隔之后打头），所以「稍后会补充」这类承诺补答不会被「会」误判成已作答。
DEFAULT_ANSWER_VERDICTS = (
    "不会成立", "不适用", "不成立", "不通用", "不接近",
    "是", "否", "会", "能", "部分", "成立", "通用", "特定", "接近",
    "不会", "不是", "不能",
)
# 结论词前后的分隔符：结论词后面只允许接这些，接别的字说明它只是句子里的一个字。
DEFAULT_ANSWER_BOUNDARY = " \t，。；、：（）()【】[]-—–|/→"
DEFAULT_ANSWER_PLACEHOLDERS = {"", "-", "—", "–", "/", "?", "？", "待定", "tbd", "n/a", "todo", "…"}
# 承诺补答不是结论：表格单元格或正文段里出现这些词，按未作答处理（「已补理由」这类不算）。
DEFAULT_ANSWER_PENDING = ("稍后", "待补", "待定", "尚未", "未答", "待完成", "补充说明", "待核")
# 方法约定八个决定逐条作答；只填一两行说明没做完，但行数不是质量判断（语义留给评审）。
MIN_DEFAULT_ANSWER_ROWS = 4
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


class Report:
    def __init__(self) -> None:
        self.errors: list[dict] = []
        self.warnings: list[dict] = []
        self.checked: list[str] = []

    def error(self, code: str, where: str, message: str) -> None:
        self.errors.append({"code": code, "where": where, "message": message})

    def warn(self, code: str, where: str, message: str) -> None:
        self.warnings.append({"code": code, "where": where, "message": message})

    def mark(self, item: str) -> None:
        self.checked.append(item)


_sha_cache: dict[tuple[str, int, int, int], str] = {}


def sha256_file(path: Path) -> str:
    # 同一文件在一次校验中常被多处引用（coverage/manifest/重复基线），按
    # (路径, mtime_ns, ctime_ns, 大小) 记忆化。ctime 不可被 utime 还原，
    # 覆盖“等长改写后恢复时间戳”的情形；文件变动或消失时键不命中，行为与原实现一致。
    try:
        st = path.stat()
        key: tuple[str, int, int, int] | None = (
            str(path), st.st_mtime_ns, st.st_ctime_ns, st.st_size)
    except OSError:
        key = None
    if key is not None and key in _sha_cache:
        return _sha_cache[key]
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    digest = h.hexdigest()
    if key is not None:
        _sha_cache[key] = digest
    return digest


def png_size(path: Path) -> tuple[int, int] | None:
    """轻量图片头部宽高（PNG/JPEG/WebP）；无效或不可解析返回 None（不引入图像库依赖）。"""
    prob = ef.probe_image(path)
    if not prob.get("valid"):
        return None
    w, h = prob.get("width"), prob.get("height")
    return (int(w), int(h)) if w and h else None


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def resolve(root: Path, rel: str) -> Path:
    p = Path(rel)
    return p if p.is_absolute() else root / p


def resolve_artifact(root: Path, task: Path, rel: str, where: str, rep: Report) -> Path:
    """记录里的路径以仓库根为规范基准；旧记录按任务目录写相对路径时兼容解析并提示。"""
    canonical = resolve(root, rel)
    if canonical.exists() or Path(rel).is_absolute():
        return canonical
    fallback = task / rel
    if fallback.exists():
        rep.warn("path-base-ambiguous", where,
                 f"路径按任务目录解析到 {rel}；规范基准是仓库根，建议改写为仓库根相对路径")
        return fallback
    return canonical


def evidence_identity(task: Path, raw: str) -> tuple[str, str]:
    """证据文件的真实身份：优先文件系统 inode，退化时用归一化路径。

    返回 (identity, display)。identity 用于「同一文件不能声明为两个档位」的比较：
    同一文件经 `./`、`..`、相对/绝对路径、符号链接或硬链接改写后仍得到同一 identity。
    `stat()` 失败（文件缺失、权限、网络盘异常）时退回 `resolve()` 后的路径字符串，
    并在 identity 前缀 `path:` 标明这是退化比较；display 保留调用方写法。
    限制：跨文件系统的两份不同文件不可能因为 inode 相同而被混淆（inode 只在同设备内有意义，
    且硬链接本身不能跨设备创建）；`path:` 回退只针对 stat 真的失败，不是跨设备时的常规路径。
    """
    p = Path(raw)
    p = p if p.is_absolute() else task / p
    try:
        st = p.stat()
    except OSError:
        try:
            return f"path:{p.resolve()}", raw
        except (OSError, RuntimeError):
            # 符号链接环等场景 resolve 可能抛 RuntimeError；退化为未解析绝对路径
            return f"path:{p.absolute()}", raw
    return f"file:{st.st_dev}:{st.st_ino}", raw


def html_prototype_applies(task: Path) -> bool | None:
    """coverage 是否声明了 HTML 原型项。

    肯定式判断，只信任完整合法的 coverage：
    - 先证明 schema、scope 合法、items 非空且 id 唯一、每项 prototype 都是合法枚举；
    - 多页/整机必须有 `design_validation.medium`（`html-prototype` / `native-runtime` /
      `mixed`），且 `html-prototype`/`mixed` 必须有 rendered 项、`native-runtime` 不得有；
      单页/局部不得带 `design_validation`；
    - 合法 HTML 路线（`html-prototype`/`mixed` 且有 rendered，或单页有 rendered）=> `True`；
    - 合法原生路线（多页 `native-runtime` 无 rendered，或单页/局部全项 deferred-native/not-applicable）
      => `False`（阶段 2 原型与阶段 4 七件套不适用）；
    - 其余（缺失、旧 schema/media、未知 scope/prototype/medium、矛盾声明）返回 `None`，
      保持原有产物要求，不凭「不等于 rendered」获得豁免。
    """
    path = task / "coverage.json"
    try:
        data = json.loads(read_text(path))
    except (json.JSONDecodeError, OSError):
        return None
    if not isinstance(data, dict):
        return None
    if data.get("schema") != COVERAGE_SCHEMA:
        return None
    scope = data.get("scope")
    if scope not in COVERAGE_SCOPES:
        return None
    if data.get("media") is not None:
        return None
    items = data.get("items")
    if not isinstance(items, list) or not items:
        return None
    if not all(isinstance(item, dict) for item in items):
        return None
    ids = [str(item.get("id") or "").strip() for item in items]
    if any(not i for i in ids) or len(set(ids)) != len(ids):
        return None
    protos = [item.get("prototype") for item in items]
    if any(p not in COVERAGE_PROTOTYPE for p in protos):
        return None
    rendered = [p for p in protos if p == "rendered"]
    dv = data.get("design_validation")
    if scope in ("multi-page", "full-app"):
        # 多页/整机必须用 design_validation.medium 明确声明路线，缺失或矛盾都返回未知。
        if not isinstance(dv, dict) or "media" in dv:
            return None
        medium = dv.get("medium")
        if medium not in DESIGN_VALIDATION_MEDIA:
            return None
        if medium == "native-runtime":
            return None if rendered else False
        # html-prototype / mixed 必须存在真实 rendered 项，否则声明自相矛盾。
        return True if rendered else None
    if scope in ("local-patch", "single-page"):
        if dv is not None:
            return None
        if rendered:
            return True
        return False
    return None


def _assertion_records(data: dict) -> list[dict[str, object]]:
    """兼容包装：断言抽取统一由 evidence_facts 实现（5.0 P0-2）。"""
    return ef.extract_legacy_assertions(data)


def check_runtime_record(path: Path, want: str, assertion: str = "") -> str:
    """校验 action/reach 运行记录；统一委托 evidence_facts（失败断言不可被其他成功字段覆盖）。"""
    return ef.check_legacy_runtime_record(path, want, assertion)


def check_artifacts(root: Path, task: Path, stage: int, rep: Report) -> None:
    native_first = html_prototype_applies(task) is False
    skipped = []
    for s in sorted(STAGE_ARTIFACTS):
        if s > stage:
            continue
        for rel in STAGE_ARTIFACTS[s]:
            if native_first and rel in HTML_ONLY_ARTIFACTS:
                skipped.append(rel)
                continue
            target = task / rel
            rep.mark(rel)
            if not target.exists():
                rep.error("missing-artifact", str(target), f"阶段 {s} 声明要求的产物不存在")
    if skipped:
        rep.warn("native-first-artifacts-skipped", str(task / "coverage.json"),
                 "coverage 声明了原生路线（medium=native-runtime 或全部 deferred-native / not-applicable），"
                 "不要求 HTML 原型与七件套：" + "、".join(skipped)
                 + "；替代证据是原生切片证据、每项的 defer_reason/native_verify 与 verification-report 的"
                 "工程/设计双验收，缺状态、缺实现或缺真机证据仍会失败")


def _claims_ab(text: str) -> bool:
    """方向记录是否声明了 A/B 对照（而不是单方案）。

    只认结构信号：出现 A/B 字样，或同时提到「方向 A」与「方向 B」。声明 A/B 就必须有
    至少两个独立真实生成结果；单方案要明确写单方案，不能把一张图拆成 A/B。
    """
    lowered = text.replace("／", "/")
    if re.search(r"A\s*/\s*B", lowered):
        return True
    has_a = "方向 A" in text or "方向A" in text
    has_b = "方向 B" in text or "方向B" in text
    if has_a and has_b:
        return True
    return bool(re.search(r"方向\s*A\b.*方向\s*B\b", lowered, re.S))


def _concept_generation_bound(concept: dict, image_sha: str,
                              root: Path, task: Path) -> tuple[str, str]:
    """方向是否绑定到一次独立、成功的真实生成。

    返回 `(request_id, 原因)`：原因为空串表示绑定成立，否则 request_id 为空。
    判定只认结构化记录：`meta_file` 指向 `designwise-image-meta/v1` 且 `status: ok`，
    其 `request_id` 与本方向一致，`request.request.prompt_sha256` 与本方向声明一致，
    `request.model` 与声明一致，且 `assets[]` 里有一项的 sha256 等于本方向的图。
    这样「一张图裁成两个衍生文件」或「没有成功生成记录的第二方向」都不能充当独立方向。
    """
    meta_rel = concept.get("meta_file")
    if not isinstance(meta_rel, str) or not meta_rel.strip():
        return "", "缺少 meta_file（成功生成记录）；方向必须绑定到一次真实生成"
    meta_path = Path(meta_rel.strip())
    if not meta_path.is_absolute():
        canonical = resolve(root, meta_rel.strip())
        meta_path = canonical if canonical.exists() else task / meta_rel.strip()
    if not meta_path.is_file():
        return "", f"meta_file 不存在：{meta_rel}"
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return "", f"meta_file 无法解析：{exc}"
    if not isinstance(meta, dict):
        return "", "meta_file 顶层不是对象"
    if meta.get("schema") != "designwise-image-meta/v1":
        return "", (f"生成记录 schema={meta.get('schema')!r}；需要 "
                    "designwise-image-meta/v1")
    if meta.get("status") != "ok":
        return "", (f"生成记录 status={meta.get('status')!r}；只有 ok 的真实生成"
                    "才能登记为方向")
    meta_rid = meta.get("request_id")
    own_rid = concept.get("request_id")
    if not isinstance(meta_rid, str) or not meta_rid.strip():
        return "", "生成记录缺少 request_id"
    if isinstance(own_rid, str) and own_rid.strip() and own_rid.strip() != meta_rid.strip():
        return "", f"方向声明的 request_id={own_rid!r} 与生成记录 {meta_rid!r} 不一致"
    req = meta.get("request") if isinstance(meta.get("request"), dict) else {}
    own_prompt_sha = str(concept.get("prompt_sha256") or "").lower()
    meta_prompt_sha = str(req.get("prompt_sha256") or "").lower()
    if not own_prompt_sha:
        return "", ("方向缺少 prompt_sha256；没有 prompt 指纹就无法证明图和 prompt 来自"
                    "同一次生成")
    if not meta_prompt_sha:
        return "", "生成记录没有 request.prompt_sha256，无法核对方向用的是哪份 prompt"
    if meta_prompt_sha != own_prompt_sha:
        return "", ("生成记录的 request.prompt_sha256 与本方向声明的 prompt_sha256 "
                    "不一致；图和 prompt 不是同一次生成")
    own_model = str(concept.get("model") or "").strip()
    meta_model = str(req.get("model") or "").strip()
    if not own_model:
        return "", "方向缺少 model；无法核对生成用的是哪个模型"
    if not meta_model:
        return "", "生成记录没有 request.model；无法核对生成用的是哪个模型"
    if own_model != meta_model:
        return "", f"方向声明 model={own_model!r} 与生成记录 {meta_model!r} 不一致"
    persisted = concept.get("prompt_persisted_at")
    requested = req.get("requested_at") or meta.get("requested_at")
    if isinstance(persisted, str) and isinstance(requested, str) \
            and persisted.strip() and requested.strip() and persisted.strip() > requested.strip():
        return "", (f"prompt_persisted_at={persisted} 晚于生成记录 requested_at={requested}；"
                    "prompt 必须在请求前落盘")
    assets = meta.get("assets")
    if not isinstance(assets, list) or not assets:
        return "", "生成记录没有 assets（没有成功产物）"
    shas = {str(a.get("sha256") or "").lower() for a in assets if isinstance(a, dict)}
    if image_sha.lower() not in shas:
        return "", "生成记录的 assets 里没有本方向的图（sha256 不匹配）"
    return meta_rid.strip(), ""


LEGAL_SINGLE_BASIS = (
    ("用户明确指定方向", re.compile(
        r"用户(?!不|未|没有|拒绝)[^\n]{0,12}(?:明确指定|指定)(?:了)?(?:方向|现有结构|结构|交互|方案)")),
    ("结构被业务锁定", re.compile(
        r"(?:结构|信息架构|交互)[^\n]{0,10}(?:已|被)?(?:业务|产品)[^\n]{0,4}锁定|(?:业务|产品)锁定(?:了)?(?:结构|信息架构)|结构锁定")),
    ("仅比较交互与工艺", re.compile(
        r"(?:仅|只)(?:比较|对比)[^\n]{0,6}(?:交互|工艺)")),
)
LEGAL_EXEMPTION_TYPES = (
    ("user-skip", re.compile(r"用户(?:本次)?(?:明说|明确表示|明确说明|要求)跳过(?:方向(?:选择)?)?")),
    ("same-project-iteration", re.compile(
        r"同项目[^\n]{0,20}(?:已选|选定)[^\n]{0,12}方向[^\n]{0,12}(?:迭代|后续)")),
    ("non-design-mechanical", re.compile(r"非设计(?:的)?机械(?:操作)?|纯机械(?:操作)?")),
)
NEGATED_EXEMPTION_RE = re.compile(
    r"(?:不|不能|不可|不得|未|没有|无|并非|不是)[^\n。；;]{0,10}豁免"
    r"|豁免[^\n。；;]{0,6}(?:不成立|无效|不适用)"
    r"|(?:不|未|没有)明说跳过"
    r"|跳过[^\n。；;]{0,6}不构成")
EXEMPTION_BASIS_RE = re.compile(
    r"原话\s*[：:]?\s*(?:「[^」]{2,}」|“[^”]{2,}”|\"[^\"]{2,}\"|[^\n，,。；;]{2,})"
    r"|依据\s*[：:]\s*\S{2,}"
    r"|「[^」]{2,}」|“[^”]{2,}”")
INVALID_BASIS_RE = re.compile(
    r"(?:赶时间|来不及|没时间|待定|待补|稍后|尚未|tbd|todo|随[便手]|无依据|没有依据)", re.I)
GPT_DECISION_RE = re.compile(
    r"(?:GPT|Copilot|模型|助手|ZCode)\s*(?:代选|代替用户|决定|推荐|选择|选定)|(?:自动|机器)\s*(?:选择|选定)")
PENDING_SINGLE_BASIS_RE = re.compile(r"(?:待定|待补|稍后|尚未|tbd|todo|用户指定方向.*结构.*锁定)", re.I)
NEGATED_SINGLE_BASIS_RE = re.compile(
    r"(?:未被|未明确|未指定|未锁定|未选择|未决定|没有(?:明确|指定|锁定|选择|决定)"
    r"|拒绝|并非|不是|不属于|赶时间|GPT|Copilot|ZCode|模型|助手|代选|自动\s*(?:选择|选定))", re.I)
PENDING_USER_CHOICE_RE = re.compile(
    r"(?:待定|待补|稍后|尚未|待选|待确认|待用户|tbd|todo|\bn/?a\b)", re.I)


def _candidate_section_text(text: str) -> str:
    """只取候选方向标题下的明确记录，避免把其他段落的「候选/依据」当成候选表。"""
    lines = text.splitlines()
    chunks: list[str] = []
    i = 0
    while i < len(lines):
        m = re.match(r"^(#{1,3})\s+(.+?)\s*$", lines[i])
        if m and "候选" in m.group(2):
            level = len(m.group(1))
            start = i + 1
            j = start
            while j < len(lines):
                hm = re.match(r"^(#{1,3})\s+", lines[j])
                if hm and len(hm.group(1)) <= level:
                    break
                j += 1
            chunks.append("\n".join(lines[start:j]))
            i = j
            continue
        i += 1
    return "\n".join(chunks)


def _table_candidate_rows(text: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for cells in _table_rows(text):
        clean = [_clean_cell(c) for c in cells]
        if not any(clean):
            continue
        first = clean[0].lower()
        joined = " ".join(clean)
        if first in ("候选", "id", "方向", "序号", "#"):
            continue
        if ("机制差异" in joined and ("证据" in joined or "sha256" in joined or "优势" in joined)):
            continue
        if len([c for c in clean if c]) < 2:
            continue
        rows.append(clean)
    return rows


def _candidate_bindings(text: str) -> list[tuple[str, str]]:
    """从候选记录段落（兼容旧记录全表）取出带图片路径与 64 位 sha256 的候选行。"""
    scoped = _candidate_section_text(text)
    source = scoped if scoped.strip() else text
    out: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for cells in _table_rows(source):
        clean = [_clean_cell(c) for c in cells]
        if not clean or clean[0].lower() in ("候选", "id", "序号", "#"):
            continue
        images = [c for c in clean if c.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
        shas = [c.lower() for c in clean if SHA_RE.fullmatch(c.lower())]
        if not images or not shas:
            continue
        key = (images[0], shas[0])
        if key in seen:
            continue
        seen.add(key)
        out.append(key)
    return out


def _single_direction_basis_valid(text: str) -> bool:
    """单方向必须有显式、非空、属于合法情形之一的可追溯依据。"""
    for m in re.finditer(r"(?m)^\s*(?:[-*]\s*)?单方向依据\s*[：:]\s*(.*?)\s*$", text):
        value = m.group(1).strip().strip("`*_ ")
        if not value or value in ("-", "—", "…", "/", "?", "？"):
            continue
        if PENDING_SINGLE_BASIS_RE.search(value) or NEGATED_SINGLE_BASIS_RE.search(value):
            continue
        if "/" in value and ("用户" in value and "结构" in value and "工艺" in value):
            continue  # 模板原样未选择
        user_ok = bool(LEGAL_SINGLE_BASIS[0][1].search(value))
        lock_ok = bool(LEGAL_SINGLE_BASIS[1][1].search(value)) and bool(
            re.search(r"(?:依据|出处|来源|见\s|锁定[于在]|（[^）]{2,}）|\([^)]{2,}\))", value))
        compare_ok = bool(LEGAL_SINGLE_BASIS[2][1].search(value)) and ("工艺" in value)
        if user_ok or lock_ok or compare_ok:
            return True
    return False


def _exemption_analysis(text: str) -> tuple[bool, bool, str]:
    """返回 (合法豁免成立, 是否存在无效豁免声明, 原因)。逐条声明校验，不跨声明拼接。"""
    claims: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        is_claim = bool(re.match(r"^(?:[-*]\s*)?(?:合法)?豁免\s*[：:]", line))
        if not is_claim and any(p.search(line) for _, p in LEGAL_EXEMPTION_TYPES):
            # 类型词单独出现也可能是方法说明；只在同时出现豁免/跳过/迭代/机械语境时算声明
            if any(k in line for k in ("豁免", "跳过", "迭代", "机械")):
                is_claim = True
        if is_claim:
            claims.append(line)
    if not claims:
        return False, False, ""
    valid_any = False
    bad_reason = ""
    for line in claims:
        if NEGATED_EXEMPTION_RE.search(line):
            bad_reason = "否定/无效豁免表述不能作为合法豁免（豁免仅三种合法情形）"
            continue
        if INVALID_BASIS_RE.search(line):
            bad_reason = "豁免依据无效或未决；豁免必须带用户原话或可追溯依据"
            continue
        if not any(p.search(line) for _, p in LEGAL_EXEMPTION_TYPES):
            bad_reason = "豁免类型不属于三种合法情形（用户本次明说跳过 / 同项目已选定方向后的迭代 / 非设计机械操作）"
            continue
        if not EXEMPTION_BASIS_RE.search(line):
            bad_reason = "豁免缺少用户原话或可追溯依据"
            continue
        valid_any = True
    if bad_reason:
        return False, True, bad_reason
    if valid_any:
        return True, False, ""
    return False, True, "豁免声明无法解析"


def _user_choice_valid(text: str) -> bool:
    """用户选择必须有实际原话/决定；只有标题、GPT 代选或空/未决字段不算。"""
    body_parts: list[str] = []
    for heading in ("用户选择", "用户意见"):
        sec = _section_around(text, heading)
        if sec:
            body_parts.extend(ln for ln in sec.splitlines() if not re.match(r"^#{1,6}\s", ln))
    body = "\n".join(body_parts).strip()
    if not body:
        return False
    if GPT_DECISION_RE.search(body):
        return False
    field_re = re.compile(
        r"^\s*(?:[-*]\s*)?(?:用户选择原话|用户原话|用户选择意见|用户选择|用户意见)\s*[：:]\s*(.+?)\s*$")
    for raw in body.splitlines():
        line = raw.strip()
        if not line or PENDING_USER_CHOICE_RE.search(line):
            continue
        m = field_re.match(line)
        if m:
            value = m.group(1).strip().strip("`*_ ")
            if len(value) >= 2 and not re.fullmatch(r"[-—–/…?？\s]+", value):
                return True
        # 兼容用户选择写在同一节内的直接引语
        if re.search(r"(?:选|选定|选择|拒绝|采用|融合|确认)[：:\s]*[^\n]{2,}", line):
            return True
        if re.search(r"「[^」]{2,}」|“[^”]{2,}”", line):
            return True
    return False


def check_directions(root: Path, task: Path, rep: Report, stage: int) -> None:
    """方向探索（SG1）产物一致性：V6 默认 2–3 可比较候选或单方向依据/合法豁免；兼容旧记录。"""
    path = task / "directions.md"
    if not path.exists():
        return
    rep.mark("directions.md")
    text = read_text(path)
    if not text.strip():
        rep.error("directions-empty", str(path), "directions.md 为空")
        return
    approved = task / "direction-approved.md"
    approved_text = read_text(approved) if approved.exists() else ""
    combined = text + "\n" + approved_text
    valid_basis = _single_direction_basis_valid(combined)
    valid_exemption, invalid_claim, exemption_reason = _exemption_analysis(combined)
    section = _candidate_section_text(text)
    raw_rows = _table_candidate_rows(section) if section.strip() else []
    rows = []
    seen_rows: set[object] = set()
    for r in raw_rows:
        paths = tuple(c.lower() for c in r if c.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".html")))
        shas = tuple(c.lower() for c in r if SHA_RE.fullmatch(c.lower()))
        key: object = (paths, shas) if (paths or shas) else tuple(r)
        if key in seen_rows:
            continue
        seen_rows.add(key)
        rows.append(r)
    dir_count = len(rows)
    # 旧记录兼容：明确的六候选方向卡 + 可区分的 C1..C6，不把单独「候选」二字当候选集
    if dir_count == 0 and "六候选" in text:
        legacy_ids = set(re.findall(r"\bC[1-6]\b", text))
        if len(legacy_ids) >= 2:
            dir_count = len(legacy_ids)
    if invalid_claim:
        rep.error("direction-exemption-invalid", str(path), exemption_reason)
    if "单方向" in text and not valid_basis and not valid_exemption:
        rep.error("directions-single-direction-unreasoned", str(path),
                  "单方向须写显式「单方向依据：…」（用户明确指定方向 / 结构被业务锁定 / 仅比较交互与工艺），或记录三类合法豁免之一；仅有「单方向」标题或空依据不算")
    elif dir_count == 0 and not valid_basis and not valid_exemption:
        rep.error("directions-candidates-missing", str(path),
                  "缺少可比较候选方向的明确记录段落（候选方向表中的候选行；默认 2–3 个机制差异候选）；单方向须写「单方向依据」，合法豁免需写明原话或依据")
    elif dir_count == 1 and not valid_basis and not valid_exemption:
        rep.error("directions-single-direction-unreasoned", str(path),
                  "候选方向表只有 1 个候选；单方向必须有「单方向依据」（用户明确指定方向 / 结构被业务锁定 / 仅比较交互与工艺）或三类合法豁免之一")
    # 声明的可选 HTML 初稿路径必须真实存在（不强制必须有 HTML，但引用必须真实）
    for rel in sorted(set(re.findall(r"(?<![A-Za-z0-9_./-])([^\s`'\"()<>|*：:，,。；;、]+?\.html)(?![\w.-])", text))):
        rel = rel.strip("，,。；;：:、[]{}")
        if not rel or "*" in rel or "<" in rel or "://" in rel or rel.startswith(("http://", "https://", "file://")):
            continue
        target = resolve_artifact(root, task, rel, str(path), rep)
        if not target.is_file():
            rep.error("directions-draft-missing", str(path), f"声明的初稿 HTML 不存在：{rel}")


def _table_rows(text: str) -> list[list[str]]:
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not (line.startswith("|") and line.endswith("|")):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        rows.append(cells)
    return rows


def _field(text: str, name: str) -> str | None:
    """只认行首字段，避免「体验状态：…」被当成「状态：…」。"""
    m = re.search(rf"(?m)^\s*(?:[-*]\s*)?{re.escape(name)}\s*[：:]\s*(.+?)\s*$", text)
    return m.group(1).strip() if m else None


def _section_around(text: str, heading: str) -> str:
    """取包含 `heading` 的那一节（到下一个 1–2 级标题为止）。

    默认答案的四个问题可能散落在正文别处（如「去掉首字下沉」里的「去掉」），
    只在本节内计数才不会把无关文字当成回答。
    """
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if heading in line:
            start = i
            break
    if start is None:
        return ""
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if re.match(r"^#{1,2}\s", lines[j]):
            end = j
            break
    return "\n".join(lines[start:end])


def _clean_cell(value: str) -> str:
    return value.strip().strip("*`_ ").strip()


def _is_pending(value: str) -> bool:
    """「稍后补充 / 待定 / 尚未确定」是承诺补答，不是结论。"""
    return any(cue in value for cue in DEFAULT_ANSWER_PENDING)


def _has_verdict(fragment: str) -> bool:
    """判断一小段文字是否给出了结论，而不是只提到问题或承诺稍后补答。"""
    text = fragment.strip(DEFAULT_ANSWER_BOUNDARY)
    if not text:
        return False
    for token in DEFAULT_ANSWER_VERDICTS:
        if text == token or text.endswith(token):
            return True
        if text.startswith(token) and text[len(token)] in DEFAULT_ANSWER_BOUNDARY:
            return True
    return False


def _default_answer_coverage(section: str) -> tuple[set[str], int, int]:
    """返回（真正答过的问题类别, 表格数据行数, 表格「决定」列的不同决定数）。

    只认「答过」不认「提过」：表格里四个问题在表头、结论在数据行单元格；正文里问题词
    所在段必须同时给出结论。只留表头、把四个问题罗列成一段、用「-」占位、或写「稍后
    补充」都不算覆盖。决定数用来挡「同一决定重复四行」凑够行数的写法。
    """
    rows = _table_rows(section)
    header_at = None
    col: dict[str, int] = {}
    decision_col = None
    for i, cells in enumerate(rows):
        hits: dict[str, int] = {}
        for ci, cell in enumerate(cells):
            for name, syns in DEFAULT_ANSWER_CATEGORIES.items():
                if name not in hits and any(s in cell for s in syns):
                    hits[name] = ci
        if len(hits) >= 2:
            header_at, col = i, hits
            decision_col = next((ci for ci, cell in enumerate(cells) if "决定" in cell), None)
            break
    answered: set[str] = set()
    data_rows = 0
    decisions = 0
    if header_at is not None:
        data = rows[header_at + 1:]
        data_rows = len(data)
        # 逐条回答 = 每一行决定对四问都有结论；任何一行留空/占位，该列就不算答过
        if data:
            for name, ci in col.items():
                if all(ci < len(cells) and _clean_cell(cells[ci])
                       and _clean_cell(cells[ci]).lower() not in DEFAULT_ANSWER_PLACEHOLDERS
                       and not _is_pending(cells[ci])
                       for cells in data):
                    answered.add(name)
        if decision_col is not None:
            labels = {
                _clean_cell(cells[decision_col]) for cells in data
                if decision_col < len(cells)
                and _clean_cell(cells[decision_col]).lower() not in DEFAULT_ANSWER_PLACEHOLDERS
            }
            decisions = len(labels)
    # 表格只答了部分问题时，其余问题仍可写在正文里
    # 正文形式只在四问都答齐时才算：零散的「换到同类…成立吗」句子常是判据复述，
    # 无法与回答区分，只认完整作答的正文，避免一句话混过整节。
    prose: set[str] = set()
    for line in section.splitlines():
        if DEFAULT_ANSWER_HEADING in line:
            continue
        # 「；/|/。」分开的多条结论各自判断；同一段里出现两个问题名是在罗列问题，不是回答
        for segment in re.split(r"[；;|。]", line):
            cats_in_segment = [n for n, syns in DEFAULT_ANSWER_CATEGORIES.items()
                               if any(s in segment for s in syns)]
            if len(cats_in_segment) != 1 or _is_pending(segment):
                continue
            rest = segment
            for syns in DEFAULT_ANSWER_CATEGORIES.values():
                for syn in syns:
                    rest = rest.replace(syn, " ")
            # 「是否 / 仍成立 / 变差 / 只是」属于问题本身，不是回答；去掉后仍要能在结论位置
            # 找到结论词，只复述问题或写「稍后补充」都不算答过
            for question_word in ("是否", "能否", "仍成立", "变差", "只是", "吗", "？", "?"):
                rest = rest.replace(question_word, " ")
            if _has_verdict(rest) or any(
                    _has_verdict(clause)
                    for clause in re.split(r"[：:，,（）()【】\[\]]", rest)):
                prose.update(cats_in_segment)
    if len(prose) == len(DEFAULT_ANSWER_CATEGORIES):
        answered |= prose
    return answered, data_rows, decisions


def _decision_exit(text: str) -> str | None:
    """显式「决策出口」字段优先；旧模板用「## 采用 / ## 融合 / ## 拒绝」分节表达同一结论。"""
    line = _field(text, "决策出口")
    if line:
        for choice in EXIT_CHOICES:
            if choice in line:
                return choice
        return line
    if re.search(r"^#+\s*融合", text, re.M):
        return "融合"
    if re.search(r"^#+\s*采用", text, re.M) and _field(text, "采用方向"):
        return "采用"
    if re.search(r"^#+\s*(全部拒绝|拒绝)", text, re.M):
        return "全部拒绝"
    return None


def check_direction(root: Path, task: Path, rep: Report, stage: int = 6) -> None:
    path = task / "direction-approved.md"
    if not path.exists():
        handoff = task / "handoff" / "README.md"
        if stage >= 5 and handoff.exists():
            # 从阶段 5 承接既有 handoff：允许历史记录不在本目录，但不能静默当作有方向记录
            rep.warn("direction-record-missing", str(path),
                     "阶段 5+ 沿用既有 handoff，但本任务目录没有 direction-approved.md；"
                     "确认方向来自哪份有效记录")
        elif stage >= 2:
            # 阶段 2 起必须有设计决策记录：原型不能在没有采用/融合/拒绝结论时开工
            rep.error("direction-record-missing", str(path),
                      "阶段 2 起必须存在 direction-approved.md（采用 / 融合 / 全部拒绝的决策记录）")
        return
    rep.mark("direction-approved.md")
    text = read_text(path)
    if not text:
        rep.error("direction-unreadable", str(path), "文件为空或不可读")
        return

    status = _field(text, "状态")
    if not status or not any(s in status for s in STATUS_CHOICES):
        rep.warn("direction-status-missing", str(path),
                 "未声明「实施基线 / 实验推荐」；旧记录兼容，新任务必须写")
    elif "实验推荐" in status and "晋升" not in text:
        rep.warn("direction-promotion-untracked", str(path),
                 "实验推荐缺少晋升为实施基线的裁决记录")

    exit_value = _decision_exit(text)
    if not exit_value or not any(e in exit_value for e in EXIT_CHOICES):
        rep.error("direction-exit-invalid", str(path),
                  "决策出口必须是「采用 / 融合 / 全部拒绝」之一（字段或分节均可）")
    elif "采用" in exit_value or "融合" in exit_value:
        # 4.0 模板以「用户选择原话」为方向门核心证据；兼容旧「采用方向」字段
        pass
    # 方向门：用户选择原话或合法豁免必须可追溯；不得把 ZCode/GPT 自判写成用户选择
    directions_text = read_text(task / "directions.md") if (task / "directions.md").exists() else ""
    combined = text + "\n" + directions_text
    valid_exemption, invalid_claim, exemption_reason = _exemption_analysis(combined)
    valid_basis = _single_direction_basis_valid(combined)
    valid_user = _user_choice_valid(text)
    if invalid_claim:
        rep.error("direction-exemption-invalid", str(path), exemption_reason)
    if not valid_user and not valid_exemption:
        rep.error("direction-user-choice-missing", str(path),
                  "缺少真实的用户选择记录（用户选择原话）或三类合法豁免之一的原话/依据；仅有标题、GPT 代选或 ZCode 自判不算")
    elif valid_user:
        user_sec = _section_around(text, "用户选择") or _section_around(text, "用户意见") or ""
        if not re.search(r"(原话|选择|选定|确认|拒绝)[：:\s]*[^\n]{2,}", user_sec):
            rep.warn("direction-user-verbatim-thin", str(path),
                     "用户选择记录较短，建议保留逐字原话与日期")

    bindings = _candidate_bindings(text)
    candidates = 0
    for rel, declared in bindings:
        candidates += 1
        image = resolve_artifact(root, task, rel, str(path), rep)
        if not image.exists():
            rep.error("direction-candidate-missing", str(path), f"初稿截图不存在：{rel}")
        elif sha256_file(image) != declared:
            rep.error("direction-candidate-sha-mismatch", str(path),
                      f"初稿截图 sha256 与记录不一致：{rel}")
    if candidates == 0:
        rep.error("direction-candidates-missing", str(path),
                  "未找到带路径与 sha256 的初稿截图记录（无法绑定展示给用户的像素）")
    elif candidates == 1 and not valid_basis and not valid_exemption:
        rep.error("direction-single-direction-unreasoned", str(path),
                  "仅记录 1 个方向候选；V6 默认 2–3 个可比较候选，单方向必须写显式「单方向依据」（用户明确指定方向 / 结构被业务锁定 / 仅比较交互与工艺）或记录三类合法豁免之一")

    # 默认答案测试是 art-direction.md §3 的必过项。只写在方法文件里不会被执行——
    # 真实的跳过就是把结论写进决策记录的这一步，所以这里要求记录里有这一节。
    if stage >= 2:
        if DEFAULT_ANSWER_HEADING not in text:
            rep.error("direction-default-answer-missing", str(path),
                      "缺少「默认答案测试」结论：八个决定要逐条回答"
                      "「换到同类产品是否仍成立 / 能否被截图检验 / 去掉是否变差 / "
                      "是否只是更贵的默认值」，写进 direction-approved.md 再重跑")
        else:
            section = _section_around(text, DEFAULT_ANSWER_HEADING)
            covered, rows, decisions = _default_answer_coverage(section)
            if len(covered) < len(DEFAULT_ANSWER_CATEGORIES):
                missing = [n for n in DEFAULT_ANSWER_CATEGORIES if n not in covered]
                rep.error("direction-default-answer-incomplete", str(path),
                          "「默认答案测试」只答了 %d/%d 类问题（缺：%s）；"
                          "同义写法只算一类，每类都要有结论，不要只留表头、把问题罗列成一行、"
                          "用占位符凑数或写「稍后补充」"
                          % (len(covered), len(DEFAULT_ANSWER_CATEGORIES),
                             "、".join(missing)))
            elif rows and rows < MIN_DEFAULT_ANSWER_ROWS:
                rep.error("direction-default-answer-too-few-rows", str(path),
                          "「默认答案测试」表格只有 %d 行结论；八个决定要逐条作答，"
                          "只填一两行说明没做完" % rows)
            elif decisions and decisions < MIN_DEFAULT_ANSWER_ROWS:
                rep.error("direction-default-answer-duplicate-decisions", str(path),
                          "「默认答案测试」表格「决定」列只有 %d 个不同决定；"
                          "八个决定要逐条作答，同一决定重复几行不算逐条" % decisions)


def check_baselines(task: Path, rep: Report) -> None:
    """同一任务内只能有一个实施基线。

    不同任务各自有实施基线是合法状态，不互相排斥；因此作用域是本任务目录
    （含其下嵌套的方向记录，如实验子目录），不扫描仓库内其他任务。
    """
    baselines = []
    for path in sorted(task.rglob("direction-approved.md")):
        status = _field(read_text(path), "状态") or ""
        if "实施基线" in status:
            baselines.append(str(path.relative_to(task)))
    rep.mark("direction-baseline-uniqueness")
    if len(baselines) > 1:
        rep.error("multiple-baselines", str(task / "direction-approved.md"),
                  "同一任务内同时存在多个「实施基线」：" + "，".join(sorted(baselines)))


def _map_ids(text: str) -> set[str]:
    return set(MAP_ID_RE.findall(text))


def check_brief(task: Path, rep: Report) -> None:
    """brief 的信息优先级是四原则在生图前的稳定落点（SKILL 阶段 0 / SG0）。

    id 的判定取 brief 与 state-map 的并集：页面-状态地图是范围内页面的正式来源，
    只写在 map 里也算有范围，避免「brief 不写 id 就绕过检查」。只查存在性，不评审内容。
    """
    path = task / "design-brief.md"
    if not path.exists():
        return
    map_path = task / "state-map.md"
    scope_ids = _map_ids(read_text(path))
    if map_path.exists():
        scope_ids |= _map_ids(read_text(map_path))
    if not scope_ids:
        return
    text = read_text(path)
    rep.mark("design-brief.md 信息优先级")
    if not any(marker in text for marker in ("信息优先级", "第一眼看什么", "不进首屏")):
        rep.warn("brief-priority-missing", str(path),
                 "范围内已声明页面 id（brief 或 state-map），但 brief 缺少「信息优先级」"
                 "（第一眼看什么 / 下一层 / 不进首屏，以及系统承担什么）；"
                 "它是原则转译与方向提示词的输入，不是可选装饰")

def check_coverage(root: Path, task: Path, rep: Report, stage: int) -> None:
    """校验 `coverage.json` 的结构与 id 集合（不判断覆盖去向是否合理）。

    结构规则来自 SKILL.md §6.3；id 集合规则来自 references/state-map.md §7：
    地图（design-brief.md）有的 id 不能在 coverage 里消失，coverage 也不能自造 id。
    局部迭代可没有 coverage.json——brief 无 P*/S*/X* 时不提示，有则只给 warning。
    """
    coverage_path = task / "coverage.json"
    brief_path = task / "design-brief.md"
    brief_ids = _map_ids(read_text(brief_path)) if brief_path.exists() else set()
    if not coverage_path.exists():
        rep.mark("coverage.json")
        if brief_ids:
            rep.warn("coverage-missing", str(coverage_path),
                     "设计地图含 " + "、".join(sorted(brief_ids))
                     + " 但无 coverage.json；整机/多页面任务必需（局部迭代可忽略）")
        return
    rep.mark("coverage.json")
    try:
        data = json.loads(coverage_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        rep.error("coverage-invalid", str(coverage_path), f"JSON 无法解析：{exc}")
        return
    if not isinstance(data, dict):
        rep.error("coverage-invalid", str(coverage_path), "顶层必须是对象")
        return
    legacy_keys = [k for k in ("pages", "overlays", "global_states")
                   if isinstance(data.get(k), list)]
    if legacy_keys and "items" not in data:
        rep.error("coverage-legacy-format", str(coverage_path),
                  "检测到旧版覆盖记录（" + "/".join(legacy_keys)
                  + "）；交付覆盖必须用 designwise-coverage/v1 的 items"
                  "（schema 见 SKILL.md §6.3、最小合法形状见 references/state-map.md §7）。"
                  "旧文件可只读保留，但不能作为本任务的交付覆盖证据")
        return
    schema = data.get("schema")
    if schema != COVERAGE_SCHEMA:
        rep.error("coverage-schema", str(coverage_path),
                  f"schema 必须是 {COVERAGE_SCHEMA}，当前为 {schema!r}")
    items = data.get("items")
    if not isinstance(items, list) or not items:
        rep.error("coverage-invalid", str(coverage_path), "缺少非空 items 数组")
        return

    # 任务范围决定设计深度：范围必须显式声明，不能由「做没做原型」反推。
    # 阶段 2 起（原型适用性首次判定之前）就要有 scope；只靠缺省 scope 跳过
    # 多页/整机的代表性验证，是流程退化成「事后看做了多少」的入口。
    scope = data.get("scope")
    if scope is not None and scope not in COVERAGE_SCOPES:
        rep.error("coverage-scope-invalid", str(coverage_path),
                  f"scope={scope!r}，只能是 {'/'.join(COVERAGE_SCOPES)}")
        scope = None
    if stage >= 2 and brief_ids and scope is None:
        rep.error("coverage-scope-missing", str(coverage_path),
                  "有页面地图的任务从阶段 2 起必须声明 scope（local-patch / single-page / "
                  "multi-page / full-app）；设计深度由任务范围决定，不能靠事后是否做了原型反推，"
                  "也不能靠缺省 scope 跳过代表性验证")
    if scope in ("local-patch", "single-page") and isinstance(
            data.get("design_validation"), dict):
        rep.error("coverage-scope-conflict", str(coverage_path),
                  f"scope={scope} 却带 design_validation（代表性设计验证只属于 multi-page / "
                  "full-app）；范围与验证记录对不上，先纠正声明再交付")
    if scope in ("local-patch", "single-page"):
        # 声明降级不能把多页设计验证变成「删掉 design_validation 就算没有要求」：
        # 适用性同时看已发生的产物。local-patch 不建新原型，single-page 最多只有该页；
        # 一旦出现两个及以上页面原型，工作深度已经是 multi-page / full-app，必须按那个
        # 范围声明并接受相应验证要求。只改 scope 或删 design_validation 都过不去。
        rendered_pages = [
            str(it.get("id")).strip() for it in items
            if isinstance(it, dict)
            and it.get("kind") == "page"
            and it.get("prototype") == "rendered"
            and str(it.get("id") or "").strip()
        ]
        if len(rendered_pages) >= 2:
            rep.error("coverage-scope-conflict", str(coverage_path),
                      f"scope={scope} 却渲染了 {len(rendered_pages)} 个页面原型"
                      f"（{'、'.join(rendered_pages)}）；多页原型属于 multi-page / full-app "
                      "的设计验证深度，不能靠降级 scope 或删除 design_validation 去掉")

    native_review_gate = (
        stage in (3, 4) and scope != "local-patch"
        and html_prototype_applies(task) is False
    )

    # 构建绑定：阶段 5 起必须说明本版结论测的是哪个产物（APK sha256 / 构建号 / 提交）。
    # 不按文件时间推断新旧；只要求把结论绑到一个可追溯标识上。
    build = data.get("build")
    build_id = None
    if build is None:
        if stage >= 5:
            rep.error("coverage-build-missing", str(coverage_path),
                      "阶段 5 起 coverage.json 必须有顶层 build.id（APK sha256 / 构建号 / 提交），"
                      "否则无法判断本版结论测的是哪个产物")
    elif not isinstance(build, dict) or not isinstance(build.get("id"), str) or not build["id"].strip():
        rep.error("coverage-build-missing", str(coverage_path),
                  "build 必须是含非空 id 的对象（APK sha256 / 构建号 / 提交）")
    else:
        build_id = build["id"].strip()
        artifact = build.get("artifact")
        if isinstance(artifact, str) and artifact.strip():
            apath = Path(artifact)
            apath = apath if apath.is_absolute() else task / apath
            if not apath.exists():
                rep.warn("coverage-build-artifact-missing", str(coverage_path),
                         f"build.artifact 指向的产物不存在：{artifact}")

    # 候选绑定：覆盖证据、REVIEW 记录与验证报告必须指向同一个 build.id。
    # 候选变化后旧 REVIEW/旧证据不能自动沿用——这正是「换候选不重审」的绕过口。
    if stage >= 6 and build_id:
        report_text = read_text(task / "verification-report.md")
        if report_text and build_id not in report_text:
            rep.error("coverage-report-build-mismatch", str(coverage_path),
                      f"verification-report.md 未引用本版 build.id（{build_id[:24]}…）；"
                      "报告结论必须绑定被测候选，不能沿用旧候选的验收")
        review = data.get("review")
        if isinstance(review, dict):
            cand = review.get("candidate")
            if not isinstance(cand, str) or not cand.strip():
                rep.error("coverage-review-binding-missing", str(coverage_path),
                          "顶层 review 存在但缺少 candidate（它审的是哪个 build.id）")
            elif cand.strip() != build_id:
                rep.error("coverage-review-candidate-stale", str(coverage_path),
                          f"review.candidate={cand!r} 与 build.id={build_id!r} 不一致；"
                          "候选变化后必须重评审，旧 REVIEW 不能绑定新候选")
            rec = review.get("record")
            if not isinstance(rec, str) or not rec.strip():
                rep.error("coverage-review-binding-missing", str(coverage_path),
                          "顶层 review 存在但缺少 record（REVIEW 记录文件）")
            else:
                rpath = Path(rec)
                rpath = rpath if rpath.is_absolute() else task / rpath
                if not rpath.is_file():
                    rep.error("coverage-review-binding-missing", str(coverage_path),
                              f"review.record 指向的 REVIEW 记录不存在：{rec}")

    scales = data.get("scales")
    scale_set = {str(s) for s in scales} if isinstance(scales, list) else None

    seen: set[str] = set()
    coverage_ids: set[str] = set()
    # 已通过内容校验的运行证据：item id → {action, reach}。标签本身不算证明，
    # 只有记录里能找到成功断言（check-ui 或同形状的原生记录）才计入。
    proof_runtime: dict[str, set[str]] = {}
    # 结构化原生运行观察（kind=native 的 JSON，经 evidence_facts 校验状态变化与断言）：
    # item id → 已验证的 candidate/build 标识集合。
    proof_native_runtime: dict[str, set[str]] = {}
    # 经验证可解码的原生截图证据（device/native kind 的图片文件）：item id → 声明的 build 集合。
    proof_native_image: dict[str, set[str]] = {}
    # 带 assertion 的运行证据（能指到这一页自己的断言）。代表性页面必须自己有一条。
    proof_assertion: dict[str, set[str]] = {}
    device_untested_ids: list[str] = []
    device_not_tested_ids: list[str] = []
    device_fail_ids: list[str] = []
    native_todo_ids: list[str] = []
    # 没有任何被真实证据支撑的验收路径的页面项。conclusion=pass 时不得出现：
    # 范围声明、规模分级或「直接改原生」都不能替代受影响页面自己的运行证据。
    page_unvalidated: list[str] = []
    open_defect_ids: list[str] = []
    # 按档证据跨整个 coverage 聚合：同一份截图不能被不同 item 或同一 item 的
    # 两条记录分别声明为两个档位；跨 item 共用同一张同档截图仍允许。
    device_pairs: list[tuple[str, object, str]] = []
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            rep.error("coverage-item-invalid", str(coverage_path), f"items[{i}] 不是对象")
            continue
        cid = item.get("id")
        if not isinstance(cid, str) or not cid.strip():
            rep.error("coverage-item-invalid", str(coverage_path), f"items[{i}] 缺少非空 id")
            cid = f"#{i}"
        else:
            cid = cid.strip()
            coverage_ids.add(cid)
            if cid in seen:
                rep.error("coverage-id-duplicate", str(coverage_path), f"id 重复：{cid}")
            seen.add(cid)

        kind = item.get("kind")
        if kind not in COVERAGE_KINDS:
            rep.error("coverage-kind-invalid", str(coverage_path),
                      f"{cid} 的 kind={kind!r}，只能是 {'/'.join(COVERAGE_KINDS)}")
        proto = item.get("prototype")
        if proto not in COVERAGE_PROTOTYPE:
            rep.error("coverage-prototype-invalid", str(coverage_path),
                      f"{cid} 的 prototype={proto!r}，只能是 {'/'.join(COVERAGE_PROTOTYPE)}")
        native = item.get("native")
        if native not in COVERAGE_NATIVE:
            rep.error("coverage-native-invalid", str(coverage_path),
                      f"{cid} 的 native={native!r}，只能是 {'/'.join(COVERAGE_NATIVE)}")

        screens = item.get("screens")
        if proto == "rendered":
            if not isinstance(screens, list) or not [s for s in screens if str(s).strip()]:
                rep.error("coverage-screens-missing", str(coverage_path),
                          f"{cid} 标为 rendered，但 screens 为空；rendered 必须附真实屏名")
        elif screens is not None and not isinstance(screens, list):
            rep.error("coverage-item-invalid", str(coverage_path), f"{cid} 的 screens 必须是数组")
        if isinstance(screens, list):
            for s in screens:
                if not isinstance(s, str) or not s.strip():
                    rep.error("coverage-item-invalid", str(coverage_path),
                              f"{cid} 的 screens 含空值或非字符串：{s!r}")

        review = item.get("review")
        if review is not None and review not in COVERAGE_REVIEW:
            rep.error("coverage-review-invalid", str(coverage_path),
                      f"{cid} 的 review={review!r}，只能是 {'/'.join(COVERAGE_REVIEW)}")
        rendered_done = proto == "rendered"
        if rendered_done:
            if stage >= 3 and review is None:
                rep.error("coverage-review-missing", str(coverage_path),
                          f"{cid} 标为 rendered，但阶段 {stage} 起必须有 review 状态；"
                          "「已渲染、未评审」不算完成覆盖")
            if stage >= 6 and review != "reviewed":
                rep.error("coverage-review-incomplete", str(coverage_path),
                          f"{cid} 在阶段 6 的 review={review!r}；交付前每个 rendered 项"
                          "必须逐屏评审为 reviewed")
            if review == "not-applicable":
                rep.error("coverage-review-invalid", str(coverage_path),
                          f"{cid} 标为 rendered，review 不能是 not-applicable")
            if review == "not-reviewed":
                notes = item.get("notes")
                if not isinstance(notes, str) or not notes.strip():
                    rep.error("coverage-review-notes-missing", str(coverage_path),
                              f"{cid} 的 review=not-reviewed，但没有 notes 说明还差哪一屏/哪一档")

        if proto == "not-applicable":
            notes = item.get("notes")
            if not isinstance(notes, str) or not notes.strip():
                rep.error("coverage-na-notes-missing", str(coverage_path),
                          f"{cid} 标为 not-applicable，但没有 notes 说明为什么该状态"
                          "在这个产品里不存在（N/A 不是跳过必需状态的通道）")

        if proto == "deferred-native":
            reason = item.get("defer_reason")
            if not isinstance(reason, str) or not reason.strip():
                rep.error("coverage-defer-reason-missing", str(coverage_path),
                          f"{cid} 标为 deferred-native，但没有 defer_reason")
            if item.get("native_verify") is not True:
                rep.error("coverage-defer-verify-missing", str(coverage_path),
                          f"{cid} 标为 deferred-native，但没有 native_verify: true")
            # deferred-native 的意思是「改到原生里」，所以原生目标必须存在。
            # 与 native=not-applicable 同时出现是自相矛盾：既然不实现原生，
            # 就没有「改到原生」这回事，只是把跳过原型换了个写法。
            if native == "not-applicable":
                rep.error("coverage-defer-native-contradiction", str(coverage_path),
                          f"{cid} 标为 deferred-native，但 native=not-applicable；"
                          "deferred-native 必须指向真实原生实现（native 为 todo 或 done）。"
                          "产品里没有该页/状态时，prototype 与 native 都该标 not-applicable "
                          "并写 notes；不能用「改原生」当作跳过原型的理由")
            # 多页/全应用任务里，跳过原型不能是一句「直接改原生」。必须写清具体页面、
            # 原因、替代验证方法、风险，以及是否影响后续设计判断（affects_design）。
            if scope in ("multi-page", "full-app"):
                defer = item.get("defer")
                if not isinstance(defer, dict):
                    rep.error("coverage-defer-structure-missing", str(coverage_path),
                              f"{cid} 在 {scope} 任务里标为 deferred-native，但没有结构化的 "
                              "defer（pages/why/alternative_evidence/risk/affects_design）")
                else:
                    for field in DEFER_FIELDS:
                        val = defer.get(field)
                        if not isinstance(val, str) or not val.strip():
                            rep.error("coverage-defer-structure-incomplete",
                                      str(coverage_path),
                                      f"{cid} 的 defer 缺少非空的 {field}")
                    if "affects_design" not in defer or not isinstance(
                            defer.get("affects_design"), bool):
                        rep.error("coverage-defer-structure-incomplete",
                                  str(coverage_path),
                                  f"{cid} 的 defer 缺少布尔 affects_design（是否影响后续设计判断）")

        rendered = item.get("scales_rendered")
        needs_notes = False
        if proto == "rendered" and stage >= 2:
            if not isinstance(rendered, list) or not [s for s in rendered if str(s).strip()]:
                rep.error("coverage-scales-missing", str(coverage_path),
                          f"{cid} 标为 rendered，但没有记录实际渲染过的 scales_rendered"
                          "（不是计划档位，至少一档；高风险结构须含最大档）")
        if rendered is not None:
            if not isinstance(rendered, list):
                rep.error("coverage-item-invalid", str(coverage_path),
                          f"{cid} 的 scales_rendered 必须是数组")
            else:
                for s in rendered:
                    if scale_set is not None and str(s) not in scale_set:
                        rep.warn("coverage-scale-unknown", str(coverage_path),
                                 f"{cid} 的 scales_rendered 含未在 scales 声明的档位：{s!r}")

        device = item.get("device")
        if device is None:
            device = {}
        if not isinstance(device, dict):
            rep.error("coverage-device-invalid", str(coverage_path),
                      f"{cid} 的 device 必须是对象（档位 → 状态）")
            device = {}
        for scale, state in device.items():
            if state not in COVERAGE_DEVICE:
                rep.error("coverage-device-invalid", str(coverage_path),
                          f"{cid} 在档位 {scale} 的状态 {state!r}，"
                          f"只能是 {'/'.join(COVERAGE_DEVICE)}")
            if state in ("fail", "not-tested"):
                needs_notes = True
            if scale_set is not None and str(scale) not in scale_set:
                rep.warn("coverage-scale-unknown", str(coverage_path),
                         f"{cid} 的 device 档位 {scale} 未在 scales 声明")

        notes = item.get("notes")
        if needs_notes and (not isinstance(notes, str) or not notes.strip()):
            rep.error("coverage-notes-missing", str(coverage_path),
                      f"{cid} 有 fail / not-tested 档位但没有 notes 说明缺什么条件或怎么修")

        # 证据：一条证据只证明它实际覆盖的证明类型。路径必须真实存在；
        # 声明了 proof 的，每类证明都要有对应 kind 的证据（静态可见不能替代 action）。
        evidence = item.get("evidence")
        evidence_kinds: set[str] = set()
        device_evidence_scales: set[str] = set()
        if evidence is not None:
            if not isinstance(evidence, list):
                rep.error("coverage-evidence-invalid", str(coverage_path),
                          f"{cid} 的 evidence 必须是数组")
                evidence = []
            for j, ev in enumerate(evidence):
                if not isinstance(ev, dict):
                    rep.error("coverage-evidence-invalid", str(coverage_path),
                              f"{cid} 的 evidence[{j}] 不是对象")
                    continue
                kind = ev.get("kind")
                kind_ok = kind in COVERAGE_EVIDENCE_KINDS
                if not kind_ok:
                    rep.error("coverage-evidence-invalid", str(coverage_path),
                              f"{cid} 的 evidence[{j}] kind={kind!r}，"
                              f"只能是 {'/'.join(COVERAGE_EVIDENCE_KINDS)}")
                else:
                    evidence_kinds.add(kind)
                raw = ev.get("path")
                if not isinstance(raw, str) or not raw.strip():
                    rep.error("coverage-evidence-invalid", str(coverage_path),
                              f"{cid} 的 evidence[{j}] 缺少 path")
                    continue
                # 存在性检查与文件身份比较用同一个去空白后的路径，避免首尾空白文件名
                # 让两处看到不同文件（身份只在同设备内有意义，硬链接本身不能跨设备）。
                raw_path = raw.strip()
                ev_build = ev.get("build")
                if ev_build is not None and build_id and str(ev_build).strip() != build_id:
                    rep.error("coverage-evidence-candidate-stale", str(coverage_path),
                              f"{cid} 的 evidence[{j}] 标注 build={ev_build!r}，与本版 "
                              f"build.id={build_id!r} 不一致；旧候选的证据不能绑定新候选")
                if kind_ok and kind == "device":
                    # 一条 device 证据只证明它标注的那一档设备状态；
                    # 多档 pass 各需一条同档证据，不能用一条截图串档。
                    # 档位必须在本项 device 里声明过，否则证据无法回指验收矩阵。
                    scale = ev.get("scale")
                    if not isinstance(scale, str) or not scale.strip():
                        rep.error("coverage-evidence-invalid", str(coverage_path),
                                  f"{cid} 的 evidence[{j}] 是 device 证据但缺少 scale；"
                                  "device 证据必须写明它证明的档位")
                    else:
                        scale_clean = scale.strip()
                        device_evidence_scales.add(scale_clean)
                        device_pairs.append((cid, raw_path, scale_clean))
                        declared = {str(k) for k in device}
                        if scale_clean not in declared:
                            rep.error("coverage-evidence-scale-unknown", str(coverage_path),
                                      f"{cid} 的 device 证据标了档位 {scale_clean}，"
                                      f"但本项 device 只声明了 {'、'.join(sorted(declared)) or '（空）'}；"
                                      "证据必须回指本项的验收矩阵，不能挂到未声明的档位")
                epath = Path(raw_path)
                epath = epath if epath.is_absolute() else task / epath
                if not epath.is_file():
                    rep.error("coverage-evidence-missing", str(coverage_path),
                              f"{cid} 的 evidence[{j}] 路径不存在或不是文件：{raw}"
                              "（证据必须能定位到真实文件）")
                elif kind_ok and (
                    kind in ("render", "device")
                    or (kind == "native" and epath.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))
                ):
                    prob = ef.probe_image(epath)
                    if not prob.get("valid"):
                        rep.error("coverage-evidence-media-invalid", str(coverage_path),
                                  f"{cid} 的 evidence[{j}] kind={kind} 不是有效图片文件："
                                  + "；".join(prob.get("problems", [])))
                    elif kind in ("device", "native"):
                        proof_native_image.setdefault(cid, set()).add(
                            str(ev_build or "").strip())
                elif kind_ok and kind == "native" and epath.suffix.lower() == ".json":
                    # 原生结构化运行观察：静态截图/源码/HTML 记录不能冒充。
                    try:
                        raw_ev = json.loads(epath.read_text(encoding="utf-8"))
                    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                        raw_ev = None
                    scope_hint = (str(raw_ev.get("target_scope") or "").strip()
                                  if isinstance(raw_ev, dict) else "")
                    obs_hint = (str(raw_ev.get("observable") or "").strip()
                                if isinstance(raw_ev, dict) else "")
                    targets = ([{"scope": scope_hint, "observable": obs_hint}]
                               if scope_hint and obs_hint else [])
                    why = ""
                    if not isinstance(raw_ev, dict):
                        why = "不是可解析的 JSON 运行观察"
                    elif build_id and str(raw_ev.get("candidate") or "").strip() != build_id:
                        why = (f"candidate={raw_ev.get('candidate')!r} 与本版 "
                               f"build.id={build_id!r} 不一致")
                    elif native_review_gate and scope_hint != cid:
                        why = f"target_scope={scope_hint!r} 与本项 id={cid!r} 不一致"
                    elif native_review_gate and not obs_hint:
                        why = "缺少 observable（观察对象必须可定位）"
                    else:
                        res = ef.validate_runtime_observation(
                            epath,
                            candidate=str(raw_ev.get("candidate") or "").strip(),
                            device=str(raw_ev.get("device") or "").strip(),
                            targets=targets,
                            task_dir=task,
                            require_pass=True,
                        )
                        if not res.get("ok") or not res.get("passed"):
                            why = "；".join(res.get("problems") or ["原生运行观察未通过"])
                    if why:
                        rep.error("coverage-evidence-kind-unproven", str(coverage_path),
                                  f"{cid} 的 evidence[{j}] 标为 native，但{why}")
                    else:
                        proof_native_runtime.setdefault(cid, set()).add(
                            str(raw_ev.get("candidate") or "").strip())
                elif kind_ok and kind in ("action", "reach"):
                    # 「标成 action」不等于「真的点出了一次状态变化」：必须能在记录里
                    # 找到成功的交互/可达断言。PNG、空 JSON、失败交互、无断言记录都不算。
                    why = check_runtime_record(epath, kind, str(ev.get("assertion") or ""))
                    if why:
                        rep.error("coverage-evidence-kind-unproven", str(coverage_path),
                                  f"{cid} 的 evidence[{j}] 标为 {kind}，但{why}")
                    else:
                        proof_runtime.setdefault(cid, set()).add(kind)
                        if str(ev.get("assertion") or "").strip():
                            proof_assertion.setdefault(cid, set()).add(kind)
                    # 运行记录也必须绑定本版候选：省略 build 不等于「等于当前候选」，
                    # 旧候选的成功运行不能因为外层字段缺失就被算进新候选。
                    if stage >= 5 and build_id:
                        if str(ev.get("build") or "").strip() != build_id:
                            rep.error("coverage-evidence-candidate-unbound",
                                      str(coverage_path),
                                      f"{cid} 的 evidence[{j}] 是 {kind} 运行记录但没有绑定"
                                      f"本版 build.id（{build_id[:24]}…）；旧候选的运行结果"
                                      "不能省略 build 就当作当前候选证据，重跑后标注本版")
        proof = item.get("proof")
        if proof is not None:
            if not isinstance(proof, list) or not proof:
                rep.error("coverage-evidence-invalid", str(coverage_path),
                          f"{cid} 的 proof 必须是非空数组（render/action/reach/device/native）")
            else:
                for kind in proof:
                    if kind not in COVERAGE_EVIDENCE_KINDS:
                        rep.error("coverage-evidence-invalid", str(coverage_path),
                                  f"{cid} 的 proof 含未知类型：{kind!r}")
                    elif kind not in evidence_kinds:
                        rep.error("coverage-proof-unbacked", str(coverage_path),
                                  f"{cid} 声明 proof 含 {kind}，但没有同 kind 的证据；"
                                  "静态 render 不能替代 action/reach，布局 pass 不能替代设备证据")
        # 阶段 5 起：已声明 reviewed / native=done 的项必须有证据（见 SKILL.md §6.3）；
        # 具体的设备/原生类型证据留到阶段 6——阶段 5 还没有真机验收。
        if stage >= 5 and (review == "reviewed" or native == "done") and not evidence_kinds:
            rep.error("coverage-evidence-missing", str(coverage_path),
                      f"{cid} 在阶段 {stage} 标为 {review or native}，但没有 evidence；"
                      "评审/落地结论必须能定位到真实截图、交互记录或设备证据")
        missing_device_scales = [str(s) for s, v in device.items()
                                 if v == "pass" and str(s) not in device_evidence_scales]
        if missing_device_scales:
            rep.error("coverage-device-evidence-missing", str(coverage_path),
                      f"{cid} 的 device 在 {'、'.join(missing_device_scales)} 标 pass，"
                      "但没有同档位 kind: device 证据；布局 pass 必须能指到该档真机截图")
        if stage >= 6 and native == "done" and not (evidence_kinds & {"device", "native"}):
            rep.error("coverage-native-evidence-missing", str(coverage_path),
                      f"{cid} 的 native=done，但没有 device/native 证据")
        # 原型不能只靠静态截图过关：rendered 项必须能指到真实运行/交互证据
        # （check-ui 的 action/reach）。声明 pass 时是硬错误；partial/blocked 时
        # 降为警告——诚实记录「原型仅静态」仍可，但不能据此宣告通过。
        if stage >= 6 and proto == "rendered" and not (proof_runtime.get(cid, set())
                                                       & {"action", "reach"}):
            static_only_msg = (
                f"{cid} 标为 rendered，但没有可校验的 action/reach 运行记录"
                "（只有静态 render/device 证据，或交互记录里没有成功断言）；"
                "静态截图不能替代真实运行与交互验证")
            if data.get("conclusion") == "pass":
                rep.error("coverage-rendered-static-only", str(coverage_path), static_only_msg)
            else:
                rep.warn("coverage-rendered-static-only", str(coverage_path),
                         static_only_msg + "；只能支撑 PARTIAL")
        if stage >= 6:
            for scale, state in device.items():
                if state == "fail":
                    device_fail_ids.append(f"{cid}@{scale}")
            if native == "todo":
                native_todo_ids.append(cid)
                rep.error("coverage-native-incomplete", str(coverage_path),
                          f"{cid} 在阶段 6 的 native='todo'；阶段 6 是交付完成门，原生项必须实现（done）"
                          "才能通过；没做就如实保持 todo、把整体交付标 PARTIAL 并写明未实现范围，"
                          "不要改标 not-applicable（它只表示产品本身没有该页/状态）")
            elif native == "done":
                # 适用档位 = device 里除 not-applicable 之外的档；N/A 不能当成"测过"。
                applicable = {str(s): v for s, v in device.items() if v != "not-applicable"}
                # 范围内显式记 not-tested 的档 = 本版没验过；N/A 只说明"不适用"，
                # 两者都不支撑 pass，但表达不同：N/A 是范围外，not-tested 是范围内未测。
                device_not_tested_ids.extend(
                    f"{cid}@{s}" for s, v in applicable.items() if v == "not-tested"
                )
                # N/A 的理由义务与"是否还有别的档 pass"无关：一档 pass 不能证明
                # 另一档被合理排除。否则把 not-tested 改写成 not-applicable 就能绕过
                # 未测汇总，正是本检查要堵的通道。notes 需说明各档或共同适用性依据。
                na_scales = sorted(str(s) for s, v in device.items() if v == "not-applicable")
                if na_scales:
                    notes = item.get("notes")
                    if not isinstance(notes, str) or not notes.strip():
                        rep.error("coverage-device-na-unjustified", str(coverage_path),
                                  f"{cid} 的 device 把 {'、'.join(na_scales)} 标为 not-applicable，"
                                  "但没有 notes 说明适用性依据；N/A 不是跳过真机验收的通道，"
                                  "也不能算通过")
                if not any(device.values()):
                    rep.error("coverage-device-missing", str(coverage_path),
                              f"{cid} 的 native='done'，但 device 为空；真机验收必须有档位证据"
                              "（无设备时记 not-tested 并写 notes，整体 PARTIAL）")
                elif not applicable:
                    # 即使 N/A 有依据，也只说明"该档不适用"，不代表任一档被验收过：
                    # 仍必须进入未测集合，不能支撑 conclusion=pass。
                    rep.warn("coverage-device-untested", str(coverage_path),
                             f"{cid} 的 device 全部为 not-applicable；N/A 只说明不适用，"
                             "不等于已验收，整体只能 PARTIAL，不得写成 PASS")
                    device_untested_ids.append(cid)
                elif not any(v == "pass" for v in applicable.values()):
                    rep.warn("coverage-device-untested", str(coverage_path),
                             f"{cid} 的适用设备档位没有一档 pass（{ '、'.join(sorted(applicable)) }："
                             f"{ '、'.join(sorted(set(map(str, applicable.values())))) }）；只能支撑 PARTIAL，"
                             "不得在验证矩阵或报告里写成 PASS")
                    device_untested_ids.append(cid)

        # 页面项的验收路径：要么 rendered 且有可校验的 action/reach 运行记录，
        # 要么原生已落地（native=done）且有 device/native 证据。两条都没有的页面项
        # 不能靠 scope（含 local-patch 的 native-first 豁免）、defer 文案或状态字段
        # 支撑 conclusion=pass。local-patch 省的是原型，不是受影响页面的验收。
        # 注意：上面的证据循环把 `kind` 重绑成了证据类型，这里必须重新读 item 的类型，
        # 否则「有 render 证据的页面项」会被漏判。
        if item.get("kind") == "page":
            runtime_ok = proto == "rendered" and bool(
                proof_runtime.get(cid, set()) & {"action", "reach"})
            native_ok = native == "done" and bool(evidence_kinds & {"device", "native"})
            if not (runtime_ok or native_ok):
                page_unvalidated.append(cid)

    # 原生路线在 SG3 评审/SG4 冻结前必须有同一当前构建、同一适用原生目标的
    # 真实单屏图像与动态运行证据；全局非空、跨项拼凑、旧构建图、HTML action 都不算。
    if native_review_gate:
        if not build_id:
            rep.error("coverage-native-review-build-missing", str(coverage_path),
                      "原生路线在阶段 %d 的 SG3/SG4 证据必须绑定当前 build.id；"
                      "缺 build.id 无法证明图像与运行观察来自同一构建" % stage)
        else:
            item_map = {str(it.get("id")).strip(): it for it in items
                        if isinstance(it, dict) and str(it.get("id") or "").strip()}
            dv = data.get("design_validation") if isinstance(data.get("design_validation"), dict) else {}
            rep_ids = [str(x).strip() for x in (dv.get("representative") or [])
                       if str(x).strip() in item_map] if isinstance(
                           dv.get("representative"), list) else []
            if scope in ("multi-page", "full-app") and rep_ids:
                targets = rep_ids
            else:
                targets = [cid for cid, it in item_map.items()
                           if it.get("kind") == "page" and it.get("prototype") == "deferred-native"]
                if not targets:
                    targets = [cid for cid, it in item_map.items()
                               if it.get("prototype") == "deferred-native"]
            for cid in targets:
                if build_id not in proof_native_image.get(cid, set()):
                    rep.error("coverage-native-review-image-missing", str(coverage_path),
                              f"{cid} 在阶段 %d 缺绑定当前 build.id={build_id!r} 的可解码原生单屏"
                              "截图证据（device/native 图片且 evidence.build 一致）；"
                              "源码、规范、旧图、他项图或 HTML 截图不能代替" % stage)
                if build_id not in proof_native_runtime.get(cid, set()):
                    rep.error("coverage-native-review-runtime-missing", str(coverage_path),
                              f"{cid} 在阶段 %d 缺绑定当前 build.id={build_id!r} 的同范围原生"
                              "运行观察（kind=native JSON，target_scope/observable 与 candidate "
                              "均校验通过）；静态截图、他项观察、HTML action/reach 或规格完整"
                              "不能证明点击/状态变化" % stage)

    # 同一份截图不能声明为两个档位：一张截图只对应一个缩放档。作用域是整个 coverage
    # （跨 item），比较用文件真实身份，`./`、等价相对路径、绝对路径与链接别名视为同一文件；
    # 跨 item 共用同一张同档截图仍允许（同一屏被两项引用）。
    path_scales: dict[str, set[str]] = {}
    path_display: dict[str, str] = {}
    path_items: dict[str, set[str]] = {}
    for cid, raw_path, scale in device_pairs:
        if isinstance(raw_path, str) and raw_path.strip():
            ident, display = evidence_identity(task, raw_path.strip())
            path_scales.setdefault(ident, set()).add(scale)
            path_display.setdefault(ident, display)
            path_items.setdefault(ident, set()).add(cid)
    for ident, scales in path_scales.items():
        if len(scales) > 1:
            items_hint = "、".join(sorted(path_items.get(ident, set())))
            rep.error("coverage-evidence-invalid", str(coverage_path),
                      f"device 证据 {path_display[ident]}（{items_hint}）被同时声明为 "
                      f"{'、'.join(sorted(scales))} 档；一张截图只对应一个缩放档，"
                      "各档需各自的证据文件（按真实文件身份比较，别名写法不绕过）")

    # 全应用/多页：必须证明「代表性设计验证」真实发生，不能把所有关键页统一 deferred。
    # medium 不强制 HTML：html-prototype / native-runtime / mixed 都可以，但必须有真实
    # 运行或交互证据（action/reach），静态截图不算。阶段 2 起就拦「全册推给原生」，
    # 阶段 6 再要求结构化的 design_validation 与至少两个代表性页面。
    if stage >= 2 and scope in ("multi-page", "full-app"):
        item_map = {str(it.get("id")).strip(): it for it in items
                    if isinstance(it, dict) and it.get("id")}
        page_ids = [cid for cid, it in item_map.items() if it.get("kind") == "page"]
        rendered_ids = [cid for cid, it in item_map.items()
                        if it.get("prototype") == "rendered"]
        page_action_items: set[str] = {
            cid for cid, it in item_map.items()
            if it.get("kind") == "page"
            and ((proof_runtime.get(cid) or set()) & {"action", "reach"})
        }
        dv = data.get("design_validation")
        medium = None
        rep_ids: list[str] = []
        if dv is not None and not isinstance(dv, dict):
            rep.error("coverage-design-validation-invalid", str(coverage_path),
                      "design_validation 必须是对象")
            dv = None
        if dv is not None:
            medium = dv.get("medium")
            if medium not in DESIGN_VALIDATION_MEDIA:
                rep.error("coverage-design-validation-invalid", str(coverage_path),
                          f"design_validation.medium={medium!r}，只能是 "
                          f"{'/'.join(DESIGN_VALIDATION_MEDIA)}")
            elif medium == "native-runtime" and rendered_ids:
                rep.error("coverage-design-validation-invalid", str(coverage_path),
                          "design_validation.medium=native-runtime 但存在 rendered 原型项；"
                          "原生与 HTML 混合验证应声明 medium=mixed")
            elif medium in ("html-prototype", "mixed") and not rendered_ids:
                rep.error("coverage-design-validation-invalid", str(coverage_path),
                          f"design_validation.medium={medium} 但没有任何 rendered 原型项；"
                          "HTML 路线须有真实渲染项，纯原生路线应声明 medium=native-runtime")
            representative = dv.get("representative")
            if not isinstance(representative, list) or not [
                    r for r in representative if str(r).strip()]:
                rep.error("coverage-design-validation-invalid", str(coverage_path),
                          "design_validation.representative 必须是非空数组（代表性页面 id）")
                representative = []
            for rid in representative:
                if str(rid).strip() not in item_map:
                    rep.error("coverage-design-validation-invalid", str(coverage_path),
                              f"design_validation.representative 含不在 coverage.items 的 id：{rid!r}")
            rep_ids = [str(r).strip() for r in representative if str(r).strip()]
            dup_reps = sorted({rid for rid in rep_ids if rep_ids.count(rid) > 1})
            if dup_reps:
                rep.error("coverage-design-validation-invalid", str(coverage_path),
                          "design_validation.representative 重复列出同一 id："
                          + "、".join(dup_reps)
                          + "；代表性数量按唯一页面计，同一页列两次不算两个代表页")
            ev_list = dv.get("evidence")
            if not isinstance(ev_list, list) or not ev_list:
                rep.error("coverage-design-validation-invalid", str(coverage_path),
                          "design_validation.evidence 必须是非空数组（真实运行/交互证据）")
                ev_list = []
            for k, ev in enumerate(ev_list):
                if not isinstance(ev, dict):
                    rep.error("coverage-design-validation-invalid", str(coverage_path),
                              f"design_validation.evidence[{k}] 不是对象")
                    continue
                eitem = str(ev.get("item") or "").strip()
                ekind = ev.get("kind")
                epath_raw = ev.get("path")
                if eitem not in item_map:
                    rep.error("coverage-design-validation-invalid", str(coverage_path),
                              f"design_validation.evidence[{k}].item={eitem!r} 不在 coverage.items")
                if ekind not in COVERAGE_EVIDENCE_KINDS:
                    rep.error("coverage-design-validation-invalid", str(coverage_path),
                              f"design_validation.evidence[{k}].kind={ekind!r} 不合法")
                if not isinstance(epath_raw, str) or not epath_raw.strip():
                    rep.error("coverage-design-validation-invalid", str(coverage_path),
                              f"design_validation.evidence[{k}] 缺少 path")
                else:
                    ep = Path(epath_raw.strip())
                    ep = ep if ep.is_absolute() else task / ep
                    if not ep.is_file():
                        rep.error("coverage-design-validation-invalid", str(coverage_path),
                                  f"design_validation.evidence[{k}] 路径不存在：{epath_raw}")
                    elif ekind in ("render", "device"):
                        prob = ef.probe_image(ep)
                        if not prob.get("valid"):
                            rep.error("coverage-evidence-media-invalid", str(coverage_path),
                                      f"design_validation.evidence[{k}] kind={ekind} 不是有效图片文件："
                                      + "；".join(prob.get("problems", [])))
                    elif ekind in ("action", "reach"):
                        why = check_runtime_record(
                            ep, ekind, str(ev.get("assertion") or ""))
                        if why:
                            rep.error("coverage-design-validation-unproven",
                                      str(coverage_path),
                                      f"design_validation.evidence[{k}] 标为 {ekind}，但{why}")
                        if stage >= 5 and build_id and \
                                str(ev.get("build") or "").strip() != build_id:
                            rep.error("coverage-evidence-candidate-unbound",
                                      str(coverage_path),
                                      f"design_validation.evidence[{k}] 没有绑定本版 build.id"
                                      f"（{build_id[:24]}…）；代表性验证也要重跑并标注本版")
                # design_validation 里的 action 证据只证明「那次验证真实发生」，
                # 不能反过来替 item 声明「这一页有可交互原型」：否则把页面改标
                # deferred-native、保留旧的 dv 证据，就能绕过 all-deferred 检查。
                # 原生路线的代表性验证必须绑定 native=done 的页面项。
        native_action_items = {
            cid for cid in page_action_items
            if item_map.get(cid, {}).get("native") == "done"
        }
        if scope == "full-app":
            if page_ids and not (set(page_ids) & set(rendered_ids)) and not native_action_items:
                rep.error("coverage-fullapp-all-deferred", str(coverage_path),
                          "full-app 重设计的全部页面项都 deferred-native；必须至少有一个"
                          "核心页有真实原型，或有 native=done 页面项的原生运行/交互证据"
                          "（画一张静态图不算）")
            if stage >= 6:
                if not isinstance(dv, dict):
                    rep.error("coverage-design-validation-missing", str(coverage_path),
                              "full-app 重设计必须有 design_validation（medium + representative + "
                              "evidence）；不能用「全部 deferred-native」代替代表性设计验证")
                if medium != "native-runtime" and not rendered_ids:
                    rep.error("coverage-fullapp-no-representative", str(coverage_path),
                              "full-app 重设计没有任何 rendered 原型项；必须对代表性页面做真实"
                              "渲染验证，或改用 native-runtime 并附 action/reach 证据")
                # 代表性数量按唯一页面计：同一页列两次、或拿状态项凑数，都不算两个代表页。
                uniq_pages = [rid for rid in dict.fromkeys(rep_ids)
                              if item_map.get(rid, {}).get("kind") == "page"]
                if isinstance(dv, dict) and len(uniq_pages) < 2:
                    rep.error("coverage-design-validation-insufficient", str(coverage_path),
                              f"full-app 重设计至少要有 2 个不同的代表性页面（当前唯一页面 "
                              f"{len(uniq_pages)} 个）；状态/弹层项可以列入，但不能替代页面")
                # 必验核心页由任务自己声明（`core`），representative 必须覆盖全部 core：
                # 「核心页漏做」不能靠代表页数量看起来够就过。
                if isinstance(dv, dict):
                    core = dv.get("core")
                    if not isinstance(core, list) or not [
                            c for c in core if str(c).strip()]:
                        rep.error("coverage-design-validation-core-missing",
                                  str(coverage_path),
                                  "full-app 重设计的 design_validation 必须声明 core"
                                  "（本次必验的核心页面 id 列表）；核心页集合不能省略")
                        core = []
                    core_ids = [str(c).strip() for c in core if str(c).strip()]
                    missing_core = [c for c in core_ids if c not in item_map]
                    if missing_core:
                        rep.error("coverage-design-validation-core-missing",
                                  str(coverage_path),
                                  "design_validation.core 含不在 coverage.items 的 id："
                                  + "、".join(missing_core))
                    uncovered = [c for c in core_ids if c not in rep_ids]
                    if uncovered:
                        rep.error("coverage-design-validation-core-uncovered",
                                  str(coverage_path),
                                  "核心页没有列入代表性验证：" + "、".join(uncovered)
                                  + "；full-app 的核心页必须逐项被代表性原型/原生验证覆盖，"
                                  "可以合并进少量原型，但不能漏")
                # 代表性对象必须自己带真实验证：rendered 项要有带 assertion 的 action/reach，
                # 原生项要 native=done 且有同样带 assertion 的记录。只把 id 列进
                # representative、再用 dv.evidence 指向别处的证据，不算这一项被验证过。
                # 页面、状态、弹层一视同仁：状态项不能被拿来凑数后免检。
                if isinstance(dv, dict) and isinstance(dv.get("representative"), list):
                    unbacked = []
                    for rid in dv["representative"]:
                        rid = str(rid).strip()
                        it = item_map.get(rid)
                        if not isinstance(it, dict):
                            continue
                        has_runtime = bool((proof_runtime.get(rid) or set())
                                           & {"action", "reach"})
                        owns_assertion = bool(proof_assertion.get(rid))
                        if it.get("prototype") == "rendered":
                            ok = has_runtime and owns_assertion
                        else:
                            ok = (it.get("native") == "done" and has_runtime
                                  and owns_assertion)
                        if not ok:
                            unbacked.append(rid)
                    if unbacked:
                        rep.error("coverage-design-validation-unbacked", str(coverage_path),
                                  "代表性对象没有绑定到自己的真实验证：" + "、".join(unbacked)
                                  + "；rendered 项要有 action/reach 且证据写明 assertion（这条"
                                  "断言属于这一项），原生项要 native=done 且同样可定位。"
                                  "别把 id 列进来再用别处的证据充当这一项自己的验证")
                # 核心对象即使是状态/弹层，也不能只被列进 core 就算覆盖：它要有自己的
                # 成功运行证据，否则「核心页漏做」会通过改建模粒度（页面改成状态）绕过。
                if isinstance(dv, dict):
                    core_new = [str(c).strip() for c in (dv.get("core") or [])
                                if str(c).strip()]
                    core_unproven = [c for c in core_new
                                     if c in item_map
                                     and item_map[c].get("kind") != "page"
                                     and not ((proof_runtime.get(c) or set())
                                              & {"action", "reach"})]
                    if core_unproven:
                        rep.error("coverage-design-validation-core-unproven",
                                  str(coverage_path),
                                  "核心对象没有自己的运行证据：" + "、".join(core_unproven)
                                  + "；把核心页改建成状态/弹层也必须单独证明它可用，"
                                  "不能靠改建模粒度省掉验证")
        elif scope == "multi-page":
            if not rendered_ids and not native_action_items:
                rep.error("coverage-multipage-no-validation", str(coverage_path),
                          "多页改版至少要有一个 rendered 原型，或有 native=done 页面项的"
                          " action/reach 证据；不能整册只有 deferred-native")


    defects = data.get("defects")
    if defects is not None and not isinstance(defects, list):
        rep.error("coverage-defects-invalid", str(coverage_path),
                  "defects 必须是数组（没有已知缺陷可省略）")
    elif isinstance(defects, list):
        item_by_id = {str(it.get("id")).strip(): it for it in items
                      if isinstance(it, dict) and it.get("id")}
        seen_defects: set[str] = set()
        for i, defect in enumerate(defects):
            if not isinstance(defect, dict):
                rep.error("coverage-defect-invalid", str(coverage_path),
                          f"defects[{i}] 不是对象")
                continue
            did = defect.get("id")
            if not isinstance(did, str) or not did.strip():
                rep.error("coverage-defect-invalid", str(coverage_path),
                          f"defects[{i}] 缺少非空 id")
                did = f"#{i}"
            else:
                did = did.strip()
                if did in seen_defects:
                    rep.error("coverage-defect-duplicate", str(coverage_path),
                              f"defect id 重复：{did}")
                seen_defects.add(did)
            item_id = defect.get("item")
            if not isinstance(item_id, str) or item_id.strip() not in item_by_id:
                rep.error("coverage-defect-item-missing", str(coverage_path),
                          f"{did} 的 item={item_id!r} 不在 coverage.items 里")
                target = None
            else:
                target = item_by_id[item_id.strip()]
            kind = defect.get("kind")
            if kind not in COVERAGE_DEFECT_KINDS:
                rep.error("coverage-defect-kind", str(coverage_path),
                          f"{did} 的 kind={kind!r}，只能是 {'/'.join(COVERAGE_DEFECT_KINDS)}")
            if not isinstance(defect.get("summary"), str) or not defect["summary"].strip():
                rep.error("coverage-defect-summary-missing", str(coverage_path),
                          f"{did} 缺少 summary（一句话说清用户看到什么）")
            if "root_cause" in defect:
                rc = defect.get("root_cause")
                if rc not in COVERAGE_DEFECT_ROOT_CAUSES:
                    rep.error("coverage-defect-root-cause", str(coverage_path),
                              f"{did} 的 root_cause={rc!r}，只能是 "
                              f"{'/'.join(COVERAGE_DEFECT_ROOT_CAUSES)}（不确定可省略，先补证）")
            scale = defect.get("scale")
            if scale is not None and scale_set is not None and str(scale) not in scale_set:
                rep.error("coverage-defect-scale", str(coverage_path),
                          f"{did} 的 scale={scale!r} 未在 scales 声明")
            status = defect.get("status")
            if status not in COVERAGE_DEFECT_STATUS:
                rep.error("coverage-defect-status", str(coverage_path),
                          f"{did} 的 status={status!r}，只能是 {'/'.join(COVERAGE_DEFECT_STATUS)}")
                continue
            if status == "fixed":
                evidence = defect.get("evidence")
                version = defect.get("verified_version")
                if not isinstance(evidence, str) or not evidence.strip():
                    rep.error("coverage-defect-fixed-unverified", str(coverage_path),
                              f"{did} 标为 fixed，但没有 evidence（复验证据路径/截图名）")
                if not isinstance(version, str) or not version.strip():
                    rep.error("coverage-defect-fixed-unverified", str(coverage_path),
                              f"{did} 标为 fixed，但没有 verified_version"
                              "（APK sha256 / 构建号 / 提交 / 截图集版本）；"
                              "不能用修复前的旧 PASS 充当复验")
            elif status == "accepted-risk":
                if not isinstance(defect.get("reason"), str) or not defect["reason"].strip():
                    rep.error("coverage-defect-risk-unapproved", str(coverage_path),
                              f"{did} 标为 accepted-risk，但没有 reason 说明为什么接受")
            elif status == "invalid":
                evidence = defect.get("evidence")
                reason = defect.get("reason")
                if not isinstance(evidence, str) or not evidence.strip():
                    rep.error("coverage-defect-invalid-unverified", str(coverage_path),
                              f"{did} 标为 invalid（有反证、未改代码），但没有 evidence；"
                              "一次未复现请保持 open 并写复现条件")
                if not isinstance(reason, str) or not reason.strip():
                    rep.error("coverage-defect-invalid-unverified", str(coverage_path),
                              f"{did} 标为 invalid，但没有 reason 说明反证与剩余边界")
            elif status == "open" and target is not None:
                open_defect_ids.append(did)
                rep.warn("coverage-open-defect", str(coverage_path),
                         f"{did}（{item_id}{' @' + str(scale) if scale else ''}）仍为 open："
                         "整体交付只能 PARTIAL，不得写无保留 PASS；修复后补 evidence 与 verified_version")

    # 汇总结论必须与缺陷/设备/原生状态一致；索引合法不等于设计验收成立。
    conclusion = data.get("conclusion")
    if conclusion is not None and conclusion not in COVERAGE_CONCLUSIONS:
        rep.error("coverage-conclusion-invalid", str(coverage_path),
                  f"conclusion={conclusion!r}，只能是 {'/'.join(COVERAGE_CONCLUSIONS)}")
    if stage >= 6:
        if conclusion is None:
            rep.error("coverage-conclusion-missing", str(coverage_path),
                      "阶段 6 必须有顶层 conclusion（pass/partial/blocked）；"
                      "结构合法只说明记录自洽，不等于交付成立")
        elif conclusion == "pass":
            conflicts = []
            if open_defect_ids:
                conflicts.append("open 缺陷：" + "、".join(sorted(open_defect_ids)))
            if device_fail_ids:
                conflicts.append("设备 fail：" + "、".join(sorted(device_fail_ids)))
            if native_todo_ids:
                conflicts.append("native 未完成：" + "、".join(sorted(native_todo_ids)))
            if device_untested_ids:
                conflicts.append("适用设备档位没有一档 pass：" + "、".join(sorted(device_untested_ids)))
            if device_not_tested_ids:
                conflicts.append("范围内有未测档位：" + "、".join(sorted(device_not_tested_ids)))
            if page_unvalidated:
                conflicts.append(
                    "页面项没有可校验的验收路径：" + "、".join(page_unvalidated)
                    + "（rendered 需 action/reach 运行记录；原生需 native=done 且有 "
                    "device/native 证据。改 scope、改 deferred-native 或改状态字段都不算）")
            if conflicts:
                rep.error("coverage-conclusion-unsupported", str(coverage_path),
                          "conclusion=pass 与以下事实冲突，应写 partial/blocked：" + "；".join(conflicts))

    if brief_ids:
        extra = coverage_ids - brief_ids
        missing = brief_ids - coverage_ids
        if extra:
            rep.error("coverage-id-unmapped", str(coverage_path),
                      "coverage 出现地图里没有的 id：" + "、".join(sorted(extra)))
        if missing:
            rep.error("coverage-id-missing", str(coverage_path),
                      "地图里的 id 在 coverage 中消失：" + "、".join(sorted(missing)))


def _local_assets(task: Path) -> list[Path]:
    """任务目录下已落盘的素材文件（assets/ 里的图片）。"""
    found: list[Path] = []
    base = task / "assets"
    if not base.is_dir():
        return found
    for path in base.rglob("*"):
        if path.is_file() and path.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            found.append(path)
    return found


def check_manifest(root: Path, task: Path, rep: Report) -> None:
    path = task / "asset-manifest.json"
    if not path.exists():
        assets = _local_assets(task)
        if assets:
            rep.error("manifest-missing", str(path),
                      f"assets/ 下已有 {len(assets)} 个素材文件，但缺少 asset-manifest.json"
                      "（清单是唯一事实源，有素材就必须登记）")
        return
    rep.mark("asset-manifest.json")
    try:
        proc = subprocess.run(
            [sys.executable, str(HERE / "asset_manifest.py"), "verify",
             "--manifest", str(path), "--strict-provenance"],
            capture_output=True, text=True, timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        rep.error("manifest-verify-failed", str(path), f"asset_manifest.py verify 无法执行：{exc}")
        return
    if proc.returncode != 0:
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-4:]
        rep.error("manifest-verify-failed", str(path), "asset_manifest.py verify 未通过：" + " / ".join(tail))


def check_prototype_notes(root: Path, task: Path, rep: Report, stage: int) -> None:
    notes = task / "prototype-notes.md"
    if not notes.exists():
        return
    rep.mark("prototype-notes.md")
    text = read_text(notes)
    if stage >= 3:
        markers = ("设计评审", "评审轮次", "评审范围", "打磨轮次", "打磨记录")
        if not any(marker in text for marker in markers):
            rep.error("prototype-notes-review-missing", str(notes),
                      "阶段 3 起 prototype-notes.md 必须有设计评审/打磨记录"
                      "（评审轮次、范围、缺陷与修复去向）；只有截图指纹不算评审")
    index: dict[str, int] = {}
    for path in task.rglob("*"):
        if path.is_file() and path.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            sha = sha256_file(path)
            index[sha] = index.get(sha, 0) + 1
    for line in text.splitlines():
        if "截图" not in line and ".png" not in line.lower():
            continue
        for sha in SHA_RE.findall(line.lower()):
            if sha not in index:
                rep.error("screenshot-fingerprint-unmatched", str(notes),
                          f"记录的截图指纹在任务目录里找不到对应文件：{sha[:12]}…")


def check_report(task: Path, stage: int, rep: Report) -> None:
    report = task / "verification-report.md"
    if not report.exists() or stage < 6:
        return
    rep.mark("verification-report.md")
    text = read_text(report)
    missing = [k for k in ("工程验收", "设计验收") if k not in text]
    if missing:
        rep.error("dual-acceptance-missing", str(report),
                  "阶段 6 需分开给出工程验收与设计验收结论，缺少：" + "、".join(missing))
    for phrase in ("动效与反馈", "体验状态与转场"):
        if phrase not in text:
            rep.warn("verification-motion-row-missing", str(report),
                     "验证报告缺少「%s」行；动效/状态证据未进入验收矩阵" % phrase)
    motion_dir = task / "handoff" / "baselines" / "motion"
    if not motion_dir.is_dir() or not any(p.is_file() for p in motion_dir.iterdir()):
        rep.warn("motion-baseline-missing", str(report),
                 "缺少 handoff/baselines/motion/ 动效录屏或关键帧；动效验收无物化证据")


def check_duplicate_baselines(task: Path, rep: Report) -> None:
    shots = {sha256_file(p): p for p in (task / "prototype" / "screenshots").glob("*.png")} \
        if (task / "prototype" / "screenshots").is_dir() else {}
    base_dir = task / "handoff" / "baselines"
    if not shots or not base_dir.is_dir():
        return
    rep.mark("baseline-duplication")
    for p in base_dir.glob("*.png"):
        sha = sha256_file(p)
        if sha in shots:
            rep.warn("duplicate-baseline", str(p),
                     f"与原型截图逐字节相同（{shots[sha].name}）；确认不是重复存储")


def main() -> int:
    ap = argparse.ArgumentParser(description="DesignWise 产物一致性自检（只读）")
    ap.add_argument("--task-dir", required=True, help="任务目录，如 design-demos/<task>")
    ap.add_argument("--root", default=".", help="仓库根（解析记录里的相对路径用），默认当前目录")
    ap.add_argument("--stage", type=int, default=6, help="已完成的最高阶段（0-6），默认 6")
    ap.add_argument("--min-concepts", type=int, default=1,
                    help="（兼容旧命令保留，不再用于要求方向数量；三方向门见 directions.md）")
    ap.add_argument("--json", action="store_true", help="输出机器可读结果")
    ap.add_argument("--skip-artifacts", action="store_true",
                    help="跳过阶段产物存在性检查（局部迭代或只需校验已存在记录时）")
    ap.add_argument("--strict", action="store_true", help="warning 也计入失败")
    ap.add_argument("--impl-root", help="SG5/SG6 工程源码根目录（覆盖契约 implementation.project_root）")
    ap.add_argument("--impl-base-ref", help="任务工程基线 Git ref（覆盖契约 implementation.baseline_ref）")
    ap.add_argument("--legacy-v1", action="store_true",
                    help="按历史只读策略解释 native-contract v1（不把旧弱证据升级为 5.0 新验收）")
    args = ap.parse_args()

    if not 0 <= args.stage <= 6:
        print("check-deliverables: --stage 必须在 0-6", file=sys.stderr)
        return 2
    root = Path(args.root).resolve()
    task = Path(args.task_dir)
    task = task if task.is_absolute() else root / task
    if not task.is_dir():
        print(f"check-deliverables: 任务目录不存在：{task}", file=sys.stderr)
        return 2

    rep = Report()
    if not args.skip_artifacts:
        check_artifacts(root, task, args.stage, rep)
    check_directions(root, task, rep, args.stage)
    check_direction(root, task, rep, args.stage)
    check_brief(task, rep)
    check_baselines(task, rep)
    check_coverage(root, task, rep, args.stage)
    check_manifest(root, task, rep)
    check_prototype_notes(root, task, rep, args.stage)
    native_contract.check_native_contract(
        root, task, args.stage, rep,
        legacy_v1=args.legacy_v1,
        impl_root=args.impl_root,
        impl_base_ref=args.impl_base_ref,
    )
    check_report(task, args.stage, rep)
    check_duplicate_baselines(task, rep)

    ok = not rep.errors and not (args.strict and rep.warnings)
    result = {
        "task": str(task),
        "stage": args.stage,
        "ok": ok,
        "checked": rep.checked,
        "errors": rep.errors,
        "warnings": rep.warnings,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"一致性自检：{task}")
        print(f"  已检查：{'、'.join(rep.checked) if rep.checked else '（无可检查产物）'}")
        for item in rep.errors:
            print(f"  ❌ [{item['code']}] {item['where']}\n     {item['message']}")
        for item in rep.warnings:
            print(f"  ⚠️  [{item['code']}] {item['where']}\n     {item['message']}")
        if ok:
            print("结论：机械一致性通过（**不等于设计通过**）")
        else:
            print("结论：存在不一致，先修产物或记录；不改设计判断")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
