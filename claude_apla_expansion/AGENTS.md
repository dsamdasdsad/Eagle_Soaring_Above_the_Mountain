# Claude: Temporary Authority

## Scope
- This is a standalone submod for The Fire Rises ONLY. LRD / 潜龙腾渊 is not a dependency or a validation fallback; its bundled TFR is not authoritative. This is not the old USB project.
- APLA / 美人解 is APA. The successor is the real country CLD; the player explicitly switches to CLD. Do not substitute a cosmetic tag.
- Keep old LRD_usa_sub, all Workshop/base-game files, backups, saves and launcher enable lists untouched. No replace_path or large upstream-file overrides.
- Use ONE fixed DeepSeek Flash child by default; at most TWO fixed child conversations for this task, not merely two concurrent workers. Reuse them; do not spawn additional audit, validation, research, or packaging agents. Never use DeepSeek Pro. The user has waived the dated-model requirement; use the available deepseek-flash route.
- Keep child reports short and do not repeat full details in closing messages. The parent owns architecture and acceptance.
- Do not use MCP or control the game unless the user explicitly asks. The user performs in-game testing; only edit code and run necessary code checks/builds, without extra validation rounds.

## Contracts and ownership
- New identifiers use claude_apla_. Country TAG CLD is the three-letter exception.
- Influence variable is claude_apla_influence_var (0..100); hearing threshold is 60; identity event threshold is 50. Do not silently rename the variable.
- The shared registry is docs/INTERFACES.json. If a prompt disagrees with checked-in code, report the mismatch before changing another worker’s interface.
- Phase 1 owns opening events/decisions, its own ideas/loc, descriptor and task-plan initialization.
- Takeover owns CLD country/history/character, migration decisions/events/effects and its loc.
- Core circle owns the new tree, background focus scheduler, inlay GUI, its own ideas/loc.
- North owns claude_apla_north_* files only. Integration QA owns its validator and interface registry.
- Never overwrite another running worker’s files. Read existing files before edits; use targeted edits. Preserve UTF-8 BOM for both English and Simplified Chinese localisation.

## Required behavior
- Do not equate California unification with the end of the entire US civil war. The agreement is reviewed at California unification.
- change_tag_from only switches the player; assets, cores, units, technology, wars and faction relationships require explicit handling. Never fake inheritance with forced peace or unrelated annexation.
- In CLD the player uses the normal focus slot; Claude’s real core-circle focuses advance in the background. The actor must visibly be Claude, not Anthropic.
- Core-circle completion must not clear or replace the player’s current focus. Queue from a single guarded entry; do not double-schedule on load.
- Paid image generation is prohibited. Do not install/login/upload to image MCPs. Original art is already bound; approved base/TFR graphic reuse is valid, not automatically a placeholder.
- Debug decisions must be visible to a human from the start without console commands or waiting for the US civil war. World-changing fixtures require explicit in-game confirmation, zero AI use, and clear new-test-save warnings. No fixture runs automatically; keep normal campaign behavior unchanged when debug is unused.
- Debug fixtures may skip prerequisites but must not be reported as proof of the natural campaign path. Prefer the real takeover/core-circle entry instead of setting their completed flags.

## Evidence
- Run scoped static checks after changes, then integration checks when all modules exist. Fix failures before reporting.
- Static checks cannot establish engine compatibility, complete wartime inheritance, save/load persistence, visible GUI layout, or uninterrupted player focus progress. Report these as untested until actual game evidence exists.
- Verify current local game and TFR versions from their actual files. Never include LRD paths to make TFR-only checks pass. Do not claim a successful fresh-save test from source inspection.
