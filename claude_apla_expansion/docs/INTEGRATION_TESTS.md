# Cross-module integration QA — claude_apla_expansion

Owner: Integration QA. The QA workstream owns this file, `docs/INTERFACES.json`,
`docs/ART_MANIFEST.json`, `README.md`, `TASK_PLAN.md`, `tools/validate_integration.py`,
`tools/fixtures/qa/**`, and the existing scoped validators; functional module scripts and the two
descriptors are owned by their respective implementation tasks. Current validation is TFR-only.

## 1. What the static tool can and cannot prove

`tools/validate_integration.py` is a **static** cross-module checker. It strips comments, tokenises
Clausewitz-style `txt/gui/gfx` script into a small structural tree and indexes identifiers/contracts
across the whole project. It is deliberately not a mini game engine.

It can prove (for the checked files):

- exactly-one declarations for the successor tag, its country-history file, the actor character,
  the CLD focus tree and the core-circle start effect;
- cross-module callers/definitions match: scripted effects/triggers, events, focus references,
  ideas, scripted-localisation functions, GUI/inlay names and components;
- focuses used as real background rows exist, prerequisites exist with no cycle, registered player
  focuses are not permanently disabled and registered Claude focuses are permanently unclickable;
- every `complete_national_focus` target is a registered background focus, never a player focus;
- forbidden focus-changing effects are absent (the one intentional APA→CLD tree load is allowlisted
  by file+tree+keep_completed);
- event namespaces are isolated, event IDs are unique, and every referenced event exists in the project or (for external TFR references) in the real TFR `events/` tree; unknown external events are errors, not a blank allowlist;
- localisation: every referenced new key exists in both English and Simplified Chinese, all yml
  files carry UTF-8 BOM and the right header, no duplicate keys, EN/ZH parity, project prefix;
- referenced GFX sprites exist in project + Base game + TFR interface gfx;
  texture paths in project-owned gfx files exist. There is no LRD root or fallback;
- Art manifest classification: own GFX→texture mappings and approved-reuse GFX→texture→source
  mappings are cross-checked against actual `.gfx` files at the declared `definition_root` and
  `texture_root` (TFR or BASE); only verified approved reuse is excluded from placeholder warnings;
- no vanilla-GER inner-circle/DLC hardcoding and no replace_path;
- DEBUG contract: category/decision gates are evaluated for a human USA 2020 opening with no civil-war
  flags, no APA/CLD and no debug markers; decision cost is 0, AI must be excluded, pending-flag
  re-entry and confirm/cancel semantics are checked, pre-confirm effects are restricted to the
  pending flag + confirmation event, and debug scripts cannot directly set progression flags or
  complete focuses. Unknown trigger constructs in these gates are reported as unproven, never true;
- DEBUG on_daily_APA callback is guarded by a confirmed pending global and is inert without one;
  normal scripts may not reference the debug namespace;
- registered flags/variables have producers and consumers, flags read but never written are
  reported, influence variable spelling/range/clamp are guarded, flags marked external are checked,
  registry thresholds are present (hearing 60, identity event 50, human review 6);
- current placeholder-art references are listed as an **unfinished warning** (not as completed art).

It cannot prove: event trigger scope at runtime, engine parsing/loading, index validity, complete
wartime inheritance, AI-only/human-only actor semantics, exactly-once semantics at runtime, visible
GUI layout, save/load persistence/duplication, uninterrupted player focus progress, whether a
national war ends, or whether the north settlement behaves correctly. Those remain **untested**
until a real fresh-save run. No source inspection here may be reported as a successful test.

### Rules that are intentionally not enforced

- Not every flag needs localisation. Marker/tracker flags are allowed and set-only flags are not
  errors (static code cannot distinguish an intentional marker from a typo; typos on the read side
  are still errors).
- Real TFR effects/triggers do not need project definitions; external event references are
  resolved against real TFR `events/` (not a hardcoded list). Only `claude_apla_*` item keys and
  registered interface IDs are resolved as project definitions; state/ideology/trigger/tag source
  proofs for takeover/debug are checked against real TFR files.
- CLD is **not** required to continue APA's opening decisions. After act one those decisions
  disappear by design; the influence variable and relevant flags are explicitly copied/handled by
  the takeover module.

## 2. Commands

From the project root:

```powershell
# development run: pending items are listed but do not fail the command
python tools\validate_integration.py --project .

# final gate: pending items are failures too
python tools\validate_integration.py --project . --require-complete

# machine-readable output
python tools\validate_integration.py --project . --require-complete --json

# checker self-test (writes only under tools/fixtures/qa/_tmp, then removes it)
python tools\fixtures\qa\run_fixture_tests.py
```

Optional roots: `--game`, `--tfr`, `--registry`. Defaults are the local HOI4 1.20.2.1 install,
TFR 3350890356 and this project's `docs/INTERFACES.json`. There is no `--lrd` option; passing it is
an argument error. The TFR root must carry the real TFR descriptor (`name = "The Fire Rises"`,
`remote_file_id = "3350890356"`).

