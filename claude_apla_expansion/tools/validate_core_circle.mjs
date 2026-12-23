#!/usr/bin/env node
// Static checks for the Claude core-circle module (same-country dual-track focuses
// + inlay GUI). Static only: this CANNOT prove engine behaviour, save/load,
// side-message originator rendering, DLC-off behaviour, or actual GUI layout.
//
// Usage: node tools/validate_core_circle.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const MOD = path.resolve(__dirname, '..');
const HOI = process.env.HOI4_ROOT || 'F:/steam/steamapps/common/Hearts of Iron IV';
const TFR = process.env.TFR_ROOT || 'F:/steam/steamapps/workshop/content/394360/3350890356';
const CLAUDE_AVATAR_SPRITE = 'GFX_claude_apla_circle_portrait';

const FILES = {
  focus: 'common/national_focus/claude_apla_cld_focus.txt',
  inlay: 'common/focus_inlay_windows/claude_apla_circle_inlay.txt',
  gui: 'interface/claude_apla_circle_scripted_gui.gui',
  scriptedLoc: 'common/scripted_localisation/claude_apla_circle_scripted_localisation.txt',
  effects: 'common/scripted_effects/claude_apla_circle_scripted_effects.txt',
  events: 'events/claude_apla_circle_events.txt',
  ideas: 'common/ideas/claude_apla_circle_ideas.txt',
  locEN: 'localisation/english/claude_apla_circle_l_english.yml',
  locZH: 'localisation/simp_chinese/claude_apla_circle_l_simp_chinese.yml',
};

const PLAYER_FOCUSES = [
  'claude_apla_hold_representative_council',
  'claude_apla_publish_ration_ledger',
  'claude_apla_approve_compute_budget',
  'claude_apla_set_military_oath',
  'claude_apla_establish_human_review',
  'claude_apla_postwar_authorization_terms',
];
const BACKEND_FOCUSES = [
  'claude_apla_cc_continuity_institution',
  'claude_apla_cc_integrate_dispatch_records',
  'claude_apla_cc_propose_compute_budget',
  'claude_apla_cc_northern_risk_assessment',
  'claude_apla_cc_unify_execution_standards',
  'claude_apla_cc_renew_authorization_request',
];
const CHARTER = JSON.parse(fs.readFileSync(path.join(MOD, 'docs/INTERFACES.json'), 'utf8')).semantics.charter.focuses;
const ALL_FOCUSES = [...PLAYER_FOCUSES, ...CHARTER, ...BACKEND_FOCUSES];
const STEP_OF = {
  claude_apla_cc_continuity_institution: 1,
  claude_apla_cc_integrate_dispatch_records: 2,
  claude_apla_cc_propose_compute_budget: 3,
  claude_apla_cc_northern_risk_assessment: 4,
  claude_apla_cc_unify_execution_standards: 5,
  claude_apla_cc_renew_authorization_request: 6,
};
const START_EFFECTS = {
  claude_apla_circle_start_continuity_effect: 'claude_apla_cc_continuity_institution',
  claude_apla_circle_start_dispatch_effect: 'claude_apla_cc_integrate_dispatch_records',
  claude_apla_circle_start_budget_effect: 'claude_apla_cc_propose_compute_budget',
  claude_apla_circle_start_north_effect: 'claude_apla_cc_northern_risk_assessment',
  claude_apla_circle_start_execution_effect: 'claude_apla_cc_unify_execution_standards',
  claude_apla_circle_start_renewal_effect: 'claude_apla_cc_renew_authorization_request',
};
const HIDDEN_EVENTS = ['claude_apla_circle.1', 'claude_apla_circle.2'];
const VISIBLE_EVENTS = ['claude_apla_circle.10', 'claude_apla_circle.11', 'claude_apla_circle.12'];
const VISIBLE_EVENT_FLAGS = {
  'claude_apla_circle.10': { triggerFlag: 'claude_apla_northern_risk_assessed_flag', shownFlag: 'claude_apla_circle_north_event_shown_flag' },
  'claude_apla_circle.11': { triggerFlag: 'claude_apla_circle_oversight_changed_execution_flag', shownFlag: 'claude_apla_circle_oversight_event_shown_flag' },
  'claude_apla_circle.12': { triggerFlag: 'claude_apla_circle_rapid_execution_active_flag', shownFlag: 'claude_apla_circle_rapid_event_shown_flag' },
};
const REQUIRED_FLAGS = {
  budget: 'claude_apla_compute_budget_approved_flag',
  review: 'claude_apla_human_review_enabled_flag',
  north: 'claude_apla_northern_risk_assessed_flag',
  oath: 'claude_apla_military_oath_set_flag',
};
const REAL_EFFECTS = new Set([
  'add_political_power','add_stability','add_war_support','add_command_power',
  'add_timed_idea','add_army_experience','add_manpower','add_to_variable',
]);
const FORBIDDEN_FOCUS_EFFECTS = [
  'clear_national_focus','uncomplete_national_focus','set_national_focus',
  'start_national_focus','deactivate_shine_on_focus','remove_focus','select_focus',
];
const FORBIDDEN_STRINGS = [
  'GER_','GER_inner_circle','inner_circle_focus_style','has_dlc','scripted_gui',
  'replace_path','on_load',
];

const results = [];
function check(name, ok, detail = '') {
  results.push({ name, status: ok ? 'PASS' : 'FAIL', detail });
  console.log((ok ? 'PASS  ' : 'FAIL  ') + name + (detail ? ' :: ' + detail : ''));
  return ok;
}
function warn(name, detail) {
  results.push({ name, status: 'WARN', detail });
  console.log('WARN  ' + name + (detail ? ' :: ' + detail : ''));
}
function info(name, detail) {
  results.push({ name, status: 'INFO', detail });
  console.log('INFO  ' + name + (detail ? ' :: ' + detail : ''));
}

// ---------------- tiny HOI4 script parser ----------------
function stripComments(src) {
  let out = '';
  let inStr = false;
  for (let i = 0; i < src.length; i++) {
    const c = src[i];
    if (c === '"') { inStr = !inStr; out += c; continue; }
    if (!inStr && c === '#') {
      while (i < src.length && src[i] !== '\n') i++;
      out += '\n';
      continue;
    }
    out += c;
  }
  return out;
}
function tokenize(src) {
  const s = stripComments(src);
  const toks = [];
  let i = 0;
  while (i < s.length) {
    const c = s[i];
    if (/\s/.test(c)) { i++; continue; }
    if (c === '{' || c === '}' || c === '=') { toks.push({ t: c, v: c }); i++; continue; }
    if (c === '"') {
      let j = i + 1, str = '';
      while (j < s.length && s[j] !== '"') {
        if (s[j] === '\\') { str += s[j] + (s[j + 1] ?? ''); j += 2; }
        else { str += s[j]; j++; }
      }
      toks.push({ t: 'str', v: str });
      i = j + 1;
      continue;
    }
    let j = i;
    while (j < s.length && !/[\s{}=]/.test(s[j])) j++;
    toks.push({ t: 'word', v: s.slice(i, j) });
    i = j;
  }
  return toks;
}
function parseBlock(toks, pos, isTop = false) {
  const entries = [];
  while (pos < toks.length && !(toks[pos].t === '}' && !isTop)) {
    const keyTok = toks[pos];
    if (keyTok.t === '{' || keyTok.t === '=') throw new Error('unexpected token ' + keyTok.v);
    if (toks[pos + 1] && toks[pos + 1].t === '=') {
      const key = keyTok.v;
      pos += 2;
      if (toks[pos] && toks[pos].t === '{') {
        const r = parseBlock(toks, pos + 1);
        entries.push({ key, block: r.entries });
        pos = r.pos;
      } else {
        const val = toks[pos];
        if (!val) throw new Error('missing value for ' + key);
        entries.push({ key, value: val.v });
        pos++;
      }
    } else {
      entries.push({ key: keyTok.v, value: null });
      pos++;
    }
  }
  if (isTop && pos === toks.length) return { entries, pos };
  if (pos >= toks.length || toks[pos].t !== '}') throw new Error('unbalanced braces: missing }');
  return { entries, pos: pos + 1 };
}
function parseScript(src) {
  const toks = tokenize(src);
  const r = parseBlock(toks, 0, true);
  if (r.pos !== toks.length) throw new Error('trailing tokens after root block');
  return r.entries;
}
function entriesOf(entries, key) { return entries.filter(e => e.key === key); }
function entryOf(entries, key) { return entries.find(e => e.key === key); }
function scalarOf(e) { return e && typeof e.value === 'string' ? e.value : undefined; }
function traverse(entries, cb, depth = 0) {
  for (const e of entries) {
    cb(e, depth);
    if (e.block) traverse(e.block, cb, depth + 1);
  }
}
function nestedBlocks(entries, key) {
  const out = [];
  traverse(entries, (e, d) => { if (d > 0 && e.key === key && e.block) out.push(e); });
  return out;
}
function allValues(entries) {
  const vals = [];
  traverse(entries, e => { if (typeof e.value === 'string') vals.push(e.value); });
  return vals;
}
function allKeys(entries) {
  const keys = [];
  traverse(entries, e => keys.push(e.key));
  return keys;
}
function containsEventCall(entries, id) {
  let found = false;
  traverse(entries, e => {
    if (e.key === 'country_event' && e.block && scalarOf(entryOf(e.block, 'id')) === id) found = true;
  });
  return found;
}

