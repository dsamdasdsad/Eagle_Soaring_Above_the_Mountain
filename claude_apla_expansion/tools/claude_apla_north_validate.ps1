# Static validation for the North phase loop (claude_apla_north_*).
# Does not launch HOI4 and does not claim engine/runtime validation.
$ErrorActionPreference = 'Stop'
$Project = Split-Path -Parent $PSScriptRoot
$ModRoot = Split-Path -Parent $Project
$GameRoot = 'F:\steam\steamapps\common\Hearts of Iron IV'
$Tfr = 'F:\steam\steamapps\workshop\content\394360\3350890356'
$script:Failures = New-Object System.Collections.Generic.List[string]
function Fail([string]$msg) { $script:Failures.Add($msg); Write-Host ('FAIL: ' + $msg) }
function Pass([string]$msg) { Write-Host ('PASS: ' + $msg) }
function Flatten([string]$s) { return (($s -replace '\r', '') -replace '\n', ' ' -replace '\s+', ' ') }
function Find-All([string]$text, [string]$pattern, [string]$opts = '') {
    $o = [System.Text.RegularExpressions.RegexOptions]::None
    if ($opts -match 's') { $o = $o -bor [System.Text.RegularExpressions.RegexOptions]::Singleline }
    if ($opts -match 'm') { $o = $o -bor [System.Text.RegularExpressions.RegexOptions]::Multiline }
    return [regex]::Matches($text, $pattern, $o)
}
function Test-Braces([string]$path) {
    $text = [System.IO.File]::ReadAllText($path)
    $depth = 0; $inString = $false; $escaped = $false; $line = 1
    $chars = $text.ToCharArray()
    for ($i = 0; $i -lt $chars.Length; $i++) {
        $c = $chars[$i]
        if ($c -eq [char]10) { $line++; continue }
        if ($inString) {
            if ($escaped) { $escaped = $false; continue }
            if ($c -eq '\') { $escaped = $true; continue }
            if ($c -eq '"') { $inString = $false; continue }
            continue
        }
        if ($c -eq '#') { while ($i -lt $chars.Length -and $chars[$i] -ne [char]10) { $i++ }; $line++; continue }
        if ($c -eq '"') { $inString = $true; continue }
        if ($c -eq '{') { $depth++ }
        elseif ($c -eq '}') { $depth--; if ($depth -lt 0) { return ('negative depth at line ' + $line) } }
    }
    if ($inString) { return 'unterminated string' }
    if ($depth -ne 0) { return ('unbalanced depth ' + $depth) }
    return 'ok'
}
function Read-Loc([string]$path) {
    $bytes = [System.IO.File]::ReadAllBytes($path)
    $bom = ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF)
    $text = [System.IO.File]::ReadAllText($path)
    $lines = $text -split '\r?\n'
    $header = $false; $keys = New-Object System.Collections.Generic.List[string]; $dups = New-Object System.Collections.Generic.List[string]; $seen = @{}
    for ($i = 0; $i -lt $lines.Length; $i++) {
        $line = $lines[$i]
        if ($i -eq 0) {
            $clean = $line.TrimStart([char]0xFEFF)
            if ($clean -match '^l_(english|simp_chinese):\s*$') { $header = $true }
            continue
        }
        if ($line -match '^\s*#') { continue }
        if ($line -match '^\s*l_[a-z_]+:\s*$') { continue }
        $m = [regex]::Match($line, '^\s*([A-Za-z0-9_.]+)\s*:')
        if ($m.Success) {
            $k = $m.Groups[1].Value
            if ($seen.ContainsKey($k)) { $dups.Add($k) } else { $seen[$k] = $true; $keys.Add($k) }
        }
    }
    return [pscustomobject]@{ Bom = $bom; HeaderOk = $header; Keys = $keys; Dups = $dups; Set = $seen }
}

