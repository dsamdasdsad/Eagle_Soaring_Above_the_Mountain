# USB overhaul — pre-audit risk baseline (2026-12-20)

Scope: quick source/config inspection, NOT HOI4 engine validation; no gameplay fixes applied. Existing files fingerprinted in uoa_exp_setup_baseline_hashes.json. Reference folders are empty, so upstream comparisons and optional-LRD claims remain unverified.

## Observed high-priority compatibility risks
1. descriptor.mod:8-10 declares only the Chinese-named LRD dependency (潜龙腾渊（中国扩展与完善）), not an explicit TFR dependency. Current metadata is not an established TFR-only setup. Verify exact upstream names/load order before any metadata change; do not blindly require LRD when targeting an optional-LRD playset.
2. Existing TFR-named focus, event, decision/category, law, history, dynamic-modifier and GUI files are full-path override candidates. This affects much more than new USB content and can mask upstream updates. New filename prefixes alone do not fix legacy global-ID collisions.
3. No runtime LRD marker has been established. The project relies on upstream scripted effects/triggers; whether each reference exists in TFR-only and LRD playsets must be audited.

## Concrete source concerns (suspected, not proven crash causes)
- common/on_actions/00_submod_test_on_actions.txt:4-6 places limit directly inside USA scope instead of an explicit if; inspect HOI4 error.log for unsupported context. Lines 19-59 place set_variable entries outside effect inside on_startup. These may be invalid hook structure or ignored effects. Do not label these a confirmed crash without reproducing.
- events/submod_test_events.txt:1 declares submod_test namespace, but line 16 uses usb.6767. Another loaded file may declare usb; nevertheless the event is unprefixed and collision-prone. Verify namespace and uniqueness against both references. Lines 5-10/17-18 contain literal player-facing text rather than bilingual keys.
- This project has no localisation/english directory. Existing localisation files inspected are Chinese/replace files plus languages.yml; all 9 live YAML files have UTF-8 BOM. Inherited English may cover old keys, but local English for custom content is not established.

- history/countries/USA - USA.txt:16-21 nests else inside the preceding if, rather than as its sibling. The no-Man-the-Guns naval OOB fallback may be invalid or unreachable. Confirm in game logs; source not modified.

## Preserve known historical warnings
- _design/stable_state_20261220_v2.md:3 reports a user-tested TFR 350-focus tree + LRD remainder surviving past February 8. This is historical, not a fresh test. Lines 12-15 explicitly warn against restoring the TFR decisions/categories/scripted GUI bundle that previously crashed.
- _design/fix_20261220_crash4.md records an early bdnspch hypothesis, but _design/bisect_plan_20261220.md:15-21 explicitly reports crashes persisted after those calls were removed. Do NOT treat bdnspch as an established cause. Later _design/fix_20261220_lawsync.md:6 says test changes were restored; do not assume old stubs/removals are active.
- _design/fix_20261220_lawsync.md:3-7 records whole-file TFR law replacement to fill LRD differences and a historical zero-missing-ideas check. Verify against current upstream versions; that old check does not establish current compatibility.

## Additional quick-review findings
- common/decisions/ZYZD_decisions_USA_pre_war.txt:3-29 defines a zero-cost repeatable civil-war shortcut, with no before-war guard in available; repeated usa.5 / usa.16 dispatch could create out-of-order setup. Suspected state risk, not reproduced.
- events/ZYD_debug_events.txt:1-19 defines generic cub.1 and a USB change_tag_from = CUB option. Collision/state risk if invoked; no automatic invocation established.
- common/decisions/TFR_decisions_USB.txt:7818-7835 retains repeatable USB Caligula debug entry, visible without a local condition and calling bdnspch.999; verify parent category visibility and integration before release.
- Historical missing-law concerns must not be presented as currently unresolved: subsequent law-sync notes record the fixes; reconfirm against both upstream snapshots during the real audit.

## Next audit acceptance
Link both references, compare overrides/IDs/dependencies, validate hooks, namespaces, focus graph and bilingual key parity, then test fresh saves with TFR+submod and TFR+LRD+submod. Exercise startup, civil-war transitions, USB_secure_the_capital and political branches; capture versions/load order and error.log/crash logs.