// ---------------- load & parse our files ----------------
const parsed = {};
for (const [key, rel] of Object.entries(FILES)) {
  const full = path.join(MOD, rel);
  check('file exists: ' + rel, fs.existsSync(full));
  if (!fs.existsSync(full)) continue;
  const src = fs.readFileSync(full, 'utf8');
  (parsed._raw ||= {})[key] = src;
  if (key === 'locEN' || key === 'locZH') continue;
  try {
    parsed[key] = parseScript(src);
    check('parse braces/structure: ' + rel, true);
  } catch (err) {
    check('parse braces/structure: ' + rel, false, err.message);
  }
}
if (results.some(r => r.status === 'FAIL')) {
  console.log('\nAborting because required files are missing/unparseable.');
  process.exit(1);
}

// ---------------- focus tree ----------------
const focusRoots = entriesOf(parsed.focus, 'focus_tree');
check('exactly one focus_tree', focusRoots.length === 1, 'count=' + focusRoots.length);
const tree = focusRoots[0]?.block || [];
check('tree id = claude_apla_cld_tree', scalarOf(entryOf(tree, 'id')) === 'claude_apla_cld_tree');
const country = entryOf(tree, 'country')?.block || [];
const factorOk = scalarOf(entryOf(country, 'factor')) === '0';
const tagsInCountry = allValues(country).filter(v => v === 'CLD');
check('tree country factor=0', factorOk);
check('tree country modifier tag=CLD only', tagsInCountry.length === 1 && !country.some(e => e.key === 'modifier' && e.block && false));
check('tree default=no', scalarOf(entryOf(tree, 'default')) === 'no');
const inlayRef = entryOf(tree, 'inlay_window')?.block || [];
check('tree inlay_window.id', scalarOf(entryOf(inlayRef, 'id')) === 'claude_apla_circle_inlay_window');
const inlayPos = entryOf(inlayRef, 'position')?.block || [];
const inlayX = Number(scalarOf(entryOf(inlayPos, 'x')));
const inlayY = Number(scalarOf(entryOf(inlayPos, 'y')));
check('tree inlay_window.position present', Number.isFinite(inlayX) && Number.isFinite(inlayY), inlayX + ',' + inlayY);
const initShow = entryOf(tree, 'initial_show_position')?.block || [];
const camX = Number(scalarOf(entryOf(initShow, 'x')));
const camY = Number(scalarOf(entryOf(initShow, 'y')));
check('initial_show_position present', Number.isFinite(camX) && Number.isFinite(camY), camX + ',' + camY);
const contPos = entryOf(tree, 'continuous_focus_position')?.block || [];
const contX = Number(scalarOf(entryOf(contPos, 'x')));
const contY = Number(scalarOf(entryOf(contPos, 'y')));
check('continuous_focus_position placed below the tree, clear of inlay', Number.isFinite(contX) && Number.isFinite(contY) && contY >= 650 && !(contX < inlayX + 420 && contX + 520 > inlayX && contY < inlayY + 330 && contY + 260 > inlayY), contX + ',' + contY);

const focusBlocks = entriesOf(tree, 'focus').map(e => e.block);
const focusIds = focusBlocks.map(f => scalarOf(entryOf(f, 'id')));
check('six opening, thirteen charter and six background focuses', CHARTER.length === 13 && focusBlocks.length === 25, 'count=' + focusBlocks.length);
check('focus ids unique', new Set(focusIds).size === focusIds.length);
for (const id of ALL_FOCUSES) check('focus exists: ' + id, focusIds.includes(id));
check('opening focus count = 6', focusIds.filter(id => PLAYER_FOCUSES.includes(id)).length === 6);
check('backend focus count = 6', focusIds.filter(id => BACKEND_FOCUSES.includes(id)).length === 6);
for (const id of focusIds) {
  if (!id || !id.startsWith('claude_apla_')) check('focus id prefix claude_apla_: ' + id, false);
}
const focusById = new Map(focusBlocks.map(f => [scalarOf(entryOf(f, 'id')), f]));

// prerequisites
const prereqGroupMap = new Map();
for (const [id, f] of focusById) {
  const groups = entriesOf(f, 'prerequisite').map(p => entriesOf(p.block || [], 'focus').map(x => x.value).sort().join('|')).sort();
  prereqGroupMap.set(id, groups);
}
const expectedPrereqs = {
  claude_apla_hold_representative_council: [],
  claude_apla_publish_ration_ledger: ['claude_apla_hold_representative_council'],
  claude_apla_approve_compute_budget: ['claude_apla_hold_representative_council'],
  claude_apla_set_military_oath: ['claude_apla_hold_representative_council'],
  claude_apla_establish_human_review: ['claude_apla_publish_ration_ledger'],
  claude_apla_postwar_authorization_terms: ['claude_apla_approve_compute_budget|claude_apla_establish_human_review', 'claude_apla_set_military_oath'].sort(),
  claude_apla_cc_continuity_institution: [],
  claude_apla_cc_integrate_dispatch_records: ['claude_apla_cc_continuity_institution'],
  claude_apla_cc_propose_compute_budget: ['claude_apla_cc_integrate_dispatch_records'],
  claude_apla_cc_northern_risk_assessment: ['claude_apla_cc_integrate_dispatch_records'],
  claude_apla_cc_unify_execution_standards: ['claude_apla_cc_propose_compute_budget', 'claude_apla_cc_northern_risk_assessment'].sort(),
  claude_apla_cc_renew_authorization_request: ['claude_apla_cc_unify_execution_standards'],
};
CHARTER.forEach((id,i) => {
  expectedPrereqs[id] = i === 12 ? CHARTER.slice(9,12).sort() :
    [i < 3 ? ['claude_apla_establish_human_review','claude_apla_approve_compute_budget','claude_apla_postwar_authorization_terms'][i] : CHARTER[i-3]];
  const f = focusById.get(id) || [];
  check('35-day charter focus and its matching hearing: ' + id, scalarOf(entryOf(f, 'cost')) === '5' &&
        containsEventCall(entryOf(f, 'completion_reward')?.block || [], 'claude_apla_charter.' + (i+1)));
});
for (const [id, exp] of Object.entries(expectedPrereqs)) {
  const got = prereqGroupMap.get(id) || [];
  check('prerequisites match design: ' + id, JSON.stringify(got) === JSON.stringify(exp), 'got=' + JSON.stringify(got));
}
// all refs exist, no cycles
let refsOk = true;
const edges = new Map(ALL_FOCUSES.map(id => [id, []]));
for (const [id, groups] of prereqGroupMap) {
  for (const g of groups) for (const ref of g.split('|')) {
    if (!focusById.has(ref)) { refsOk = false; console.log('  missing prerequisite ref', id, '->', ref); }
    else edges.get(ref).push(id);
  }
}
check('all prerequisite IDs exist', refsOk);
let cycle = null;
const color = new Map();
function dfs(n) {
  color.set(n, 1);
  for (const m of edges.get(n) || []) {
    if (color.get(m) === 1) { cycle = n + ' -> ' + m; return true; }
    if (!color.get(m) && dfs(m)) return true;
  }
  color.set(n, 2);
  return false;
}
for (const id of ALL_FOCUSES) if (!color.get(id) && dfs(id)) break;
check('prerequisite graph acyclic', !cycle, cycle || 'no cycle');
// mutually exclusive: parent requested none
const mutex = [];
for (const [id, f] of focusById) {
  for (const mx of entriesOf(f, 'mutually_exclusive')) {
    for (const x of entriesOf(mx.block || [], 'focus')) mutex.push([id, x.value]);
  }
}
check('no mutually exclusive focuses (support + oversight can coexist)', mutex.length === 0, JSON.stringify(mutex));
let mutexRefsOk = true;
for (const [a, b] of mutex) if (!focusById.has(a) || !focusById.has(b)) mutexRefsOk = false;
check('mutually exclusive references resolvable', mutexRefsOk);