$required = @(
    'common\on_actions\claude_apla_north_on_actions.txt',
    'common\decisions\categories\claude_apla_north_decision_categories.txt',
    'common\decisions\claude_apla_north_decisions.txt',
    'common\ideas\claude_apla_north_ideas.txt',
    'common\dynamic_modifiers\claude_apla_north_dynamic_modifiers.txt',
    'events\claude_apla_north_events.txt',
    'localisation\english\claude_apla_north_l_english.yml',
    'localisation\simp_chinese\claude_apla_north_l_simp_chinese.yml',
    'docs\NORTH_PHASE_NOTES.md'
)
foreach ($rel in $required) { if (-not (Test-Path -LiteralPath (Join-Path $Project $rel))) { Fail ('missing required North file: ' + $rel) } }
Pass ('required North files checked (' + $required.Count + ')')

$ownedRelTxt = @(
    'common\on_actions\claude_apla_north_on_actions.txt',
    'common\decisions\categories\claude_apla_north_decision_categories.txt',
    'common\decisions\claude_apla_north_decisions.txt',
    'common\ideas\claude_apla_north_ideas.txt',
    'common\dynamic_modifiers\claude_apla_north_dynamic_modifiers.txt',
    'events\claude_apla_north_events.txt'
)
$txtFiles = @()
foreach ($rel in $ownedRelTxt) {
    $p = Join-Path $Project $rel
    if (-not (Test-Path -LiteralPath $p)) { Fail ('missing owned North script: ' + $rel) } else { $txtFiles += Get-Item -LiteralPath $p }
}
foreach ($f in $txtFiles) {
    $r = Test-Braces $f.FullName
    if ($r -ne 'ok') { Fail ('brace/string problem in ' + $f.Name + ': ' + $r) }
}
Pass ('brace/string scan of ' + $txtFiles.Count + ' North script files')

$hookPath = Join-Path $Project 'common\on_actions\claude_apla_north_on_actions.txt'
$eventPath = Join-Path $Project 'events\claude_apla_north_events.txt'
$decPath = Join-Path $Project 'common\decisions\claude_apla_north_decisions.txt'
$catPath = Join-Path $Project 'common\decisions\categories\claude_apla_north_decision_categories.txt'
$ideaPath = Join-Path $Project 'common\ideas\claude_apla_north_ideas.txt'
$dynPath = Join-Path $Project 'common\dynamic_modifiers\claude_apla_north_dynamic_modifiers.txt'
$hookText = [System.IO.File]::ReadAllText($hookPath)
$eventText = [System.IO.File]::ReadAllText($eventPath)
$decText = [System.IO.File]::ReadAllText($decPath)
$catText = [System.IO.File]::ReadAllText($catPath)
$ideaText = [System.IO.File]::ReadAllText($ideaPath)
$dynText = [System.IO.File]::ReadAllText($dynPath)
$allText = $hookText + $eventText + $decText + $catText + $ideaText + $dynText

