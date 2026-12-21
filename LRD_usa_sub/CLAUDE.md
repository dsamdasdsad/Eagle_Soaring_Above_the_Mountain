# Union of America overhaul — project rules

## Scope and baseline
- Project: existing LRD_usa_sub (launcher name: Eagle Soaring the Mountain), USB/Union of America overhaul for TFR with optional LRD support as the target. Compatibility is NOT yet certified.
- Preserve existing work. Do not rebuild the skeleton, overwrite descriptor.mod, rename legacy IDs, restore backups, or fix gameplay during a setup/review request. Existing TFR-named overrides are legacy compatibility debt, not permission to add more.
- Read _design/uoa_exp_risk_baseline.md and relevant existing _design crash/stability notes before debugging. Historical reports are not new engine tests.

## Reference boundaries (strict)
- ./_ref/tfr/ is base TFR, READ-ONLY; Workshop ID 3350890356.
- ./_ref/lrd/ is LRD, READ-ONLY; Workshop ID 3608513517.
- NEVER edit, overwrite, move, delete, format, or generate into either reference tree or its linked Workshop target. This is an agent rule, not an OS ACL.
- Empty placeholders are not reference data. Stop dependency-sensitive work and request links before claiming a comparison.
- Exclude _ref and _backup_* from live mod scans, packaging and uploads. Do not traverse reference links when writing or cleaning.

## Non-destructive modding
- NEVER overwrite original TFR or LRD installation files. New implementation files, IDs, flags, variables, triggers, effects, namespaces and localization keys use uoa_exp_ unless an approved blueprint documents a required legacy integration.
- Prefer additive on_actions hooks and verified shared_focus integration / allow_branch gating. allow_branch only gates a declared branch; it does not itself inject focuses into another tree. Prefixing a file alone does not prevent global ID conflicts.
- Runtime LRD integration uses if = { limit = { ... } } with a VERIFIED stable runtime marker and a TFR-only fallback. A Workshop ID is not a runtime trigger. Never invent an LRD flag or detection command.
- Runtime conditions do not protect unknown definitions from parse-time errors. Optional LRD-only IDs/effects must be proven safe at load time; otherwise use an explicitly approved separate compatibility layer.
- No replace_path or new full-file overrides without explicit approval and a comparison against both references. Do not silently rename/delete current overrides.

## Localization — mandatory English AND Simplified Chinese
- Every new or changed focus, event, idea and decision has matching keys (including descriptions, event options and tooltips where used) in BOTH:
  - localisation/english/uoa_exp_l_english.yml (header l_english:)
  - localisation/simp_chinese/uoa_exp_l_simp_chinese.yml (header l_simp_chinese:)
- Both files must be UTF-8 WITH BOM (EF BB BF). Preserve Clausewitz placeholders and formatting tokens. No player-facing literal strings in script.
- Before delivery check key parity, duplicate keys, missing required keys and BOM. Existing Chinese-only/replace localization is audit debt, not proof of English coverage.

## Model division and honest routing
- Harness: DeepSeek Harness (DSH). Plan/architecture/hard debugging: openai-codex/gpt-6.1-sol; escalation: openai-codex/gpt-6-astra.
- Repetitive implementation, bulk retrieval, Clausewitz generation and localization: existing deepseek-official/deepseek-flash route. Requested legacy deepseek-chat is NOT advertised by this installed harness; do not silently claim it is configured or invent an alias. If that exact ID is required, obtain a supported provider configuration and verify a real call first.
- Configured authorization is not automatic task routing. The main GPT must explicitly route repetitive retrieval, bulk file scans, mechanical Clausewitz edits, localization generation and routine test/report work to DeepSeek Flash through the `subagent` tool:
  `subagent({ provider: 'deepseek-official', model: 'deepseek-flash', description: '...', prompt: '...' })`.
  Do not use `subagent_fork` when changing model: it inherits the parent model. Start independent DeepSeek delegations together and keep only planning/review/hard debugging in GPT.
- If the `subagent` schema in the current session has no `provider`/`model` fields, that session cannot change child models. Say so and ask the user to start a new top-level session (model-selection policy is sampled when a fresh session is created); do not silently do all the retrieval/implementation yourself or claim a model switch that did not happen.
- New sessions sample Plugins > Subagent > Model selection; Sol, Astra and DeepSeek Flash are authorized in the web profile. The default main model is `openai-codex/gpt-6.1-sol`; DeepSeek Flash remains the subagent route for implementation.

## Plan -> Build
- GPT planning pass: read references, compare TFR/LRD discrepancies and write a concise decision-complete TASK_PLAN.md; do NOT write gameplay code. Include scope, touched paths, IDs/hooks, runtime detection evidence, localization keys, failure cases, test matrix and rollback.
- If DSH /plan forbids ALL writes, present through exit_plan_mode, then persist approved blueprint to TASK_PLAN.md after leaving Plan. Project rules do not override harness Plan restrictions.
- DeepSeek Build pass executes the approved TASK_PLAN.md only. Stop and return to GPT if reference facts contradict it; do not improvise architecture.
- Verify TFR+submod and TFR+LRD+submod on fresh saves, inspect error.log, and test startup/civil-war/USB capital and political transitions. Record versions/load order and observed results. No 100% compatibility claim without both runs.

## Delivery
- Report changed files, checks actually run, suspected vs confirmed failures, and untested engine behavior. Preserve baseline hashes and existing backups.