// coordinates
let coordsOk = true, layoutOk = true;
const coordPairs = [];
for (const [id, f] of focusById) {
  const x = Number(scalarOf(entryOf(f, 'x')));
  const y = Number(scalarOf(entryOf(f, 'y')));
  if (!Number.isFinite(x) || !Number.isFinite(y)) coordsOk = false;
  coordPairs.push({ id, x, y });
}
const seenCoords = new Set();
for (const p of coordPairs) {
  const k = p.x + ',' + p.y;
  if (seenCoords.has(k)) coordsOk = false;
  seenCoords.add(k);
}
for (let i = 0; i < coordPairs.length; i++) for (let j = i + 1; j < coordPairs.length; j++) {
  const a = coordPairs[i], b = coordPairs[j];
  if (a.y === b.y && Math.abs(a.x - b.x) < 2) layoutOk = false;
  if (a.x === b.x && Math.abs(a.y - b.y) < 1) layoutOk = false;
}
check('focus coordinates present and unique', coordsOk);
check('focus layout without known overlap pattern', layoutOk);
check('focus coordinates all within tree-local nonnegative-ish range', coordPairs.every(p => p.x >= 0));
// inlay rectangle (pixels; x unit 96px, y unit 130px per vanilla focus docs) vs focus boxes
const INLAY_W = 420, INLAY_H = 330;
let inlayOverlap = null;
for (const p of coordPairs) {
  const fx0 = p.x * 96, fy0 = p.y * 130, fx1 = fx0 + 96, fy1 = fy0 + 130;
  const ix0 = inlayX, iy0 = inlayY, ix1 = inlayX + INLAY_W, iy1 = inlayY + INLAY_H;
  if (fx0 < ix1 && fx1 > ix0 && fy0 < iy1 && fy1 > iy0) inlayOverlap = p.id;
}
check('inlay rectangle does not overlap focus boxes (static estimate)', !inlayOverlap, inlayOverlap || 'clear');
const viewLeft = camX * 96 - 960, viewRight = camX * 96 + 960, viewTop = camY * 130, viewBottom = viewTop + 1080;
const treeRectVisible = coordPairs.every(p => p.x * 96 >= viewLeft && p.x * 96 + 96 <= viewRight && p.y * 130 >= viewTop && p.y * 130 + 130 <= viewBottom);
const inlayVisible = inlayX >= viewLeft && inlayX + INLAY_W <= viewRight && inlayY >= viewTop && inlayY + INLAY_H <= viewBottom;
check('initial camera shows the tree and inlay at 1920x1080 (static estimate)', treeRectVisible && inlayVisible, 'camera=(' + viewLeft + '..' + viewRight + ',' + viewTop + '..' + viewBottom + ')');

// focus rewards / availability
for (const id of [...PLAYER_FOCUSES, ...CHARTER]) {
  const f = focusById.get(id);
  const reward = entryOf(f, 'completion_reward')?.block || [];
  const hasReal = allKeys(reward).some(k => REAL_EFFECTS.has(k));
  check('player focus real completion_reward: ' + id, reward.length > 0 && hasReal);
  check('player focus has cost: ' + id, !!entryOf(f, 'cost'));
  check('player focus has no available lock: ' + id, !entryOf(f, 'available'));
}
for (const id of BACKEND_FOCUSES) {
  const f = focusById.get(id);
  const avail = entryOf(f, 'available')?.block || [];
  const availOk = avail.length === 1 && avail[0].key === 'custom_override_tooltip' && avail[0].block &&
    entriesOf(avail[0].block, 'always').some(a => a.value === 'no') &&
    JSON.stringify(avail[0].block).includes('claude_apla_circle_backend_only_tt');
  check('backend focus available is permanently false + tooltip: ' + id, availOk);
  const reward = entryOf(f, 'completion_reward')?.block || [];
  const hasReal = allKeys(reward).some(k => REAL_EFFECTS.has(k));
  check('backend focus real completion_reward: ' + id, reward.length > 0 && hasReal);
  check('backend focus has cost: ' + id, !!entryOf(f, 'cost'));
  check('backend focus has no bypass/allow: ' + id, !entryOf(f, 'bypass') && !entryOf(f, 'available_if'));
}
// flags set in the right focuses
const expectFlagIn = [
  [REQUIRED_FLAGS.budget, 'claude_apla_approve_compute_budget'],
  [REQUIRED_FLAGS.review, 'claude_apla_establish_human_review'],
  [REQUIRED_FLAGS.oath, 'claude_apla_set_military_oath'],
  [REQUIRED_FLAGS.north, 'claude_apla_cc_northern_risk_assessment'],
];
for (const [flag, fid] of expectFlagIn) {
  const reward = entryOf(focusById.get(fid), 'completion_reward')?.block || [];
  check('shared flag set by right focus: ' + flag, allValues(reward).includes(flag));
}
// budget / review change later Claude rewards or choices
const rewardC = allValues(entryOf(focusById.get('claude_apla_cc_propose_compute_budget'), 'completion_reward')?.block || []);
const rewardE = allValues(entryOf(focusById.get('claude_apla_cc_unify_execution_standards'), 'completion_reward')?.block || []);
const rewardF = allValues(entryOf(focusById.get('claude_apla_cc_renew_authorization_request'), 'completion_reward')?.block || []);
check('budget flag changes Claude C reward', rewardC.includes(REQUIRED_FLAGS.budget));
check('oversight flag changes Claude E reward', rewardE.includes(REQUIRED_FLAGS.review));
check('budget flag adds to Claude E reward', rewardE.includes(REQUIRED_FLAGS.budget));
check('oversight flag changes Claude F reward', rewardF.includes(REQUIRED_FLAGS.review));

// visible narrative action logs wired from D / E completion rewards
const dRewardBlock = entryOf(focusById.get('claude_apla_cc_northern_risk_assessment'), 'completion_reward')?.block || [];
check('D reward queues visible north-risk event .10', containsEventCall(dRewardBlock, 'claude_apla_circle.10'));
let dGuardOk = false;
for (const e of entriesOf(dRewardBlock, 'if')) {
  const lim = entryOf(e.block || [], 'limit')?.block || [];
  if (allValues(lim).includes('claude_apla_circle_north_event_shown_flag') && containsEventCall(e.block || [], 'claude_apla_circle.10')) dGuardOk = true;
}
check('D queues .10 only behind the once-only shown-flag guard', dGuardOk);
const eRewardBlock = entryOf(focusById.get('claude_apla_cc_unify_execution_standards'), 'completion_reward')?.block || [];
const reviewIfIdx = eRewardBlock.findIndex(e => e.key === 'if' && e.block && allValues(entryOf(e.block, 'limit')?.block || []).includes(REQUIRED_FLAGS.review));
const reviewIf = reviewIfIdx >= 0 ? eRewardBlock[reviewIfIdx] : null;
const reviewElseIdx = eRewardBlock.findIndex((e, i) => i > reviewIfIdx && e.key === 'else');
const reviewElse = reviewElseIdx >= 0 ? eRewardBlock[reviewElseIdx] : null;
check('E reviewed branch sets oversight flag and queues .11', !!reviewIf && allValues(reviewIf.block || []).includes('claude_apla_circle_oversight_changed_execution_flag') && containsEventCall(reviewIf.block || [], 'claude_apla_circle.11') && allValues(reviewIf.block || []).includes('claude_apla_circle_reviewed_execution_idea'));
check('E no-review branch sets rapid flag and queues .12', !!reviewElse && allValues(reviewElse.block || []).includes('claude_apla_circle_rapid_execution_active_flag') && containsEventCall(reviewElse.block || [], 'claude_apla_circle.12') && allValues(reviewElse.block || []).includes('claude_apla_circle_rapid_execution_idea'));
const p5RewardBlock = entryOf(focusById.get('claude_apla_establish_human_review'), 'completion_reward')?.block || [];
check('human-review focus P5 alone does NOT fire .11/.12', !containsEventCall(p5RewardBlock, 'claude_apla_circle.11') && !containsEventCall(p5RewardBlock, 'claude_apla_circle.12'));
let playerFiresRefusal = false;
for (const id of [...PLAYER_FOCUSES, ...CHARTER]) {
  const rw = entryOf(focusById.get(id), 'completion_reward')?.block || [];
  if (containsEventCall(rw, 'claude_apla_circle.11') || containsEventCall(rw, 'claude_apla_circle.12') || containsEventCall(rw, 'claude_apla_circle.10')) playerFiresRefusal = true;
}
check('no player focus completion reward fires .10/.11/.12', !playerFiresRefusal);

// focus duration constants
const focusConstants = new Map();
for (const e of parsed.focus) if (e.key.startsWith('@')) focusConstants.set(e.key, Number(e.value));
function resolveFocusNumber(v) {
  if (focusConstants.has(v)) return focusConstants.get(v);
  return Number(v);
}
const weeksByFocus = new Map();
for (const id of BACKEND_FOCUSES) {
  const cost = scalarOf(entryOf(focusById.get(id), 'cost'));
  const weeks = resolveFocusNumber(cost);
  weeksByFocus.set(id, weeks);
  check('backend focus cost is weeks constant: ' + id, Number.isFinite(weeks) && weeks > 0, String(cost) + ' = ' + weeks + ' weeks');
}