# Bilingual localisation.
$locEn = Read-Loc (Join-Path $Project 'localisation\english\claude_apla_north_l_english.yml')
$locZh = Read-Loc (Join-Path $Project 'localisation\simp_chinese\claude_apla_north_l_simp_chinese.yml')
$locEnText = [System.IO.File]::ReadAllText((Join-Path $Project 'localisation\english\claude_apla_north_l_english.yml'))
$locZhText = [System.IO.File]::ReadAllText((Join-Path $Project 'localisation\simp_chinese\claude_apla_north_l_simp_chinese.yml'))
if (-not $locEn.Bom) { Fail 'North English loc lacks UTF-8 BOM' } else { Pass 'North English loc BOM present' }
if (-not $locZh.Bom) { Fail 'North Chinese loc lacks UTF-8 BOM' } else { Pass 'North Chinese loc BOM present' }
if (-not $locEn.HeaderOk) { Fail 'North English loc header not l_english:' }
if (-not $locZh.HeaderOk) { Fail 'North Chinese loc header not l_simp_chinese:' }
if ($locEn.Dups.Count -gt 0) { Fail ('North English duplicate loc keys: ' + ($locEn.Dups -join ', ')) }
if ($locZh.Dups.Count -gt 0) { Fail ('North Chinese duplicate loc keys: ' + ($locZh.Dups -join ', ')) }
$diff = Compare-Object ($locEn.Keys | Sort-Object) ($locZh.Keys | Sort-Object)
if ($diff) { foreach ($d in $diff) { Fail ('North loc key parity difference: ' + $d.SideIndicator + ' ' + $d.InputObject) } }
else { Pass ('North English/Chinese loc key parity (' + $locEn.Keys.Count + ' keys each)') }
foreach ($k in $locEn.Keys) { if ($k -notlike 'claude_apla_north*') { Fail ('non-North loc key: ' + $k) } }
if ($locEnText -notmatch 'The First Agenda After the Northern Campaign' -or $locZhText -notmatch '北方战役之后的第一份议程') { Fail 'North post-war title is not the "after the Northern Campaign" title' }
if ($locEnText -match 'The First Agenda After the War' -or $locZhText -match '战争之后的第一份议程') { Fail 'North post-war title still uses the full-war end wording' }
if ($locEnText -notmatch 'formal territorial settlement' -or $locZhText -notmatch '正式领土结算') { Fail 'North formal victory evidence text missing' }
if ($locEnText -notmatch 'wider American war and legal sovereignty remain unresolved' -or $locZhText -notmatch '全国性战争与法理归属仍未结束') { Fail 'North military victory caveat missing' }
if ($locEnText -notmatch 'did not meet the conditions for complete territorial settlement or military victory' -or $locZhText -notmatch '未达到完整领土结算或军事胜利的条件') { Fail 'North setback text is not neutral about the two victory conditions' }
if ($locEnText -match 'not all owned or controlled by CLD' -or $locZhText -match '并未全部由CLD拥有或控制') { Fail 'North setback text still asserts the inaccurate all-owned/controlled claim' }
Pass 'North post-war titles, formal/military victory evidence texts, and neutral setback text checked'

$refs = New-Object System.Collections.Generic.List[string]
foreach ($m in (Find-All $eventText '(?m)^\s*(?:title|desc|name|custom_effect_tooltip)\s*=\s*(claude_apla_north\.[A-Za-z0-9_.]+)' 'm')) { $refs.Add($m.Groups[1].Value) }
foreach ($m in (Find-All $eventText '(?m)^\s*text\s*=\s*(claude_apla_north\.[A-Za-z0-9_.]+)' 'm')) { $refs.Add($m.Groups[1].Value) }
foreach ($m in (Find-All ($eventText + $decText) 'custom_effect_tooltip\s*=\s*(claude_apla_north_[A-Za-z0-9_]+)')) { $refs.Add($m.Groups[1].Value) }
foreach ($m in (Find-All $catText '(?m)^\s*(claude_apla_north_[A-Za-z0-9_]+_category)\s*=\s*\{' 'm')) { $id = $m.Groups[1].Value; $refs.Add($id); $refs.Add($id + '_desc') }
foreach ($m in (Find-All $decText '(?m)^\s*(claude_apla_north_[A-Za-z0-9_]+_decision)\s*=\s*\{' 'm')) { $id = $m.Groups[1].Value; $refs.Add($id); $refs.Add($id + '_desc') }
foreach ($m in (Find-All $ideaText '(?m)^\s*(claude_apla_north_[A-Za-z0-9_]+_idea)\s*=\s*\{' 'm')) { $id = $m.Groups[1].Value; $refs.Add($id); $refs.Add($id + '_desc') }
$uniqueRefs = $refs | Sort-Object -Unique
foreach ($k in $uniqueRefs) {
    if (-not $locEn.Set.ContainsKey($k)) { Fail ('missing North English loc key: ' + $k) }
    if (-not $locZh.Set.ContainsKey($k)) { Fail ('missing North Chinese loc key: ' + $k) }
}
Pass ('North script-to-loc references checked: ' + $uniqueRefs.Count + ' keys')