Scoped script validators (PS 5.1 needs UTF-8 BOM, which these scripts carry):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\validate_phase1.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\validate_takeover.ps1
node tools\validate_core_circle.mjs
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\claude_apla_north_validate.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\claude_apla_debug_validate.ps1
```

The last line is the debug module's independent, read-only source-inspection validator
(the QA integration validator also checks the cross-module debug contract).
### Layers and status

| Layer | Meaning |
|---|---|
| errors | A real conflict/typo/missing reference in checked-in code. Must be fixed. |
| warnings | Review/incomplete items: placeholder art, non-required tag loc keys, external-flag copies, etc. Warnings do not block the command, but placeholder art means artwork is **not done**. |
| pending | An interface/module piece has not been written yet. Only acceptable before the main agent announces module completion. With `--require-complete` pending fails the command. |

| Status | Exit | Meaning |
|---|---|---|
| `PASS` | 0 | errors=0, warnings=0, pending=0. Static checks only; engine behaviour still untested. |
| `PASS_WITH_WARNINGS` | 0 | errors=0, pending=0, warnings>0. With placeholder art this is **not** a completed-integration claim. |
| `INCOMPLETE` | 0 (dev) / 1 (strict) | errors=0 but pending>0. Never report as PASS. |
| `FAIL` | 1 | errors>0. |

## 3. Interface registry (`docs/INTERFACES.json`)

The registry is the single source of truth for cross-module IDs. Functional DPs must not silently
rename them. The current semantic bindings:

| Meaning | ID / value | Contract notes |
|---|---|---|
| successor TAG | `CLD` | Real country, player switches to it; not a cosmetic tag |
| actor character | `claude_apla_claude` | defined in `common/characters/`; used as `originator_name` |
| focus tree | `claude_apla_cld_tree` | exactly one tree; 6 player + 6 background focuses are listed in `focus_list` |
| takeover flag | `claude_apla_takeover_complete_flag` | country flag on CLD, **not** global; set by takeover, read by starter |
| starter | `claude_apla_start_core_circle_effect` | defined once, called once from takeover |
| influence variable | `claude_apla_influence_var` | 0..100, explicit copy to CLD; forbidden alias `claude_apla_influence` |
| ledger flag | `claude_apla_ledger_published_flag` | phase 1 producer, later phase/event reader |
| California gate | `APA_politics_unlocked_flag` | external TFR flag (country), set by real TFR `apla.22`; takeover may copy it to CLD guarded by `has_country_flag` |
| budget flag | `claude_apla_compute_budget_approved_flag` | player focus → Claude budget focus |
| human review flag | `claude_apla_human_review_enabled_flag` | player focus → Claude execution |
| human review minimum influence | 6 | checked in phase 1 decision (threshold check) |
| northern risk flag | `claude_apla_northern_risk_assessed_flag` | Claude focus → north module |
| military oath flag | `claude_apla_military_oath_set_flag` | player focus → Claude chain |
| event namespaces | `claude_apla`, `claude_apla_takeover`, `claude_apla_circle`, `claude_apla_north` | exactly one namespace per events file; one registration each |
| inlay window | `claude_apla_circle_inlay_window` | focus-tree inlay; window `claude_apla_circle_ui_window` |
| thresholds | hearing 60, identity event 50, human review 6 | checked against the registry via `threshold_checks` |

Additional contracts in the registry:

- `focus_list`: six player focuses and six Claude-only focuses. The six Claude focuses must have
  `available = { ... always = no ... }`; the player ones must not be permanently disabled.
- `banned_focus_effects`: `uncomplete_national_focus`, `set_focus`, `clear_focus`, `cancel_focus`.
- `load_focus_tree_allowlist`: the single allowlisted call is the APA→CLD switch in
  `common/scripted_effects/claude_apla_takeover_scripted_effects.txt` for tree
  `claude_apla_cld_tree` with `keep_completed = no`. Background/core-circle code may not load,
  clear or uncomplete focuses.
- `complete_national_focus` targets must be registered background focuses; `unlock_national_focus`
  may never target a background focus.
- `external flags`: `APA_politics_unlocked_flag` and `USA_american_civil_war_global` need a reader,
  not a project producer. The California gate has `allow_project_copy: true` because the takeover
  conditionally copies it to CLD; that is not a fabricated console flag.
- `behavior_contracts`: human-only/once identity action, unified vs war_over expansion stop,
  hearing remedy when unified below 60, no need to continue APA decisions in CLD, North layering
  (local military victory vs formal territorial victory; no forced peace; third-party capture not
  counted), and player-focus protection.
- `forbidden_content_tokens`: GER inner-circle ids, `focus_GER_`, `GER_ascension_of_`,
  `Gotterdammerung` and `has_dlc`. Ordinary vanilla idea IDs (e.g. `GER_*_law`) that are copied
  only when APA holds them are migration data, not hardcoded GER implementation, and are not
  flagged.
- `placeholder_gfx_patterns`: generic art still referenced is reported as `PLACEHOLDER_ART`
  warning **only when it is not covered by a cross-verified `docs/ART_MANIFEST.json`
  approved_reuse entry**. Legitimate original-art bindings and approved reuse are not treated as
  unfinished art. The validator reads the manifest; it never trusts `approved: true` alone (see
  §9 Art manifest cross-check).

If an interface changes, update this registry, the script, and rerun both commands. The fixture
self-test uses the real registry, so it also proves the registry still matches the baseline shape.

## 4. What the checker covers (error/warning codes)

- **Uniqueness**: `TAG_MISSING/DUP`, `HISTORY_MISSING/DUP`, `ACTOR_MISSING/DUP`,
  `FOCUS_TREE_MISSING/DUPLICATE/ID_MISMATCH`, `START_EFFECT_MISSING/DUP`,
  `START_EFFECT_CONSUMER_MISSING`, `INLAY_MISSING`, `GUI_WINDOW_MISSING`.
- **References**: `CALL_UNKNOWN` (unknown `claude_apla_*` scripted function key with close-match hint),
  `EVENT_CALL_UNDEFINED`, `EVENT_DUP`, `FOCUS_REF_UNDEFINED`, `FOCUS_PREREQ_MISSING`,
  `FOCUS_CYCLE`, `IDEA_REF_UNDEFINED`, `ACTOR_REF_UNKNOWN`, `GUI_FUNC_UNDEFINED`,
  `LOC_FUNC_UNDEFINED`.
- **Dual track guards**: `BACKEND_FOCUS_CLICKABLE`, `PLAYER_FOCUS_DISABLED`,
  `COMPLETE_TARGET_NOT_BACKGROUND`, `BANNED_FOCUS_EFFECT`, `UNLOCK_BACKGROUND_FOCUS`.
- **Events/namespaces**: `EVENT_DUP`, `NAMESPACE_MISSING/DUP/UNREGISTERED`,
  `EVENT_FILE_NO_NAMESPACE`, `EVENT_FILE_MULTI_NAMESPACE`, `EVENT_NS_MISMATCH`,
  `NAMESPACE_OUTSIDE_EVENTS`.
- **GUI/inlay**: `INLAY_COMPONENT_MISMATCH` (scripted_images/buttons/progressbars key must be a
  direct child of the GUI window), `INLAY_WINDOW_UNDEFINED`, `GUI_DUP_WINDOW`,
  `GUI_FUNC_UNDEFINED`.
- **Localisation**: `LOC_MISSING`, `LOC_PARITY`, `LOC_DUP`, `LOC_BOM`, `LOC_HEADER`,
  `LOC_PREFIX` (warning), `TAG_LOC_MISSING` (pending), `TAG_LOC_RECOMMENDED` (warning).
- **GFX**: `GFX_MISSING`, `GFX_TEXTURE_MISSING`, `GFX_INDEX_EMPTY`,
  `PLACEHOLDER_ART` (warning, counts distinct referenced placeholder sprites not covered by
  cross-verified approved reuse).
- **Art manifest**: `ART_MANIFEST_INVALID`, `ART_MANIFEST_SCHEMA`,
  `ART_MANIFEST_BINDING_PENDING`, `ART_MANIFEST_TEXTURE_MISSING`, `ART_BINDING_GFX_MISSING`,
  `ART_BINDING_TEXTURE_MISSING`, `ART_BINDING_TEXTURE_MISMATCH`, `ART_REUSE_NOT_APPROVED`,
  `ART_REUSE_GFX_MISSING`, `ART_REUSE_UNUSED`, `ART_REUSE_TEXTURE_MISSING`,
  `ART_REUSE_SOURCE_MISSING`, `ART_REUSE_MAPPING_MISMATCH`.
- **Flags/variables**: `FLAG_PRODUCER_MISSING`, `FLAG_CONSUMER_MISSING`,
  `FLAG_READ_NO_PRODUCER`, `EXTERNAL_FLAG_SET_BY_PROJECT`, `VAR_PRODUCER_MISSING`,
  `VAR_CONSUMER_MISSING`, `VAR_READ_NO_PRODUCER`, `VAR_SET_NO_READ`, `VAR_MISSPELL`,
  `VAR_CLAMP_RANGE`, `VAR_OUT_OF_RANGE`, `VAR_UNCLAMPED_CHANGE` (warning),
  `THRESHOLD_FILE_MISSING/BLOCK_MISSING/MISMATCH`.
- **Hardcoding/dependencies**: `FORBIDDEN_TOKEN`, `REPLACE_PATH`, `PARSE_ERROR`.
- **Project hygiene**: `DESCRIPTOR_MISSING` (pending), `LOC_DIR_MISSING/EMPTY` (pending).

Indexing notes: own `.gfx` texture paths are checked against project, Base game and TFR roots;
external GFX names are looked up in project, Base game interface and TFR interface `.gfx`.
Resolution prefers TFR over Base where both exist. No DLC folder, other mod root or fallback is read. If roots are wrong the tool reports `GFX_INDEX_EMPTY` and floods
`GFX_MISSING` rather than silently passing. A real TFR root is identified from its descriptor
(name `The Fire Rises`, workshop id `3350890356`).

TFR-only/DEBUG additions include `DESCRIPTOR_TFR_ONLY`, `TFR_ROOT_MISSING`,
`TFR_DESCRIPTOR_MISSING/MISMATCH`, `ART_REUSE_DEFINITION_ROOT`, `ART_REUSE_TEXTURE_ROOT`,
`ART_REUSE_SOURCE_MISSING`, `ART_REUSE_TEXTURE_MISSING`, and the `DEBUG_*` codes
(`DEBUG_OPENING_GATE`, `DEBUG_AI_GATE`, `DEBUG_PRE_CONFIRM_EFFECT`, `DEBUG_REENTRY`,
`DEBUG_CONFIRM_*`, `DEBUG_CANCEL_EFFECT`, `DEBUG_CONFIRM_OPTIONS`, `DEBUG_FORBIDDEN_EFFECT`,
`DEBUG_GLOBAL_WRITE`, `DEBUG_ON_ACTION`, `DEBUG_CONTAINMENT`, `DEBUG_TFR_*`).

## 5. Fixture self-test

`tools/fixtures/qa/run_fixture_tests.py` builds a minimal isolated mod in
`tools/fixtures/qa/_tmp/<case>`, writes an isolated registry derived from the real one with only
the debug-module contract/entries removed (the miniature fixtures do not implement that module),
runs the checker with `--require-complete` against a TFR descriptor fixture and a tiny fixture game
gfx root, checks the JSON result, then removes the case. It never reads or writes the real
project's functional files. The real project is checked against the full registry, including the
debug contract, by `validate_integration.py`.

Result of the latest run (this session): **24 cases, 0 failures**; baseline = `PASS` with zero
errors/warnings/pending. The original 22 cases remain. New cases:

| Case | Expected / caught by |
|---|---|
| fake-LRD-only symbol negative | `GFX_MISSING` (symbol exists only in the isolated fake-LRD tree, never passed) |
| same symbol positive control | `PASS` only when the definition is in the TFR fixture |
| removed `--lrd` CLI | argument rejection (exit 2, unrecognised argument) |

Mutations that must fail (and did):

| Case | Caught by (at least) |
|---|---|
| variable interface misspelling | `VAR_MISSPELL`, `VAR_READ_NO_PRODUCER`, threshold mismatch |
| missing start-effect call | `START_EFFECT_CONSUMER_MISSING` (pending under strict mode) |
| duplicate event id | `EVENT_DUP` |
| duplicate focus id | `FOCUS_DUP` |
| missing EN+ZH key | `LOC_MISSING`, `LOC_PARITY` |
| missing UTF-8 BOM | `LOC_BOM` |
| missing GFX name | `GFX_MISSING` |
| inlay child key ≠ GUI direct child | `INLAY_COMPONENT_MISMATCH` |
| call to undefined event | `EVENT_CALL_UNDEFINED` |
| unknown scripted-effect key | `CALL_UNKNOWN` |
| focus prerequisite missing | `FOCUS_PREREQ_MISSING` |
| focus prerequisite cycle | `FOCUS_CYCLE` |
| background focus made clickable | `BACKEND_FOCUS_CLICKABLE` (+ complete-target guard) |
| completing a player focus | `COMPLETE_TARGET_NOT_BACKGROUND` |
| banned focus effect | `BANNED_FOCUS_EFFECT` |
| GER inner-circle token | `FORBIDDEN_TOKEN` |
| replace_path | `REPLACE_PATH` |
| setting an external flag without copy allowance | `EXTERNAL_FLAG_SET_BY_PROJECT` (warning) |
| generic placeholder GFX | `PLACEHOLDER_ART` (warning) |
| missing namespace declaration | `NAMESPACE_MISSING`, `EVENT_FILE_NO_NAMESPACE`, `EVENT_NS_MISMATCH` |
| influence clamp range changed | `VAR_CLAMP_RANGE` |

These cases only prove the checker's error detection and the registry's baseline shape. They are
**not** game-behaviour evidence and must never be reported as such. The fixtures have no
`ART_MANIFEST.json`; the manifest cross-check and the DEBUG contract are exercised on the real
project (they cannot be validated by the miniature fixture baseline). The fake-LRD tree is an
isolated negative fixture, not an installed dependency.

## 6. Manual fresh-save acceptance checklist

All rows below are **待测 / untested** until a real game run on the stated build records evidence.
Use a fresh save for every acceptance run; record Base version, TFR version, TFR→submod load
order and submod version. Two passes are expected: **normal playthrough** and the controlled
**debug button path** in §7 (only where that path is applicable). Static PASS cannot substitute for
any row. The two-mod playset is TFR + this extension only.

**First-version scope:** normal play supports the flow in which a human controls APA **from the
American civil war outbreak** (opening events/decisions start inside APA). Old flows that enter
after `war_over` or switch mid-way are **out of scope and untested**. Separately, the DEBUG
buttons are intended to be clickable from a fresh 2020 human USA start for controlled testing;
this is not natural-route evidence. There is currently **no engine PASS record** and
`in_game_verified` remains false.

### 6.1 Takeover comparison (before → after)

Before triggering the hearing, record the APA baseline. After confirming the hearing and the
successor event, record the same fields for CLD. Use debug tooltips/screenshots. Note any value
that cannot be observed.

| ID | Check | Procedure / expected evidence | Result |
|---|---|---|---|
| TAK-01 | Real successor country, player switch | Player remains in control after switch; CLD exists as a real country; APA is extinguished only after the player is CLD; not a cosmetic rename; no extra TAG appears. | 待测 |
| TAK-02 | States and cores | Compare all APA-owned and APA-controlled states before/after: CLD owns/controls them; capital correct; occupied non-owned states keep their controller change; no orphan/duplicated states; core set matches design. | 待测 |
| TAK-03 | Army / navy / air and stockpiles | Divisions, ships, air wings, equipment stockpiles and orders move without disappearing or duplicating; no over-capacity/deleted units; count before vs after. | 待测 |
| TAK-04 | Generals, admirals, country leadership | Unit leaders separate from the country leader transfer; Claude becomes the active leader; the old APA leader does not wrongly follow into CLD; traits/assignments intact. | 待测 |
| TAK-05 | Technology, research, ideas/laws | Technologies and research state carry over; only whitelisted laws/ideas are copied (APA-specific/phase-1/ZZZ excluded); no illegal duplicate ideas. | 待测 |
| TAK-06 | Wars and factions | Wars continue; no forced peace; CLD inherits the relevant wars/faction relationships; no unintended new war or peace; check when the wider US war is still running. | 待测 |
| TAK-07 | AI and ownership of player country | CLD is player-controlled (is_ai = no) after the switch; other AI countries continue acting; no AI takeover of the player or of CLD. | 待测 |
| TAK-08 | Names, flag, ruler and tree | CLD country name/adj/def and flag display; Claude is visibly Claude (not Anthropic) in UI and loc; the CLD tree is loaded with completed APA focuses not carried over. | 待测 |

### 6.2 Same-country dual track (player focus + Claude background focus)

| ID | Check | Procedure / expected evidence | Result |
|---|---|---|---|
| FOC-01 | Player can start a normal focus | In CLD, select any registered player focus from the normal focus UI; it starts and advances normally. | 待测 |
| FOC-02 | Claude background focus really advances | The background chain starts by itself after takeover (event chain, not manual click); a real Claude focus shows shine and later a completion side message whose originator is Claude. | 待测 |
| FOC-03 | Player focus is not cleared/replaced | While a Claude focus is worked on, the player's selected focus keeps its progress and completes normally; no clear/replace, no lost progress, no duplicate reward. | 待测 |
| FOC-04 | Background focuses cannot be clicked | Hovering a Claude background focus shows the backend-only tooltip and it cannot be started manually; player focus nodes remain clickable. | 待测 |
| FOC-05 | Sequence and pause | The six Claude focuses progress in the designed order; a pause/no-shine case leaves the player UI responsive and does not silently finish anything. | 待测 |
| FOC-06 | Single chain, no load double-schedule | Save/load, focus completion and the next event do not restart the chain or produce duplicate side messages; only one background focus is in progress at a time. | 待测 |
| FOC-07 | No prohibited shortcuts used | Acceptance run did not use Focus.AutoComplete / Focus.NoChecks / Focus.IgnorePrerequisites, console complete_national_focus, or console focus-completion flags for the background track. | 待测 |

### 6.3 Inlay UI

Prereq: take a screenshot while a Claude focus is actively shining; also inspect a paused/idle
state.

| ID | Check | Procedure / expected evidence | Result |
|---|---|---|---|
| UI-01 | Window appears for CLD only when expected | In CLD with the chain running the custom inlay is visible in the focus view; it does not show for APA or unrelated countries; invisible when the visibility trigger is false. | 待测 |
| UI-02 | Portrait/status/current focus | Avatar, current status, current/next Claude focus (or honest idle/paused state) and countdown are readable and update as the chain moves; no misleading "completed" state. | 待测 |
| UI-03 | Layout/readability | No clipping/overlap at the user's resolution and UI scale; window can be reached in focus view; text doesn't overflow; both EN and zh strings fit. | 待测 |
| UI-04 | Assets and dependency | No missing-texture placeholder boxes; all referenced sprites resolve; no GER inner-circle UI/assets needed. Generic placeholder art remains an acknowledged unfinished warning, not completed art. | 待测 |
| UI-05 | Read-only display | The inlay/panel does not let the player start or complete Claude background focuses; clicks do nothing unintended. | 待测 |

### 6.4 Save/load at three timings

Save manually into new slot(s); never overwrite the user's main saves. For each reload compare
current player focus, background shine/current focus, timed flags/variables, queued events and
side messages.

| ID | Save timing | Procedure / expected evidence | Result |
|---|---|---|---|
| SAV-01 | Before/during takeover, after the hearing decision but before confirming | Save and reload before confirming the takeover: the hearing event/decision state survives; confirming after reload performs the switch once; no duplicate CLD or leftover flag weirdness. | 待测 |
| SAV-02 | During a Claude focus (shine active + completion event queued + timed flag) | Save, reload, let time pass: the same focus completes exactly once at the expected time; no immediate or doubled completion; player focus progress/timer is preserved; inlay shows the in-progress state correctly. | 待测 |
| SAV-03 | After a Claude focus completion, with next step queued or paused | Save, reload, advance time: next step starts exactly once (or remains correctly paused); no re-run of the just-completed focus; no duplicate side messages; chain continues to the end. | 待测 |

Also perform: reload → save again → reload; quit-to-menu and reload; verify none of the above
changes and error.log has no new parse/event errors.

### 6.5 Evidence/approval gates, thresholds, and story timing

| ID | Check | Procedure / expected evidence | Result |
|---|---|---|---|
| GATE-01 | Identity/authorization action is human-only and once | With APA played by AI the identity/authorization action cannot fire; as human it can happen only once; no re-fire after reload or route change. | 待测 |
| GATE-02 | Thresholds | Influence < 50 cannot trigger the identity event; < 60 cannot trigger the hearing; human review path requires influence >= 6 before it can be enabled; values are shown by the intended UI/tooltips. | 待测 |
| GATE-03 | Below-60 remedy | If California is unified while influence < 60, the takeover module's prepare-hearing decision is visible and usable (real decision, +10 influence, clamped), allowing progress toward the hearing. | 待测 |
| GATE-04 | Refusal path | Refusing the takeover applies the designed cost (influence -5) and does not create CLD, does not set the completion flag, and leaves the player able to continue. | 待测 |
| GATE-05 | Unification timing and expansion stop | If California is unified while the wider US war continues, the agreement/hearing logic is review timing not full-civil-war-end; after unification or war_over the two expansion gates stop as designed; no softlock. | 待测 |
| GATE-06 | CLD does not need APA decisions | After switching to CLD, no APA opening-act decisions are required to continue; their disappearance is by design; the influence variable and relevant flags are copied/handled; check CLD influence equals the pre-switch value after clamp. | 待测 |
| GATE-07 | No fabricated completion | Completion flag is set only by the real hearing/takeover effect; no console-set `claude_apla_takeover_complete_flag`, no `has_country_flag` bypass, no fake global flag. | 待测 |

### 6.6 North module acceptance (new case from the parent)

North is **not** allowed to require a forced peace. The implementation layers success so a
still-running national war cannot block the story, and third-party capture is not our victory.

| ID | Check | Procedure / expected evidence | Result |
|---|---|---|---|
| NOR-01 | Local military victory layer | All target states are controlled by CLD and every surviving target is capitulated → local military victory is recognized and the northern story advances even while the wider war continues; no forced peace. | 待测 |
| NOR-02 | Formal territorial victory layer | All target states are owned by CLD → formal territorial victory layer is reported separately; control-only must not be reported as formal ownership. | 待测 |
| NOR-03 | Larger US faction war still active | Join/observe a case where a northern target has joined a larger American faction and `has_war_with` may not clear before a national peace: north storyline must not stall waiting for national war end. | 待测 |
| NOR-04 | Third-party swallow not counted | If a third country annexes/controls a target state, this must not count as CLD's victory; the north evaluation re-evaluates remaining targets and does not grant the reward incorrectly. | 待测 |
| NOR-05 | Target joins larger faction / partial target set | Target joins a larger faction or only some targets qualify: no premature settlement, no double settlement, correct local vs formal state, rewards only once. | 待测 |
| NOR-06 | North dates/variables/UI/loc | North risk flag gates north events; scripted-loc/decisions/events work with the dual-track state; no missing loc in either language; no unresolved references. | 待测 |

### 6.7 Art / placeholder

| ID | Check | Procedure / expected evidence | Result |
|---|---|---|---|
| ART-01 | Original art status | Generic placeholder references remain a warning until real art is delivered; screenshots of placeholders are recorded as unfinished, not as completed art. No paid image generation is claimed. | 待测 |

## 7. DEBUG opening buttons (new test save only; controlled fixtures)

The user-facing entry is a human-only, cost-0 decision category, **not** a console command and not
a raw-event invocation. Full instructions, labels and scope are in [docs/DEBUG_TESTING.md](DEBUG_TESTING.md).
The category is **“DEBUG——仅限 TFR 新测试档的测试夹具”** (English: “DEBUG — TFR-only test fixtures”).
It is visible from a fresh 2020 USA start without any US civil-war flag, without APA/CLD and without
a pre-opened debug flag; AI never gets it. Buttons:

- **A — “DEBUG：一键开始 APA 第一阶段合作测试”**: click, then **Confirm** in the follow-up event.
  This sets TFR's APA-selection global and queues TFR's real `usa.5`; TFR's own `usa.6` runs about
  four game days later. A debug-only human APA daily callback (only while its confirmed pending flag
  is set) then fires real USC `usa.104` and the real phase-1 opening `claude_apla.1`. While the
  native queue is pending, the DEBUG buttons hide; advance time, no further clicks are needed.
- **B — “DEBUG：一键准备‘加州统一→听证→接管→核心圈’测试”**: click, then Confirm. It runs the
  same real collapse chain when needed, transfers the California states held by TFR's named
  California factions to APA, fires real TFR `apla.22` only if APA really owns and controls state
  941 (Sacramento), raises Claude influence to at least 60, handles the ledger/identity/open carry
  flags, and **stops before the real hearing**. It never sets the takeover-complete flag, completes
  a focus or starts the core circle. If 941 is not secured, it safely stops without granting the
  takeover prerequisites.
- **North — CLD only, “DEBUG：补上 North 的两个前置旗标”**: Confirm sets only the two North
  prerequisite flags; it does not start North, declare war, complete a focus or set North
  pending/started/completed.

**Confirmation/cancel and re-entry:** the decision available block is blocked while
`claude_apla_debug_pending_flag` is set. Its complete_effect only sets that pending flag and opens
the confirmation event. Confirm and Cancel are separate options; Cancel clears only the pending
flag. The on_daily_APA callback blocks normal new games because it is guarded by the two confirmed
debug continuation globals, `tag = APA`, `is_ai = no`, APA existing and CLD absent. The static
contract checks these gates, the human/AI exclusion, cost 0, AI weight 0, opening reachability and
the absence of pre-confirm world changes; unknown trigger constructs in those gates fail as
unproven rather than being treated as true.

**Do not use this as natural-route evidence.** It deliberately skips story/election prerequisites,
moves the map, switches the player country and grants controlled prerequisites. It is not evidence
for natural USCW, natural California unification, a natural `apla.22`/flag chain, or natural
takeover. The real hearing, real takeover effect and real core-circle starter remain for the player.
Actual trigger/scope behaviour, `usa.6` timing, `apla.22` flag timing, state ownership/control,
save/load persistence, GUI and world changes all still require an in-game test on a new save.
Older raw-console/raw-event smoke instructions are superseded and are intentionally not repeated.

## 8. Scoped static verification completed in this round (not the final packaging gate)

Environment: local Base game `launcher-settings.json` rawVersion **1.20.2.1**; TFR real
`descriptor.mod` name **The Fire Rises**, version **1.0.9.1c**, workshop **3350890356**,
`supported_version = "1.19.*"`. The 1.19 vs 1.20 mismatch is a real declared mismatch, not proof
of compatibility or of a harmless stale descriptor. Windows PowerShell 5.1.22621.6133 was used;
the validators carry UTF-8 BOM so Chinese literals parse there.

Commands (working directory this project; rerun from the parent after final GO):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\validate_phase1.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\validate_takeover.ps1
node tools\validate_core_circle.mjs
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\claude_apla_north_validate.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\claude_apla_debug_validate.ps1
python tools/validate_integration.py --require-complete --json
python tools/fixtures/qa/run_fixture_tests.py
```