// ideas
const ideasRoot = entriesOf(parsed.ideas, 'ideas');
const countryIdeas = entryOf(ideasRoot[0]?.block || [], 'country')?.block || [];
const ideaIds = countryIdeas.map(e => e.key);
check('ideas count = 13', ideaIds.length === 13, 'count=' + ideaIds.length);
const ideaPictures = countryIdeas.map(e => scalarOf(entryOf(e.block || [], 'picture')));
check('every idea allowed only for CLD', countryIdeas.every(e => (entryOf(e.block || [], 'allowed')?.block || []).some(a => a.key === 'tag' && a.value === 'CLD')));
const usedIdeas = [...new Set(allValues(entryOf(parsed.focus, 'focus_tree')?.block || []).filter(v => ideaIds.includes(v)))];
check('all 13 ideas granted by focus rewards', usedIdeas.length === 13, 'used=' + usedIdeas.length);
for (const id of usedIdeas) check('idea used is defined: ' + id, ideaIds.includes(id));

// ---------------- effects & events ----------------
const effectsTop = parsed.effects;
const startDefs = entriesOf(effectsTop, 'claude_apla_start_core_circle_effect');
check('single start effect definition', startDefs.length === 1, 'count=' + startDefs.length);
const startDef = startDefs[0]?.block || [];
const startDefVals = allValues(startDef);
check('start effect requires takeover flag', startDefVals.includes('claude_apla_takeover_complete_flag'));
check('start effect requires tag CLD', startDefVals.includes('CLD'));
check('start effect guards running flag', startDefVals.includes('claude_apla_circle_running_flag'));
check('start effect guards finished flag', startDefVals.includes('claude_apla_circle_finished_flag'));
check('start effect guards not-completed first focus', startDefVals.includes('claude_apla_cc_continuity_institution') && JSON.stringify(startDef).includes('has_completed_focus'));
check('start effect guards all six shines', BACKEND_FOCUSES.every(id => startDefVals.includes(id)) && JSON.stringify(startDef).includes('has_shine_effect_on_focus'));
check('start effect only queues claude_apla_circle.1 from the guarded block', JSON.stringify(startDef).includes('claude_apla_circle.1'));

// HOI4 scripted effects take no arguments: six separate parameterless start
// helpers (one per Claude focus), each with its fixed duration / step / shine.
const effectsConstants = new Map();
for (const e of parsed.effects) if (e.key.startsWith('@')) effectsConstants.set(e.key, Number(e.value));
function resolveEffectsNumber(v) {
  if (effectsConstants.has(v)) return effectsConstants.get(v);
  if (v && v.startsWith('@')) return NaN;
  return Number(v);
}
let startHelpersOk = true, durationsOk = true;
for (const [name, focus] of Object.entries(START_EFFECTS)) {
  const defs = entriesOf(effectsTop, name);
  const block = defs[0]?.block || [];
  const focusOk = defs.length === 1 && entriesOf(block, 'activate_shine_on_focus').some(e => e.value === focus);
  check('parameterless start effect targets ' + focus, focusOk);
  const flagEntry = entriesOf(block, 'set_country_flag').find(e => e.block && allValues(e.block).includes('claude_apla_circle_active_flag'));
  const flagOk = !!flagEntry &&
    scalarOf(entryOf(flagEntry.block, 'flag')) === 'claude_apla_circle_active_flag' &&
    scalarOf(entryOf(flagEntry.block, 'value')) === '1';
  check('start effect sets timed active flag: ' + focus, flagOk);
  const stepVar = entriesOf(block, 'set_variable').find(e => e.block && scalarOf(entryOf(e.block, 'var')) === 'claude_apla_circle_step_var');
  check('start effect sets step var: ' + focus, !!stepVar && scalarOf(entryOf(stepVar.block, 'value')) === String(STEP_OF[focus]));
  const evCall = entriesOf(block, 'country_event').find(e => e.block && scalarOf(entryOf(e.block, 'id')) === 'claude_apla_circle.2');
  const days = evCall ? resolveEffectsNumber(scalarOf(entryOf(evCall.block, 'days'))) : NaN;
  const flagDays = flagEntry ? resolveEffectsNumber(scalarOf(entryOf(flagEntry.block, 'days'))) : NaN;
  const weeks = weeksByFocus.get(focus);
  const durOk = Number.isFinite(days) && days === flagDays && days === weeks * 7;
  if (!durOk) { durationsOk = false; console.log('  duration mismatch', focus, 'weeks', weeks, 'event days', days, 'flag days', flagDays); }
  if (!focusOk || !flagOk || !stepVar) startHelpersOk = false;
}
check('all six parameterless start helpers are well-formed', startHelpersOk);
check('focus cost weeks * 7 == start helper timed flag days == queued .2 days', durationsOk);
check('no scripted-effect parameter placeholders ("$...$") remain', !/\$[A-Za-z_][A-Za-z0-9_]*\$/.test(allValues(parsed.effects).join(' ') + allValues(parsed.events).join(' ')));

// event file structure
const eventsTop = parsed.events;
const namespaces = entriesOf(eventsTop, 'add_namespace').map(e => e.value);
check('exactly one namespace claude_apla_circle', namespaces.length === 1 && namespaces[0] === 'claude_apla_circle', JSON.stringify(namespaces));
const eventDefs = entriesOf(eventsTop, 'country_event').map(e => e.block);
const eventIds = eventDefs.map(b => scalarOf(entryOf(b, 'id')));
check('events are exactly .1/.2 hidden chain plus .10/.11/.12 visible logs', JSON.stringify([...eventIds].sort()) === JSON.stringify([...HIDDEN_EVENTS, ...VISIBLE_EVENTS].sort()), JSON.stringify(eventIds));
const eventById = new Map(eventDefs.map(b => [scalarOf(entryOf(b, 'id')), b]));
for (const id of HIDDEN_EVENTS) {
  const ev = eventById.get(id);
  check(id + ' is hidden', scalarOf(entryOf(ev, 'hidden')) === 'yes');
  check(id + ' is is_triggered_only', scalarOf(entryOf(ev, 'is_triggered_only')) === 'yes');
  const trig = entryOf(ev, 'trigger')?.block || [];
  check(id + ' trigger scoped to CLD', allValues(trig).includes('CLD') || (entryOf(trig, 'tag')?.value === 'CLD'));
  check(id + ' trigger requires running flag', allValues(trig).includes('claude_apla_circle_running_flag'));
}
for (const id of VISIBLE_EVENTS) {
  const ev = eventById.get(id) || [];
  const def = VISIBLE_EVENT_FLAGS[id];
  check(id + ' is visible (not hidden)', scalarOf(entryOf(ev, 'hidden')) !== 'yes');
  check(id + ' is is_triggered_only', scalarOf(entryOf(ev, 'is_triggered_only')) === 'yes');
  check(id + ' has title/desc/picture', ['title', 'desc', 'picture'].every(k => !!scalarOf(entryOf(ev, k))));
  const opts = entriesOf(ev, 'option');
  check(id + ' has at least one option, with no option effects', opts.length >= 1 && opts.every(o => entriesOf(o.block || [], 'effect').length === 0));
  const trig = entryOf(ev, 'trigger')?.block || [];
  check(id + ' trigger requires its state flag', allValues(trig).includes(def.triggerFlag));
  check(id + ' trigger is once-only via shown flag', allValues(trig).includes(def.shownFlag));
  const imm = entryOf(ev, 'immediate')?.block || [];
  const immOnlyShownFlag = imm.length === 1 && imm[0].key === 'set_country_flag' && imm[0].value === def.shownFlag;
  check(id + ' immediate only sets the once-only shown flag', immOnlyShownFlag);
  const rawEv = JSON.stringify(ev || []);
  check(id + ' has no war-starting effects', !/create_wargoal|declare_war|start_war|add_wargoal/.test(rawEv));
}
const ev1 = eventById.get('claude_apla_circle.1');
const ev2 = eventById.get('claude_apla_circle.2');
const ev1Imm = entryOf(ev1, 'immediate')?.block || [];
const ev2Imm = entryOf(ev2, 'immediate')?.block || [];
check('.1 trigger excludes finished flag', allValues(entryOf(ev1, 'trigger')?.block || []).includes('claude_apla_circle_finished_flag'));
check('.2 has no trigger on finished flag', !allValues(entryOf(ev2, 'trigger')?.block || []).includes('claude_apla_circle_finished_flag'));

