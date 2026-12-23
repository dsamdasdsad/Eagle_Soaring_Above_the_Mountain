#!/usr/bin/env python3
"""Cross-module static integration QA for claude_apla_expansion.

This is deliberately a *static* checker. It tokenises/parses Clausewitz-style
script enough to index identifiers and check cross-module contracts. It is not
a game engine and cannot prove runtime scoping, save/load persistence, index
safety, GUI layout or focus interruption behaviour. Those stay in the manual
fresh-save checklist (docs/INTEGRATION_TESTS.md).

Exit codes: 0 = no errors (warnings/pending may exist), 1 = errors, or pending
when --require-complete is given, 2 = bad invocation/registry unreadable.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Iterator, Optional

DEFAULT_GAME = Path(r"F:\steam\steamapps\common\Hearts of Iron IV")
DEFAULT_TFR = Path(r"F:\steam\steamapps\workshop\content\394360\3350890356")
TFR_DISPLAY_NAME = "The Fire Rises"
TFR_WORKSHOP_ID = "3350890356"
MOD_DEPENDENCY = "The Fire Rises"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
OPS = ("<=", ">=", "!=", "?=", "=", "<", ">")


# ----------------------------------------------------------------------------
# Minimal Clausewitz tokenizer + structural parser (no semantic evaluation)
# ----------------------------------------------------------------------------
@dataclass
class Item:
    key: Optional[str]
    op: Optional[str]
    value: Any  # None | str | list[Item]
    line: int
    source: str


class ParseError(Exception):
    pass


def tokenize(text: str, source: str) -> list[tuple[str, str, int]]:
    tokens: list[tuple[str, str, int]] = []
    i, n, line = 0, len(text), 1
    while i < n:
        c = text[i]
        if c == "\n":
            line += 1
            i += 1
            continue
        if c.isspace():
            i += 1
            continue
        if c == "#":
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if c in "{}":
            tokens.append(("BRACE", c, line))
            i += 1
            continue
        if c == '"':
            j, buf, start = i + 1, [], line
            while j < n:
                d = text[j]
                if d == "\\" and j + 1 < n:
                    buf.append(text[j + 1])
                    j += 2
                    continue
                if d == '"':
                    j += 1
                    break
                if d == "\n":
                    line += 1
                buf.append(d)
                j += 1
            else:
                raise ParseError(f"{source}: unterminated string starting at line {start}")
            tokens.append(("STRING", "".join(buf), start))
            i = j
            continue
        matched = None
        for op in OPS:
            if text.startswith(op, i):
                matched = op
                break
        if matched is not None:
            tokens.append(("OP", matched, line))
            i += len(matched)
            continue
        j = i
        while j < n:
            d = text[j]
            if d.isspace() or d in '{}"#=<>':
                break
            if text.startswith("!=", j) or text.startswith("?=", j):
                break
            j += 1
        if j == i:
            j += 1
        tokens.append(("WORD", text[i:j], line))
        i = j
    return tokens


class Parser:
    def __init__(self, tokens: list[tuple[str, str, int]], source: str):
        self.tokens, self.i, self.source = tokens, 0, source

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def parse_block(self, expect_close: bool) -> list[Item]:
        items: list[Item] = []
        while True:
            tok = self.peek()
            if tok is None:
                if expect_close:
                    raise ParseError(f"{self.source}: unclosed block at end of file")
                return items
            if tok[0] == "BRACE" and tok[1] == "}":
                if not expect_close:
                    raise ParseError(f"{self.source}: unexpected '}}' at line {tok[2]}")
                self.i += 1
                return items
            if tok[0] == "BRACE" and tok[1] == "{":
                self.i += 1
                items.append(Item(None, None, self.parse_block(True), tok[2], self.source))
                continue
            if tok[0] in ("WORD", "STRING"):
                key, line = tok[1], tok[2]
                self.i += 1
                nxt = self.peek()
                if nxt is not None and nxt[0] == "OP":
                    op = nxt[1]
                    self.i += 1
                    items.append(Item(key, op, self.parse_value(), line, self.source))
                else:
                    items.append(Item(None, None, key, line, self.source))
                continue
            # stray operator / brace token: keep, never silently lose content
            self.i += 1
            items.append(Item(None, None, tok[1], tok[2], self.source))

    def parse_value(self):
        tok = self.peek()
        if tok is None:
            raise ParseError(f"{self.source}: missing value after operator")
        if tok[0] == "BRACE" and tok[1] == "{":
            self.i += 1
            return self.parse_block(True)
        self.i += 1
        return tok[1]


def parse_text(text: str, source: str) -> list[Item]:
    return Parser(tokenize(text, source), source).parse_block(False)


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def walk(items: list[Item], parents: tuple[Item, ...] = ()):
    for it in items:
        yield it, parents, items
        if isinstance(it.value, list):
            yield from walk(it.value, parents + (it,))


def is_block(v: Any) -> bool:
    return isinstance(v, list)


def first_scalar(items: list[Item], key: str) -> Optional[str]:
    for it in items:
        if it.key == key and isinstance(it.value, str):
            return it.value
    return None


def find_item(items: list[Item], key: str, value: Optional[str] = None) -> Optional[Item]:
    for it in items:
        if it.key == key and (value is None or (isinstance(it.value, str) and it.value == value)):
            return it
    return None


def all_scalars(items: list[Item]) -> Iterator[tuple[Item, str]]:
    for it, _parents, _s in walk(items):
        if isinstance(it.value, str):
            yield it, it.value


@dataclass
class Finding:
    code: str
    message: str
    file: Optional[str] = None
    line: Optional[int] = None


class Report:
    def __init__(self):
        self.errors: list[Finding] = []
        self.warnings: list[Finding] = []
        self.pending: list[Finding] = []

    def _add(self, bucket: list[Finding], code: str, message: str, *, item: Optional[Item] = None,
             file: Optional[str] = None, line: Optional[int] = None):
        if item is not None:
            file, line = item.source, item.line
        bucket.append(Finding(code, message, file, line))

    def err(self, code, message, *, item=None, file=None, line=None):
        self._add(self.errors, code, message, item=item, file=file, line=line)

    def warn(self, code, message, *, item=None, file=None, line=None):
        self._add(self.warnings, code, message, item=item, file=file, line=line)

    def pend(self, code, message, *, item=None, file=None, line=None):
        self._add(self.pending, code, message, item=item, file=file, line=line)


@dataclass
class ScriptFile:
    rel: str
    path: Path
    kind: str
    items: list[Item]
    text: str


def file_kind(rel: str) -> str:
    parts = rel.split("/")
    if parts[0] == "events":
        return "events"
    if parts[0] == "interface":
        if rel.endswith(".gui"):
            return "gui"
        if rel.endswith(".gfx"):
            return "gfx"
        return "other"
    if parts[0] == "history":
        if "countries" in parts:
            return "history_countries"
        if "states" in parts:
            return "history_states"
        return "history_other"
    if parts[0] == "common":
        for key in ("scripted_effects", "scripted_triggers", "scripted_guis", "scripted_localisation",
                    "decisions", "ideas", "national_focus", "on_actions", "focus_inlay_windows",
                    "characters", "country_tags", "scripted_variables", "dynamic_modifiers"):
            if key in parts:
                if key == "decisions" and "categories" in parts:
                    return "decision_categories"
                return key
        return "other_common"
    return "other"


def load_script_files(project: Path, report: Report) -> list[ScriptFile]:
    out: list[ScriptFile] = []
    for p in sorted(project.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(project).as_posix()
        if rel.split("/")[0] in ("tools", "docs", "localisation"):
            continue
        if p.suffix.lower() not in (".txt", ".gui", ".gfx"):
            continue
        try:
            text = p.read_text(encoding="utf-8-sig")
        except Exception as e:  # noqa: BLE001
            report.err("READ_ERROR", f"{rel}: {e}", file=rel)
            continue
        try:
            items = parse_text(text, rel)
        except ParseError as e:
            report.err("PARSE_ERROR", str(e), file=rel)
            items = []
        out.append(ScriptFile(rel, p, file_kind(rel), items, text))
    return out


# ----------------------------------------------------------------------------
# Loc loading
# ----------------------------------------------------------------------------
@dataclass
class LocData:
    lang: str
    keys: dict[str, list[tuple[str, int]]] = field(default_factory=dict)
    var_refs: list[tuple[str, str, int]] = field(default_factory=list)
    func_refs: list[tuple[str, str, int]] = field(default_factory=list)
    files: list[tuple[str, bool]] = field(default_factory=list)


def load_loc_language(project: Path, lang: str, report: Report) -> LocData:
    data = LocData(lang)
    base = project / "localisation" / lang
    if not base.is_dir():
        report.pend("LOC_DIR_MISSING", f"localisation/{lang} directory is missing")
        return data
    files = sorted(base.rglob("*.yml"))
    if not files:
        report.pend("LOC_DIR_EMPTY", f"localisation/{lang} contains no .yml files")
        return data
    expected = f"l_{lang}:"
    for p in files:
        rel = p.relative_to(project).as_posix()
        raw = p.read_bytes()
        bom = raw.startswith(b"\xef\xbb\xbf")
        data.files.append((rel, bom))
        if not bom:
            report.err("LOC_BOM", f"{rel} lacks a UTF-8 BOM", file=rel, line=1)
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as e:
            report.err("LOC_ENCODING", f"{rel}: {e}", file=rel)
            continue
        lines = text.splitlines()
        first = next((ln.strip() for ln in lines if ln.strip()), "")
        if not first.startswith(expected):
            report.err("LOC_HEADER", f"{rel}: expected header {expected}", file=rel, line=1)
        for idx, line in enumerate(lines, 1):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if re.match(r"^l_(english|simp_chinese):\s*$", s):
                continue
            m = re.match(r"^([A-Za-z0-9_.\-]+):\d*\s*(.*)$", s)
            if not m:
                continue
            key, value = m.group(1), m.group(2)
            data.keys.setdefault(key, []).append((rel, idx))
            for vm in re.finditer(r"\[\?([A-Za-z_][A-Za-z0-9_]*)", value):
                data.var_refs.append((vm.group(1), rel, idx))
            for fm in re.finditer(r"\[([^\[\]]+)\]", value):
                tok = fm.group(1).strip()
                if tok.startswith("?"):
                    continue
                if tok.startswith("claude_apla_") or tok.startswith("GetClaudeApla"):
                    data.func_refs.append((tok, rel, idx))
    return data


# ----------------------------------------------------------------------------
# Registry
# ----------------------------------------------------------------------------
REQUIRED_SEMANTICS = [
    "successor_tag", "actor", "focus_tree", "start_effect", "takeover_flag",
    "influence_var", "influence_range", "ledger_flag", "budget_approved_flag",
    "human_review_enabled_flag", "northern_risk_assessed_flag",
    "military_oath_set_flag", "california_gate_flag", "hearing_threshold",
    "identity_event_threshold", "namespaces", "inlay_window", "gui_window",
]
REQUIRED_TOP = [
    "schema_version", "project", "semantics", "focus_list", "flags", "variables",
    "threshold_checks", "banned_focus_effects", "forbidden_content_tokens",
    "placeholder_gfx_patterns", "tag_loc_required",
]


def load_registry(path: Path, report: Report) -> Optional[dict]:
    if not path.is_file():
        report.err("REGISTRY_MISSING", f"interface registry not found: {path}")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as e:  # noqa: BLE001
        report.err("REGISTRY_INVALID", f"cannot parse {path}: {e}")
        return None
    if not isinstance(data, dict):
        report.err("REGISTRY_INVALID", "registry root must be a JSON object")
        return None
    for k in REQUIRED_TOP:
        if k not in data:
            report.err("REGISTRY_SCHEMA", f"missing top-level key '{k}'")
    sem = data.get("semantics")
    if not isinstance(sem, dict):
        report.err("REGISTRY_SCHEMA", "semantics must be an object")
        return data
    for k in REQUIRED_SEMANTICS:
        if k not in sem:
            report.err("REGISTRY_SCHEMA", f"semantics missing '{k}'")
    flags = data.get("flags") or {}
    for k, v in sem.items():
        if k.endswith("_flag") and isinstance(v, str) and v not in flags:
            report.err("REGISTRY_SCHEMA", f"semantic {k}={v} has no contract in flags")
    if isinstance(sem.get("influence_var"), str) and sem["influence_var"] not in (data.get("variables") or {}):
        report.err("REGISTRY_SCHEMA", "influence_var has no contract in variables")
    return data


# ----------------------------------------------------------------------------
# GFX index & own texture check
# ----------------------------------------------------------------------------
def gfx_names_from_dir(interface_dir: Path) -> set[str]:
    found: set[str] = set()
    if not interface_dir.is_dir():
        return found
    for p in interface_dir.rglob("*.gfx"):
        try:
            txt = p.read_text(encoding="utf-8-sig", errors="ignore")
        except Exception:  # noqa: BLE001
            continue
        found.update(re.findall(r'\bname\s*=\s*"(GFX_[A-Za-z0-9_]+)"', txt))
    return found


def build_gfx_index(project: Path, game: Optional[Path], tfr: Optional[Path]) -> set[str]:
    gfx: set[str] = set()
    for root in (project, game, tfr):
        if root is not None:
            gfx |= gfx_names_from_dir(root / "interface")
    # Base means the HOI4 install itself; no separate DLC, other-mod or legacy root is read.
    return gfx


def resolve_path(relpath: str, project: Path, roots: list[Optional[Path]]) -> Optional[Path]:
    rp = relpath.replace("\\", "/")
    for root in [project, *roots]:
        if root is None:
            continue
        try:
            candidate = root / rp
            if candidate.is_file():
                return candidate
        except OSError:
            pass
    return None


def resolve_asset(relpath: str, project: Path, roots: list[Optional[Path]]) -> bool:
    return resolve_path(relpath, project, roots) is not None


def descriptor_dependencies(path: Path) -> tuple[str, list[str]]:
    raw = path.read_text(encoding="utf-8-sig", errors="ignore")
    block = re.search(r"dependencies\s*=\s*\{([^}]*)\}", raw, re.S)
    deps = re.findall(r'"([^"]+)"', block.group(1)) if block else []
    return raw, deps


def check_tfr_only_descriptor(path: Path, label: str, report: "Report", *, required: bool = True) -> None:
    if not path.is_file():
        if required:
            report.err("DESCRIPTOR_TFR_ONLY", f"{label} descriptor is missing: {path}")
        return
    raw, deps = descriptor_dependencies(path)
    if deps != [MOD_DEPENDENCY] or re.search(r"LRD|3504418504|潜龙", raw):
        report.err("DESCRIPTOR_TFR_ONLY", f"{label} must depend only on '{MOD_DEPENDENCY}' (found {deps!r}; LRD/Qianlong is not allowed)", file=str(path))


def check_tfr_install(tfr: Optional[Path], report: "Report") -> tuple[str, str]:
    if tfr is None:
        report.err("TFR_ROOT_MISSING", "--tfr is required; TFR 1.0.9.1c is the only upstream total-conversion source")
        return "", ""
    desc = tfr / "descriptor.mod"
    if not desc.is_file():
        report.err("TFR_DESCRIPTOR_MISSING", f"TFR descriptor not found at {desc}")
        return "", ""
    raw = desc.read_text(encoding="utf-8-sig", errors="ignore")
    name = re.search(r'(?m)^\s*name\s*=\s*"([^"]+)"', raw)
    rid = re.search(r'(?m)^\s*remote_file_id\s*=\s*"([^"]+)"', raw)
    version = re.search(r'(?m)^\s*version\s*=\s*"([^"]+)"', raw)
    if not name or name.group(1) != TFR_DISPLAY_NAME or not rid or rid.group(1) != TFR_WORKSHOP_ID:
        report.err("TFR_DESCRIPTOR_MISMATCH", f"TFR root {tfr} is not '{TFR_DISPLAY_NAME}' workshop item {TFR_WORKSHOP_ID}: name={name.group(1) if name else None!r}, remote_file_id={rid.group(1) if rid else None!r}")
    return (version.group(1) if version else ""), raw


def rooted_file(root: Optional[Path], relpath: str) -> Optional[Path]:
    """Resolve a proof path inside exactly one explicit root (Base or TFR)."""
    if root is None:
        return None
    try:
        base = root.resolve()
        candidate = (root / relpath.replace("\\", "/")).resolve()
        candidate.relative_to(base)
        return candidate if candidate.is_file() else None
    except (OSError, ValueError):
        return None


# ----------------------------------------------------------------------------
# Main validation
# ----------------------------------------------------------------------------
def collect_text_definition_ids(directory: Optional[Path], pattern: str) -> set[str]:
    """Collect real ids from an upstream (TFR) definition directory; never a hand allowlist."""
    ids: set[str] = set()
    if directory is None or not directory.is_dir():
        return ids
    rx = re.compile(pattern)
    for p in directory.rglob("*.txt"):
        try:
            text = p.read_text(encoding="utf-8-sig", errors="ignore")
        except OSError:
            continue
        for m in rx.finditer(text):
            ids.add(m.group(1).strip('"'))
    return ids


def debug_eval_trigger(items: list[Item], ctx: dict, triggers: dict[str, Item], stack: tuple[str, ...] = ()) -> Optional[bool]:
    """Evaluate only the trigger subset used by the debug opening gates.
    Returns None for anything unrecognised; callers must treat None as unproven."""
    for it in items:
        key = it.key
        if key in ("OR", "AND"):
            if not is_block(it.value):
                return None
            values = [debug_eval_trigger([ch], ctx, triggers, stack) for ch in it.value]
            if any(v is None for v in values):
                return None
            if key == "OR" and any(values):
                continue
            if key == "AND" and all(values):
                continue
            return False
        if key == "NOT":
            if not is_block(it.value):
                return None
            nested = debug_eval_trigger(it.value, ctx, triggers, stack)
            if nested is None:
                return None
            if nested:
                return False
            continue
        if key in triggers:
            if key in stack:
                return None
            nested = debug_eval_trigger(triggers[key].value, ctx, triggers, stack + (key,))
            if nested is None:
                return None
            if not nested:
                return False
            continue
        if key == "is_ai" and it.op == "=":
            expected = it.value
            actual = "yes" if ctx["is_ai"] else "no"
            if actual != expected:
                return False
            continue
        if key in ("tag", "original_tag") and it.op == "=":
            if ctx.get(key) != it.value:
                return False
            continue
        if key == "country_exists" and it.op == "=":
            if not ctx["countries"].get(it.value, False):
                return False
            continue
        if key == "has_country_flag" and it.op == "=":
            if it.value not in ctx["country_flags"]:
                return False
            continue
        if key == "has_global_flag" and it.op == "=":
            if it.value not in ctx["global_flags"]:
                return False
            continue
        return None
    return True


def debug_block_item(body: list[Item], key: str) -> Optional[Item]:
    for it in body:
        if it.key == key:
            return it
    return None


def debug_is_yes(items: list[Item], key: str) -> bool:
    it = debug_block_item(items, key)
    return bool(it is not None and it.op == "=" and it.value == "yes")


def validate_debug_contract(files: list[ScriptFile], registry: dict, tfr: Optional[Path],
                            decision_categories: dict[str, list[tuple[ScriptFile, Item]]],
                            decision_defs: dict[str, list[tuple[ScriptFile, Item]]],
                            event_defs: dict[str, list[tuple[ScriptFile, Item]]],
                            scripted_func_defs: dict[str, list[tuple[ScriptFile, Item]]],
                            project_tags: set[str], report: "Report") -> None:
    contract = registry.get("debug_contract")
    if not isinstance(contract, dict):
        return
    ns = contract.get("namespace", "claude_apla_debug")
    pending_flag = contract.get("pending_flag", "claude_apla_debug_pending_flag")
    opening_decisions = contract.get("opening_decisions", [])
    all_decisions = contract.get("decisions", opening_decisions)
    debug_files = [sf for sf in files if ns in sf.rel or ("claude_apla_debug" in sf.text and sf.kind in ("events", "decisions", "decision_categories", "scripted_effects", "scripted_triggers"))]
    if not debug_files:
        report.err("DEBUG_MODULE_MISSING", f"registry debug_contract exists but no {ns} debug files were found")
        return
    # Triggers: project definitions plus real upstream ones (for validating that references resolve).
    triggers: dict[str, Item] = {}
    for sf in files:
        if sf.kind == "scripted_triggers":
            for it in sf.items:
                if it.key and is_block(it.value):
                    triggers[it.key] = it
    tfr_triggers = collect_text_definition_ids(tfr / "common" / "scripted_triggers" if tfr else None, r"(?m)^\s*([A-Za-z0-9_]+)\s*=\s*\{")
    tfr_effects = collect_text_definition_ids(tfr / "common" / "scripted_effects" if tfr else None, r"(?m)^\s*([A-Za-z0-9_]+)\s*=\s*\{")
    tfr_tags = collect_text_definition_ids(tfr / "common" / "country_tags" if tfr else None, r"(?m)^\s*([A-Z0-9]{3})\s*=")
    all_tags = set(project_tags) | tfr_tags

    opening = {
        "tag": "USA", "original_tag": "USA", "is_ai": False,
        "countries": {"USA": True, "APA": False, "CLD": False},
        "country_flags": set(), "global_flags": set(),
    }
    ai_ctx = {**opening, "is_ai": True}

    category_name = contract.get("category", "claude_apla_debug_category")
    cat_defs = decision_categories.get(category_name, [])
    if len(cat_defs) != 1:
        report.err("DEBUG_CATEGORY", f"registry debug_contract requires exactly one decision category {category_name}")
    else:
        _, cat = cat_defs[0]
        for gate in ("allowed", "visible"):
            block = debug_block_item(cat.value, gate)
            if block is None or not is_block(block.value):
                report.err("DEBUG_OPENING_GATE", f"debug category is missing {gate}; opening visibility is not proved", item=cat)
                continue
            human_result = debug_eval_trigger(block.value, opening, triggers)
            if human_result is not True:
                report.err("DEBUG_OPENING_GATE", f"debug category {gate} does not evaluate true for a human USA opening (result={human_result}); unknown triggers are not assumed true", item=block)
        visible = debug_block_item(cat.value, "visible")
        if visible is not None and is_block(visible.value):
            ai_result = debug_eval_trigger(visible.value, ai_ctx, triggers)
            if ai_result is not False:
                report.err("DEBUG_AI_GATE", f"debug category must be hidden from AI (visible result={ai_result})", item=visible)
    tfr_event_ids = collect_text_definition_ids(tfr / "events" if tfr else None, r'(?m)^\s*id\s*=\s*"?([A-Za-z0-9_.]+)"?')
    for did in all_decisions:
        defs = decision_defs.get(did, [])
        if len(defs) != 1:
            report.err("DEBUG_DECISION", f"debug opening decision '{did}' must be defined exactly once (found {len(defs)})")
            continue
        sf, dec = defs[0]
        body = dec.value
        cost = debug_block_item(body, "cost")
        if cost is None or cost.value != "0":
            report.err("DEBUG_COST", f"debug decision '{did}' must have cost = 0", item=dec)
        ai = debug_block_item(body, "ai_will_do")
        if ai is None or not is_block(ai.value) or debug_block_item(ai.value, "base") is None or debug_block_item(ai.value, "base").value not in ("0", 0):
            report.err("DEBUG_AI_WEIGHT", f"debug decision '{did}' must have ai_will_do = {{ base = 0 }}", item=dec)
        gates_ok = True
        is_opening = did in opening_decisions
        for gate, want in (("allowed", True), ("visible", True), ("available", True)):
            block = debug_block_item(body, gate)
            if block is None or not is_block(block.value):
                report.err("DEBUG_OPENING_GATE", f"debug decision '{did}' is missing {gate}", item=dec)
                gates_ok = False
                continue
            result = debug_eval_trigger(block.value, opening, triggers)
            if is_opening and result is not want:
                report.err("DEBUG_OPENING_GATE", f"debug decision '{did}' {gate} must evaluate true for a human USA opening; got {result}", item=block)
                gates_ok = False
            if not is_opening and result is None:
                report.err("DEBUG_OPENING_GATE", f"debug decision '{did}' {gate} contains a trigger the opening contract cannot evaluate; unknown triggers are not assumed true", item=block)
            if gate in ("visible", "available"):
                ai_result = debug_eval_trigger(block.value, ai_ctx, triggers)
                if ai_result is not False:
                    report.err("DEBUG_AI_GATE", f"debug decision '{did}' {gate} must be false for AI; got {ai_result}", item=block)
        # pending guard: with the pending flag present, available must become false.
        avail = debug_block_item(body, "available")
        if avail is not None and is_block(avail.value):
            pending_ctx = {**opening, "country_flags": {pending_flag}}
            if debug_eval_trigger(avail.value, pending_ctx, triggers) is not False:
                report.err("DEBUG_REENTRY", f"debug decision '{did}' is still available while {pending_flag} is set", item=avail)
        ce = debug_block_item(body, "complete_effect")
        if ce is None or not is_block(ce.value):
            report.err("DEBUG_PRE_CONFIRM_EFFECT", f"debug decision '{did}' has no complete_effect block", item=dec)
            continue
        confirm_ids = []
        for eff in ce.value:
            if eff.key in ("custom_effect_tooltip",):
                continue
            if eff.key == "set_country_flag" and eff.value == pending_flag:
                continue
            if eff.key in ("country_event", "news_event") and is_block(eff.value):
                ev = first_scalar(eff.value, "id")
                if ev:
                    confirm_ids.append(ev)
                else:
                    report.err("DEBUG_PRE_CONFIRM_EFFECT", f"debug decision '{did}' has an event call without id", item=eff)
                continue
            report.err("DEBUG_PRE_CONFIRM_EFFECT", f"debug decision '{did}' changes the world before confirmation via key '{eff.key}'", item=eff)
        if not confirm_ids:
            report.err("DEBUG_CONFIRM_EVENT_MISSING", f"debug decision '{did}' does not open a confirmation event")
        # Confirmation event must be project-owned, triggered-only, no immediate, and have a real cancel.
        for ev in confirm_ids:
            defs_ev = event_defs.get(ev, [])
            if len(defs_ev) != 1:
                report.err("DEBUG_CONFIRM_EVENT_MISSING", f"confirmation event '{ev}' is not defined exactly once in the project")
                continue
            esf, evit = defs_ev[0]
            ebody = evit.value
            if not debug_is_yes(ebody, "is_triggered_only"):
                report.err("DEBUG_CONFIRM_TRIGGER", f"confirmation event '{ev}' must be is_triggered_only = yes", item=evit)
            if debug_block_item(ebody, "immediate") is not None:
                report.err("DEBUG_PRE_CONFIRM_EFFECT", f"confirmation event '{ev}' has an immediate effect before the player confirms", item=evit)
            opts = [ch for ch in ebody if ch.key == "option" and is_block(ch.value)]
            if len(opts) != 2:
                report.err("DEBUG_CONFIRM_OPTIONS", f"confirmation event '{ev}' must have exactly a confirm and a cancel option (found {len(opts)})", item=evit)
                continue
            confirm_opt = [o for o in opts if debug_block_item(o.value, "trigger") is not None]
            cancel_opt = [o for o in opts if debug_block_item(o.value, "trigger") is None]
            if len(confirm_opt) != 1 or len(cancel_opt) != 1:
                report.err("DEBUG_CONFIRM_OPTIONS", f"confirmation event '{ev}' needs one guarded confirm option and one unguarded cancel option", item=evit)
                continue
            cb = confirm_opt[0].value
            xb = cancel_opt[0].value
            # Confirm must guard itself and clear pending before the actual effect.
            ctrigger = debug_block_item(cb, "trigger")
            if is_opening and ctrigger is not None and is_block(ctrigger.value):
                ctr = debug_eval_trigger(ctrigger.value, opening, triggers)
                if ctr is not True:
                    report.err("DEBUG_CONFIRM_GUARD", f"confirmation event '{ev}' confirm guard does not evaluate true in the opening fixture context; got {ctr}", item=ctrigger)
            che = debug_block_item(cb, "hidden_effect")
            if che is None or not is_block(che.value) or not che.value:
                report.err("DEBUG_CONFIRM_GUARD", f"confirmation event '{ev}' has no hidden_effect", item=confirm_opt[0])
            else:
                first = che.value[0]
                if not (first.key == "clr_country_flag" and first.value == pending_flag):
                    report.err("DEBUG_REENTRY", f"confirmation event '{ev}' must first clear {pending_flag} before running its effect", item=first)
                for eit in che.value[1:]:
                    allowed_effect_key = eit.key.startswith("claude_apla_debug_") and eit.key.endswith("_effect") and eit.value == "yes"
                    allowed_north_flag = eit.key == "set_country_flag" and eit.value in (
                        "claude_apla_northern_risk_assessed_flag", "claude_apla_military_oath_set_flag")
                    if not (allowed_effect_key or allowed_north_flag):
                        report.err("DEBUG_CONFIRM_EFFECT", f"confirmation event '{ev}' runs an unexpected effect '{eit.key}' after confirm", item=eit)
            xhe = debug_block_item(xb, "hidden_effect")
            if xhe is None or not is_block(xhe.value) or len(xhe.value) != 1 or not (xhe.value[0].key == "clr_country_flag" and xhe.value[0].value == pending_flag):
                report.err("DEBUG_CANCEL_EFFECT", f"confirmation event '{ev}' cancel must only clear {pending_flag}", item=cancel_opt[0])

    # Forbidden direct world/progression effects in every debug-owned script.
    forbidden_calls = {"complete_national_focus", "claude_apla_start_core_circle_effect", "annex_country", "declare_war_on", "set_capital"}
    forbidden_country_flags = {
        "claude_apla_takeover_complete_flag", "claude_apla_takeover_started_flag",
        "claude_apla_north_started_flag", "claude_apla_north_pending_flag", "claude_apla_north_completed_flag",
    }
    allowed_global_writes = {
        "play_APA_global", "claude_apla_intro_fired_global", "claude_apla_event3_fired_global",
    }
    allowed_global_writes.update(flag for flag in contract["allowed_confirmed_global_writes"]
                                 if flag in {"play_PTF_global", "play_ATW_global", "play_NSM_global"})
    for sf in debug_files:
        for it, _parents, _siblings in walk(sf.items):
            if it.key in forbidden_calls:
                report.err("DEBUG_FORBIDDEN_EFFECT", f"debug module directly calls forbidden '{it.key}'", item=it)
            if it.key == "set_country_flag" and it.value in forbidden_country_flags:
                report.err("DEBUG_FORBIDDEN_EFFECT", f"debug module directly sets progression flag '{it.value}'", item=it)
            if it.key == "set_global_flag" and isinstance(it.value, str):
                if it.value not in allowed_global_writes and not it.value.startswith(ns + "_"):
                    report.err("DEBUG_GLOBAL_WRITE", f"debug module writes an unapproved global flag '{it.value}'", item=it)
            # world-changing calls to other countries' debug chains are event-driven; no direct USA_* setters.
            if it.key in ("set_global_flag",) and it.value in ("USA_american_civil_war_global", "USA_american_civil_war_over_global"):
                report.err("DEBUG_GLOBAL_WRITE", f"debug module must not directly set TFR world flag '{it.value}'", item=it)

    # Debug-only containment: no normal script may contain the debug namespace.
    for sf in files:
        if "claude_apla_debug" in sf.text and "claude_apla_debug" not in Path(sf.rel).name:
            report.err("DEBUG_CONTAINMENT", f"normal script '{sf.rel}' references the debug namespace; debug must stay isolated")

    # The debug-only on_daily_APA callback must be inert without a confirmed pending flag.
    continuation_globals = contract.get("continuation_global_flags", [])
    debug_text = "\n".join(sf.text for sf in debug_files)
    debug_on_actions = [sf for sf in debug_files if "on_actions" in sf.rel.replace("\\", "/").split("/") and "claude_apla_debug" in sf.rel]
    if continuation_globals:
        if not debug_on_actions:
            report.err("DEBUG_ON_ACTION", "debug continuation flags exist but no debug-only on_actions file was found")
        no_pending = {
            "tag": "APA", "original_tag": "APA", "is_ai": False,
            "countries": {"USA": True, "APA": True, "CLD": False, "USC": True},
            "country_flags": set(), "global_flags": set(),
        }
        for sf in debug_on_actions:
            raw = sf.text
            if "on_daily_APA" not in raw:
                report.err("DEBUG_ON_ACTION", f"debug on_actions '{sf.rel}' has no on_daily_APA callback")
            for g in continuation_globals:
                if g not in raw:
                    report.err("DEBUG_ON_ACTION", f"debug on_actions '{sf.rel}' does not guard on continuation flag '{g}'")
                if f"set_global_flag = {g}" not in debug_text:
                    report.err("DEBUG_ON_ACTION", f"debug continuation flag '{g}' is not produced by a confirmed debug script")
            for it, parents, _siblings in walk(sf.items):
                if it.key == "country_event" and is_block(it.value):
                    ev = first_scalar(it.value, "id")
                    if ev and ev.startswith(ns):
                        guarded = False
                        # A debug event may only fire under an ancestor if-guard that names a continuation flag.
                        for p in parents:
                            if p.key == "if" and is_block(p.value):
                                lim = debug_block_item(p.value, "limit")
                                if lim is not None and is_block(lim.value):
                                    tokens = {x.value for x, _pp, _ss in walk(lim.value) if isinstance(x.value, str)}
                                    if any(g in tokens for g in continuation_globals):
                                        guarded = True
                        if not guarded:
                            report.err("DEBUG_ON_ACTION", f"debug on_actions '{sf.rel}' can fire '{ev}' without a continuation-flag guard", item=it)
            for it, _parents, _siblings in walk(sf.items):
                if it.key == "if" and is_block(it.value):
                    lim = debug_block_item(it.value, "limit")
                    if lim is not None and is_block(lim.value):
                        tokens = {x.value for x, _pp, _ss in walk(lim.value) if isinstance(x.value, str)}
                        if any(g in tokens for g in continuation_globals):
                            result = debug_eval_trigger(lim.value, no_pending, triggers)
                            if result is not False:
                                report.err("DEBUG_ON_ACTION", f"debug on_actions guard evaluates true without a pending flag (result={result}); no-DEBUG must not change the world", item=lim)

    # External TFR references must resolve in real upstream files; never an empty allowlist.
    tfr_effects_text = ""
    if tfr is not None:
        for base_dir in (tfr / "events", tfr / "common" / "scripted_effects"):
            if base_dir.is_dir():
                for fp in base_dir.rglob("*.txt"):
                    try:
                        tfr_effects_text += fp.read_text(encoding="utf-8-sig", errors="ignore") + "\n"
                    except OSError:
                        pass
    if "play_APA_global" not in tfr_effects_text:
        report.err("DEBUG_TFR_SOURCE", "play_APA_global does not resolve in real TFR events/scripted effects")
    debug_text = "\n".join(sf.text for sf in debug_files)
    for ev in sorted(set(re.findall(r"\b(?:country_event|news_event)\s*=\s*\{\s*id\s*=\s*([A-Za-z0-9_.]+)", debug_text))):
        if ev not in event_defs and ev not in tfr_event_ids:
            report.err("DEBUG_TFR_EVENT", f"debug external event '{ev}' does not resolve to a real TFR event definition")
    for tag in sorted(set(re.findall(r'\b(?:tag|original_tag|country_exists)\s*=\s*([A-Z][A-Z0-9]{2})\b', debug_text))):
        if tag not in all_tags:
            report.err("DEBUG_TFR_TAG", f"debug external tag '{tag}' does not resolve in real TFR/project country_tags")
    for trigger in contract.get("external_scripted_triggers", []):
        if trigger not in tfr_triggers:
            report.err("DEBUG_TFR_TRIGGER", f"debug external trigger '{trigger}' does not resolve in real TFR scripted_triggers")
    for sid in contract.get("states", []):
        # state definitions are in files named after the state; verify real TFR ownership/history below.
        if tfr is None or not any((tfr / "history" / "states").glob(f"{sid}-*.txt")):
            report.err("DEBUG_TFR_STATE", f"debug state {sid} is not evidenced by real TFR history/states")
    for it_trigger in contract.get("external_scripted_triggers", []):
        if it_trigger not in debug_text:
            report.err("DEBUG_TFR_REF_UNUSED", f"registered debug external trigger '{it_trigger}' is not actually referenced")


def validate(project: Path, registry_path: Path, game: Optional[Path], tfr: Optional[Path],
             require_complete: bool) -> tuple[Report, dict]:
    report = Report()
    registry = load_registry(registry_path, report)
    meta: dict[str, Any] = {}
    if registry is None:
        return report, meta
    sem = registry.get("semantics", {})
    tag = sem.get("successor_tag")
    actor = sem.get("actor")
    focus_tree_id = sem.get("focus_tree")
    start_effect = sem.get("start_effect")
    inlay_id = sem.get("inlay_window")
    gui_window_name = sem.get("gui_window")
    influence_var = sem.get("influence_var")
    influence_range = sem.get("influence_range", [0, 100])

    tfr_version, tfr_descriptor = check_tfr_install(tfr, report)
    meta["tfr_name"] = TFR_DISPLAY_NAME if tfr_descriptor else None
    meta["tfr_workshop_id"] = TFR_WORKSHOP_ID if tfr_descriptor else None
    meta["tfr_version"] = tfr_version or None
    check_tfr_only_descriptor(project / "descriptor.mod", "project", report)
    check_tfr_only_descriptor(project.parent / (project.name + ".mod"), "top-level mod", report, required=False)

    files = load_script_files(project, report)
    sf_by_rel = {sf.rel: sf for sf in files}
    loc_en = load_loc_language(project, "english", report)
    loc_zh = load_loc_language(project, "simp_chinese", report)

    # ---------------- GFX index ----------------
    gfx_index = build_gfx_index(project, game, tfr)
    if not gfx_index:
        report.err("GFX_INDEX_EMPTY", "no GFX definitions found (check --game/--tfr); GFX existence cannot be checked")
    meta["gfx_definitions"] = len(gfx_index)

    # ---------------- focus trees / focuses ----------------
    focus_trees: list[tuple[ScriptFile, Item, Optional[str]]] = []
    focus_defs: dict[str, tuple[ScriptFile, Item]] = {}
    for sf in files:
        if sf.kind != "national_focus":
            continue
        for it in sf.items:
            if it.key == "focus_tree" and is_block(it.value):
                tid = first_scalar(it.value, "id")
                focus_trees.append((sf, it, tid))
                for ch in it.value:
                    if ch.key == "focus" and is_block(ch.value):
                        fid = first_scalar(ch.value, "id")
                        if not fid:
                            report.err("FOCUS_NO_ID", "focus block without id", item=ch)
                            continue
                        if fid in focus_defs:
                            prev = focus_defs[fid][1]
                            report.err("FOCUS_DUP", f"duplicate focus id '{fid}' (first at {prev.source}:{prev.line})", item=ch)
                        else:
                            focus_defs[fid] = (sf, ch)
    if len(focus_trees) == 0:
        report.pend("FOCUS_TREE_MISSING", f"focus_tree '{focus_tree_id}' is missing")
    elif len(focus_trees) > 1:
        for sf, it, tid in focus_trees:
            report.err("FOCUS_TREE_DUPLICATE", f"expected exactly one focus_tree, found id '{tid}'", item=it)
    else:
        sf, it, tid = focus_trees[0]
        if tid != focus_tree_id:
            report.err("FOCUS_TREE_ID_MISMATCH", f"focus_tree id is '{tid}', registry expects '{focus_tree_id}'", item=it)

    def focus_is_backend(block: list[Item]) -> bool:
        for it, _p, _s in walk(block):
            if it.key == "available" and is_block(it.value):
                for sub, _sp, _ss in walk(it.value):
                    if sub.key == "always" and isinstance(sub.value, str) and sub.value.lower() == "no":
                        return True
        return False

    focus_list = registry.get("focus_list", {})
    player_ids = set(focus_list.get("player", []))
    background_ids = set(focus_list.get("background", []))
    backend_by_actual: dict[str, bool] = {}
    for fid, (sf, block_item) in focus_defs.items():
        backend = focus_is_backend(block_item.value)
        backend_by_actual[fid] = backend
        if fid in background_ids and not backend:
            report.err("BACKEND_FOCUS_CLICKABLE",
                       f"registered Claude focus '{fid}' is missing available {{ ... always = no ... }} and can be clicked by the player",
                       item=block_item)
        if fid in player_ids and backend:
            report.err("PLAYER_FOCUS_DISABLED", f"registered player focus '{fid}' is permanently unavailable (always = no)", item=block_item)
        if fid not in background_ids and fid not in player_ids:
            report.warn("FOCUS_UNLISTED", f"focus '{fid}' is not listed in the registry focus_list", item=block_item)
    for fid in sorted(player_ids | background_ids):
        if fid not in focus_defs:
            report.pend("FOCUS_LIST_MISSING", f"registered focus '{fid}' is not defined in the project")

    # prerequisites + cycles
    graph: dict[str, set[str]] = {fid: set() for fid in focus_defs}
    for fid, (sf, block_item) in focus_defs.items():
        for it, parents, _siblings in walk(block_item.value):
            if it.key == "prerequisite" and is_block(it.value):
                for sub in it.value:
                    if sub.key == "focus" and isinstance(sub.value, str):
                        target = sub.value
                        if target not in focus_defs:
                            report.err("FOCUS_PREREQ_MISSING", f"focus '{fid}' requires unknown focus '{target}'", item=sub)
                        else:
                            graph[fid].add(target)
    color: dict[str, int] = {}
    reported_cycles: set[tuple[str, ...]] = set()
    for start_node in sorted(graph):
        if color.get(start_node, 0) != 0:
            continue
        stack: list[tuple[str, Iterator[str]]] = [(start_node, iter(sorted(graph.get(start_node, set()))))]
        color[start_node] = 1
        path = [start_node]
        while stack:
            node, itr = stack[-1]
            try:
                nxt = next(itr)
            except StopIteration:
                color[node] = 2
                stack.pop()
                path.pop()
                continue
            state = color.get(nxt, 0)
            if state == 1:
                idx = path.index(nxt)
                cyc = path[idx:] + [nxt]
                key = tuple(cyc)
                if key not in reported_cycles:
                    reported_cycles.add(key)
                    node_item = focus_defs[nxt][1]
                    report.err("FOCUS_CYCLE", "focus prerequisite cycle: " + " -> ".join(cyc), item=node_item)
            elif state == 0:
                color[nxt] = 1
                path.append(nxt)
                stack.append((nxt, iter(sorted(graph.get(nxt, set())))))

    # ---------------- inlay windows / GUI ----------------
    inlay_defs: dict[str, tuple[ScriptFile, Item]] = {}
    for sf in files:
        if sf.kind != "focus_inlay_windows":
            continue
        for it in sf.items:
            if it.key and is_block(it.value):
                if it.key in inlay_defs:
                    prev = inlay_defs[it.key][1]
                    report.err("INLAY_DUP", f"duplicate inlay window definition '{it.key}' (first at {prev.source}:{prev.line})", item=it)
                else:
                    inlay_defs[it.key] = (sf, it)
    gui_windows: dict[str, tuple[ScriptFile, Item, set[str]]] = {}
    gui_functions: list[tuple[str, ScriptFile, Item]] = []
    gui_loc_refs: list[tuple[str, ScriptFile, Item]] = []
    for sf in files:
        if sf.kind != "gui":
            continue
        for it, _parents, _siblings in walk(sf.items):
            if it.key == "containerWindowType" and is_block(it.value):
                name = first_scalar(it.value, "name")
                if not name:
                    report.err("GUI_NO_NAME", "containerWindowType without name", item=it)
                    continue
                if name in gui_windows:
                    prev = gui_windows[name][1]
                    report.err("GUI_DUP_WINDOW", f"duplicate GUI window name '{name}' (first at {prev.source}:{prev.line})", item=it)
                    continue
                child_names: set[str] = set()
                for ch in it.value:
                    if is_block(ch.value):
                        cn = first_scalar(ch.value, "name")
                        if cn:
                            child_names.add(cn)
                gui_windows[name] = (sf, it, child_names)
            if it.key == "context_aware_text" and isinstance(it.value, str):
                v = it.value.strip()
                m = re.match(r"^\[(.+)\]$", v)
                if m:
                    gui_functions.append((m.group(1), sf, it))
                elif v.startswith("claude_apla"):
                    gui_loc_refs.append((v, sf, it))
            if it.key in ("text", "tooltip", "pdx_tooltip") and isinstance(it.value, str):
                v = it.value.strip()
                if v.startswith("claude_apla"):
                    gui_loc_refs.append((v, sf, it))

    # focus_tree inlay references
    for sf, tree_item, _tid in focus_trees:
        for it, _parents, _siblings in walk(tree_item.value):
            if it.key == "inlay_window" and is_block(it.value):
                ref = first_scalar(it.value, "id")
                if not ref:
                    report.err("INLAY_REF_NO_ID", "inlay_window entry without id", item=it)
                elif ref not in inlay_defs:
                    if ref == inlay_id:
                        report.pend("INLAY_MISSING", f"registered inlay window '{ref}' is not defined")
                    else:
                        report.err("INLAY_REF_UNDEFINED", f"focus tree references undefined inlay window '{ref}'", item=it)
    if inlay_id and inlay_id not in inlay_defs:
        report.pend("INLAY_MISSING", f"registered inlay window '{inlay_id}' is not defined")
    if gui_window_name and gui_window_name not in gui_windows:
        report.pend("GUI_WINDOW_MISSING", f"registered GUI window '{gui_window_name}' is not defined")
    for iid, (sf, idef) in inlay_defs.items():
        window_name = first_scalar(idef.value, "window_name")
        if not window_name:
            report.err("INLAY_NO_WINDOW", f"inlay window '{iid}' has no window_name", item=idef)
            continue
        if window_name not in gui_windows:
            if window_name == gui_window_name:
                report.pend("GUI_WINDOW_MISSING", f"inlay window '{iid}' refers to '{window_name}' but that GUI window is not defined", item=idef)
            else:
                report.err("INLAY_WINDOW_UNDEFINED", f"inlay window '{iid}' refers to undefined GUI window '{window_name}'", item=idef)
            continue
        direct = gui_windows[window_name][2]
        for subkey in ("scripted_images", "scripted_buttons", "scripted_progressbars"):
            blk = find_item(idef.value, subkey)
            if blk and is_block(blk.value):
                for sub in blk.value:
                    if sub.key and sub.key not in direct:
                        report.err("INLAY_COMPONENT_MISMATCH",
                                   f"inlay '{iid}' {subkey} key '{sub.key}' is not a direct child of GUI window '{window_name}'",
                                   item=sub)

    # ---------------- scripted localisation ----------------
    defined_texts: dict[str, list[tuple[ScriptFile, Item]]] = {}
    for sf in files:
        if sf.kind != "scripted_localisation":
            continue
        for it in sf.items:
            if it.key == "defined_text" and is_block(it.value):
                name = first_scalar(it.value, "name")
                if not name:
                    report.err("SLOC_NO_NAME", "defined_text without name", item=it)
                    continue
                if name in defined_texts:
                    prev = defined_texts[name][0][1]
                    report.err("SLOC_DUP", f"duplicate defined_text name '{name}' (first at {prev.source}:{prev.line})", item=it)
                else:
                    defined_texts[name] = [(sf, it)]
    for func, sf, it in gui_functions:
        if func not in defined_texts:
            report.err("GUI_FUNC_UNDEFINED", f"context_aware_text [{func}] has no defined_text definition", item=it)

    # ---------------- scripted functions & definitions ----------------
    scripted_func_defs: dict[str, list[tuple[ScriptFile, Item]]] = {}
    effect_defs: dict[str, list[tuple[ScriptFile, Item]]] = {}
    gui_declarations: set[int] = set()
    for sf in files:
        if sf.kind not in ("scripted_effects", "scripted_triggers", "scripted_guis"):
            continue
        if sf.kind == "scripted_guis":
            for wrapper in sf.items:
                if wrapper.key != "scripted_gui" or not is_block(wrapper.value):
                    continue
                for gui in wrapper.value:
                    if not gui.key or not is_block(gui.value):
                        continue
                    gui_declarations.add(id(gui))
                    scripted_func_defs.setdefault(gui.key, []).append((sf, gui))
                    window = first_scalar(gui.value, "window_name")
                    if window not in gui_windows:
                        report.err("SCRIPT_GUI_WINDOW", f"Unknown GUI window {window!r}", item=gui)
                        continue
                    children = gui_windows[window][2]
                    for group in gui.value:
                        if group.key not in ("triggers", "effects") or not is_block(group.value):
                            continue
                        for handler in group.value:
                            if not handler.key or not is_block(handler.value):
                                continue
                            suffixes = ("_visible", "_click_enabled") if group.key == "triggers" else ("_click", "_right_click")
                            if not any(handler.key == child + suffix for child in children for suffix in suffixes):
                                report.err("SCRIPT_GUI_BINDING", f"No matching component in {window} for {handler.key}", item=handler)
                            gui_declarations.add(id(handler))
            continue
        for it in sf.items:
            if it.key and is_block(it.value) and not it.key.startswith("@"):
                scripted_func_defs.setdefault(it.key, []).append((sf, it))
                if sf.kind == "scripted_effects":
                    effect_defs.setdefault(it.key, []).append((sf, it))
    for name, defs in scripted_func_defs.items():
        if len(defs) > 1:
            for sf, it in defs[1:]:
                prev = defs[0][1]
                report.err("FUNC_DUP", f"duplicate scripted function '{name}' (first at {prev.source}:{prev.line})", item=it)

    # decisions / categories / ideas
    decision_categories: dict[str, list[tuple[ScriptFile, Item]]] = {}
    decision_defs: dict[str, list[tuple[ScriptFile, Item]]] = {}
    idea_defs: dict[str, list[tuple[ScriptFile, Item]]] = {}
    for sf in files:
        if sf.kind == "decision_categories":
            for it in sf.items:
                if it.key and is_block(it.value):
                    decision_categories.setdefault(it.key, []).append((sf, it))
        elif sf.kind == "decisions":
            for it in sf.items:
                if it.key and is_block(it.value):
                    for ch in it.value:
                        if ch.key and is_block(ch.value):
                            decision_defs.setdefault(ch.key, []).append((sf, ch))
        elif sf.kind == "ideas":
            for it in sf.items:
                if it.key == "ideas" and is_block(it.value):
                    for cat in it.value:
                        if is_block(cat.value):
                            for idea in cat.value:
                                if idea.key and is_block(idea.value):
                                    idea_defs.setdefault(idea.key, []).append((sf, idea))
    for name, defs in decision_defs.items():
        if len(defs) > 1:
            for sf, it in defs[1:]:
                report.err("DECISION_DUP", f"duplicate decision id '{name}'", item=it)
    for name, defs in idea_defs.items():
        if len(defs) > 1:
            for sf, it in defs[1:]:
                report.err("IDEA_DUP", f"duplicate idea id '{name}'", item=it)
    for sf in files:
        if sf.kind == "decisions":
            for it in sf.items:
                if it.key and is_block(it.value) and it.key not in decision_categories:
                    report.err("DECISION_CATEGORY_UNDEFINED", f"decision category '{it.key}' is not defined in common/decisions/categories", item=it)

    # function calls / unknown claude_apla_* item keys
    calls: dict[str, list[tuple[ScriptFile, Item]]] = {}
    top_skip_kinds = {"scripted_effects", "scripted_triggers", "scripted_guis", "scripted_localisation",
                      "decisions", "decision_categories", "focus_inlay_windows", "country_tags",
                      "scripted_variables", "dynamic_modifiers"}
    for sf in files:
        if sf.kind in ("gui", "gfx", "characters"):
            continue
        candidates: list[Item] = []
        if sf.kind == "ideas":
            def rec_idea(items: list[Item]):
                for it in items:
                    if it.key in idea_defs:
                        # skip the idea definition key but still inspect its body
                        if is_block(it.value):
                            yield from rec_idea(it.value)
                        continue
                    if it.key is not None:
                        yield it
                    if is_block(it.value):
                        yield from rec_idea(it.value)
            candidates = list(rec_idea(sf.items))
        elif sf.kind == "decisions":
            def rec_dec(items: list[Item], depth: int = 0):
                for it in items:
                    if it.key in decision_defs:
                        # skip the decision definition key, inspect its body
                        if is_block(it.value):
                            yield from rec_dec(it.value, depth + 1)
                        continue
                    if depth == 0:
                        # top-level category key: inspect the category body
                        if is_block(it.value):
                            yield from rec_dec(it.value, depth + 1)
                        continue
                    if it.key is not None:
                        yield it
                    if is_block(it.value):
                        yield from rec_dec(it.value, depth + 1)
            candidates = list(rec_dec(sf.items))
        elif sf.kind in top_skip_kinds:
            def rec_top(items: list[Item], depth: int = 0):
                for it in items:
                    if depth > 0 and it.key is not None:
                        yield it
                    if is_block(it.value):
                        yield from rec_top(it.value, depth + 1)
            candidates = list(rec_top(sf.items))
        else:
            def rec_all(items: list[Item]):
                for it in items:
                    if it.key is not None:
                        yield it
                    if is_block(it.value):
                        yield from rec_all(it.value)
            candidates = list(rec_all(sf.items))
        if sf.rel.startswith("common/unit_leader/"):
            for group in sf.items:
                if group.key == "leader_traits" and is_block(group.value):
                    for trait in group.value:
                        if trait.key and is_block(trait.value):
                            candidates = [c for c in candidates if c is not trait]
        for it in candidates:
            if id(it) in gui_declarations:
                continue
            k = it.key
            if k is None:
                continue
            if k in scripted_func_defs:
                calls.setdefault(k, []).append((sf, it))
            elif k.startswith("claude_apla_"):
                if k == start_effect:
                    continue  # a missing start effect is reported as pending by the registry contract
                close = difflib.get_close_matches(k, list(scripted_func_defs.keys()), n=2, cutoff=0.75)
                hint = f" (did you mean {', '.join(close)}?)" if close else ""
                report.err("CALL_UNKNOWN", f"unknown claude_apla_* item key '{k}': not a defined scripted effect/trigger/gui{hint}", item=it)
    # scripted effect calls also include calls made from another scripted effect body; collected above.

    # ---------------- events / namespaces ----------------
    event_defs: dict[str, list[tuple[ScriptFile, Item]]] = {}
    event_calls: list[tuple[str, ScriptFile, Item]] = []
    namespace_decls: list[tuple[str, ScriptFile, Item]] = []
    for sf in files:
        for it, parents, _siblings in walk(sf.items):
            if it.key == "add_namespace" and isinstance(it.value, str):
                namespace_decls.append((it.value, sf, it))
            if it.key in ("country_event", "news_event") and is_block(it.value):
                ev = first_scalar(it.value, "id")
                if sf.kind == "events" and len(parents) == 0:
                    if ev:
                        event_defs.setdefault(ev, []).append((sf, it))
                else:
                    if ev:
                        event_calls.append((ev, sf, it))
    for ev, defs in event_defs.items():
        if len(defs) > 1:
            for sf, it in defs[1:]:
                prev = defs[0][1]
                report.err("EVENT_DUP", f"duplicate event id '{ev}' (first at {prev.source}:{prev.line})", item=it)
    registry_namespaces = set(sem.get("namespaces", []))
    ns_counts: dict[str, list[tuple[ScriptFile, Item]]] = {}
    for ns, sf, it in namespace_decls:
        ns_counts.setdefault(ns, []).append((sf, it))
        if sf.kind != "events":
            report.err("NAMESPACE_OUTSIDE_EVENTS", f"add_namespace = {ns} outside an events file", item=it)
    for ns, items in ns_counts.items():
        if ns not in registry_namespaces:
            for sf, it in items:
                report.err("NAMESPACE_UNREGISTERED", f"event namespace '{ns}' is not in the registry", item=it)
        if len(items) > 1:
            for sf, it in items[1:]:
                report.err("NAMESPACE_DUP", f"add_namespace = {ns} declared more than once (first at {items[0][0].rel}:{items[0][1].line})", item=it)
    for ns in sorted(registry_namespaces):
        if ns not in ns_counts:
            report.pend("NAMESPACE_MISSING", f"registered event namespace '{ns}' is not declared")
    for sf in files:
        if sf.kind != "events":
            continue
        decls = [ns for ns, ssf, _ in namespace_decls if ssf is sf]
        for ns, ssf, it in namespace_decls:
            if ssf is sf and len(decls) > 1:
                pass  # already reported as NAMESPACE_DUP
        evs_in_file = [(ev, it) for ev, defs in event_defs.items() for ssf, it in defs if ssf is sf]
        if evs_in_file and not decls:
            report.err("EVENT_FILE_NO_NAMESPACE", "events file defines events without add_namespace", file=sf.rel, line=1)
        if len(decls) > 1:
            report.err("EVENT_FILE_MULTI_NAMESPACE", f"events file declares {len(decls)} namespaces; use one namespace per file", file=sf.rel, line=1)
        for ev, it in evs_in_file:
            ns = ev.split(".")[0]
            if ns not in decls:
                report.err("EVENT_NS_MISMATCH", f"event '{ev}' is defined in a file whose add_namespace is {decls or '(none)'}", item=it)
    external_event_ids = collect_text_definition_ids(tfr / "events" if tfr else None, r'(?m)^\s*id\s*=\s*"?([A-Za-z0-9_.]+)"?')
    for ev, sf, it in event_calls:
        if ev not in event_defs and ev not in external_event_ids:
            report.err("EVENT_CALL_UNDEFINED", f"event '{ev}' is called but defined in neither the project nor real TFR", item=it)

    # ---------------- origins / references: focus, ideas, characters ----------------
    focus_ref_keys = {"focus", "has_completed_focus", "has_shine_effect_on_focus", "activate_shine_on_focus",
                      "deactivate_shine_on_focus", "uncomplete_national_focus"}
    for sf in files:
        if sf.kind in ("gui", "gfx", "decisions", "decision_categories", "ideas", "characters", "country_tags"):
            continue
        for it, parents, _siblings in walk(sf.items):
            if it.key in focus_ref_keys and isinstance(it.value, str) and it.value.startswith("claude_apla_"):
                if any(p.key == "prerequisite" for p in parents):
                    continue
                if it.value not in focus_defs:
                    report.err("FOCUS_REF_UNDEFINED", f"focus reference '{it.value}' is not defined", item=it)
            if it.key in ("idea", "has_idea") and isinstance(it.value, str) and it.value.startswith("claude_apla_"):
                if it.value not in idea_defs:
                    report.err("IDEA_REF_UNDEFINED", f"idea reference '{it.value}' is not defined", item=it)
            if it.key == "add_timed_idea" and is_block(it.value):
                iv = first_scalar(it.value, "idea")
                if iv and iv.startswith("claude_apla_") and iv not in idea_defs:
                    report.err("IDEA_REF_UNDEFINED", f"idea reference '{iv}' is not defined", item=it)

    # banned focus effects / complete target guards
    banned = set(registry.get("banned_focus_effects", []))
    for sf in files:
        if sf.kind in ("gui", "gfx"):
            continue
        for it, _parents, _siblings in walk(sf.items):
            if it.key in banned:
                report.err("BANNED_FOCUS_EFFECT", f"player focus-changing effect '{it.key}' is not allowed in this project", item=it)
            if it.key == "load_focus_tree":
                tree = it.value if isinstance(it.value, str) else (first_scalar(it.value, "tree") if is_block(it.value) else None)
                keep = first_scalar(it.value, "keep_completed") if is_block(it.value) else None
                allowed = False
                for entry in registry.get("load_focus_tree_allowlist", []):
                    if (isinstance(entry, dict) and entry.get("file") == sf.rel and entry.get("tree") == tree
                            and (not entry.get("keep_completed") or entry.get("keep_completed") == keep)):
                        allowed = True
                        break
                if not allowed:
                    report.err("BANNED_FOCUS_EFFECT",
                               f"load_focus_tree is only allowed in its registry allowlist entry (file/tree/keep_completed); got file={sf.rel} tree={tree} keep_completed={keep}",
                               item=it)
            if it.key == "complete_national_focus" and is_block(it.value):
                target = first_scalar(it.value, "focus")
                if not target:
                    report.err("COMPLETE_NO_TARGET", "complete_national_focus without focus target", item=it)
                elif target not in focus_defs:
                    report.err("FOCUS_REF_UNDEFINED", f"complete_national_focus target '{target}' is not defined", item=it)
                elif target not in background_ids or not backend_by_actual.get(target, False):
                    report.err("COMPLETE_TARGET_NOT_BACKGROUND",
                               f"complete_national_focus targets '{target}', which is not a registered permanently-unavailable Claude focus (player focus risk)",
                               item=it)
            if it.key == "unlock_national_focus":
                target = it.value if isinstance(it.value, str) else (first_scalar(it.value, "focus") if is_block(it.value) else None)
                if target and target in background_ids:
                    report.err("UNLOCK_BACKGROUND_FOCUS", f"unlock_national_focus targets background-only focus '{target}'", item=it)

    # activeness / actor consumers
    originator_refs: list[tuple[str, ScriptFile, Item]] = []
    for sf in files:
        if sf.kind in ("gui", "gfx", "characters"):
            continue
        for it, _parents, _siblings in walk(sf.items):
            if it.key == "originator_name" and isinstance(it.value, str):
                originator_refs.append((it.value, sf, it))
    actor_refs = [x for x in originator_refs if x[0] == actor]
    char_defs: dict[str, list[tuple[ScriptFile, Item]]] = {}
    for sf in files:
        if sf.kind != "characters":
            continue
        for it in sf.items:
            if it.key and is_block(it.value):
                if it.key == "characters":
                    for ch in it.value:
                        if ch.key and is_block(ch.value):
                            char_defs.setdefault(ch.key, []).append((sf, ch))
                else:
                    char_defs.setdefault(it.key, []).append((sf, it))
    for name, defs in char_defs.items():
        if len(defs) > 1:
            for sf, it in defs[1:]:
                report.err("ACTOR_DUP", f"duplicate character id '{name}'", item=it)
    if actor:
        if actor not in char_defs:
            report.pend("ACTOR_MISSING", f"registered actor character '{actor}' is not defined")
        if not actor_refs:
            report.pend("ACTOR_CONSUMER_MISSING", f"registered actor '{actor}' is never used as originator_name")
    for val, sf, it in originator_refs:
        if val.startswith("claude_apla_") and val not in char_defs:
            if val == actor:
                continue  # missing actor definition is already pending via ACTOR_MISSING
            report.err("ACTOR_REF_UNKNOWN", f"originator_name '{val}' is not a defined character", item=it)

    # ---------------- tag / history / start effect ----------------
    tag_defs: list[tuple[ScriptFile, Item]] = []
    for sf in files:
        if sf.kind != "country_tags":
            continue
        for it in sf.items:
            if it.key == tag and (is_block(it.value) or isinstance(it.value, str)):
                tag_defs.append((sf, it))
    if len(tag_defs) == 0:
        report.pend("TAG_MISSING", f"successor tag '{tag}' is not declared in common/country_tags")
    elif len(tag_defs) > 1:
        for sf, it in tag_defs[1:]:
            report.err("TAG_DUP", f"successor tag '{tag}' declared more than once (first at {tag_defs[0][0].rel}:{tag_defs[0][1].line})", item=it)
    project_tags: set[str] = set()
    for sf in files:
        if sf.kind == "country_tags":
            for it in sf.items:
                if it.key:
                    project_tags.add(it.key)
    validate_debug_contract(files, registry, tfr, decision_categories, decision_defs, event_defs,
                            scripted_func_defs, project_tags, report)
    history_files = []
    if tag:
        pat = re.compile(r"^" + re.escape(tag) + r"(?:\b|[-_. ])")
        for sf in files:
            if sf.kind == "history_countries" and pat.match(sf.path.stem):
                history_files.append(sf)
    if len(history_files) == 0:
        report.pend("HISTORY_MISSING", f"no history/countries file starting with '{tag}' was found")
    elif len(history_files) > 1:
        for sf in history_files[1:]:
            report.err("HISTORY_DUP", f"more than one history/countries file for '{tag}' (first: {history_files[0].rel})", file=sf.rel, line=1)
    start_defs = effect_defs.get(start_effect, [])
    if not start_defs:
        report.pend("START_EFFECT_MISSING", f"registered start effect '{start_effect}' is not defined in common/scripted_effects")
    elif len(start_defs) > 1:
        for sf, it in start_defs[1:]:
            report.err("START_EFFECT_DUP", f"start effect '{start_effect}' defined more than once", item=it)
    if not calls.get(start_effect):
        report.pend("START_EFFECT_CONSUMER_MISSING", f"registered start effect '{start_effect}' is never called")

    # ---------------- flags / variables ----------------
    country_flag_sets: dict[str, list[tuple[ScriptFile, Item]]] = {}
    country_flag_reads: dict[str, list[tuple[ScriptFile, Item]]] = {}
    country_flag_clears: dict[str, list[tuple[ScriptFile, Item]]] = {}
    global_flag_sets: dict[str, list[tuple[ScriptFile, Item]]] = {}
    global_flag_reads: dict[str, list[tuple[ScriptFile, Item]]] = {}
    global_flag_clears: dict[str, list[tuple[ScriptFile, Item]]] = {}
    var_producers: dict[str, list[tuple[ScriptFile, Item]]] = {}
    var_uses: dict[str, list[tuple[ScriptFile, Item]]] = {}
    var_all_values: list[tuple[str, ScriptFile, Item]] = []
    clamp_records: list[tuple[str, str, str, ScriptFile, Item]] = []
    influence_changes: list[tuple[str, str, ScriptFile, Item, list[Item], tuple[Item, ...]]] = []
    VAR_PROD_KEYS = {"set_variable", "add_to_variable", "subtract_from_variable", "multiply_variable",
                     "divide_variable", "set_local_variable", "add_to_local_variable", "subtract_from_local_variable"}
    VAR_USE_KEYS = {"check_variable", "clamp_variable", "round_variable", "modulo_variable", "compare_variable"}
    for sf in files:
        if sf.kind in ("gui", "gfx"):
            continue
        for it, parents, siblings in walk(sf.items):
            if it.key in ("set_country_flag", "clr_country_flag", "has_country_flag", "set_global_flag",
                          "clr_global_flag", "has_global_flag"):
                name = it.value if isinstance(it.value, str) else (first_scalar(it.value, "flag") if is_block(it.value) else None)
                if not name:
                    continue
                target = country_flag_sets if it.key == "set_country_flag" else country_flag_reads if it.key == "has_country_flag" else country_flag_clears if it.key == "clr_country_flag" else global_flag_sets if it.key == "set_global_flag" else global_flag_reads if it.key == "has_global_flag" else global_flag_clears
                target.setdefault(name, []).append((sf, it))
            if it.key in VAR_PROD_KEYS and is_block(it.value):
                v = first_scalar(it.value, "var")
                if v:
                    var_producers.setdefault(v, []).append((sf, it))
                if v and influence_var and v == influence_var:
                    lit = first_scalar(it.value, "value")
                    influence_changes.append((v, lit or "", sf, it, siblings, parents))
            elif it.key in VAR_USE_KEYS and is_block(it.value):
                v = first_scalar(it.value, "var")
                if v:
                    var_uses.setdefault(v, []).append((sf, it))
                    if it.key == "clamp_variable":
                        clamp_records.append((v, first_scalar(it.value, "min") or "", first_scalar(it.value, "max") or "", sf, it))
            elif it.key == "has_variable":
                v = it.value if isinstance(it.value, str) else (first_scalar(it.value, "var") if is_block(it.value) else None)
                if v:
                    var_uses.setdefault(v, []).append((sf, it))
            elif it.key == "var" and isinstance(it.value, str):
                var_all_values.append((it.value, sf, it))
            elif it.key == "has_variable" and isinstance(it.value, str):
                var_all_values.append((it.value, sf, it))

    # add localisation variable uses to var_uses. Timed country flags are also shown
    # in loc with [?flag:days]; those are flags, not variables.
    known_flag_names = (set(country_flag_sets) | set(country_flag_reads) | set(country_flag_clears)
                        | set(global_flag_sets) | set(global_flag_reads) | set(global_flag_clears))
    for loc in (loc_en, loc_zh):
        for v, rel, ln in loc.var_refs:
            if v.startswith("claude_apla_") and v not in known_flag_names:
                var_uses.setdefault(v, []).append((ScriptFile(rel, project / rel, "loc", [], ""), Item(None, None, None, ln, rel)))

    # variable misspell / alias checks
    semantics_var = influence_var
    var_contracts = registry.get("variables", {})
    aliases: set[str] = set()
    for c in var_contracts.values():
        if isinstance(c, dict):
            aliases.update(c.get("forbidden_aliases", []))
    def check_var_name(name: str, sf: ScriptFile, it: Item):
        if not isinstance(name, str) or not name.startswith("claude_apla_"):
            return
        if name in aliases:
            report.err("VAR_MISSPELL", f"variable '{name}' is a forbidden alias; use '{semantics_var}'", item=it)
        elif name.startswith("claude_apla_infl") and semantics_var and name != semantics_var:
            report.err("VAR_MISSPELL", f"variable '{name}' looks like a misspelling of '{semantics_var}'", item=it)
    for name, sf, it in var_all_values:
        check_var_name(name, sf, it)
    for scope_map in (var_producers, var_uses):
        for name, refs in scope_map.items():
            for sf, it in refs:
                check_var_name(name, sf, it)

    # registry flag contracts
    handled_flags: set[tuple[str, str]] = set()
    flag_maps = {
        "country": (country_flag_sets, country_flag_reads, country_flag_clears),
        "global": (global_flag_sets, global_flag_reads, global_flag_clears),
    }
    registry_flags = registry.get("flags", {})
    for name, contract in registry_flags.items():
        if not isinstance(contract, dict):
            continue
        scope = contract.get("scope", "country")
        if scope not in flag_maps:
            report.err("REGISTRY_SCHEMA", f"flag contract '{name}' has unsupported scope '{scope}'")
            continue
        handled_flags.add((name, scope))
        sets_map, reads_map, clears_map = flag_maps[scope]
        n_sets = len(sets_map.get(name, []))
        n_reads = len(reads_map.get(name, []))
        if contract.get("expect_producer", True) and n_sets == 0:
            report.pend("FLAG_PRODUCER_MISSING", f"registered flag '{name}' is never set in project" + (f" (producer: {contract.get('produced_by')})" if contract.get("produced_by") else ""))
        if contract.get("expect_consumer", True) and n_reads == 0:
            report.pend("FLAG_CONSUMER_MISSING", f"registered flag '{name}' is never read with has_*_flag" + (f" (expected consumer: {contract.get('consumed_by')})" if contract.get("consumed_by") else ""))
        if not contract.get("expect_producer", True) and n_sets > 0 and not contract.get("allow_project_copy", False):
            report.warn("EXTERNAL_FLAG_SET_BY_PROJECT", f"flag '{name}' is marked external but is set somewhere in the project")
    for scope, (sets_map, reads_map, clears_map) in flag_maps.items():
        names = set(sets_map) | set(reads_map) | set(clears_map)
        for name in sorted(names):
            if (name, scope) in handled_flags or not name.startswith("claude_apla_"):
                continue
            n_sets = len(sets_map.get(name, []))
            n_reads = len(reads_map.get(name, []))
            n_clears = len(clears_map.get(name, []))
            if n_sets == 0 and (n_reads + n_clears) > 0:
                first = (reads_map.get(name) or clears_map.get(name))[0]
                report.err("FLAG_READ_NO_PRODUCER", f"flag '{name}' is read/cleared but never set in project", item=first[1])
            # set-without-read is intentionally not reported: marker flags are a
            # normal Paradox pattern and static code cannot tell them from typos.

    # variables contracts & checks
    handled_vars: set[str] = set()
    for name, contract in var_contracts.items():
        if not isinstance(contract, dict):
            continue
        handled_vars.add(name)
        n_prod = len(var_producers.get(name, []))
        n_use = len(var_uses.get(name, []))
        if contract.get("expect_producer", True) and n_prod == 0:
            report.pend("VAR_PRODUCER_MISSING", f"registered variable '{name}' is never written in project")
        if contract.get("expect_consumer", True) and n_use == 0:
            report.pend("VAR_CONSUMER_MISSING", f"registered variable '{name}' is never read/used in project")
        rng = contract.get("range") or (influence_range if name == semantics_var else None)
        if rng and name == semantics_var:
            lo, hi = rng[0], rng[1]
            for v, mn, mx, sf, it in clamp_records:
                if v != name:
                    continue
                try:
                    if int(mn) != lo or int(mx) != hi:
                        report.err("VAR_CLAMP_RANGE", f"clamp_variable for '{name}' uses min={mn} max={mx}, expected {lo}..{hi}", item=it)
                except ValueError:
                    report.err("VAR_CLAMP_RANGE", f"clamp_variable for '{name}' must give integer min={lo} max={hi}", item=it)
            for v, lit, sf, it, siblings, parents in influence_changes:
                if not lit:
                    continue
                try:
                    n = int(lit)
                except ValueError:
                    n = None
                if n is not None:
                    if it.key == "set_variable" and (n < lo or n > hi):
                        report.err("VAR_OUT_OF_RANGE", f"'{name}' set literal {n} is outside {lo}..{hi}", item=it)
                    if n == 0 and it.key == "set_variable":
                        continue
                # adjacency clamp check (warning only)
                has_clamp = any(isinstance(sib.value, list) and sib.key == "clamp_variable" and first_scalar(sib.value, "var") == name for sib in siblings if sib is not it)
                if not has_clamp:
                    # A clamp that is a later sibling of an enclosing effect block on the same
                    # path also bounds the assignment (e.g. debug: set 60 in if/else_if, then clamp).
                    for anc in reversed(parents):
                        if not isinstance(anc.value, list):
                            continue
                        if any(isinstance(sib.value, list) and sib.key == "clamp_variable" and first_scalar(sib.value, "var") == name and sib.line > it.line for sib in anc.value):
                            has_clamp = True
                            break
                if not has_clamp:
                    report.warn("VAR_UNCLAMPED_CHANGE", f"influence change '{it.key}' on '{name}' has no sibling clamp_variable; confirm it is clamped", item=it)
    for name in sorted(set(var_producers) | set(var_uses)):
        if name in handled_vars or not name.startswith("claude_apla_"):
            continue
        n_prod = len(var_producers.get(name, []))
        n_use = len(var_uses.get(name, []))
        if n_prod == 0 and n_use > 0:
            first = var_uses[name][0]
            report.err("VAR_READ_NO_PRODUCER", f"variable '{name}' is used but never written in project", item=first[1])
        if n_prod > 0 and n_use == 0:
            first = var_producers[name][0]
            report.warn("VAR_SET_NO_READ", f"variable '{name}' is written but never read", item=first[1])

    # ---------------- loc references ----------------
    loc_refs: dict[str, list[tuple[ScriptFile, Item]]] = {}
    def add_loc_ref(key: str, sf: ScriptFile, it: Item):
        if key.startswith("claude_apla"):
            loc_refs.setdefault(key, []).append((sf, it))
    LOC_REF_KEYS = {"title", "desc", "name", "custom_effect_tooltip", "localization_key", "text", "tooltip"}
    for sf in files:
        if sf.kind in ("gui", "gfx"):
            continue
        for it, _parents, _siblings in walk(sf.items):
            if it.key in LOC_REF_KEYS and isinstance(it.value, str):
                v = it.value.strip()
                if sf.kind == "scripted_localisation" and it.key == "name":
                    continue  # defined_text name, not a localisation key
                if v.startswith("claude_apla"):
                    add_loc_ref(v, sf, it)
    for func, sf, it in gui_loc_refs:
        add_loc_ref(func, sf, it)
    for fid, (sf, it) in focus_defs.items():
        add_loc_ref(fid, sf, it)
        add_loc_ref(fid + "_desc", sf, it)
    for name, defs in decision_defs.items():
        sf, it = defs[0]
        add_loc_ref(name, sf, it)
        add_loc_ref(name + "_desc", sf, it)
    for name, defs in decision_categories.items():
        sf, it = defs[0]
        add_loc_ref(name, sf, it)
        add_loc_ref(name + "_desc", sf, it)
    for name, defs in idea_defs.items():
        sf, it = defs[0]
        add_loc_ref(name, sf, it)
        add_loc_ref(name + "_desc", sf, it)
    saved_targets = {it.value for sf in files for it, _, _ in walk(sf.items)
                     if it.key == "save_event_target_as" and isinstance(it.value, str)}
    for loc in (loc_en, loc_zh):
        for func, rel, ln in loc.func_refs:
            if func.endswith(".GetName") and func.split(".")[0] in saved_targets:
                continue
            if func in defined_texts:
                continue
            report.err("LOC_FUNC_UNDEFINED", f"localisation reference [{func}] at {rel}:{ln} has no defined_text definition")
    for key, refs in sorted(loc_refs.items()):
        for lang, loc in (("english", loc_en), ("simp_chinese", loc_zh)):
            if key not in loc.keys:
                sf, it = refs[0]
                report.err("LOC_MISSING", f"loc key '{key}' referenced at {it.source}:{it.line} is missing in {lang}", item=it)
    # duplicate & parity & prefix & BOM accounted
    for lang, loc in (("english", loc_en), ("simp_chinese", loc_zh)):
        for key, places in loc.keys.items():
            if len(places) > 1:
                report.err("LOC_DUP", f"[{lang}] duplicate loc key '{key}' at " + ", ".join(f"{p[0]}:{p[1]}" for p in places[:4]))
    en_keys, zh_keys = set(loc_en.keys), set(loc_zh.keys)
    for key in sorted(en_keys ^ zh_keys):
        side = "english" if key in en_keys else "simp_chinese"
        report.err("LOC_PARITY", f"loc key '{key}' exists only in {side}")
    for key in sorted(en_keys | zh_keys):
        if not (key.startswith("claude_apla") or (tag and key.startswith(tag))):
            report.warn("LOC_PREFIX", f"loc key '{key}' is outside claude_apla_/ {tag} namespaces")
    for lang, loc in (("english", loc_en), ("simp_chinese", loc_zh)):
        for key in registry.get("tag_loc_required", []):
            if key not in loc.keys:
                report.pend("TAG_LOC_MISSING", f"required successor-tag loc key '{key}' is missing in {lang}")
        for key in registry.get("tag_loc_recommended", []):
            if key not in loc.keys:
                report.warn("TAG_LOC_RECOMMENDED", f"recommended successor-tag loc key '{key}' is missing in {lang}")

    # ---------------- thresholds ----------------
    for tc in registry.get("threshold_checks", []):
        if not isinstance(tc, dict):
            continue
        tc_file = tc.get("file", "")
        sf = sf_by_rel.get(tc_file)
        if sf is None or not sf.path.is_file():
            report.pend("THRESHOLD_FILE_MISSING", f"threshold check '{tc.get('name')}' file missing: {tc_file}")
            continue
        value = sem.get(tc.get("value_from_semantics", ""))
        varname = sem.get(tc.get("var_from_semantics", ""))
        container = tc.get("container", {})
        kind, cname = container.get("kind"), container.get("name")
        block: Optional[Item] = None
        if kind == "defined_text":
            for it in sf.items:
                if it.key == "defined_text" and is_block(it.value) and first_scalar(it.value, "name") == cname:
                    block = it
                    break
        elif kind == "event":
            for sf2, it in event_defs.get(cname, []):
                if sf2 is sf:
                    block = it
                    break
        elif kind == "decision":
            for sf2, it in decision_defs.get(cname, []):
                if sf2 is sf:
                    block = it
                    break
        elif kind == "on_action":
            for it in sf.items:
                if it.key == "on_actions" and is_block(it.value):
                    for ch in it.value:
                        if ch.key == cname and is_block(ch.value):
                            block = ch
                            break
        if block is None:
            report.err("THRESHOLD_BLOCK_MISSING", f"threshold check '{tc.get('name')}': {kind} '{cname}' not found in {tc_file}")
            continue
        found = False
        for it, _p, _s in walk(block.value if is_block(block.value) else []):
            if it.key == "check_variable" and is_block(it.value):
                if first_scalar(it.value, "var") == varname and first_scalar(it.value, "value") == str(value):
                    compare = first_scalar(it.value, "compare")
                    if tc.get("compare") and compare and compare != tc.get("compare"):
                        continue
                    found = True
                    break
        if not found:
            report.err("THRESHOLD_MISMATCH", f"threshold check '{tc.get('name')}': expected check_variable var={varname} value={value} inside {kind} '{cname}' in {tc_file}", item=block)

    # ---------------- forbidden content / replace_path ----------------
    forbidden_tokens = [t for t in registry.get("forbidden_content_tokens", []) if isinstance(t, str)]
    for sf in files:
        if sf.kind in ("gui", "gfx"):
            continue
        for it, _p, _s in walk(sf.items):
            vals: list[str] = []
            if isinstance(it.value, str):
                vals.append(it.value)
            if it.key:
                vals.append(it.key)
            for v in vals:
                for tok in forbidden_tokens:
                    if tok in v:
                        report.err("FORBIDDEN_TOKEN", f"forbidden vanilla-GER/DLC token '{tok}' in '{v}'", item=it)
        if sf.kind in ("gui", "gfx"):
            continue
        for it, _p, _s in walk(sf.items):
            if it.key == "replace_path":
                report.err("REPLACE_PATH", "replace_path is forbidden", item=it)
    descriptor = project / "descriptor.mod"
    if descriptor.is_file():
        try:
            desc_items = parse_text(descriptor.read_text(encoding="utf-8-sig"), "descriptor.mod")
            for it, _p, _s in walk(desc_items):
                if it.key == "replace_path":
                    report.err("REPLACE_PATH", "replace_path is forbidden in descriptor.mod", item=it)
        except ParseError as e:
            report.err("PARSE_ERROR", str(e), file="descriptor.mod")
    else:
        report.pend("DESCRIPTOR_MISSING", "descriptor.mod not found")

    # ---------------- GFX references / textures ----------------
    own_gfx_texture: dict[str, str] = {}
    for sf in files:
        if sf.kind != "gfx":
            continue
        for it, _p, _s in walk(sf.items):
            if it.key and it.key.lower() in ("spritetype", "corneredtilespritetype", "frameanimatedspritetype") and is_block(it.value):
                sname = first_scalar(it.value, "name")
                stex = None
                for ch in it.value:
                    if ch.key and ch.key.lower() == "texturefile" and isinstance(ch.value, str):
                        stex = ch.value
                        break
                if sname and stex:
                    own_gfx_texture[sname] = stex
    gfx_refs: dict[str, list[tuple[ScriptFile, Item]]] = {}
    def add_gfx(ref: str, sf: ScriptFile, it: Item):
        gfx_refs.setdefault(ref.strip(), []).append((sf, it))
    for sf in files:
        for it, _p, _s in walk(sf.items):
            # In .gfx files, name = "GFX_..." is a definition, not a use.
            if sf.kind == "gfx" and it.key and it.key.lower() == "name":
                continue
            if isinstance(it.value, str) and it.value.startswith("GFX_"):
                add_gfx(it.value, sf, it)
            if sf.kind in ("decisions", "decision_categories") and it.key == "icon" and isinstance(it.value, str):
                v = it.value.strip()
                add_gfx(v if v.startswith("GFX_") else "GFX_decision_" + v, sf, it)
            if sf.kind == "ideas" and it.key == "picture" and isinstance(it.value, str):
                v = it.value.strip()
                add_gfx(v if v.startswith("GFX_") else "GFX_idea_" + v, sf, it)
        if sf.kind == "gfx":
            for it, _p, _s in walk(sf.items):
                if it.key and it.key.lower() in ("texturefile", "texturefile1", "texturefile2") and isinstance(it.value, str):
                    if not resolve_asset(it.value, project, [tfr, game]):
                        report.err("GFX_TEXTURE_MISSING", f"texturefile '{it.value}' does not exist", item=it)
    for ref, places in sorted(gfx_refs.items()):
        if ref not in gfx_index:
            sf, it = places[0]
            report.err("GFX_MISSING", f"GFX '{ref}' is referenced but not defined in project/Base/TFR interface gfx", item=it)

    # ---------------- ART_MANIFEST.json cross-check ----------------
    # Do not trust approved=true alone: for every approved reuse verify the GFX
    # exists, its texture and source file exist, the source .gfx really maps
    # that GFX to that texture, and the GFX is actually referenced. Only then
    # is it excluded from PLACEHOLDER_ART. Own-art bindings are checked against
    # the project's own interface .gfx mapping. effectFile aliases such as the
    # base-game gfx/FX/buttonstate.lua are not textures and are not resolved as
    # loose files; their in-engine rendering remains unverified.
    manifest_path = project / "docs" / "ART_MANIFEST.json"
    manifest = None
    approved_effective: set[str] = set()
    manifest = None
    manifest_own_gfx = 0
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        except Exception as e:
            report.err("ART_MANIFEST_INVALID", f"cannot parse docs/ART_MANIFEST.json: {e}", file="docs/ART_MANIFEST.json")
        if isinstance(manifest, dict):
            binding = manifest.get("binding") if isinstance(manifest.get("binding"), dict) else {}
            binding_final = manifest.get("binding_pending") is False
            if manifest.get("binding_pending") is True:
                report.pend("ART_MANIFEST_BINDING_PENDING", "ART_MANIFEST.json still declares binding_pending=true; approved reuse is not yet effective")
            custom = binding.get("custom_gfx_sprites")
            if isinstance(custom, dict):
                manifest_own_gfx = len(custom)
                for gfx, tex in custom.items():
                    if not isinstance(tex, str):
                        continue
                    if gfx not in gfx_index:
                        report.err("ART_BINDING_GFX_MISSING", f"manifest custom sprite '{gfx}' is not defined in any interface gfx", file="docs/ART_MANIFEST.json")
                    if not resolve_asset(tex, project, [tfr, game]):
                        report.err("ART_BINDING_TEXTURE_MISSING", f"manifest custom sprite '{gfx}' texture '{tex}' does not exist", file="docs/ART_MANIFEST.json")
                    actual = own_gfx_texture.get(gfx)
                    if actual != tex:
                        report.err("ART_BINDING_TEXTURE_MISMATCH", f"manifest says {gfx} -> {tex}, but project .gfx defines {actual!r}", file="docs/ART_MANIFEST.json")
            elif binding.get("applied") is True:
                report.err("ART_MANIFEST_SCHEMA", "binding.applied is true but binding.custom_gfx_sprites is missing", file="docs/ART_MANIFEST.json")
            for entry in manifest.get("textures") or []:
                if isinstance(entry, dict) and isinstance(entry.get("path"), str):
                    if not resolve_asset(entry["path"], project, [tfr, game]):
                        report.err("ART_MANIFEST_TEXTURE_MISSING", f"ART_MANIFEST textures entry '{entry.get('id')}' path '{entry['path']}' does not exist", file="docs/ART_MANIFEST.json")
            reuse_entries = manifest.get("approved_reuse")
            if not isinstance(reuse_entries, list):
                report.err("ART_MANIFEST_SCHEMA", "approved_reuse must be a list", file="docs/ART_MANIFEST.json")
                reuse_entries = []
            source_cache: dict[Path, list[Item]] = {}
            for e in reuse_entries:
                if not isinstance(e, dict):
                    report.err("ART_MANIFEST_SCHEMA", "approved_reuse entry is not an object", file="docs/ART_MANIFEST.json")
                    continue
                eid = e.get("id", "?")
                gfx = e.get("gfx")
                texture = e.get("texture")
                source = e.get("source_definition") if isinstance(e.get("source_definition"), str) else ""
                proof_roots = {"TFR": tfr, "BASE": game}
                definition_root_name = e.get("definition_root")
                texture_root_name = e.get("texture_root")
                approved = e.get("approved") is True
                ok = approved and binding_final
                if not approved:
                    report.warn("ART_REUSE_NOT_APPROVED", f"approved_reuse '{eid}' is not approved=true; placeholder classification will not suppress it", file="docs/ART_MANIFEST.json")
                if definition_root_name not in proof_roots or proof_roots[definition_root_name] is None:
                    report.err("ART_REUSE_DEFINITION_ROOT", f"approved_reuse '{eid}' must name an installed definition root: TFR or BASE (found {definition_root_name!r})", file="docs/ART_MANIFEST.json")
                    ok = False
                if texture_root_name not in proof_roots or proof_roots[texture_root_name] is None:
                    report.err("ART_REUSE_TEXTURE_ROOT", f"approved_reuse '{eid}' must name an installed texture root: TFR or BASE (found {texture_root_name!r})", file="docs/ART_MANIFEST.json")
                    ok = False
                if isinstance(gfx, str):
                    if gfx not in gfx_index:
                        report.err("ART_REUSE_GFX_MISSING", f"approved_reuse '{eid}' gfx '{gfx}' is not defined in interface gfx", file="docs/ART_MANIFEST.json")
                        ok = False
                    if gfx not in gfx_refs:
                        report.err("ART_REUSE_UNUSED", f"approved_reuse '{eid}' gfx '{gfx}' is not referenced by the project", file="docs/ART_MANIFEST.json")
                        ok = False
                tex_path = rooted_file(proof_roots.get(texture_root_name), texture) if isinstance(texture, str) else None
                if tex_path is None:
                    report.err("ART_REUSE_TEXTURE_MISSING", f"approved_reuse '{eid}' texture '{texture}' does not exist under declared root {texture_root_name!r}", file="docs/ART_MANIFEST.json")
                    ok = False
                src_token = source.split()[0] if source.split() else ""
                src_path = rooted_file(proof_roots.get(definition_root_name), src_token) if src_token else None
                if src_path is None:
                    report.err("ART_REUSE_SOURCE_MISSING", f"approved_reuse '{eid}' source_definition '{source}' does not resolve under declared root {definition_root_name!r}", file="docs/ART_MANIFEST.json")
                    ok = False
                if ok and isinstance(gfx, str) and src_path is not None and src_path.suffix.lower() == ".gfx":
                    if src_path not in source_cache:
                        try:
                            source_cache[src_path] = parse_text(src_path.read_text(encoding="utf-8-sig"), str(src_path))
                        except Exception:
                            source_cache[src_path] = []
                    src_tex = None
                    for sit, _sp, _ss in walk(source_cache[src_path]):
                        if sit.key and sit.key.lower() in ("spritetype", "corneredtilespritetype", "frameanimatedspritetype") and is_block(sit.value) and first_scalar(sit.value, "name") == gfx:
                            for ch in sit.value:
                                if ch.key and ch.key.lower() == "texturefile" and isinstance(ch.value, str):
                                    src_tex = ch.value
                                    break
                            if src_tex:
                                break
                    if src_tex is None or re.sub(r"/+", "/", src_tex.replace("\\", "/")) != re.sub(r"/+", "/", texture.replace("\\", "/")):
                        report.err("ART_REUSE_MAPPING_MISMATCH", f"approved_reuse '{eid}' claims {gfx} -> {texture} but {src_token} maps it to {src_tex!r}", file="docs/ART_MANIFEST.json")
                        ok = False
                if ok and isinstance(gfx, str):
                    approved_effective.add(gfx)
        elif manifest is not None:
            report.err("ART_MANIFEST_SCHEMA", "ART_MANIFEST.json root must be an object", file="docs/ART_MANIFEST.json")

    placeholder_patterns = [p for p in registry.get("placeholder_gfx_patterns", []) if isinstance(p, str)]
    placeholder_hits: set[str] = set()
    for ref in gfx_refs:
        for pat in placeholder_patterns:
            if pat in ref:
                placeholder_hits.add(ref)
                break
    placeholder_hits -= approved_effective
    if placeholder_hits:
        sample = ", ".join(sorted(placeholder_hits)[:10])
        more = "" if len(placeholder_hits) <= 10 else f" (+{len(placeholder_hits) - 10} more)"
        report.warn("PLACEHOLDER_ART", f"{len(placeholder_hits)} generic placeholder GFX reference(s) remain and are NOT covered by docs/ART_MANIFEST.json approved_reuse (art is not complete for these): {sample}{more}")

    # ---------------- metadata ----------------
    meta.update({
        "script_files": len(files),
        "focus_trees": len(focus_trees),
        "focuses": len(focus_defs),
        "events": len(event_defs),
        "event_calls": len(event_calls),
        "loc_keys_english": len(loc_en.keys),
        "loc_keys_simp_chinese": len(loc_zh.keys),
        "gui_windows": len(gui_windows),
        "inlay_windows": len(inlay_defs),
        "defined_texts": len(defined_texts),
        "scripted_functions": len(scripted_func_defs),
        "art_manifest": "present" if manifest_path.is_file() else "absent",
        "art_own_gfx": manifest_own_gfx,
        "art_approved_reuse": len(approved_effective),
    })
    return report, meta


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------
def render_text(report: Report, meta: dict, status: str, project: Path, require_complete: bool) -> str:
    lines: list[str] = []
    lines.append("=== claude_apla_expansion cross-module static integration QA ===")
    lines.append(f"project: {project}")
    lines.append("scanned: " + ", ".join(f"{k}={v}" for k, v in meta.items()))
    lines.append(f"mode: {'require-complete' if require_complete else 'development (pending allowed)'}")
    for title, findings in (("ERRORS", report.errors), ("WARNINGS", report.warnings), ("PENDING", report.pending)):
        lines.append("")
        lines.append(f"--- {title} ({len(findings)}) ---")
        if not findings:
            lines.append("(none)")
        for f in findings:
            where = ""
            if f.file:
                where = f"{f.file}:{f.line}: " if f.line else f"{f.file}: "
            lines.append(f"[{f.code}] {where}{f.message}")
    lines.append("")
    lines.append(f"SUMMARY: errors={len(report.errors)} warnings={len(report.warnings)} pending={len(report.pending)} status={status}")
    lines.append("Static-only: runtime scoping, index/save-load, GUI layout and focus-interruption behaviour remain untested; see docs/INTEGRATION_TESTS.md.")
    return "\n".join(lines)


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Cross-module static integration QA for claude_apla_expansion")
    ap.add_argument("--project", default=str(PROJECT_ROOT))
    ap.add_argument("--registry", default=None)
    ap.add_argument("--game", default=str(DEFAULT_GAME))
    ap.add_argument("--tfr", default=str(DEFAULT_TFR))
    ap.add_argument("--require-complete", action="store_true", help="treat pending items as failures")
    ap.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = ap.parse_args(argv)
    project = Path(args.project).resolve()
    registry_path = Path(args.registry).resolve() if args.registry else project / "docs" / "INTERFACES.json"

    def opt_path(s: str) -> Optional[Path]:
        return Path(s).resolve() if s else None

    game, tfr = opt_path(args.game), opt_path(args.tfr)
    report, meta = validate(project, registry_path, game, tfr, args.require_complete)
    n_err, n_warn, n_pend = len(report.errors), len(report.warnings), len(report.pending)
    if n_err > 0:
        status, code = "FAIL", 1
    elif n_pend > 0:
        status = "INCOMPLETE"
        code = 1 if args.require_complete else 0
    elif n_warn > 0:
        status, code = "PASS_WITH_WARNINGS", 0
    else:
        status, code = "PASS", 0
    if args.json:
        payload = {
            "status": status,
            "project": str(project),
            "registry": str(registry_path),
            "meta": meta,
            "require_complete": args.require_complete,
            "errors": [f.__dict__ for f in report.errors],
            "warnings": [f.__dict__ for f in report.warnings],
            "pending": [f.__dict__ for f in report.pending],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_text(report, meta, status, project, args.require_complete))
    return code


if __name__ == "__main__":
    sys.exit(main())