# GFX references against Base + TFR only.
$gfxSet = @{}
foreach ($dir in @((Join-Path $GameRoot 'interface'), (Join-Path $Tfr 'interface'))) {
    if (Test-Path -LiteralPath $dir) {
        Get-ChildItem -LiteralPath $dir -Filter '*.gfx' -Recurse | ForEach-Object {
            $t = [System.IO.File]::ReadAllText($_.FullName)
            foreach ($m in (Find-All $t 'name\s*=\s*"(GFX_[A-Za-z0-9_]+)"')) { $gfxSet[$m.Groups[1].Value] = $true }
        }
    }
}
if ($gfxSet.Count -eq 0) { Fail 'could not read any GFX definitions for North' }
foreach ($m in (Find-All $eventText 'picture\s*=\s*(GFX_[A-Za-z0-9_]+)')) { if (-not $gfxSet.ContainsKey($m.Groups[1].Value)) { Fail ('missing North event GFX: ' + $m.Groups[1].Value) } }
foreach ($m in (Find-All ($catText + $decText) '(?m)^\s*icon\s*=\s*([A-Za-z0-9_]+)' 'm')) {
    $sprite = 'GFX_decision_' + $m.Groups[1].Value
    if (-not $gfxSet.ContainsKey($sprite)) { Fail ('missing North decision/category GFX: ' + $sprite) }
}
foreach ($m in (Find-All $ideaText 'picture\s*=\s*([A-Za-z0-9_]+)')) {
    $raw = $m.Groups[1].Value
    $sprite = if ($raw -like 'GFX_*') { $raw } else { 'GFX_idea_' + $raw }
    if (-not $gfxSet.ContainsKey($sprite)) { Fail ('missing North idea GFX: ' + $sprite) }
}
Pass ('North GFX references checked against ' + $gfxSet.Count + ' sprite definitions')

# Namespace and event references.
$ns = Find-All $eventText 'add_namespace\s*=\s*([A-Za-z0-9_]+)'
if ($ns.Count -ne 1 -or $ns[0].Groups[1].Value -ne 'claude_apla_north') { Fail 'event namespace is not exactly add_namespace = claude_apla_north' } else { Pass 'North event namespace add_namespace = claude_apla_north' }
$definedEvents = @{}
foreach ($m in (Find-All $eventText '(?m)^\s*id\s*=\s*(claude_apla_north\.[0-9]+)' 'm')) { $definedEvents[$m.Groups[1].Value] = $true }
if ($definedEvents.Count -ne 5) { Fail ('expected 5 North events, found ' + $definedEvents.Count) }
foreach ($n in @('1', '2', '3', '4', '5')) { if (-not $definedEvents.ContainsKey('claude_apla_north.' + $n)) { Fail ('missing North event claude_apla_north.' + $n) } }
$allScriptsForCalls = $hookText + $eventText + $decText
$calledEvents = @{}
foreach ($m in (Find-All $allScriptsForCalls '(?s)country_event\s*=\s*\{\s*id\s*=\s*(claude_apla_north\.[0-9]+)')) { $calledEvents[$m.Groups[1].Value] = $true; if (-not $definedEvents.ContainsKey($m.Groups[1].Value)) { Fail ('North event call without definition: ' + $m.Groups[1].Value) } }
foreach ($need in @('claude_apla_north.1', 'claude_apla_north.2', 'claude_apla_north.3', 'claude_apla_north.4', 'claude_apla_north.5')) { if (-not $calledEvents.ContainsKey($need)) { Fail ('North event never called: ' + $need) } }
$e1CallBlock = [regex]::Match($eventText, '(?s)id = claude_apla_north\.1.*?# \.2 Hidden execution event').Value
if (-not $e1CallBlock -or $e1CallBlock -match 'country_event\s*=\s*\{') { Fail 'event .1 schedules an event directly; the 14-day preparation must wait for the timed-flag hook' }
if ($decText -match 'claude_apla_north\.2') { Fail 'decision file schedules event .2 directly; it must come from the timed-flag hook' }
if ($eventText -notmatch 'id = claude_apla_north\.2\s+hidden = yes') { Fail 'event .2 is not hidden = yes' }
Pass ('North event definitions/calls checked: ' + (($definedEvents.Keys | Sort-Object) -join ', '))