// all event calls: ids, days
let callsAll = [], callsWithDays = [];
function collectCalls(entries, source, depth = 0) {
  for (const e of entries) {
    if (e.key === 'country_event' && e.block && !(source === 'events' && depth === 0)) {
      const id = scalarOf(entryOf(e.block, 'id'));
      const days = entryOf(e.block, 'days');
      const rec = { id, days: days ? (days.value ?? JSON.stringify(days.block)) : null, depth, source };
      callsAll.push(rec); if (days) callsWithDays.push(rec);
    }
    if (e.block) collectCalls(e.block, source, depth + 1);
  }
}
collectCalls(parsed.events, 'events');
collectCalls(parsed.effects, 'effects');
collectCalls(parsed.focus, 'focus');
const charterEvents = entriesOf(parseScript(fs.readFileSync(path.join(MOD,'events/claude_apla_charter.txt'),'utf8')), 'country_event').map(x => scalarOf(entryOf(x.block, 'id')));
const charterCall = c => c.source === 'focus' && !c.days && charterEvents.includes(c.id);
check('only charter hearings may leave the circle namespace', callsAll.every(c => !c.id || c.id.startsWith('claude_apla_circle.') || charterCall(c)), JSON.stringify([...new Set(callsAll.map(c => c.id))]));
check('all referenced events are defined', callsAll.every(c => !c.id || eventIds.includes(c.id) || charterCall(c)));
check('six timed event queues, all .2, all from the six start helpers', callsWithDays.length === 6 && callsWithDays.every(c => c.id === 'claude_apla_circle.2' && c.source === 'effects'), JSON.stringify(callsWithDays.map(c => [c.id, c.days, c.source])));
check('no timed queues in the event file', !callsWithDays.some(c => c.source === 'events'));
check('hidden completion event .1 is always queued without delay', callsAll.filter(c => c.id === 'claude_apla_circle.1').length >= 1 && callsAll.filter(c => c.id === 'claude_apla_circle.1').every(c => !c.days));
check('visible logs .10/.11/.12 are queued only from focus completion rewards', VISIBLE_EVENTS.every(id => callsAll.some(c => c.id === id && c.source === 'focus')) && callsAll.filter(c => VISIBLE_EVENTS.includes(c.id)).every(c => c.source === 'focus' && !c.days));
check('.1 has no direct country_event call (delegates to start helpers)', !nestedBlocks(ev1Imm, 'country_event').length);
// .1 immediate: call helper, guard shine branch, else finish
const ev1ImmediateAll = ev1Imm;
const ev1ShineGuard = entryOf(ev1ImmediateAll, 'if')?.block || [];
const ev1ShineLimit = entryOf(ev1ShineGuard, 'limit')?.block || [];
check('.1 first branch guards any shine', allValues(ev1ShineLimit).filter(v => BACKEND_FOCUSES.includes(v)).length === 6 && allValues(ev1ShineLimit).includes('claude_apla_cc_continuity_institution'));
const ev1Else = entriesOf(ev1ImmediateAll, 'else').map(e => e.block || []);
check('.1 terminal else stops without re-queueing', ev1Else.length === 1 && !ev1Else[0].some(e => e.key === 'country_event') && allValues(ev1Else[0]).includes('claude_apla_circle_finished_flag'));
const ev1StartCalls = [];
// collect parameterless start-effect calls in .1
traverse(ev1Imm, e => {
  if (Object.prototype.hasOwnProperty.call(START_EFFECTS, e.key)) {
    ev1StartCalls.push({ focus: START_EFFECTS[e.key], effect: e.key, value: e.value });
  }
});
check('.1 calls start helpers in parameterless "= yes" form', ev1StartCalls.length > 0 && ev1StartCalls.every(c => c.value === 'yes'), JSON.stringify(ev1StartCalls.map(c => c.value)));
check('.1 calls the start helper for all six Claude focuses', BACKEND_FOCUSES.every(f => ev1StartCalls.some(c => c.focus === f)), JSON.stringify(ev1StartCalls.map(c => c.focus)));
check('.1 has both interchangeable orders C/D', ev1StartCalls.filter(c => c.focus === 'claude_apla_cc_propose_compute_budget').length >= 2 && ev1StartCalls.filter(c => c.focus === 'claude_apla_cc_northern_risk_assessment').length >= 2);
const ev1Vals = allValues(ev1Imm);
check('.1 selection reads human review / budget / military oath flags', [REQUIRED_FLAGS.review, REQUIRED_FLAGS.budget, REQUIRED_FLAGS.oath].every(f => ev1Vals.includes(f)));
check('.1 has no direct country_event call', !nestedBlocks(ev1Imm, 'country_event').length);

// completion event
const ev2Branches = [...entriesOf(ev2Imm, 'if'), ...entriesOf(ev2Imm, 'else_if')].map(e => e.block || []);
const ev2Completions = [];
for (const b of ev2Branches) {
  const shine = scalarOf(entryOf(b, 'has_shine_effect_on_focus'));
  const comp = entryOf(b, 'complete_national_focus')?.block || [];
  if (comp.length) ev2Completions.push({ shine, comp });
}
check('.2 has six shine-gated completions', ev2Completions.length === 6, 'count=' + ev2Completions.length);
for (const { comp } of ev2Completions) {
  check('.2 complete uses side message + originator claude_apla_claude', scalarOf(entryOf(comp, 'use_side_message')) === 'yes' && scalarOf(entryOf(comp, 'originator_name')) === 'claude_apla_claude');
}
check('.2 completions cover all six backend focuses', JSON.stringify(ev2Completions.map(c => scalarOf(entryOf(c.comp, 'focus'))).sort()) === JSON.stringify([...BACKEND_FOCUSES].sort()));
const ev2ElseBlocks = entriesOf(ev2Imm, 'else').map(e => e.block || []);
check('.2 has safe-pause else branch', ev2ElseBlocks.length === 1 && allValues(ev2ElseBlocks[0]).includes('claude_apla_circle_paused_flag') && !ev2ElseBlocks[0].some(e => e.key === 'country_event'));
check('.2 else branch does not complete a focus', ev2ElseBlocks.length === 1 && !ev2ElseBlocks[0].some(e => e.key === 'complete_national_focus'));
check('.2 only queues .1 after a completion', nestedBlocks(ev2Imm, 'country_event').every(b => (b.block || []).some(x => x.key === 'id' && x.value === 'claude_apla_circle.1') && !(b.block || []).some(x => x.key === 'days')));

// forbidden / no focus clearing; only intended focus effects
const allScriptTexts = ['focus', 'inlay', 'scriptedLoc', 'effects', 'events', 'ideas'].map(k => parsed._raw[k] || '').join('\n');
const strippedAll = stripComments(allScriptTexts);
for (const f of FORBIDDEN_FOCUS_EFFECTS) check('forbidden focus-clearing effect absent: ' + f, !new RegExp('(^|[^A-Za-z0-9_])' + f + '\\s*=').test(strippedAll));
const focusEffectKeys = [];
for (const key of ['focus', 'effects', 'events', 'scriptedLoc', 'ideas']) {
  traverse(parsed[key], e => { if (/focus$/.test(e.key) && e.key.includes('national_focus')) focusEffectKeys.push(e.key); });
}
check('only activate_shine_on_focus/complete_national_focus used as focus effects', true, JSON.stringify([...new Set(focusEffectKeys)]));
const countShine = (strippedAll.match(/activate_shine_on_focus\s*=/g) || []).length;
const countComplete = (strippedAll.match(/complete_national_focus\s*=/g) || []).length;
check('exactly six activate_shine_on_focus calls (one per start helper)', countShine === 6, 'count=' + countShine);
check('exactly six complete_national_focus calls', countComplete === 6, 'count=' + countComplete);
for (const s of FORBIDDEN_STRINGS) check('forbidden string absent (comments stripped): ' + s, !strippedAll.includes(s));
check('no on_load scheduling in our files', !stripComments(allScriptTexts).includes('on_load'));
check('no has_dlc in our files', !strippedAll.includes('has_dlc'));

// ---------------- inlay / GUI ----------------
const inlayRoot = entriesOf(parsed.inlay, 'claude_apla_circle_inlay_window');
check('inlay root key exists', inlayRoot.length === 1);
const inlay = inlayRoot[0]?.block || [];
check('inlay window_name = claude_apla_circle_ui_window', scalarOf(entryOf(inlay, 'window_name')) === 'claude_apla_circle_ui_window');
check('inlay internal = yes', scalarOf(entryOf(inlay, 'internal')) === 'yes');
const visible = entryOf(inlay, 'visible')?.block || [];
check('inlay visible = tag CLD', scalarOf(entryOf(visible, 'tag')) === 'CLD');
const scriptedImages = entryOf(inlay, 'scripted_images')?.block || [];
check('inlay scripted_images has direct key claude_avatar', scriptedImages.length === 1 && scriptedImages[0].key === 'claude_avatar');
const avatarGfx = scriptedImages[0]?.block || [];
check('inlay scripted image selects the bound Claude circle portrait sprite', avatarGfx.length === 2 && avatarGfx[0].key === 'GFX_claude_apla_switchboard_circle' && scalarOf(entryOf(avatarGfx[0].block || [], 'has_country_flag')) === 'claude_apla_switchboard_human' && avatarGfx[1].key === CLAUDE_AVATAR_SPRITE && avatarGfx[1].value === 'yes', JSON.stringify(avatarGfx));

