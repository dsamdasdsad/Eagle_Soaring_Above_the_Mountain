# Acceptance contract — congress and health overhaul

Draft before implementation. These are desired tests, NOT tests already passed.

## Source-based mechanical checks
- Parse Clausewitz with comments/strings respected; compare decision/category ID inventory with uoa_exp_congress_decision_inventory.json: zero added, zero removed.
- Check referenced focus/event/idea IDs against current submod + actual upstream version; report unresolved imports rather than pretend missing file-local references are errors.
- Match changed player-facing keys in English/Simplified Chinese, validate UTF8 BOM, placeholders and duplicate keys.
- Record a pre-build hash manifest; changes must be limited to approved existing integration files plus prefixed helper scripts/localization/tests/docs. Do not touch pre-war USA equipment-transfer decisions or reverse previous unrelated work.

## Formula tests
- support=.5, influence=.5, resource constant=1 -> .25.
- support=0 OR influence=0 -> 0; negative values clamp0, values>1 clamp1.
- At support=.5, raising influence .40->.45 with resource constant1 raises benefit .20->.225.
- Each positive influence-decision delta stays within .01..05; cap at1 after modifications and initialization; reductions and automatic decay policy must be explicitly approved separately.
- A recompute sets derived modifiers from current state; recomputing ten times cannot compound benefits.
- Old five-tier faction benefit spirits must not add their old payload on top of the same new continuous benefit.
- Legislative passage calculation remains separate from buff product; changing buff coefficients cannot secretly make every bill pass.
- Tests must execute extracted scripted-effect behavior for supported operations (set/add/multiply/divide/clamp/conditions), not test an independent Python/JS copy of the intended formula alone. Unsupported operations fail loudly. This is partial static semantics validation, not the HOI4 engine.

## Time/route tests after policy choices
- Health countdown starts once at the approved campaign milestone; no accidental reinitialization through capital focus reload or old events.
- Derive selected-path political+economic nominal duration from actual focus blocks with alternatives resolved; do not sum mutually exclusive focuses. Exact same-day completion/death order is deterministic per chosen policy.
- Dead-during-civil-war history cannot be cleared by changing leader traits. VP interim and death fire only once. No late timeout kills a replacement leader.
- Trump defeat and all-USA reunification are separate conditions. Validate both explicitly.
- Federal and omniscient eligibility overlap follows an explicit approved priority/locking rule, never file order.
- Every chosen route is mutually exclusive and irreversible once committed, without adding a decision.
- Existing health interventions cannot extend life indefinitely unless explicitly intended; stage timers and event extensions must be included in balance accounting.

## Engine evidence via MCP
Read-only MCP records pre-test checkpoint and NEW errors/log assertions afterward. It does not run the engine or directly see current flags/UI. Full two-playset validation still requires HOI4 and optional separately approved telemetry. No claim that tests imply guaranteed no-military victory or exact combat completion time.