# Shared input flags: read-only here.
$prereqFlags = @('claude_apla_takeover_complete_flag', 'claude_apla_northern_risk_assessed_flag', 'claude_apla_military_oath_set_flag')
foreach ($flag in $prereqFlags) {
    if ($decText -notmatch [regex]::Escape($flag)) { Fail ('North launch decision missing prerequisite flag: ' + $flag) }
    if ($eventText -notmatch [regex]::Escape($flag)) { Fail ('North events missing prerequisite flag: ' + $flag) }
}
foreach ($flag in @('claude_apla_human_review_enabled_flag', 'claude_apla_compute_budget_approved_flag')) {
    if ($eventText -notmatch [regex]::Escape($flag)) { Fail ('North post-war events missing shared settlement flag: ' + $flag) }
}
foreach ($flag in @('claude_apla_takeover_complete_flag', 'claude_apla_northern_risk_assessed_flag', 'claude_apla_military_oath_set_flag', 'claude_apla_human_review_enabled_flag', 'claude_apla_compute_budget_approved_flag')) {
    if ($allText -match ('(?s)(set_country_flag|clr_country_flag|set_global_flag|clr_global_flag)\s*=\s*(\{\s*flag\s*=\s*)?' + [regex]::Escape($flag))) { Fail ('North scripts write a shared input flag: ' + $flag) }
}
Pass 'shared input flags are read-only in North scripts'

# Pending / started / completed de-duplication.
$pendingSet = (Find-All $allText 'set_country_flag\s*=\s*claude_apla_north_pending_flag').Count
$prepSet = (Find-All $allText 'set_country_flag\s*=\s*claude_apla_north_prep_flag').Count
$timerSet = (Find-All $allText '(?s)set_country_flag\s*=\s*\{\s*flag = claude_apla_north_prep_timer_flag\s+days = 14\s+value = 1\s*\}').Count
$startedSet = (Find-All $allText 'set_country_flag\s*=\s*claude_apla_north_started_flag').Count
$completedSet = (Find-All $allText 'set_country_flag\s*=\s*claude_apla_north_completed_flag').Count
if ($pendingSet -ne 1) { Fail ('expected exactly one pending set, found ' + $pendingSet) }
if ($prepSet -ne 1) { Fail ('expected exactly one prep set, found ' + $prepSet) }
if ($timerSet -ne 1) { Fail ('expected exactly one 14-day prep timer set, found ' + $timerSet) }
if ($startedSet -ne 1) { Fail ('expected exactly one started set, found ' + $startedSet) }
if ($completedSet -ne 3) { Fail ('expected three mutually-exclusive completed sets (one per outcome branch), found ' + $completedSet) }
$launchBlock = [regex]::Match($decText, '(?s)claude_apla_north_launch_decision\s*=\s*\{.*?complete_effect').Value
foreach ($needle in @('NOT = { has_country_flag = claude_apla_north_pending_flag }', 'NOT = { has_country_flag = claude_apla_north_started_flag }', 'NOT = { has_country_flag = claude_apla_north_completed_flag }')) {
    if ((Flatten $launchBlock) -notmatch [regex]::Escape($needle)) { Fail ('launch decision missing lock: ' + $needle) }
}
$event1Block = [regex]::Match($eventText, '(?s)id = claude_apla_north\.1.*?option = \{').Value
foreach ($needle in @('has_country_flag = claude_apla_north_pending_flag', 'NOT = { has_country_flag = claude_apla_north_started_flag }', 'NOT = { has_country_flag = claude_apla_north_completed_flag }')) {
    if ((Flatten $event1Block) -notmatch [regex]::Escape($needle)) { Fail ('event .1 trigger missing lock: ' + $needle) }
}
$event2Guard = [regex]::Match($eventText, '(?s)id = claude_apla_north\.2.*?Base northern targets').Value
foreach ($needle in @('has_country_flag = claude_apla_north_pending_flag', 'has_country_flag = claude_apla_north_prep_flag', 'NOT = { has_country_flag = claude_apla_north_started_flag }', 'NOT = { has_country_flag = claude_apla_north_completed_flag }')) {
    if ((Flatten $event2Guard) -notmatch [regex]::Escape($needle)) { Fail ('event .2 guard missing lock: ' + $needle) }
}
if ($hookText -notmatch '(?s)has_country_flag = claude_apla_north_pending_flag\s+has_country_flag = claude_apla_north_prep_flag\s+NOT\s*=\s*\{\s*has_country_flag = claude_apla_north_prep_timer_flag\s*\}') { Fail 'hook preparation gate missing pending/prep/timer guard' }
if ($hookText -notmatch 'has_country_flag = claude_apla_north_started_flag' -or $hookText -notmatch 'NOT\s*=\s*\{\s*has_country_flag = claude_apla_north_completed_flag\s*\}') { Fail 'hook completion gate missing started/completed guard' }
Pass ('North pending/prep/timer/started/completed locks checked (pending set=' + $pendingSet + ', started set=' + $startedSet + ', completed set=' + $completedSet + ')')