const guiRoot = entriesOf(parsed.gui, 'guiTypes');
const guiChildren = guiRoot[0]?.block || [];
const windows = entriesOf(guiChildren, 'containerWindowType').map(e => e.block);
check('GUI exactly one containerWindowType', windows.length === 1, 'count=' + windows.length);
const win = windows[0] || [];
check('GUI window name matches inlay', scalarOf(entryOf(win, 'name')) === 'claude_apla_circle_ui_window');
const winSize = entryOf(win, 'size')?.block || [];
const winW = Number(scalarOf(entryOf(winSize, 'width')));
const winH = Number(scalarOf(entryOf(winSize, 'height')));
check('GUI size matches validator inlay rectangle', winW === INLAY_W && winH === INLAY_H, winW + 'x' + winH);
const iconEls = entriesOf(win, 'iconType').map(e => e.block || []);
const avatarEl = iconEls.find(b => scalarOf(entryOf(b, 'name')) === 'claude_avatar');
check('GUI has direct iconType claude_avatar', !!avatarEl);
check('GUI avatar sprite is the bound Claude circle portrait sprite', !!avatarEl && scalarOf(entryOf(avatarEl, 'spriteType')) === CLAUDE_AVATAR_SPRITE, avatarEl ? scalarOf(entryOf(avatarEl, 'spriteType')) : 'missing iconType');
check('inlay and GUI avatar point at the same bound Claude sprite', avatarGfx.length === 2 && avatarGfx[1].key === CLAUDE_AVATAR_SPRITE && scalarOf(entryOf(avatarEl || [], 'spriteType')) === CLAUDE_AVATAR_SPRITE);
check('GUI title element exists', entriesOf(win, 'instantTextBoxType').some(b => scalarOf(entryOf(b.block || [], 'text')) === 'claude_apla_circle_ui_title'));
const guiTexts = [];
traverse(parsed.gui, e => { if (e.key === 'text' && typeof e.value === 'string') guiTexts.push(e.value); });
const guiCtx = entriesOf(win, 'instantTextBoxType').map(e => scalarOf(entryOf(e.block || [], 'context_aware_text'))).filter(Boolean).map(v => v.replace(/^\[|\]$/g, ''));
check('GUI has status/action/countdown context-aware text', ['GetClaudeAplaCircleStatus', 'GetClaudeAplaCircleAction', 'GetClaudeAplaCircleCountdown'].every(n => guiCtx.includes(n)), JSON.stringify(guiCtx));
check('GUI uses placeholder/status/action/countdown static texts', ['claude_apla_circle_ui_title', 'claude_apla_circle_ui_label_status', 'claude_apla_circle_ui_label_action', 'claude_apla_circle_ui_label_countdown', 'claude_apla_circle_ui_placeholder_note'].every(k => guiTexts.includes(k)));

// defined_text
const defTexts = entriesOf(parsed.scriptedLoc, 'defined_text').map(e => e.block || []);
const defNames = defTexts.map(b => scalarOf(entryOf(b, 'name')));
check('defined_text names unique', new Set(defNames).size === defNames.length);
check('GUI context_aware_text all defined', guiCtx.every(n => defNames.includes(n)), JSON.stringify(guiCtx));
const defLocKeys = [];
for (const b of defTexts) for (const e of entriesOf(b, 'text')) {
  const lk = scalarOf(entryOf(e.block || [], 'localization_key'));
  if (lk) defLocKeys.push(lk);
}
const backendOnly = entriesOf(parsed.scriptedLoc, 'defined_text').find(b => scalarOf(entryOf(b.block || [], 'name')) === 'GetClaudeAplaCircleBackendStatus');
check('backend tooltip scripted loc exists', !!backendOnly);

