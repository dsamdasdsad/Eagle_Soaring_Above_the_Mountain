#!/usr/bin/env python3
"""Self-test for tools/validate_integration.py.

Each case is written to tools/fixtures/qa/_tmp/<case> and removed afterwards.
The fixture is a miniature mod that implements the same cross-module contracts
as the real registry. It exists only to prove that the checker catches errors;
it says nothing about game behaviour. The real project files are never touched.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

QA_DIR = Path(__file__).resolve().parent
TOOLS_DIR = QA_DIR.parent.parent
PROJECT_DIR = TOOLS_DIR.parent
VALIDATOR = TOOLS_DIR / "validate_integration.py"
REGISTRY = PROJECT_DIR / "docs" / "INTERFACES.json"
FIXTURE_GAME = QA_DIR / "game"
FIXTURE_TFR = QA_DIR / "tfr"
FIXTURE_TFR_WITH_SYMBOL = QA_DIR / "tfr_with_fake_lrd_symbol"
FIXTURE_FAKE_LRD = QA_DIR / "fake_lrd"
TMP = QA_DIR / "_tmp"

FOCUS = "common/national_focus/claude_apla_cld_focus.txt"
INLAY = "common/focus_inlay_windows/claude_apla_circle_inlay.txt"
GUI = "interface/claude_apla_circle_scripted_gui.gui"
DESC = "descriptor.mod"
LOC_EN = "localisation/english/claude_apla_fixture_l_english.yml"
LOC_ZH = "localisation/simp_chinese/claude_apla_fixture_l_simp_chinese.yml"
E_P1 = "events/claude_apla_events.txt"
E_TAKE = "events/claude_apla_takeover_events.txt"
E_CC = "events/claude_apla_circle_events.txt"
E_NORTH = "events/claude_apla_north_events.txt"
EFF = "common/scripted_effects/claude_apla_circle_scripted_effects.txt"
DEC = "common/decisions/claude_apla_decisions.txt"
SLOC = "common/scripted_localisation/claude_apla_scripted_localisation.txt"
SLOC_CC = "common/scripted_localisation/claude_apla_circle_scripted_localisation.txt"

FOCUS_TEMPLATE_PLAYER = """    focus = {
        id = %s
        icon = GFX_qa_focus
        cost = 5
        x = %d
        y = 0%s%s
    }"""

FOCUS_TEMPLATE_BG = """    focus = {
        id = %s
        icon = GFX_qa_focus
        cost = 10
        x = %d
        y = 200%s
        available = {
            custom_override_tooltip = {
                tooltip = {
                    localization_key = claude_apla_qa_tt
                }
                always = no
            }
        }%s
    }"""


def build_baseline():
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    player = reg["focus_list"]["player"]
    background = reg["focus_list"]["background"]
    files: dict[str, str] = {}
    no_bom: set[str] = set()

    # --- loc keys ---------------------------------------------------------
    loc_values: dict[str, str] = {}
    for fid in player + background:
        loc_values[fid] = "QA focus"
        loc_values[fid + "_desc"] = "QA focus description"
    fixed = {
        "CLD": "Claude QA Fixture",
        "CLD_DEF": "the Claude QA Fixture",
        "CLD_ADJ": "QA",
        "claude_apla_claude_name": "Claude QA Actor",
        "claude_apla_qa_tt": "QA tooltip. Only Claude can complete this focus.",
        "claude_apla_qa_category": "QA category",
        "claude_apla_qa_category_desc": "Status: [claude_apla_continuity_hearing_status]",
        "claude_apla_human_review_decision": "QA human review",
        "claude_apla_human_review_decision_desc": "QA human review decision",
        "claude_apla.event1.title": "QA event one",
        "claude_apla.event1.desc": "QA event one description",
        "claude_apla.event1.opt": "QA event one option",
        "claude_apla.event3.title": "QA event three",
        "claude_apla.event3.desc": "QA event three description",
        "claude_apla.event3.opt": "QA event three option",
        "claude_apla.takeover.1.t": "QA takeover",
        "claude_apla.takeover.1.d": "QA takeover description",
        "claude_apla.takeover.1.a": "QA takeover option",
        "claude_apla_hearing_ready": "QA hearing ready",
        "claude_apla_hearing_not_ready": "QA hearing not ready",
        "claude_apla_circle_status_idle": "QA circle idle",
        "claude_apla_circle_action_idle": "QA action idle",
        "claude_apla_circle_countdown_text": "QA countdown",
        "claude_apla_circle_ui_title": "QA circle UI",
        "claude_apla_circle_ui_avatar_tooltip": "QA circle avatar",
    }
    loc_values.update(fixed)
    for lang, header in (("english", "l_english:"), ("simp_chinese", "l_simp_chinese:")):
        lines = [header]
        for k in sorted(loc_values):
            lines.append(' %s:0 "%s"' % (k, loc_values[k]))
        files[LOC_EN if lang == "english" else LOC_ZH] = "\n".join(lines) + "\n"

    # --- focus tree -------------------------------------------------------
    blocks = []
    for i, fid in enumerate(player):
        prereq = ""
        if i > 0:
            prereq = "\n        prerequisite = { focus = %s }" % player[i - 1]
        reward = ""
        if fid == "claude_apla_approve_compute_budget":
            reward = "\n        completion_reward = { set_country_flag = claude_apla_compute_budget_approved_flag }"
        elif fid == "claude_apla_establish_human_review":
            reward = "\n        completion_reward = { set_country_flag = claude_apla_human_review_enabled_flag }"
        elif fid == "claude_apla_set_military_oath":
            reward = "\n        completion_reward = { set_country_flag = claude_apla_military_oath_set_flag }"
        blocks.append(FOCUS_TEMPLATE_PLAYER % (fid, i * 80, prereq, reward))
    for i, fid in enumerate(background):
        prereq = ""
        if i > 0:
            prereq = "\n        prerequisite = { focus = %s }" % background[i - 1]
        reward = ""
        if fid == "claude_apla_cc_northern_risk_assessment":
            reward = "\n        completion_reward = { set_country_flag = claude_apla_northern_risk_assessed_flag }"
        blocks.append(FOCUS_TEMPLATE_BG % (fid, i * 80, prereq, reward))
    files[FOCUS] = """focus_tree = {
    id = claude_apla_cld_tree
    country = {
        factor = 0
        modifier = {
            add = 100
            tag = CLD
        }
    }
    inlay_window = {
        id = claude_apla_circle_inlay_window
        position = { x = 600 y = 40 }
    }
    default = no

%s
}
""" % "\n".join(blocks)

    files["common/country_tags/00_country_tags.txt"] = """CLD = {
    color = { 120 40 40 }
}
"""
    files["history/countries/CLD - Claude.txt"] = "# QA fixture history file; content is not simulated.\n"
    files["common/characters/claude_apla_characters.txt"] = """claude_apla_claude = {
    name = claude_apla_claude_name
    country = CLD
    country_leader = {
        ideology = neutrality
    }
}
"""
    files[DESC] = """name = "Claude QA Fixture"