# Targets, state snapshot, war declaration.
foreach ($tag in @('CAC', 'ORE', 'WAS', 'BBC', 'PDX', 'RCA')) {
    if ($eventText -notmatch ('country_exists = ' + $tag)) { Fail ('North target candidate missing country_exists: ' + $tag) }
}
if ($eventText -notmatch 'has_global_flag = RCA_northwest_republic_cascadia_flag') { Fail 'North RCA unified-Cascadia branch missing the real global flag' }
if ($eventText -notmatch 'country_exists = RCA') { Fail 'North RCA branch missing RCA existence check' }
$everyStateCount = (Find-All $eventText '(?s)every_state\s*=\s*\{\s*limit\s*=\s*\{\s*is_owned_by\s*=\s*(CAC|ORE|WAS|BBC|PDX|RCA)\s*\}\s*set_state_flag\s*=\s*claude_apla_north_objective_state_flag\s*\}').Count
if ($everyStateCount -ne 6) { Fail ('expected six target-state snapshots, found ' + $everyStateCount) }
$candidateGates = 0
foreach ($tag in @('CAC', 'ORE', 'WAS', 'BBC', 'PDX', 'RCA')) {
    $pat = '(?s)country_exists = ' + $tag + '\s+' + $tag + '\s*=\s*\{.*?\}\s+any_state\s*=\s*\{\s*is_owned_by = ' + $tag + '\s*\}\s*\}\s*' + $tag + '\s*=\s*\{\s*set_country_flag = claude_apla_north_target_flag'
    if ($eventText -match $pat) { $candidateGates++ } else { Fail ('candidate ' + $tag + ' lacks a nonempty owned-state gate in its validity limit') }
}
if ($candidateGates -ne 6) { Fail ('expected six nonempty candidate ownership gates, found ' + $candidateGates) }
$factionCount = (Find-All $eventText 'is_in_faction_with = CLD').Count
$subjectCount = (Find-All $eventText 'is_subject_of = CLD').Count
$puppetCount = (Find-All $eventText 'is_puppet_of = CLD').Count
if ($factionCount -lt 6 -or $subjectCount -lt 6 -or $puppetCount -lt 6) { Fail ('target validity needs same-faction/subject/puppet exclusion on all six candidates: faction=' + $factionCount + ' subject=' + $subjectCount + ' puppet=' + $puppetCount) }
$hasTargetsSet = (Find-All $eventText 'set_country_flag\s*=\s*claude_apla_north_has_targets_flag').Count
if ($hasTargetsSet -ne 6) { Fail ('expected six target-block has_targets sets, found ' + $hasTargetsSet) }
if ($eventText -notmatch '(?s)has_country_flag = claude_apla_north_has_targets_flag\s+any_state\s*=\s*\{\s*has_state_flag = claude_apla_north_objective_state_flag\s*\}\s*\}\s*(?:#[^\n]*\s*)*every_other_country\s*=\s*\{.*?NOT\s*=\s*\{\s*has_war_with = ROOT\s*\}.*?war_with_PREV = yes.*?set_country_flag = claude_apla_north_started_flag') { Fail 'North start/war path is not dominated by has_targets + nonempty objective-state guard' }
if ((Find-All $eventText 'war_with_PREV = yes').Count -ne 1) { Fail 'expected exactly one war_with_PREV declaration path' }
if ($eventText -notmatch '(?s)every_other_country\s*=\s*\{\s*limit\s*=\s*\{\s*has_country_flag = claude_apla_north_target_flag') { Fail 'war loop is not limited to this operation target flag' }
foreach ($forbidden in @('annex_country', 'annex_everything', 'transfer_state_to', 'end_wars', 'white_peace', 'force_peace', 'release_as')) {
    if ($allText -match ('\b' + $forbidden + '\b')) { Fail ('forbidden North effect found: ' + $forbidden) }
}
if ($allText -match '\bpuppet\s*=') { Fail 'forbidden puppet effect found in North scripts' }
Pass ('North targets/state snapshot/war loop checked: ' + $candidateGates + ' nonempty candidate gates, six state snapshots, 6 has_targets blocks, war/started dominated by nonempty objective guard; no annex/forced-peace effects')