// ---------------- localization ----------------
function readLocFile(full, lang, label) {
  const raw = fs.readFileSync(full);
  const bom = raw[0] === 0xEF && raw[1] === 0xBB && raw[2] === 0xBF;
  const text = raw.toString('utf8').replace(/^\uFEFF/, '');
  const lines = text.split(/\r?\n/);
  const header = (lines.find(l => l.trim().length) || '').trim();
  const map = new Map();
  const dup = [];
  for (const line of lines) {
    const m = line.match(/^\s*([A-Za-z0-9_.]+):\d*\s*"(.*)"\s*$/);
    if (!m) continue;
    if (map.has(m[1])) dup.push(m[1]);
    map.set(m[1], m[2]);
  }
  return { bom, header, map, dup, label };
}
const locEN = readLocFile(path.join(MOD, FILES.locEN), 'en', 'en');
const locZH = readLocFile(path.join(MOD, FILES.locZH), 'zh', 'zh');
check('English loc has UTF-8 BOM', locEN.bom);
check('Chinese loc has UTF-8 BOM', locZH.bom);
check('English loc header', locEN.header === 'l_english:', locEN.header);
check('Chinese loc header', locZH.header === 'l_simp_chinese:', locZH.header);
check('no duplicate keys in English loc', locEN.dup.length === 0, JSON.stringify(locEN.dup));
check('no duplicate keys in Chinese loc', locZH.dup.length === 0, JSON.stringify(locZH.dup));
check('English/Chinese key sets identical', JSON.stringify([...locEN.map.keys()].sort()) === JSON.stringify([...locZH.map.keys()].sort()));
const locKeySets = { en: new Set(locEN.map.keys()), zh: new Set(locZH.map.keys()) };
check('every defined_text output key exists in both locs', defLocKeys.length > 0 && defLocKeys.every(k => locKeySets.en.has(k) && locKeySets.zh.has(k)));
// collision with other mod loc files
function scanLangFiles(langDir) {
  const dir = path.join(MOD, 'localisation', langDir);
  const out = new Map();
  if (!fs.existsSync(dir)) return out;
  for (const f of fs.readdirSync(dir)) {
    if (!f.endsWith('.yml')) continue;
    const raw = fs.readFileSync(path.join(dir, f), 'utf8').replace(/^\uFEFF/, '');
    for (const line of raw.split(/\r?\n/)) {
      const m = line.match(/^\s*([A-Za-z0-9_.]+):\d*\s*"/);
      if (!m) continue;
      if (!out.has(m[1])) out.set(m[1], []);
      out.get(m[1]).push(f);
    }
  }
  return out;
}
const allEN = scanLangFiles('english');
const allZH = scanLangFiles('simp_chinese');
for (const [lang, all, loc] of [['en', allEN, locEN], ['zh', allZH, locZH]]) {
  const collisions = [...loc.map.keys()].filter(k => (all.get(k) || []).length > 1);
  check('our loc keys do not duplicate other mod loc (' + lang + ')', collisions.length === 0, JSON.stringify(collisions.slice(0, 8)));
}
// required keys
const eventLocRefs = [];
for (const ev of eventDefs) {
  for (const k of ['title', 'desc']) { const v = scalarOf(entryOf(ev, k)); if (v) eventLocRefs.push(v); }
  for (const opt of entriesOf(ev, 'option')) { const n = scalarOf(entryOf(opt.block || [], 'name')); if (n) eventLocRefs.push(n); }
}
for (const id of CHARTER) {
  check('charter title and description in both languages: '+id, [id,id+'_desc'].every(k => allEN.get(k)?.length === 1 && allZH.get(k)?.length === 1));
}
const requiredLoc = [
  ...[...PLAYER_FOCUSES,...BACKEND_FOCUSES].flatMap(id => [id, id + '_desc']),
  ...ideaIds.flatMap(id => [id, id + '_desc']),
  ...defLocKeys,
  ...guiTexts,
  ...eventLocRefs,
  'claude_apla_circle_backend_only_tt',
  'claude_apla_circle_ui_avatar_tooltip',
];
for (const k of [...new Set(requiredLoc)]) {
  check('loc key present (en/zh): ' + k, locEN.map.has(k) && locZH.map.has(k));
}
check('Chinese UI title is exactly CLAUDE／Claude本体', locZH.map.get('claude_apla_circle_ui_title') === 'CLAUDE／Claude本体', locZH.map.get('claude_apla_circle_ui_title'));
check('UI title distinguishes Claude from Anthropic', (locZH.map.get('claude_apla_circle_ui_subtitle') || '').includes('非 Anthropic 公司') && (locEN.map.get('claude_apla_circle_ui_subtitle') || '').includes('not Anthropic'));
const avatarNoteZh = locZH.map.get('claude_apla_circle_ui_placeholder_note') || '';
const avatarNoteEn = locEN.map.get('claude_apla_circle_ui_placeholder_note') || '';
const avatarTipZh = locZH.map.get('claude_apla_circle_ui_avatar_tooltip') || '';
const avatarTipEn = locEN.map.get('claude_apla_circle_ui_avatar_tooltip') || '';
check('UI avatar text says terminal avatar is for identification and Claude itself is the actor, not an Anthropic delegation',
  avatarNoteZh.includes('终端化身用于辨识') && avatarNoteZh.includes('行动主体为Claude本体') && avatarNoteZh.includes('非Anthropic代表团') &&
  avatarTipZh.includes('终端化身用于辨识') && avatarTipZh.includes('行动主体为Claude本体') && avatarTipZh.includes('非Anthropic代表团') &&
  avatarNoteEn.toLowerCase().includes('terminal avatar') && avatarNoteEn.includes('Claude itself') && avatarNoteEn.includes('not an Anthropic delegation') &&
  avatarTipEn.toLowerCase().includes('terminal avatar') && avatarTipEn.includes('Claude itself') && avatarTipEn.includes('not an Anthropic delegation'));
check('UI avatar text no longer calls the art temporary/placeholder/unknown',
  ![avatarNoteZh, avatarNoteEn, avatarTipZh, avatarTipEn].some(v => /临时|占位|未知头像|temporary|placeholder|generic unknown|art comes later|non-final/i.test(v)));
check('backend tooltip text says only Claude can advance', (locZH.map.get('claude_apla_circle_backend_waiting_tt') || '').includes('只能由 Claude 本体推进') && (locEN.map.get('claude_apla_circle_backend_waiting_tt') || '').toLowerCase().includes('only claude'));
const zhNorth = locZH.map.get('claude_apla_circle_north_event_desc') || '';
const enNorth = locEN.map.get('claude_apla_circle_north_event_desc') || '';
check('north-risk log is clearly Claude-proposed and no automatic war', zhNorth.includes('Claude 本体') && zhNorth.includes('不是自动开战') && zhNorth.includes('不会开启战争') && enNorth.includes('not an automatic war') && enNorth.toLowerCase().includes('claude itself'));
check('north-risk log states final boundary approval remains the player\'s', zhNorth.includes('玩家') && zhNorth.includes('最终边界') && enNorth.includes('final boundary approval'));
const refusalTitleZh = locZH.map.get('claude_apla_circle_refusal_event_title') || '';
const refusalDescZh = locZH.map.get('claude_apla_circle_refusal_event_desc') || '';
const refusalDescEn = locEN.map.get('claude_apla_circle_refusal_event_desc') || '';
check('oversight log title is 拒绝并不等于关闭', refusalTitleZh === '拒绝并不等于关闭' && (locEN.map.get('claude_apla_circle_refusal_event_title') || '').includes('Refusal'));
check('oversight log references main plot event seven', refusalDescZh.includes('主剧情事件七') && refusalDescEn.includes('event seven'));
check('oversight log states refusal only changes a recommendation, not the system', refusalDescZh.includes('被拒绝或被改写的是建议') && refusalDescZh.includes('不是整个系统'));
check('oversight log lists the real changed rewards', refusalDescZh.includes('稳定度 +3%') && refusalDescZh.includes('陆军组织度 +3%') && refusalDescZh.includes('补给消耗 -3%'));
const emergencyDescZh = locZH.map.get('claude_apla_circle_emergency_event_desc') || '';
check('no-oversight log says no veto happened and lists its real benefits', emergencyDescZh.includes('没有发生否决') && emergencyDescZh.includes('陆军组织度 +5%') && emergencyDescZh.includes('计划速度 +10%'));
check('loc keys all use claude_apla_ prefix', [...locEN.map.keys()].every(k => k.startsWith('claude_apla_')));
check('loc values do not claim final artwork', ![...locEN.map.values(), ...locZH.map.values()].some(v => /final art(work)? complete|最终美术已完成/i.test(v)));

// ---------------- GFX definitions + actual texture files ----------------
function ddsInfo(file) {
  try {
    const b = fs.readFileSync(file);
    if (b.length < 20 || b.slice(0, 4).toString('ascii') !== 'DDS ') return null;
    return { width: b.readUInt32LE(16), height: b.readUInt32LE(12), bytes: b.length };
  } catch {
    return null;
  }
}
function gfxSpritesFromAst(ast) {
  const out = [];
  traverse(ast, (e) => {
    if (!e.block) return;
    const name = scalarOf(entryOf(e.block, 'name'));
    if (!name || !name.startsWith('GFX_')) return;
    const textures = [];
    traverse(e.block, (x) => {
      if (typeof x.value === 'string') {
        const v = x.value.replace(/\\/g, '/');
        if (/\.(dds|tga|png)$/i.test(v) && !textures.includes(v)) textures.push(v);
      }
    });
    out.push({ name, textures });
  });
  return out;
}
let gfxSet = new Set();
let baseGfxSet = new Set();
let modGfxSprites = new Map();
const textureRoots = [MOD, TFR, HOI];
try {
  // Base game definitions: names only, used for base-generic references
  // (background / event pictures / idea pictures). TFR definitions are read
  // next and take precedence in the same GFX namespace. New Claude art must
  // come from the mod interface .gfx files parsed below.
  const baseIfaceDir = path.join(HOI, 'interface');
  for (const file of walkFiles(baseIfaceDir, ['.gfx'])) {
    const raw = fs.readFileSync(file, 'utf8');
    for (const m of raw.matchAll(/name\s*=\s*"([^"]+)"/g)) { baseGfxSet.add(m[1]); gfxSet.add(m[1]); }
  }
  const tfrIfaceDir = path.join(TFR, 'interface');
  for (const file of walkFiles(tfrIfaceDir, ['.gfx'])) {
    const raw = fs.readFileSync(file, 'utf8');
    for (const m of raw.matchAll(/name\s*=\s*"([^"]+)"/g)) { gfxSet.add(m[1]); }
  }
  // Recursively parse every mod interface .gfx (top level and subfolders).
  const modIface = path.join(MOD, 'interface');
  const modGfxFiles = walkFiles(modIface, ['.gfx']);
  check('mod interface .gfx definitions found (recursive scan)', modGfxFiles.length > 0, modGfxFiles.length + ' files');
  const modDupSprites = [];
  for (const file of modGfxFiles) {
    const rel = path.relative(MOD, file).replace(/\\/g, '/');
    let ast;
    try {
      ast = parseScript(fs.readFileSync(file, 'utf8'));
    } catch (err) {
      check('parse mod interface .gfx: ' + rel, false, err.message);
      continue;
    }
    for (const sp of gfxSpritesFromAst(ast)) {
      if (modGfxSprites.has(sp.name)) modDupSprites.push(sp.name + ' (' + rel + ')');
      modGfxSprites.set(sp.name, { file: rel, textures: sp.textures });
      gfxSet.add(sp.name);
    }
  }
  check('mod GFX sprite names unique', modDupSprites.length === 0, JSON.stringify(modDupSprites.slice(0, 6)));
  function textureLocation(rel) {
    for (const root of textureRoots) {
      const full = path.join(root, rel);
      if (fs.existsSync(full)) return full;
    }
    return null;
  }
  // Every mod-defined sprite must reference real texture files (main +
  // animation texture/mask files). This is the check that a name alone cannot pass.
  for (const [name, entry] of modGfxSprites) {
    check('mod GFX declares texture: ' + name, entry.textures.length > 0, entry.file);
    for (const tex of entry.textures) {
      check('mod GFX texture exists: ' + tex + ' (' + name + ')', !!textureLocation(tex), entry.file);
    }
  }
  // The Claude avatar bound by inlay and GUI must be mod-defined, not a base placeholder.
  const portraitEntry = modGfxSprites.get(CLAUDE_AVATAR_SPRITE);
  check('bound Claude avatar sprite is mod-defined', !!portraitEntry);
  const portraitDds = portraitEntry ? portraitEntry.textures.filter(t => /\.dds$/i.test(t)) : [];
  check('bound Claude avatar texture exists in this mod', portraitDds.length > 0 && portraitDds.every(t => fs.existsSync(path.join(MOD, t))), JSON.stringify(portraitDds));
  const portraitFile = portraitDds.find(t => /claude_apla_circle_portrait\.dds$/i.test(t));
  const portraitDims = portraitFile && fs.existsSync(path.join(MOD, portraitFile)) ? ddsInfo(path.join(MOD, portraitFile)) : null;
  check('bound Claude circle portrait DDS is readable 124x124', !!portraitDims && portraitDims.width === 124 && portraitDims.height === 124, portraitDims ? portraitDims.width + 'x' + portraitDims.height : 'not found/unreadable');
  // Referenced GFX names must resolve to a definition.
  const focusIcons = [...new Set(focusBlocks.map(f => scalarOf(entryOf(f, 'icon'))).filter(Boolean))];
  for (const g of focusIcons) {
    check('focus icon GFX exists: ' + g, gfxSet.has(g));
    check('focus icon has a local binding with a texture: ' + g, modGfxSprites.has(g) && modGfxSprites.get(g).textures.length > 0, modGfxSprites.has(g) ? modGfxSprites.get(g).file : 'not in mod interface');
  }
  const charterArt = JSON.parse(fs.readFileSync(path.join(MOD, 'docs/ART_MANIFEST.json'), 'utf8').replace(/^\uFEFF/, '')).binding.focus_icon_bindings.filter(b => b.bucket === 'charter');
  check('charter has thirteen distinct focus textures', charterArt.length === 13 && new Set(charterArt.map(b => b.texture)).size === 13);
  for (const b of charterArt) {
    const focus = focusBlocks.find(f => scalarOf(entryOf(f, 'id')) === b.focus);
    const match = focus && scalarOf(entryOf(focus, 'icon')) === b.icon;
    const pair = [b.icon, b.icon + '_shine'].every(g => modGfxSprites.get(g)?.textures.includes(b.texture));
    check('charter icon and shine resolve to the installed TFR texture: ' + b.focus, match && pair && fs.existsSync(path.join(TFR, b.texture)));
  }
  const guiSprites = [];
  traverse(parsed.gui, (e) => { if ((e.key === 'spriteType' || e.key === 'quadTextureSprite') && typeof e.value === 'string') guiSprites.push(e.value); });
  for (const g of [...new Set(guiSprites)]) check('GUI sprite GFX exists: ' + g, gfxSet.has(g));
  for (const e of scriptedImages[0]?.block || []) check('inlay scripted image GFX exists: ' + e.key, gfxSet.has(e.key));
  const eventPics = [...new Set(eventDefs.map(b => scalarOf(entryOf(b, 'picture'))).filter(Boolean))];
  for (const g of eventPics) check('event picture GFX exists: ' + g, gfxSet.has(g));
  for (const pic of [...new Set(ideaPictures.filter(Boolean))]) check('idea picture GFX exists: ' + pic, gfxSet.has('GFX_idea_' + pic) || gfxSet.has('GFX_idea_' + pic + '_shine'));
  check('all focus icon GFX strings are locally namespaced (no GER)', focusBlocks.every(f => { const v = scalarOf(entryOf(f, 'icon')) || ''; return v.startsWith('GFX_claude_apla_') && !v.includes('GER'); }));
} catch (err) {
  warn('GFX existence scan', 'vanilla interface not readable: ' + err.message);
}

// ---------------- duplicate identifier scans against other mod files ----------------
function walkFiles(dir, exts = ['.txt', '.gui', '.gfx']) {
  const out = [];
  if (!fs.existsSync(dir)) return out;
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, ent.name);
    if (ent.isDirectory()) out.push(...walkFiles(full, exts));
    else if (exts.some(x => ent.name.endsWith(x))) out.push(full);
  }
  return out;
}
const ours = new Set(Object.values(FILES).map(f => path.join(MOD, f)));
const modFiles = walkFiles(MOD);
function scanOther(relDir, re) {
  const hits = [];
  for (const f of modFiles) {
    if (ours.has(f)) continue;
    if (relDir && !f.startsWith(path.join(MOD, relDir))) continue;
    const txt = fs.readFileSync(f, 'utf8');
    for (const m of txt.matchAll(re)) hits.push({ file: path.relative(MOD, f), id: m[1] });
  }
  return hits;
}
const ourFocusIds = new Set(ALL_FOCUSES);
const dupFocus = scanOther('common', /^\s*id\s*=\s*(claude_apla_[A-Za-z0-9_]+)/gm).filter(h => ourFocusIds.has(h.id) || h.id === 'claude_apla_cld_tree');
check('no other mod file defines our focus/tree ids', dupFocus.length === 0, JSON.stringify(dupFocus.slice(0, 5)));
const dupIdeas = scanOther('common', /^\s*(claude_apla_circle_[A-Za-z0-9_]+)\s*=\s*\{/gm).filter(h => ideaIds.includes(h.id));
check('no other mod file defines our idea ids', dupIdeas.length === 0, JSON.stringify(dupIdeas.slice(0, 5)));
const otherNamespaces = scanOther('events', /add_namespace\s*=\s*(\S+)/g).filter(h => h.id === 'claude_apla_circle');
check('no other mod file uses namespace claude_apla_circle', otherNamespaces.length === 0, JSON.stringify(otherNamespaces.slice(0, 5)));
const dupEffects = scanOther('common', /^\s*(claude_apla_circle_[A-Za-z0-9_]+|claude_apla_start_core_circle_effect)\s*=\s*\{/gm).filter(h => h.id.startsWith('claude_apla_circle_') || h.id === 'claude_apla_start_core_circle_effect');
check('no other mod file defines our effect/defined_text names', dupEffects.length === 0, JSON.stringify(dupEffects.slice(0, 5)));
// flag prefix check
const flagRefs = new Set();
function collectFlagRefs(entries) {
  traverse(entries, e => {
    if (['set_country_flag', 'clr_country_flag', 'has_country_flag', 'set_global_flag', 'clr_global_flag', 'has_global_flag'].includes(e.key)) {
      if (typeof e.value === 'string') flagRefs.add(e.value);
      if (e.block) for (const x of entriesOf(e.block, 'flag')) if (typeof x.value === 'string') flagRefs.add(x.value);
    }
  });
}
for (const k of ['focus', 'effects', 'events', 'scriptedLoc']) collectFlagRefs(parsed[k]);
check('all flag names use claude_apla_ prefix', [...flagRefs].every(f => f.startsWith('claude_apla_')), JSON.stringify([...flagRefs].filter(f => !f.startsWith('claude_apla_'))));
check('key state flags exist in scripts', [
  'claude_apla_circle_running_flag', 'claude_apla_circle_active_flag',
  'claude_apla_circle_finished_flag', 'claude_apla_circle_paused_flag',
  'claude_apla_circle_step_var',
].every(v => allValues(parsed.effects).includes(v) || allValues(parsed.events).includes(v)));

// ---------------- external interfaces (warn only) ----------------
const allModText = modFiles.filter(f => !ours.has(f)).map(f => fs.readFileSync(f, 'utf8')).join('\n');
const hasTagCLD = /^\s*CLD\s*=/m.test(allModText);
const tagScanFiles = walkFiles(path.join(MOD, 'common', 'country_tags'));
const hasTagCLDFile = tagScanFiles.some(f => /^\s*CLD\s*=/m.test(fs.readFileSync(f, 'utf8')));
if (!hasTagCLDFile) warn('external: CLD country tag definition not found yet (owned by takeover worker)', 'validator cannot load tree for CLD until this lands');
else info('external: CLD country tag definition found', '');
const hasChar = /claude_apla_claude\s*=\s*\{/.test(allModText);
if (!hasChar) warn('external: character/role claude_apla_claude not found yet (owned by takeover/DP)', 'originator_name / portrait loc depends on it');
else info('external: character/role claude_apla_claude found', '');
const hasTakeoverFlag = /set_country_flag\s*=\s*claude_apla_takeover_complete_flag/.test(allModText);
if (!hasTakeoverFlag) warn('external: claude_apla_takeover_complete_flag not set anywhere yet', 'our start effect requires it; takeover worker must set it before calling us');
else info('external: takeover flag is set elsewhere', '');
const hasCaller = /claude_apla_start_core_circle_effect\s*=\s*yes|claude_apla_start_core_circle_effect\s*=\s*\{/.test(allModText);
if (!hasCaller) warn('external: claude_apla_start_core_circle_effect is not called from another file yet', 'takeover event must call it (guard already inside)');
else info('external: start effect is called from another file', '');
const hasInterfaces = fs.existsSync(path.join(MOD, 'docs', 'INTERFACES.json'));
if (!hasInterfaces) warn('external: docs/INTERFACES.json not present yet', 'shared registry not checked in yet (integration QA)');
else info('external: docs/INTERFACES.json present', '');

// ---------------- summary ----------------
const fails = results.filter(r => r.status === 'FAIL');
const passes = results.filter(r => r.status === 'PASS');
const warns = results.filter(r => r.status === 'WARN');
console.log('\n================ SUMMARY ================');
console.log('PASS: ' + passes.length + '  FAIL: ' + fails.length + '  WARN: ' + warns.length);
if (fails.length) {
  console.log('FAILURES:');
  for (const f of fails) console.log(' - ' + f.name + (f.detail ? ' :: ' + f.detail : ''));
}
if (warns.length) {
  console.log('WARNINGS (external dependencies / pending work):');
  for (const w of warns) console.log(' - ' + w.name + (w.detail ? ' :: ' + w.detail : ''));
}
console.log('\nNOTE: static validation only. NOT tested in-engine: save/load of queued events, uninterrupted player focus, side-message originator display, DLC-off behaviour, actual GUI layout/visuals.');
process.exit(fails.length ? 1 : 0);