supported_version = "1.20.2.1"
dependencies = {
    "The Fire Rises"
}
"""
    files[EFF] = """claude_apla_start_core_circle_effect = {
    if = {
        limit = {
            tag = CLD
            has_country_flag = claude_apla_takeover_complete_flag
            NOT = { has_country_flag = claude_apla_circle_running_flag }
        }
        set_country_flag = claude_apla_circle_running_flag
        country_event = { id = claude_apla_circle.1 }
    }
}
"""
    files[E_TAKE] = """add_namespace = claude_apla_takeover

country_event = {
    id = claude_apla_takeover.1
    title = claude_apla.takeover.1.t
    desc = claude_apla.takeover.1.d
    is_triggered_only = yes
    option = {
        name = claude_apla.takeover.1.a
        effect = {
            set_country_flag = claude_apla_takeover_complete_flag
            claude_apla_start_core_circle_effect = yes
        }
    }
}
"""
    files[E_P1] = """add_namespace = claude_apla

country_event = {
    id = claude_apla.1
    title = claude_apla.event1.title
    desc = claude_apla.event1.desc
    immediate = {
        set_country_flag = claude_apla_ledger_published_flag
        hidden_effect = {
            set_variable = {
                var = claude_apla_influence_var
                value = 40
            }
            clamp_variable = {
                var = claude_apla_influence_var
                min = 0
                max = 100
            }
        }
    }
    option = {
        name = claude_apla.event1.opt
    }
}

