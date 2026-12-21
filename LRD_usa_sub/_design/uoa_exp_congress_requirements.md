# Requested existing congress / Biden overhaul — 2026-12-20

## Explicit user constraints
- Modify the existing TFR congressional/faction system; NO new decisions or decision categories. Preserve existing IDs and interface entry points.
- Support: decision-driven, capped at 1.00 (100%).
- Influence: decision-driven, positive increments 0.01..0.05, capped at 1.00 (100%).
- Final faction benefit = support * influence * per-modifier constant.
- Required example: conservative support 0.5 * influence (0.25+0.25) * resource constant 1.0 = resource benefit 0.25 (25%).

| Faction | Existing family | Requested benefits | Constants |
|---|---|---|---|
| Social democrats | pro | Reduced consumer goods, increased construction speed | Not specified; reduction needs negative coefficient |
| Democrats | neo | Political power, stability | Not specified; PP flat vs percentage not specified |
| Conservatives | con | Business growth, resource extraction | Resource constant 1.0 demonstrated; exact business-growth modifier to confirm |
| Innovationists | ino | Factory output, research speed | Not specified |

Do NOT confuse ideology-popularity drift, legislative vote support, faction support and benefit coefficients. Do not double-count old tier spirits and new continuous benefits. Existing political/economic focus rewards must be inspected for intentional stacking; do not erase prior work blindly.

## Requested Biden time pressure
Total health survival time approximately equals selected political+economic focus path time; the intended challenge is unification plus those lines before death, leaving effectively no time for military focuses. This is a balance target, not a request to hard-disable the military branch. Need actual focus duration calculation; mutually exclusive alternatives cannot all be required. A defeat-Trump combat-time estimate is not derivable from static files alone.

## Requested scenarios
1. Trump defeated; story focus not completed -> Biden dies, VP interim, then postwar Caligula.
2. Trump defeated; USB_a_hand_on_our_shoulder (同舟共济) completed; Biden did not die during civil war -> omniscient route.
3. All USA reunited; chosen political+economic lines complete; Biden alive -> federal route.

## Choices to resolve before gameplay edits
- Existing influence is zero-sum, redistributing gains away from the other factions. Should requested influence become four independently cumulative benefits or remain 100% total political share?
- Scenario 2 may lock omniscient before scenario 3 can be reached. Must establish lock timing and federal priority, and whether 同舟共济 is optional/excluded from federal requirements.
- State exact completed political/economic focus sets and small timer margin (same-day completion/death cannot be left to accidental event order).
- Old staged health decay is NOT one 150-day death timer; preserve/rework whole chain intentionally rather than editing one number.

## Baseline
Read-only inventory _design/uoa_exp_congress_decision_inventory.json captures 134 existing USB-file decisions, including 32 normal congress and 29 Caligula congress entries. No gameplay file has been changed for this request during the audit. Actual installed LRD observed in current playset is Workshop 3504418504, not the originally supplied 3608513517. References are being read directly from the installed folders, never modified. Both-playset compatibility remains unverified.