Observed results (all exit 0):

- Phase 1: `STATIC VALIDATION PASSED`; 16 PASS / 46 loc keys; the external flag whitelist
  (`APA_politics_unlocked_flag`, `USA_american_civil_war_global`, `USA_american_civil_war_over_global`)
  resolved to real TFR setters. GFX checked from project + Base + TFR (no other mod root).
- Takeover: `RESULT: PASS`; `USA_civil_war_divisions` template helpers verified from exactly **1**
  real TFR source; seed states 941/932/931 and `neo_socialism` resolved in real TFR files. One
  retained warning: event picture `GFX_report_event_generic_parliament` is an approved Base/TFR reuse
  cross-checked in ART_MANIFEST, not incomplete art; the guard was not removed to force zero warnings.
- Core-circle: `PASS: 428 FAIL: 0 WARN: 0`.
- North: `NORTH STATIC VALIDATION PASSED`.
- DEBUG-specific validator: exit 0, `ALL DEBUG STATIC CHECKS PASSED` (source inspection only; no engine test).
- Integration: `status=PASS`, `errors=[]`, `warnings=[]`, `pending=[]`; meta included TFR
  `1.0.9.1c`, 49,484 GFX definitions (project + Base + TFR only), 36 script files, 23 events, 47 event calls, 225 EN/ZH loc keys,
  13 effective approved-reuse GFX. Internal TFR descriptor validation passed. No `--lrd` path exists.