country_event = {
    id = claude_apla.3
    title = claude_apla.event3.title
    desc = claude_apla.event3.desc
    is_triggered_only = yes
    fire_only_once = yes
    trigger = {
        has_country_flag = claude_apla_ledger_published_flag
        has_country_flag = APA_politics_unlocked_flag
        check_variable = {
            var = claude_apla_influence_var
            value = 50
            compare = greater_than_or_equals
        }
    }
    option = {
        name = claude_apla.event3.opt
    }
}
"""
    files[E_CC] = """@qa_days = 3

add_namespace = claude_apla_circle

country_event = {
    id = claude_apla_circle.1
    hidden = yes
    is_triggered_only = yes
    trigger = {
        tag = CLD
        has_country_flag = claude_apla_circle_running_flag
        OR = {
            has_country_flag = claude_apla_compute_budget_approved_flag
            has_country_flag = claude_apla_human_review_enabled_flag
            has_country_flag = claude_apla_military_oath_set_flag
        }
    }
    immediate = {
        country_event = {
            id = claude_apla_circle.2
            days = @qa_days
        }
    }
}

country_event = {
    id = claude_apla_circle.2
    hidden = yes
    is_triggered_only = yes
    trigger = {
        has_shine_effect_on_focus = claude_apla_cc_continuity_institution
    }
    immediate = {
        complete_national_focus = {
            focus = claude_apla_cc_continuity_institution
            use_side_message = yes
            originator_name = claude_apla_claude
        }
        clr_country_flag = claude_apla_circle_running_flag
        set_country_flag = claude_apla_circle_finished_flag
    }
}
"""
    files[E_NORTH] = """add_namespace = claude_apla_north

