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

STAGE_ARTIFACTS = {
    0: ["design-brief.md"],
    1: ["concept-prompts.md", "concept-index.json"],
    # 阶段 1 的 direction-approved.md 在决策形成前不得存在，故不列为阶段产物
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
COVERAGE_DEFECT_KINDS = ("interaction", "content", "platform", "visual", "other")
COVERAGE_DEFECT_STATUS = ("open", "fixed", "accepted-risk", "invalid")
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
    """只读 PNG 头；非 PNG 返回 None（不引入图像库依赖）。"""
    try:
        with path.open("rb") as fh:
            head = fh.read(24)
    except OSError:
        return None
    if len(head) < 24 or not head.startswith(PNG_MAGIC) or head[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", head[16:24])
    return int(width), int(height)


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

    `False`：coverage 合法且每项都是 `deferred-native`/`not-applicable` —— 既有产品直接改原生
    （native-first），阶段 2 原型与阶段 4 七件套不适用；`None`：没有可判定的 coverage
    （缺失、旧格式、items 为空），保持原有产物要求，避免用「没写覆盖」换豁免。
    """
    path = task / "coverage.json"
    try:
        data = json.loads(read_text(path))
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    items = data.get("items")
    if not isinstance(items, list) or not items:
        return None
    if not all(isinstance(item, dict) for item in items):
        return None
    return any(item.get("prototype") == "rendered" for item in items)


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
                 "coverage 声明无 HTML 原型项（全部 deferred-native / not-applicable），"
                 "不要求原型与交接装订：" + "、".join(skipped)
                 + "；替代证据是每项的 defer_reason/native_verify 与 verification-report 的"
                 "工程/设计双验收，缺状态、缺实现或缺真机证据仍会失败")


def check_concept_index(root: Path, task: Path, min_concepts: int, rep: Report) -> None:
    path = task / "concept-index.json"
    if not path.exists():
        return
    rep.mark("concept-index.json")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        rep.error("concept-index-invalid", str(path), f"JSON 无法解析：{exc}")
        return
    concepts = data.get("concepts")
    if not isinstance(concepts, list) or not concepts:
        rep.error("concept-index-invalid", str(path), "缺少非空 concepts 数组")
        return
    if len(concepts) < min_concepts:
        rep.error("concept-count", str(path),
                  f"只有 {len(concepts)} 个方向，低于要求的 {min_concepts} 个")
    seen_sha: dict[str, str] = {}
    sizes: dict[tuple[int, int], list[str]] = {}
    for i, c in enumerate(concepts):
        if not isinstance(c, dict):
            rep.error("concept-index-invalid", str(path), f"concepts[{i}] 不是对象")
            continue
        cid = str(c.get("id") or f"#{i}")
        for field in ("file", "sha256"):
            if not c.get(field):
                rep.error("concept-field-missing", str(path), f"方向 {cid} 缺少 {field}")
        if c.get("prompt_file") and not resolve_artifact(
                root, task, c["prompt_file"], str(path), rep).exists():
            rep.error("prompt-file-missing", str(path),
                      f"方向 {cid} 的 prompt 文件不存在：{c['prompt_file']}")
        rel = c.get("file")
        if not rel:
            continue
        image = resolve_artifact(root, task, rel, str(path), rep)
        if not image.exists():
            rep.error("concept-file-missing", str(path), f"方向 {cid} 的图不存在：{rel}")
            continue
        actual_sha = sha256_file(image)
        declared = str(c.get("sha256") or "").lower()
        if declared and declared != actual_sha:
            rep.error("concept-sha-mismatch", str(path),
                      f"方向 {cid} 声明的 sha256 与文件不一致（文件现为 {actual_sha[:12]}…）")
        if actual_sha in seen_sha:
            rep.error("concept-duplicate", str(path),
                      f"方向 {cid} 与 {seen_sha[actual_sha]} 是同一张图（sha256 相同）")
        seen_sha[actual_sha] = cid
        size = png_size(image)
        if size:
            sizes.setdefault(size, []).append(cid)
            if c.get("width") and c.get("height") and (c["width"], c["height"]) != size:
                rep.error("concept-size-mismatch", str(path),
                          f"方向 {cid} 声明 {c.get('width')}x{c.get('height')}，实际 {size[0]}x{size[1]}")
        elif not (c.get("width") and c.get("height")):
            rep.warn("concept-size-unknown", str(path),
                     f"方向 {cid} 既非 PNG 也未声明宽高，无法校验尺寸一致性")
    if len(sizes) > 1:
        rep.error("concept-size-variance", str(path),
                  "方向图尺寸不一致：" + "，".join(f"{s[0]}x{s[1]}" for s in sizes))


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
    elif "采用" in exit_value:
        adopted = (_field(text, "采用方向") or _field(text, "目标方案") or "").strip()
        if not adopted or adopted in ("-", "…", "..."):
            rep.error("direction-adopt-empty", str(path), "出口为采用，但「采用方向 / 目标方案」为空")
    elif "融合" in exit_value:
        if "整合概念图" not in text:
            rep.warn("direction-fusion-unverified", str(path),
                     "出口为融合但未记录整合概念图；若融合改变了结构骨架，须补真实整合图")
        elif not re.search(r"整合概念图[^\n]*[0-9a-f]{64}", text):
            rep.warn("direction-fusion-sha-missing", str(path),
                     "整合概念图未附 sha256，无法绑定送检文件")

    candidates = 0
    for cells in _table_rows(text):
        if len(cells) < 3:
            continue
        # 表格里用 `path` / **path** 包起来是自然写法，先把修饰符去掉再判断
        rel = cells[1].strip().strip("`*").strip()
        declared = cells[2].strip().strip("`*").lower()
        if not rel.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            continue
        if not SHA_RE.fullmatch(declared):
            continue
        candidates += 1
        image = resolve_artifact(root, task, rel, str(path), rep)
        if not image.exists():
            rep.error("direction-candidate-missing", str(path), f"候选图不存在：{rel}")
        elif sha256_file(image) != declared:
            rep.error("direction-candidate-sha-mismatch", str(path),
                      f"候选图 sha256 与记录不一致：{rel}")
    if candidates == 0:
        rep.error("direction-candidates-missing", str(path),
                  "未找到带路径与 sha256 的候选图表（无法绑定送检像素）")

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

    # 构建绑定：阶段 5 起必须说明本版结论测的是哪个产物（APK sha256 / 构建号 / 提交）。
    # 不按文件时间推断新旧；只要求把结论绑到一个可追溯标识上。
    build = data.get("build")
    if build is None:
        if stage >= 5:
            rep.error("coverage-build-missing", str(coverage_path),
                      "阶段 5 起 coverage.json 必须有顶层 build.id（APK sha256 / 构建号 / 提交），"
                      "否则无法判断本版结论测的是哪个产物")
    elif not isinstance(build, dict) or not isinstance(build.get("id"), str) or not build["id"].strip():
        rep.error("coverage-build-missing", str(coverage_path),
                  "build 必须是含非空 id 的对象（APK sha256 / 构建号 / 提交）")
    else:
        artifact = build.get("artifact")
        if isinstance(artifact, str) and artifact.strip():
            apath = Path(artifact)
            apath = apath if apath.is_absolute() else task / apath
            if not apath.exists():
                rep.warn("coverage-build-artifact-missing", str(coverage_path),
                         f"build.artifact 指向的产物不存在：{artifact}")

    scales = data.get("scales")
    scale_set = {str(s) for s in scales} if isinstance(scales, list) else None

    seen: set[str] = set()
    coverage_ids: set[str] = set()
    device_untested_ids: list[str] = []
    device_not_tested_ids: list[str] = []
    device_fail_ids: list[str] = []
    native_todo_ids: list[str] = []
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

    # 已知缺陷：device 只记录布局证据，交互/内容/平台缺陷不能只藏在 notes 里，
    # 也不能在没有最终产物版本复验的情况下写「已修」。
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
            [sys.executable, str(HERE / "asset_manifest.py"), "verify", "--manifest", str(path)],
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
                    help="要求的最少方向数（V3 按分歧决定 1..N，通常 1–3），默认 1")
    ap.add_argument("--json", action="store_true", help="输出机器可读结果")
    ap.add_argument("--skip-artifacts", action="store_true",
                    help="跳过阶段产物存在性检查（局部迭代或只需校验已存在记录时）")
    ap.add_argument("--strict", action="store_true", help="warning 也计入失败")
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
    check_concept_index(root, task, args.min_concepts, rep)
    check_direction(root, task, rep, args.stage)
    check_brief(task, rep)
    check_baselines(task, rep)
    check_coverage(root, task, rep, args.stage)
    check_manifest(root, task, rep)
    check_prototype_notes(root, task, rep, args.stage)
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