# Completion must not rely on global peace; outcomes follow ownership.
if ($hookText -match 'USA_american_civil_war_over_global' -or $hookText -match 'USA_american_civil_war_global') { Fail 'North completion hook depends on the US civil-war global flags' }
foreach ($needle in @('has_country_flag = claude_apla_north_started_flag', 'has_country_flag = claude_apla_north_has_targets_flag', 'has_state_flag = claude_apla_north_objective_state_flag', 'has_country_flag = claude_apla_north_target_flag', 'has_war_with = ROOT')) {
    if ($hookText -notmatch [regex]::Escape($needle)) { Fail ('North completion hook missing: ' + $needle) }
}
if ($hookText -notmatch '(?s)NOT\s*=\s*\{\s*any_state\s*=\s*\{\s*has_state_flag = claude_apla_north_objective_state_flag\s+NOT\s*=\s*\{\s*is_owned_by = CLD\s*\}\s*\}\s*\}') { Fail 'North success gate is not "all marked states owned by CLD"' }
if ($hookText -notmatch '(?s)any_state\s*=\s*\{\s*has_state_flag = claude_apla_north_objective_state_flag\s+is_owned_by = CLD\s*\}') { Fail 'North partial-result check missing marked state owned by CLD' }
# Second victory evidence: all marked states controlled by CLD and all still-existing marked opponents capitulated.
if ($hookText -notmatch 'set_country_flag = claude_apla_north_outcome_military_victory_flag') { Fail 'North military-victory outcome flag missing' }
if ($hookText -notmatch 'is_controlled_by = CLD') { Fail 'North military-victory gate missing CLD control check' }
if ($hookText -notmatch 'has_capitulated = yes') { Fail 'North military-victory gate missing capitulation check' }
if ($hookText -notmatch '(?s)NOT\s*=\s*\{\s*any_other_country\s*=\s*\{\s*has_country_flag = claude_apla_north_target_flag\s+NOT\s*=\s*\{\s*has_capitulated = yes\s*\}\s*\}\s*\}') { Fail 'North military-victory gate must require every still-existing marked opponent to have capitulated' }
if ((Find-All $hookText 'id = claude_apla_north\.4').Count -lt 2) { Fail ('North event .4 should be fired for both formal and military victory; found ' + (Find-All $hookText 'id = claude_apla_north\.4').Count) }
$outer = [regex]::Match($hookText, '(?s)has_country_flag = claude_apla_north_has_targets_flag.*?# Evidence 1').Value
if (-not $outer -or $outer -match 'has_war_with') { Fail 'North outer victory gate waits for target wars to end; formal/military victory must not depend on national peace' }
$e4Block = [regex]::Match($eventText, '(?s)id = claude_apla_north\.4.*?option = \{').Value
if (-not $e4Block -or $e4Block -notmatch 'text = claude_apla_north\.4\.d\.formal' -or $e4Block -notmatch 'text = claude_apla_north\.4\.d\.military') { Fail 'North event .4 lacks conditional formal/military victory descriptions' }
if ($e4Block -notmatch '(?s)OR\s*=\s*\{\s*has_country_flag = claude_apla_north_outcome_success_flag\s+has_country_flag = claude_apla_north_outcome_military_victory_flag') { Fail 'North event .4 trigger does not accept both victory evidence flags' }
$iCompleted = $hookText.IndexOf('set_country_flag = claude_apla_north_completed_flag')
$i4 = $hookText.IndexOf('id = claude_apla_north.4')
$i5 = $hookText.IndexOf('id = claude_apla_north.5')
if ($iCompleted -lt 0 -or $i4 -lt 0 -or $i5 -lt 0 -or $i4 -lt $iCompleted -or $i5 -lt $iCompleted) { Fail 'North completion flag is not set before both .4/.5 outcome events' }
if ($eventText -notmatch 'id = claude_apla_north\.4' -or $eventText -notmatch 'id = claude_apla_north\.5') { Fail 'North outcome events are not defined in the North event file' }
$callsTo3 = (Find-All $eventText 'id = claude_apla_north\.3').Count
if ($callsTo3 -lt 2) { Fail ('North no-target/prerequisite-lapse branches should call .3; found ' + $callsTo3 + ' occurrences') }
Pass 'North completion uses only marked targets/states, not global peace; formal ownership and control+capitulation victory evidence both checked'