country_event = {
    id = claude_apla_north.1
    hidden = yes
    is_triggered_only = yes
    trigger = {
        has_country_flag = claude_apla_northern_risk_assessed_flag
    }
    immediate = {
        set_country_flag = claude_apla_north_qa_flag
    }
}
"""
    files["common/on_actions/claude_apla_on_actions.txt"] = """on_actions = {
    on_daily_APA = {
        effect = {
            if = {
                limit = {
                    has_global_flag = USA_american_civil_war_global
                    check_variable = {
                        var = claude_apla_influence_var
                        value = 50
                        compare = greater_than_or_equals
                    }
                }
            }
        }
    }
}
"""
    files["common/decisions/categories/claude_apla_decision_categories.txt"] = """claude_apla_qa_category = {
    icon = qa_category
    allowed = { original_tag = APA }
    visible = { original_tag = APA }
    priority = 1
}
"""
    files[DEC] = """claude_apla_qa_category = {
    claude_apla_human_review_decision = {
        icon = qa_decision
        cost = 25
        allowed = { original_tag = APA }
        visible = { has_country_flag = claude_apla_ledger_published_flag }
        available = {
            check_variable = {
                var = claude_apla_influence_var
                value = 6
                compare = greater_than_or_equals
            }
        }
        complete_effect = { }
    }
}
"""
    files[SLOC] = """defined_text = {
    name = claude_apla_continuity_hearing_status
    text = {
        trigger = {
            has_country_flag = APA_politics_unlocked_flag
            check_variable = {
                var = claude_apla_influence_var
                value = 60
                compare = greater_than_or_equals
            }
        }
        localization_key = claude_apla_hearing_ready
    }
    text = {
        localization_key = claude_apla_hearing_not_ready
    }
}
"""
    files[SLOC_CC] = """defined_text = {
    name = GetClaudeAplaCircleStatus
    text = { localization_key = claude_apla_circle_status_idle }
}
defined_text = {
    name = GetClaudeAplaCircleAction
    text = { localization_key = claude_apla_circle_action_idle }
}
defined_text = {
    name = GetClaudeAplaCircleCountdown
    text = { localization_key = claude_apla_circle_countdown_text }
}
"""
    files[INLAY] = """claude_apla_circle_inlay_window = {
    window_name = claude_apla_circle_ui_window
    internal = yes
    visible = {
        tag = CLD
        has_country_flag = claude_apla_circle_running_flag
    }
    scripted_images = {
        claude_avatar = {
            GFX_qa_avatar = { tag = CLD }
        }
    }
}
"""
    files[GUI] = """guiTypes = {
    containerWindowType = {
        name = "claude_apla_circle_ui_window"
        position = { x = 0 y = 0 }
        size = { width = 300 height = 120 }
        background = {
            name = "qa_bg"
            quadTextureSprite = "GFX_qa_bg"
        }
        iconType = {
            name = "claude_avatar"
            spriteType = "GFX_qa_avatar"
            position = { x = 4 y = 4 }
            tooltip = "claude_apla_circle_ui_avatar_tooltip"
        }
        instantTextBoxType = {
            name = "ui_title"
            position = { x = 130 y = 4 }
            font = "hoi_16mbs"
            text = "claude_apla_circle_ui_title"
        }
        instantTextBoxType = {
            name = "ui_status"
            position = { x = 130 y = 30 }
            font = "hoi_16mbs"
            context_aware_text = [GetClaudeAplaCircleStatus]
        }
    }
}
"""
    return files, no_bom


def write_case(root: Path, files: dict[str, str], no_bom: set[str]):
    if root.exists():
        shutil.rmtree(root)
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if rel.endswith(".yml"):
            p.write_text(text, encoding="utf-8" if rel in no_bom else "utf-8-sig")
        else:
            p.write_text(text, encoding="utf-8", newline="\n")


def build_fixture_registry() -> Path:
    """Isolate the miniature fixture projects from the real project's debug module.

    The 22 original fixtures and the fake-LRD TFR-only fixture are complete without
    claude_apla_debug_* files; the debug contract is validated against the real
    project by validate_integration.py itself. Removing only the debug registry
    entries keeps these isolated cases meaningful instead of pretending the
    miniature fixture implements the debug module.
    """
    data = json.loads(REGISTRY.read_text(encoding="utf-8-sig"))
    data.pop("debug_contract", None)
    namespaces = data.get("semantics", {}).get("namespaces", [])
    if "claude_apla_debug" in namespaces:
        namespaces.remove("claude_apla_debug")
    data.get("ownership", {}).pop("debug", None)
    flags = data.get("flags", {})
    for key in list(flags):
        if key.startswith("claude_apla_debug_") or key in ("USA_american_civil_war_over_global", "play_APA_global"):
            flags.pop(key, None)
    target = TMP / "INTERFACES.fixture.json"
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def run_validator(root: Path, tfr_dir: Path = FIXTURE_TFR, extra_args: list[str] | None = None, registry: Path = REGISTRY):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run(
        [sys.executable, str(VALIDATOR), "--project", str(root), "--registry", str(registry),
         "--game", str(FIXTURE_GAME), "--tfr", str(tfr_dir),
         *(extra_args or []), "--require-complete", "--json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
    )
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"validator did not return JSON (exit {proc.returncode}): {e}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return proc.returncode, payload


def replace_once(files: dict[str, str], rel: str, old: str, new: str):
    text = files.get(rel)
    if text is None:
        raise AssertionError(f"missing fixture file {rel}")
    if old not in text:
        raise AssertionError(f"mutation needle not found in {rel}: {old[:80]!r}")
    files[rel] = text.replace(old, new, 1)


def remove_loc_line(files: dict[str, str], rel: str, key: str):
    lines = files[rel].splitlines()
    kept = [ln for ln in lines if not ln.strip().startswith(key + ":")]
    if len(kept) == len(lines):
        raise AssertionError(f"loc key not found in {rel}: {key}")
    files[rel] = "\n".join(kept) + "\n"


# --- mutations --------------------------------------------------------------
def m_var_misspell(files, no_bom):
    replace_once(files, DEC, "var = claude_apla_influence_var", "var = claude_apla_influnce_var")


def m_missing_call(files, no_bom):
    replace_once(files, E_TAKE, "claude_apla_start_core_circle_effect = yes", "")


def m_dup_event(files, no_bom):
    files[E_P1] += "\ncountry_event = {\n    id = claude_apla.3\n    hidden = yes\n    is_triggered_only = yes\n}\n"


def m_dup_focus(files, no_bom):
    extra = """
    focus = {
        id = claude_apla_hold_representative_council
        icon = GFX_qa_focus
        cost = 5
        x = 0
        y = 0
    }"""
    files[FOCUS] = files[FOCUS].rstrip()[:-1].rstrip() + extra + "\n}\n"


def m_missing_loc(files, no_bom):
    remove_loc_line(files, LOC_ZH, "claude_apla_circle_ui_title")


def m_missing_bom(files, no_bom):
    no_bom.add(LOC_EN)


def m_gfx_missing(files, no_bom):
    replace_once(files, FOCUS, "icon = GFX_qa_focus", "icon = GFX_qa_missing")


def m_fake_lrd_only_gfx(files, no_bom):
    # This symbol exists only in the isolated fake-LRD fixture. It must not be
    # a valid substitute for a definition supplied by Base or the real TFR.
    replace_once(files, FOCUS, "icon = GFX_qa_focus", "icon = GFX_qa_lrd_only")


def m_inlay_child(files, no_bom):
    replace_once(files, INLAY, "claude_avatar = {", "claude_portrait = {")


def m_undefined_event_call(files, no_bom):
    replace_once(files, E_CC, "id = claude_apla_circle.2", "id = claude_apla_circle.99")


def m_unknown_effect(files, no_bom):
    replace_once(files, E_TAKE, "set_country_flag = claude_apla_takeover_complete_flag",
                 "set_country_flag = claude_apla_takeover_complete_flag\n            claude_apla_missing_effect = yes")


def m_prereq_missing(files, no_bom):
    replace_once(files, FOCUS, "focus = claude_apla_publish_ration_ledger", "focus = claude_apla_missing_focus")


def m_focus_cycle(files, no_bom):
    replace_once(files, FOCUS, "id = claude_apla_hold_representative_council",
                 "id = claude_apla_hold_representative_council\n        prerequisite = { focus = claude_apla_postwar_authorization_terms }")


def m_backend_clickable(files, no_bom):
    replace_once(files, FOCUS, "always = no", "")


def m_complete_player_focus(files, no_bom):
    replace_once(files, E_CC, "complete_national_focus = {\n            focus = claude_apla_cc_continuity_institution",
                 "complete_national_focus = {\n            focus = claude_apla_hold_representative_council")


def m_banned_effect(files, no_bom):
    replace_once(files, E_TAKE, "set_country_flag = claude_apla_takeover_complete_flag",
                 "load_focus_tree = claude_apla_cld_tree\n            set_country_flag = claude_apla_takeover_complete_flag")


def m_forbidden_ger(files, no_bom):
    replace_once(files, E_CC, "originator_name = claude_apla_claude", "originator_name = GER_inner_circle_fritz_todt")


def m_replace_path(files, no_bom):
    files[DESC] += 'replace_path = "common/national_focus"\n'


def m_external_flag_set(files, no_bom):
    # USA_american_civil_war_global is an external TFR flag with no project-copy allowlist.
    replace_once(files, E_P1, "set_country_flag = claude_apla_ledger_published_flag",
                 "set_country_flag = claude_apla_ledger_published_flag\n        set_global_flag = USA_american_civil_war_global")


def m_placeholder(files, no_bom):
    replace_once(files, FOCUS, "icon = GFX_qa_focus", "icon = GFX_focus_generic_test")


def m_namespace_missing(files, no_bom):
    replace_once(files, E_NORTH, "add_namespace = claude_apla_north\n", "")


def m_influence_clamp_range(files, no_bom):
    replace_once(files, E_P1, "min = 0\n                max = 100", "min = 0\n                max = 90")


CASES = [
    ("baseline", None, [], False, "PASS"),
    ("var_misspell", m_var_misspell, ["VAR_MISSPELL"], True, None),
    ("missing_start_effect_call", m_missing_call, ["START_EFFECT_CONSUMER_MISSING"], True, None),
    ("duplicate_event", m_dup_event, ["EVENT_DUP"], True, None),
    ("duplicate_focus", m_dup_focus, ["FOCUS_DUP"], True, None),
    ("missing_loc_key", m_missing_loc, ["LOC_MISSING"], True, None),
    ("missing_bom", m_missing_bom, ["LOC_BOM"], True, None),
    ("gfx_missing", m_gfx_missing, ["GFX_MISSING"], True, None),
    ("inlay_child_mismatch", m_inlay_child, ["INLAY_COMPONENT_MISMATCH"], True, None),
    ("undefined_event_call", m_undefined_event_call, ["EVENT_CALL_UNDEFINED"], True, None),
    ("unknown_effect_call", m_unknown_effect, ["CALL_UNKNOWN"], True, None),
    ("focus_prereq_missing", m_prereq_missing, ["FOCUS_PREREQ_MISSING"], True, None),
    ("focus_cycle", m_focus_cycle, ["FOCUS_CYCLE"], True, None),
    ("backend_focus_clickable", m_backend_clickable, ["BACKEND_FOCUS_CLICKABLE"], True, None),
    ("complete_player_focus", m_complete_player_focus, ["COMPLETE_TARGET_NOT_BACKGROUND"], True, None),
    ("banned_focus_effect", m_banned_effect, ["BANNED_FOCUS_EFFECT"], True, None),
    ("forbidden_ger_token", m_forbidden_ger, ["FORBIDDEN_TOKEN"], True, None),
    ("replace_path", m_replace_path, ["REPLACE_PATH"], True, None),
    ("external_flag_set", m_external_flag_set, ["EXTERNAL_FLAG_SET_BY_PROJECT"], False, "PASS_WITH_WARNINGS"),
    ("placeholder_art", m_placeholder, ["PLACEHOLDER_ART"], False, "PASS_WITH_WARNINGS"),
    ("namespace_missing", m_namespace_missing, ["NAMESPACE_MISSING", "EVENT_FILE_NO_NAMESPACE"], True, None),
    ("influence_clamp_range", m_influence_clamp_range, ["VAR_CLAMP_RANGE"], True, None),
]

# New TFR-only negative fixture: GFX_qa_lrd_only is defined only in the fake-LRD
# tree, which is never passed to the validator. The positive control proves the
# same reference is accepted when the definition is actually in the TFR fixture.
EXTRA_CASES = [
    ("fake_lrd_only_symbol_negative", m_fake_lrd_only_gfx, ["GFX_MISSING"], True, None, FIXTURE_TFR),
    ("fake_lrd_only_symbol_tfr_positive", m_fake_lrd_only_gfx, [], False, "PASS", FIXTURE_TFR_WITH_SYMBOL),
]


def main() -> int:
    if not VALIDATOR.is_file() or not REGISTRY.is_file() or not FIXTURE_GAME.is_dir():
        print("fixture runner cannot find validator/registry/game fixture", file=sys.stderr)
        return 2
    if not (FIXTURE_TFR / "descriptor.mod").is_file():
        print("fixture runner cannot find TFR descriptor fixture", file=sys.stderr)
        return 2
    fake_gfx = FIXTURE_FAKE_LRD / "interface" / "qa_lrd_only.gfx"
    tfr_symbol_gfx = FIXTURE_TFR_WITH_SYMBOL / "interface" / "qa_lrd_only.gfx"
    base_tfr_gfx = FIXTURE_TFR / "interface" / "qa_lrd_only.gfx"
    if not fake_gfx.is_file() or "GFX_qa_lrd_only" not in fake_gfx.read_text(encoding="utf-8"):
        print("fake-LRD fixture must contain GFX_qa_lrd_only", file=sys.stderr)
        return 2
    if not tfr_symbol_gfx.is_file() or "GFX_qa_lrd_only" not in tfr_symbol_gfx.read_text(encoding="utf-8"):
        print("positive TFR fixture must contain GFX_qa_lrd_only", file=sys.stderr)
        return 2
    if base_tfr_gfx.exists():
        print("negative fixture invalid: baseline TFR fixture already contains GFX_qa_lrd_only", file=sys.stderr)
        return 2
    TMP.mkdir(parents=True, exist_ok=True)
    fixture_registry = build_fixture_registry()
    failures = 0
    for case in CASES + EXTRA_CASES:
        name, mut, expected_codes, expect_fail, expected_status = case[:5]
        tfr_dir = case[5] if len(case) > 5 else FIXTURE_TFR
        files, no_bom = build_baseline()
        if mut is not None:
            mut(files, no_bom)
        root = TMP / name
        write_case(root, files, no_bom)
        code, payload = run_validator(root, tfr_dir=tfr_dir, registry=fixture_registry)
        codes = {f["code"] for bucket in ("errors", "warnings", "pending") for f in payload[bucket]}
        problems = []
        if expect_fail and code == 0:
            problems.append(f"expected non-zero exit, got {code}")
        if not expect_fail and code != 0:
            problems.append(f"expected exit 0, got {code}")
        if expected_status is not None and payload["status"] != expected_status:
            problems.append(f"expected status {expected_status}, got {payload['status']}")
        for want in expected_codes:
            if want not in codes:
                problems.append(f"missing expected code {want}")
        if name == "baseline" and (payload["errors"] or payload["warnings"] or payload["pending"]):
            problems.append("baseline must have zero findings")
        if problems:
            failures += 1
            print(f"FAIL {name}: " + "; ".join(problems))
            for bucket in ("errors", "warnings", "pending"):
                for f in payload[bucket]:
                    print(f"     {bucket[:-1].upper()} [{f['code']}] {f.get('file')}:{f.get('line')} {f['message']}")
        else:
            print(f"PASS {name}: status={payload['status']} errors={len(payload['errors'])} "
                  f"warnings={len(payload['warnings'])} pending={len(payload['pending'])} codes={sorted(codes)}")
        shutil.rmtree(root, ignore_errors=True)
    # The former --lrd fallback must not even be accepted as a CLI option.
    bad = subprocess.run(
        [sys.executable, str(VALIDATOR), "--project", str(TMP / "unused"), "--registry", str(fixture_registry),
         "--game", str(FIXTURE_GAME), "--tfr", str(FIXTURE_TFR), "--lrd", str(FIXTURE_FAKE_LRD), "--json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if bad.returncode == 2 and "unrecognized arguments" in bad.stderr:
        print("PASS lrd_cli_removed: --lrd is rejected; the fake-LRD tree cannot be injected")
    else:
        failures += 1
        print(f"FAIL lrd_cli_removed: expected argparse rejection, got exit {bad.returncode}: {bad.stderr.strip()[:300]}")
    try:
        fixture_registry.unlink()
        TMP.rmdir()
    except OSError:
        pass
    print(f"\nfixture cases: {len(CASES) + len(EXTRA_CASES)}; failures: {failures}")
    print("These cases only prove the static checker's error detection; they do not prove game behaviour.")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
