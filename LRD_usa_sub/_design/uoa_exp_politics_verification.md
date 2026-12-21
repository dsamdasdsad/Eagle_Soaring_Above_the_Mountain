# Politics overhaul verification — source checks

> Superseded for playtest by `_design/uoa_exp_playtest_verification.md`; decision count and event-route details changed in the playtest edits.

- PASS decision IDs exact set — 134/134
- PASS health timeout 1449 remaining days
- PASS health timeout uses new succession
- PASS restore soul cost 10
- PASS secure the capital starts the health event
- PASS political+economic left 1484 nominal days — 212 units
- PASS political+economic right 1484 nominal days — 212 units
- PASS independent balance has no subtraction
- PASS all eight combat gauges clamped 0..1
- PASS resource constant 1.0
- PASS right route unlocks USB_NSS_flag
- PASS federal route event entry
- PASS civil war guard on Trump defeat
- PASS daily hook present
- PASS positive decision influence gains 1-5% — [0.05]
- PASS 20 old support-tier payloads cleared
- PASS no old loyalty vars bound in dynamic modifiers
- PASS BOM localisation/simp_chinese/uoa_exp_l_simp_chinese.yml
- PASS BOM localisation/english/uoa_exp_l_english.yml

Static checks only; no HOI4 engine run. Mod-checks test suite: 13 passed. Installed LRD route: 3504418504, not 3608513517.