# Settlement: review chooses one of two ideas; budget adds a timed dynamic modifier.
if ((Find-All $eventText 'has_country_flag = claude_apla_human_review_enabled_flag').Count -lt 2) { Fail 'North post-war events do not both read the human-review flag' }
if ((Find-All $eventText 'has_country_flag = claude_apla_compute_budget_approved_flag').Count -lt 2) { Fail 'North post-war events do not both read the compute-budget flag' }
if ((Find-All $eventText 'add_ideas = claude_apla_north_constrained_government_idea').Count -lt 2 -or (Find-All $eventText 'add_ideas = claude_apla_north_expanding_authority_idea').Count -lt 2) { Fail 'North post-war events do not both add the review-route settlement ideas' }
if ((Find-All $eventText 'modifier = claude_apla_north_compute_budget_dynamic').Count -lt 2) { Fail 'North post-war events do not both apply the budget dynamic modifier' }
$ideaDefs = (Find-All $ideaText '(?m)^\s*claude_apla_north_[A-Za-z0-9_]+_idea\s*=\s*\{' 'm').Count
if ($ideaDefs -ne 2) { Fail ('expected exactly two North settlement ideas, found ' + $ideaDefs) }
if ($ideaText -notmatch 'stability_factor = 0\.05' -or $ideaText -notmatch 'political_power_gain = 0\.10' -or $ideaText -notmatch 'production_speed_buildings_factor = -0\.05') { Fail 'North constrained-government idea modifiers missing or changed' }
if ($ideaText -notmatch 'industrial_capacity_factory = 0\.05' -or $ideaText -notmatch 'production_speed_buildings_factor = 0\.05' -or $ideaText -notmatch 'stability_factor = -0\.03') { Fail 'North expanding-authority idea modifiers missing or changed' }
if ($dynText -notmatch 'claude_apla_north_compute_budget_dynamic' -or $dynText -notmatch 'production_speed_buildings_factor = 0\.05' -or $dynText -notmatch 'always = yes') { Fail 'North budget dynamic modifier definition missing or changed' }
Pass ('North settlement checked: 2 ideas + 1 timed-365-day dynamic modifier; review and budget flags both affect real modifiers')

# Boundaries: no phase-1 / core-circle IDs here; original-event-only list.
if ($allText -match 'claude_apla_influence_var') { Fail 'North scripts reference the phase-1 influence variable' }
if ($allText -match 'claude_apla\.\d' -or $allText -match 'claude_apla_circle\.\d') { Fail 'North scripts reference non-North event IDs' }
if ($allText -match 'claude_apla_wartime_cooperation_category') { Fail 'North scripts reference the phase-1 decision category' }
Pass 'North-owned scripts do not reference phase-1 variable/category or non-North event namespaces'

if ($script:Failures.Count -gt 0) {
    Write-Host ('NORTH STATIC VALIDATION FAILED (' + $script:Failures.Count + ' problems)')
    exit 1
}
Write-Host 'NORTH STATIC VALIDATION PASSED (Phase North only; not an engine runtime test)'
exit 0