- Fixtures: 24 cases, 0 failures; the original 22 are retained. New cases prove a symbol supplied
  only by the isolated fake-LRD tree is rejected as `GFX_MISSING`, the same symbol is accepted only
  when the TFR fixture supplies it, and `--lrd` is rejected as an unknown CLI argument.
- DEBUG static contract on the real project: fresh-USA human opening gates evaluate true for A/B,
  AI evaluation is false, pending-flag re-entry is blocked, category/decision cost/AI weight are 0,
  Cancel clears only pending, pre-confirm decisions open only a confirmation event, debug scripts
  do not directly set takeover/North progression flags or complete focuses, the debug on_daily_APA
  callback is inert without a confirmed continuation global, and external event references resolve
  in real TFR `events/` (never a blank allowlist). This is static only.

**No engine PASS.** None of the above proves actual event/scope handling, a fresh-save run, the
about-4-day `usa.6` queue, `apla.22` flag timing, state ownership/control, inheritance completeness,
save/load, GUI or uninterrupted focus progress. The older 05:23 “final static gate” record in this
file’s history was superseded by the TFR-only data-source and DEBUG changes and is not new evidence.
Full-project final verification and packaging await the parent’s GO.

## 9. Maintenance notes

- **Scope roots:** validators resolve GFX/scripts/textures from exactly project + Base game + TFR;
  resolution prefers TFR over Base for overridden files. No DLC folder is indexed. There is no other upstream root and no fallback. The integration checker requires
  a real TFR descriptor; fixtures use a TFR descriptor fixture plus an isolated fake-LRD tree that is
  never passed. Passing `--lrd` must stay an argument error.
