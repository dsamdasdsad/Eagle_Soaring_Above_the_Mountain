# TASK_PLAN — existing USB congress and Biden health overhaul

Status: implemented by DeepSeek Flash on 2026-12-20 after the user confirmed: independent influence (0..100% each), 70-day restore-the-soul focus, economic left = federal, economic right = omniscient, natural death at the countdown / retirement if Trump is defeated before it, and no existing federal entry. See _design/uoa_exp_politics_implementation.md. No new decisions/categories were added.

## Authoritative inputs
- _design/uoa_exp_congress_requirements.md: user requirements.
- _design/uoa_exp_congress_decision_inventory.json: 134 existing decision IDs; preserve set exactly.
- _design/uoa_exp_congress_acceptance.md: proposed automated acceptance contract.
- Current installed references: base3350890356 and active LRD3504418504 on F:/steam. Never write to them; originally specified LRD3608513517 is not the active installed mod. No full compatibility claim.

## Established integration facts
- Keep existing normal USB_congressional_factions_category and Caligula variant, existing lobbying/support entries and UI. Current support/influence vars are USB_support_{pro,neo,con,ino}_var and USB_influence_{pro,neo,con,ino}_var.
- Base/LRD USB_balance_influence is zero-sum: a faction gain reduces the other three. Clarify whether this stays.
- Existing support scripts apply five-tier benefit ideas. Rebind their economic benefit layer to continuous support*influence*constant without stacking old tier bonuses. Do not replace legislative USB_support_congress_total_var with buff product.
- Keep existing USB_politics_* and USB_economy_* focus-reward layers separate unless replacement is explicitly approved; never overwrite those accumulated variables with a derived product. Recompute derived buff values with set, not repeated add.
- Reuse existing faction dynamic-modifier slots, with prefixed derived variables/helper effects where needed. A scripted-effect upstream override needs an explicit compatibility-reviewed integration plan, not duplicate definitions silently relying on load order.
- Cap support and influence [0,1]; positive decision influence deltas .01..05; negative/decay policy depends on chosen influence model.
- Four benefit pairs: pro consumer-goods reduction + construction; neo PP + stability; con business + resources; ino factory output + research. Resource constant=1 matches required .5*.5=.25 example. Other coefficient values remain a balance proposal, not secretly all1.

## Health/route facts and unresolved gates
- Existing 150-day health mission repeats staged health/mental degradation; it is not one 150-day death timer. Must rework total chain, intervention extensions, cancellation and one-shot death guards.
- 同舟共济=USB_a_hand_on_our_shoulder; alternative economy endpoint USB_nationalize_the_war_effort. Neither mutually exclusive endpoint should be required together.
- Current emergency-political prerequisite chain incl secure-capital:179 cost units; either complete economic route excluding secure-capital:93 units. Combined272*7=1904 nominal days, before focus-speed changes/waits. This is a preliminary selected-route calculation, NOT an approved health duration or combat-time measurement.
- Local USB_restore_the_soul_of_the_nation has cost70 (nominal490 days); both inspected upstream versions cost4 (28 days). Ask whether intended70 days,490 days,or restore upstream28. Other political route alternatives/innovator side branch require an explicit completion predicate.
- Trump defeat and all-USA unification must remain distinct. Avoid locking omniscient at the first milestone if federal path still needs the later milestone.
- User must clarify whether missing story at Trump defeat forces immediate death despite time remaining, or waits for health expiry.
- _design/uoa_exp_health_duration_options.md quantifies the three cost interpretations; _design/uoa_exp_faction_coefficient_proposal.md records an UNAPPROVED coefficient/unit proposal; _design/uoa_exp_existing_route_menu.md maps candidate federal/normal/Caligula IDs. No defaults accepted.

## Additional route evidence — must not guess federal identity
- NSS/全知者 entry is USB_bring_order_to_chaos, gated by USB_NSS_flag; USB_control_the_president starts a separate NSS health timer.
- Caligula entry is USB_rebirth, gated by USB_caligula_enabled; existing general death events do not reliably implement a VP-interim path. usb.49 is Caligula collapse, NOT entry; usb.11 is uprising, NOT VP succession.
- USB_the_union_forever (联邦永存) is downstream of Caligula, not evidence of a separate normal federal branch. Ask user for intended federal entry focus/screenshot.
- Focus rewards also advance inherited mental/physical deterioration, so a fixed total lifespan must explicitly account for or remove those extra health losses rather than only changing mission days.
- Four-choice UI question timed out without an answer; NO user selection or approval was received. Do not assume defaults were accepted.

## Proposed build (not begun)
1. Snapshot approved files; hash current mod; derive actual focus path schedule and terminal IDs after choices.
2. Implement narrow existing-system hooks, no new decisions; neutralize replaced tier payload only; add English+Simplified Chinese UTF8-BOM descriptions for changed mechanics.
3. Implement centralized mutually-exclusive route gates with federal priority/timing as approved, alive/history guards, VP interim, exactly-once death and timer-init guards. Preserve unrelated military, prewar-equipment and economic-reward code.
4. DeepSeek performs approved mechanical changes in this project; GPT reviews state machine and source-based tests.
5. Verify IDs unchanged, exact formula/source effect semantics, caps, idempotence, bilingual keys, reference IDs, health/route scenario matrix. Use hoi4 MCP checkpoints for NEW engine logs once a game run occurs.

## Blocking user-owned choices
1. Influence: zero-sum original political shares or four independently accumulating0..100% values?
2. Restore-the-soul cost70: intended490 days, intended70 days(cost10), or upstream28 days(cost4)?
3. Routing: defer final lock and prioritize federal at whole-US completion, or lock omniscient immediately on Trump defeat+同舟共济?
4. Missing story on Trump defeat: natural timer expiry or forced immediate Biden death?