- **TFR external references:** any non-project event call must resolve to a real TFR `events/` id.
  The debug contract resolves TFR tags, scripted triggers and global semantics against actual TFR
  files. Do not add a blank external-event allowlist or make LRD available “just to get 0 errors”.
- **Descriptor contract:** both the internal `descriptor.mod` and the top-level `.mod` must declare
  only `The Fire Rises` as a dependency. The TFR root must be the real workshop item. The top-level
  `.mod` absolute `path=` is machine-specific; document a manual edit when moving machines.
- **Art manifest:** each `approved_reuse` entry must retain explicit `definition_root` and
  `texture_root` (TFR/BASE). The validator resolves the declared `.gfx` inside that root, confirms
  the GFX→texture mapping there, and checks the texture inside `texture_root`. Base textures used
  by TFR GFX definitions are recorded as definition_root TFR / texture_root BASE. The old
  "source file exists" check alone is not sufficient. Own GFX→texture checks remain.
- **Fixtures:** keep the 22 original cases. The miniature projects do not implement the debug module,
  so the runner writes an isolated registry copy with only the debug contract/debug-specific entries
  removed; real-project validation always uses the full registry and checks the debug contract.
  Do not make fixture isolation silently strip other checks. Fixtures prove only the checker’s error
  detection, never game behaviour.
- **DEBUG:** the category/button flow is run only on a new test save. Confirmation must precede any
  world bootstrap; Cancel changes nothing. Do not weaken the pre-confirm check to allow direct
  flags, focus completion or core-circle starters. The normal campaign must not reference the debug
  namespace or run debug-only callbacks without a confirmed pending flag.
- **PowerShell:** PS 5.1 needs the UTF-8 BOM on the PS scripts that contain Chinese literals. Keep it.
- **Parser limits:** the parser is structural, not an engine. Unknown engine constructs are reported
  rather than interpreted; do not suppress `PARSE_ERROR`. Sprite dimensions and rendering remain
  unverified; `in_game_verified` stays false.

## 10. Final packaging plan (not executed yet; awaiting parent GO)

Do not package this in-progress round and do not overwrite the previous deliverable zip. After the
debug implementation, QA metadata and independent review are complete, the parent-gated final run
may produce **`claude-apla-tfr-debug-prototype.zip`** (new name, under the final deliverables folder),
containing only:

1. this extension directory `claude_apla_expansion/`;
2. its own top-level `claude_apla_expansion.mod`.

Never include saves, logs, the old mod/project, old zips, temp fixtures or any non-TFR upstream
content. Only TFR + this extension are the playset; the TFR Workshop tree and Base game stay outside
the package. Keep the top-level `.mod` absolute path note: it must be edited on another machine.
The final run must re-check two descriptors, both artifacts’ paths and the package contents before
handing it over. `in_game_verified` remains false until actual in-game evidence is recorded.
