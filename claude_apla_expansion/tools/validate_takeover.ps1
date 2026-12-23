<#
    Claude: Temporary Authority - takeover DP's own static checks.
    Owned by the takeover DP. Does NOT modify any other worker's files or the
    Integration QA validator. Static only: it cannot prove engine scoping,
    save/load behaviour, GUI rendering or runtime war/faction inheritance.
#>
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$GameRoot = 'F:\steam\steamapps\common\Hearts of Iron IV'
$Tfr = 'F:\steam\steamapps\workshop\content\394360\3350890356'
$errors = [System.Collections.Generic.List[string]]::new()
$warnings = [System.Collections.Generic.List[string]]::new()
function Fail([string]$m) { $errors.Add($m) }
function Warn([string]$m) { $warnings.Add($m) }
function Read-Text([string]$rel) { Get-Content -LiteralPath (Join-Path $root $rel) -Raw -Encoding UTF8 }
function Test-Regex([string]$text, [string]$pattern) { return [regex]::IsMatch($text, $pattern) }
function Get-NamedBlock([string]$text, [string]$name) {
    $m = [regex]::Match($text, '(?m)^\s*' + [regex]::Escape($name) + '\s*=\s*\{')
    if (-not $m.Success) { return $null }
    $brace = $text.IndexOf('{', $m.Index)
    $depth = 0
    for ($i = $brace; $i -lt $text.Length; $i++) {
        if ($text[$i] -eq [char]123) { $depth++ }
        elseif ($text[$i] -eq [char]125) { $depth--; if ($depth -eq 0) { return $text.Substring($brace, $i - $brace + 1) } }
    }
    return $null
}
function Brace-State([string]$text) {
    $depth = 0; $min = 0; $line = 1; $firstNeg = 0
    $inStr = $false; $inComment = $false; $esc = $false
    foreach ($c in $text.ToCharArray()) {
        if ($inComment) { if ($c -eq [char]10) { $inComment = $false; $line++ }; continue }
        if ($inStr) {
            if ($esc) { $esc = $false }
            elseif ($c -eq [char]92) { $esc = $true }
            elseif ($c -eq [char]34) { $inStr = $false }
            elseif ($c -eq [char]10) { $line++ }
            continue
        }
        if ($c -eq [char]35) { $inComment = $true; continue }
        if ($c -eq [char]34) { $inStr = $true; continue }
        if ($c -eq [char]123) { $depth++ }
        elseif ($c -eq [char]125) { $depth--; if ($depth -lt $min) { $min = $depth; if ($firstNeg -eq 0) { $firstNeg = $line } } }
        elseif ($c -eq [char]10) { $line++ }
    }
    return [pscustomobject]@{ Depth = $depth; Min = $min; FirstNegativeLine = $firstNeg }
}

$txtFiles = @(
    'common/country_tags/claude_apla_takeover_country_tags.txt',
    'common/countries/claude_apla_cld_country.txt',
    'history/countries/CLD - American Continuity Administration.txt',
    'common/characters/claude_apla_cld_characters.txt',
    'common/scripted_triggers/claude_apla_takeover_scripted_triggers.txt',
    'common/decisions/categories/claude_apla_takeover_decision_categories.txt',
    'common/decisions/claude_apla_takeover_decisions.txt',
    'events/claude_apla_takeover_events.txt',
    'common/scripted_effects/claude_apla_takeover_scripted_effects.txt'
)
$locs = @(
    'localisation/english/claude_apla_takeover_l_english.yml',
    'localisation/simp_chinese/claude_apla_takeover_l_simp_chinese.yml'
)
foreach ($rel in ($txtFiles + $locs)) {
    if (-not (Test-Path -LiteralPath (Join-Path $root $rel))) { Fail "missing owned file: $rel" }
}
if ($errors.Count -gt 0) { $errors | ForEach-Object { Write-Output "ERROR: $_" }; exit 1 }

# ---------- 1) brace balance in owned script/text files ----------
$texts = @{}
foreach ($rel in $txtFiles) {
    $text = Read-Text $rel
    $texts[$rel] = $text
    $st = Brace-State $text
    if ($st.Depth -ne 0 -or $st.Min -lt 0) {
        Fail "brace imbalance in $rel : depth=$($st.Depth) min=$($st.Min) firstNegativeLine=$($st.FirstNegativeLine)"
    }
}

# ---------- 2) BOM + key parity for bilingual localisation ----------
$locKeys = @{}
foreach ($rel in $locs) {
    $bytes = [System.IO.File]::ReadAllBytes((Join-Path $root $rel))
    if ($bytes.Length -lt 3 -or $bytes[0] -ne 0xEF -or $bytes[1] -ne 0xBB -or $bytes[2] -ne 0xBF) { Fail "loc lacks UTF-8 BOM: $rel" }
    $raw = Read-Text $rel
    $ms = [regex]::Matches($raw, '(?m)^\s*([A-Za-z0-9_.]+):(?:0)?\s+')
    $keys = [System.Collections.Generic.HashSet[string]]::new()
    $dups = [System.Collections.Generic.List[string]]::new()
    foreach ($m in $ms) {
        $k = $m.Groups[1].Value
        if ($k -eq 'l_english' -or $k -eq 'l_simp_chinese') { continue }
        if (-not $keys.Add($k)) { $dups.Add($k) }
    }
    if ($dups.Count -gt 0) { Fail "duplicate loc keys in $rel : $($dups -join ', ')" }
    $locKeys[$rel] = $keys
}
$enKeys = $locKeys[$locs[0]]; $zhKeys = $locKeys[$locs[1]]
$onlyEn = @($enKeys | Where-Object { -not $zhKeys.Contains($_) } | Sort-Object)
$onlyZh = @($zhKeys | Where-Object { -not $enKeys.Contains($_) } | Sort-Object)
if ($onlyEn.Count -gt 0) { Fail "loc keys only in English: $($onlyEn -join ', ')" }
if ($onlyZh.Count -gt 0) { Fail "loc keys only in Simplified Chinese: $($onlyZh -join ', ')" }

# ---------- 3) country tag CLD: collision and definition path ----------
$tagRoots = @(
    (Join-Path $GameRoot 'common\country_tags'),
    (Join-Path $Tfr 'common\country_tags')
)
foreach ($dir in $tagRoots) {
    if (-not (Test-Path -LiteralPath $dir)) { Warn "tag source not found (QAGAME move?): $dir"; continue }
    Get-ChildItem -LiteralPath $dir -Filter '*.txt' | ForEach-Object {
        $t = Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8
        if (Test-Regex $t '(?m)^\s*CLD\s*=') { Fail "CLD is already declared in a source tree: $($_.FullName)" }
    }
}
$tagsText = $texts['common/country_tags/claude_apla_takeover_country_tags.txt']
$tm = [regex]::Match($tagsText, 'CLD\s*=\s*"([^"]+)"')
if (-not $tm.Success) { Fail 'CLD tag entry not found in takeover country_tags file' }
else {
    $defPath = Join-Path $root ('common/' + $tm.Groups[1].Value)
    if (-not (Test-Path -LiteralPath $defPath)) { Fail "country definition path does not exist: common/$($tm.Groups[1].Value)" }
}

# ---------- 4) history + character ----------
$histFiles = @(Get-ChildItem -LiteralPath (Join-Path $root 'history/countries') -Filter 'CLD - *.txt' -ErrorAction SilentlyContinue)
if ($histFiles.Count -ne 1) { Fail "expected exactly one history/countries/CLD - *.txt, found $($histFiles.Count)" }
else {
    $h = Get-Content -LiteralPath $histFiles[0].FullName -Raw -Encoding UTF8
    if (-not (Test-Regex $h '(?m)^\s*capital\s*=\s*\d+')) { Fail 'history file lacks capital' }
    if (-not (Test-Regex $h '(?m)^\s*ruling_party\s*=\s*communist')) { Fail 'history ruling_party is not communist' }
    if (-not (Test-Regex $h '(?m)^\s*recruit_character\s*=\s*claude_apla_claude')) { Fail 'history does not recruit claude_apla_claude' }
    if (Test-Regex $h '(?m)^\s*oob\s*=') { Fail 'history file has oob; units must be transferred, not spawned' }
}
$charText = $texts['common/characters/claude_apla_cld_characters.txt']
if (-not (Test-Regex $charText '(?m)claude_apla_claude\s*=\s*\{')) { Fail 'character claude_apla_claude is not defined in owned characters file' }

# ---------- 5) interface symbols owned elsewhere ----------
$treeFound = $false; $startFound = $false; $flagReadByCore = $false
$focusDir = Join-Path $root 'common/national_focus'
if (Test-Path -LiteralPath $focusDir) {
    Get-ChildItem -LiteralPath $focusDir -Filter '*.txt' | ForEach-Object {
        $t = Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8
        if (Test-Regex $t '(?m)^\s*id\s*=\s*claude_apla_cld_tree\s*$') { $treeFound = $true }
    }
}
$effDir = Join-Path $root 'common/scripted_effects'
Get-ChildItem -LiteralPath $effDir -Filter '*.txt' | ForEach-Object {
    $t = Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8
    if (Test-Regex $t '(?m)^\s*claude_apla_start_core_circle_effect\s*=\s*\{') {
        $startFound = $true
        if ($t -match 'claude_apla_takeover_complete_flag') { $flagReadByCore = $true }
    }
}
if (-not $treeFound) { Fail 'claude_apla_cld_tree is not defined by the core-circle module' }
if (-not $startFound) { Fail 'claude_apla_start_core_circle_effect is not defined' }
if (-not $flagReadByCore) { Fail 'core-circle start effect does not read claude_apla_takeover_complete_flag' }

$effectText = $texts['common/scripted_effects/claude_apla_takeover_scripted_effects.txt']
$eventsText = $texts['events/claude_apla_takeover_events.txt']
$decText = $texts['common/decisions/claude_apla_takeover_decisions.txt']
if (-not (Test-Regex $eventsText 'claude_apla_start_core_circle_effect\s*=\s*yes')) { Fail 'takeover event does not call claude_apla_start_core_circle_effect' }
if (-not (Test-Regex $effectText 'set_country_flag\s*=\s*claude_apla_takeover_complete_flag')) { Fail 'complete flag is not set as a country flag in the takeover effect' }
if (Test-Regex ($effectText + $eventsText) 'set_global_flag\s*=\s*claude_apla_takeover_complete_flag') { Fail 'complete flag must never be a global flag' }
if (-not (Test-Regex $effectText 'load_focus_tree\s*=\s*\{\s*tree\s*=\s*claude_apla_cld_tree\s*keep_completed\s*=\s*no\s*\}')) { Fail 'takeover effect does not load claude_apla_cld_tree with keep_completed = no' }

# ---------- 6) identity event gate really exists in phase 1 ----------
$event3Producer = $false
Get-ChildItem -LiteralPath (Join-Path $root 'events') -Filter '*.txt' | ForEach-Object {
    $t = Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8
    if ($t -match 'set_country_flag\s*=\s*claude_apla_event3_fired_flag') { $event3Producer = $true }
}
if (-not $event3Producer) { Fail 'phase 1 does not produce claude_apla_event3_fired_flag; hearing gate would be impossible' }
if (-not (Test-Regex $decText 'claude_apla_event3_fired_flag')) { Fail 'hearing decision does not require the identity event flag' }

# ---------- 7) influence variable ----------
if (-not (Test-Regex $effectText 'set_variable\s*=\s*\{\s*var\s*=\s*claude_apla_influence_var\s+value\s*=\s*ROOT\.claude_apla_influence_var\s*\}')) {
    Warn 'influence copy statement not found in expected cross-scope form (review manually)'
}
if (-not (Test-Regex $effectText 'clamp_variable\s*=\s*\{\s*var\s*=\s*claude_apla_influence_var\s+min\s*=\s*0\s+max\s*=\s*100\s*\}')) {
    Fail 'influence copy is not clamped 0..100 in the takeover effect'
}

# ---------- 8) mandatory migration mechanics (own effect) ----------
$idxChange = $effectText.IndexOf('change_tag_from = APA')
$idxAnnex = $effectText.IndexOf('annex_country = { target = APA')
if ($idxChange -lt 0) { Fail 'change_tag_from = APA missing' }
if ($idxAnnex -lt 0) { Fail 'annex_country target = APA missing' }
if ($idxChange -ge 0 -and $idxAnnex -ge 0 -and $idxChange -gt $idxAnnex) { Fail 'annex_country appears before change_tag_from (player would be eliminated first)' }
if (-not (Test-Regex $effectText 'every_enemy_country\s*=\s*\{\s*limit\s*=\s*\{\s*NOT\s*=\s*\{\s*has_war_with\s*=\s*CLD\s*\}\s*\}')) {
    Fail 'every_enemy_country war loop lacks the candidate enemy NOT has_war_with = CLD guard'
}
if (-not (Test-Regex $effectText 'faction_leader\s*=\s*\{\s*add_to_faction\s*=\s*CLD\s*\}')) { Fail 'faction join does not run in faction_leader scope adding CLD' }
if (-not (Test-Regex $effectText 'annex_country\s*=\s*\{\s*target\s*=\s*APA\s+transfer_troops\s*=\s*yes\s*\}')) { Fail 'annex_country transfer_troops = yes missing' }
if (-not (Test-Regex $effectText 'transfer_units_fraction\s*=\s*\{[^}]*target\s*=\s*CLD[^}]*size\s*=\s*1[^}]*stockpile_ratio\s*=\s*1')) {
    Warn 'transfer_units_fraction block does not match expected full-transfer shape (review manually)'
}
if (-not (Test-Regex $effectText 'add_country_leader_role\s*=\s*\{[^}]*character\s*=\s*claude_apla_claude[^}]*promote_leader\s*=\s*yes[^}]*ideology\s*=\s*neo_socialism')) {
    Fail 'Claude is not promoted to active leader with neo_socialism in the takeover effect'
}
if (Test-Regex ($effectText + $eventsText + $decText) '\bwhite_peace\b') { Fail 'forced white peace found in takeover scripts (forbidden)' }
if (Test-Regex ($effectText + $eventsText + $decText) 'replace_path') { Fail 'replace_path found in takeover files (forbidden)' }

# ---------- 9) decision structure ----------
if (-not (Test-Regex $decText 'claude_apla_takeover_prepare_hearing_decision\s*=\s*\{')) { Fail 'prepare hearing decision missing' }
if (-not (Test-Regex $decText 'claude_apla_takeover_authorization_hearing_decision\s*=\s*\{')) { Fail 'authorization hearing decision missing' }
if (-not (Test-Regex $decText 'claude_apla_takeover_authorization_hearing_decision\s*=\s*\{[\s\S]*?has_country_flag\s*=\s*claude_apla_event3_fired_flag')) { Fail 'final hearing does not require the identity event flag' }
if (-not (Test-Regex $decText 'days_re_enable\s*=\s*14')) { Fail 'prepare decision is missing a 14-day cooldown' }
if (-not (Test-Regex $decText 'cost\s*=\s*30')) { Fail 'prepare decision is missing its 30 PP cost' }
$catText = $texts['common/decisions/categories/claude_apla_takeover_decision_categories.txt']
if (-not (Test-Regex $catText 'claude_apla_takeover_category\s*=\s*\{[\s\S]*?visible\s*=\s*\{\s*has_country_flag\s*=\s*APA_politics_unlocked_flag\s*NOT\s*=\s*\{\s*has_country_flag\s*=\s*claude_apla_dispatch_active\s*\}\s*\}')) {
    Fail 'takeover category is not visible immediately after California unification'
}

# ---------- 10) event structure / namespace / once guard ----------
if (-not (Test-Regex $eventsText '(?m)^\s*add_namespace\s*=\s*claude_apla_takeover\s*$')) { Fail 'events file lacks add_namespace = claude_apla_takeover' }
if (-not (Test-Regex $eventsText 'id\s*=\s*claude_apla_takeover\.1') -or -not (Test-Regex $eventsText 'id\s*=\s*claude_apla_takeover\.2')) { Fail 'takeover event ids .1/.2 missing' }
$evIds = [regex]::Matches($eventsText, '(?m)^\s*id\s*=\s*(claude_apla_takeover\.\d+)') | ForEach-Object { $_.Groups[1].Value }
if (@($evIds | Group-Object | Where-Object { $_.Count -gt 1 }).Count -gt 0) { Fail 'duplicate event ids in takeover events file' }

# ---------- 11) loc keys required by our own scripts ----------
$required = [System.Collections.Generic.HashSet[string]]::new()
foreach ($k in @('CLD','CLD_DEF','CLD_ADJ','claude_apla_claude','claude_apla_takeover_category','claude_apla_takeover_category_desc')) { [void]$required.Add($k) }
foreach ($id in $evIds) {
    if ($id -eq 'claude_apla_takeover.90') {
        if (-not (Test-Regex $eventsText 'id\s*=\s*claude_apla_takeover\.90\s+is_triggered_only\s*=\s*yes\s+hidden\s*=\s*yes\s+trigger\s*=\s*\{\s*has_country_flag\s*=\s*claude_apla_takeover_pending_transfer\s*\}\s*immediate\s*=\s*\{\s*claude_apla_takeover_finish_transfer_effect\s*=\s*yes')) {
            Fail 'The post-switch callback must be hidden, guarded and call the transfer effect'
        }
        continue
    }
    [void]$required.Add($id + '.t'); [void]$required.Add($id + '.d')
}
$optNames = [regex]::Matches($eventsText, '(?m)^\s*name\s*=\s*([A-Za-z0-9_.]+)\s*$') | ForEach-Object { $_.Groups[1].Value }
foreach ($n in $optNames) { [void]$required.Add($n) }
$tts = [regex]::Matches(($eventsText + [char]10 + $decText), 'custom_effect_tooltip\s*=\s*([A-Za-z0-9_.]+)') | ForEach-Object { $_.Groups[1].Value }
foreach ($n in $tts) { [void]$required.Add($n) }
foreach ($dn in @('claude_apla_takeover_prepare_hearing_decision','claude_apla_takeover_authorization_hearing_decision')) { [void]$required.Add($dn); [void]$required.Add($dn + '_desc') }
foreach ($k in $required) {
    if (-not $enKeys.Contains($k)) { Fail "loc key missing (English): $k" }
    if (-not $zhKeys.Contains($k)) { Fail "loc key missing (Simplified Chinese): $k" }
}

# ---------- 12) ownership sanity across project ----------
$projTxt = Get-ChildItem -LiteralPath (Join-Path $root 'common'), (Join-Path $root 'events') -Filter '*.txt' -Recurse -ErrorAction SilentlyContinue
foreach ($f in $projTxt) {
    if ($f.FullName -eq (Join-Path $root 'common/decisions/claude_apla_takeover_decisions.txt')) { continue }
    $t = Get-Content -LiteralPath $f.FullName -Raw -Encoding UTF8
    if (Test-Regex $t '(?m)^\s*claude_apla_takeover_(prepare_hearing|authorization_hearing)_decision\s*=\s*\{') {
        Fail "takeover decision id duplicated outside owned decisions file: $($f.FullName)"
    }
}

# ---------- 13) all new definitions unique in the expansion ----------
$allProjectTxt = Get-ChildItem -LiteralPath (Join-Path $root 'common'), (Join-Path $root 'events') -Filter '*.txt' -Recurse -ErrorAction SilentlyContinue
$allTexts = @($allProjectTxt | ForEach-Object { Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8 })
$uniqueNames = @(
    'claude_apla_takeover_refuse_effect',
    'claude_apla_takeover_copy_valid_laws_effect',
    'claude_apla_takeover_execute_effect',
    'claude_apla_takeover_eligible_trigger',
    'claude_apla_takeover_ready_trigger',
    'claude_apla_takeover_prepare_ready_trigger',
    'claude_apla_takeover_prepare_hearing_decision',
    'claude_apla_takeover_authorization_hearing_decision',
    'claude_apla_claude'
)
foreach ($n in $uniqueNames) {
    $count = 0
    foreach ($t in $allTexts) { $count += ([regex]::Matches($t, '(?m)^\s*' + [regex]::Escape($n) + '\s*=\s*\{')).Count }
    if ($count -ne 1) { Fail "new definition '$n' appears $count times in the expansion (expected 1)" }
}
foreach ($eid in @('claude_apla_takeover.1','claude_apla_takeover.2')) {
    $count = 0
    foreach ($t in $allTexts) { $count += ([regex]::Matches($t, '(?m)^\s*id\s*=\s*' + [regex]::Escape($eid) + '\s*$')).Count }
    if ($count -ne 1) { Fail "event id '$eid' is defined $count times in the expansion (expected 1)" }
}

# ---------- 14) USA_civil_war_divisions: call present; upstream helper must be template-only ----------
if (-not (Test-Regex $effectText 'CLD\s*=\s*\{\s*new_country\s*=\s*yes[\s\S]{0,400}?USA_civil_war_divisions\s*=\s*yes')) {
    Fail 'USA_civil_war_divisions = yes is not called in the CLD founding block'
}
$upstreamScripted = @(
    (Join-Path $Tfr 'common\scripted_effects\TFR_scripted_effects_USA.txt')
)
$verifiedTemplateHelpers = 0
foreach ($src in $upstreamScripted) {
    if (-not (Test-Path -LiteralPath $src)) { Warn "upstream source not found: $src"; continue }
    $srcText = Get-Content -LiteralPath $src -Raw -Encoding UTF8
    $blk = Get-NamedBlock $srcText 'USA_civil_war_divisions'
    if (-not $blk) { Fail "USA_civil_war_divisions definition not found in $src"; continue }
    $dtCount = ([regex]::Matches($blk, 'division_template\s*=\s*\{')).Count
    if ($dtCount -ne 4) { Fail "USA_civil_war_divisions in $src has $dtCount division_template blocks (expected 4)" }
    foreach ($bad in @('create_unit','add_equipment','add_equipment_to_stockpile','set_variable','add_to_variable','subtract_from_variable','multiply_variable','set_research_slots','add_ideas','add_manpower','add_political_power','set_country_flag','set_global_flag','declare_war_on','load_oob','transfer_units_fraction','set_technology','inherit_technology','add_dynamic_modifier','country_event','add_core_of','if','limit')) {
        if (Test-Regex $blk ('(?m)^\s*' + [regex]::Escape($bad) + '\s*=')) { Fail "USA_civil_war_divisions in $src contains non-template key: $bad" }
    }
    if ((Test-Regex $blk '(?m)^\s*tag\s*=') -or (Test-Regex $blk 'original_tag')) { Fail "USA_civil_war_divisions in $src has a tag condition" }
    $verifiedTemplateHelpers++
}
if ($verifiedTemplateHelpers -ne 1) { Fail ('USA_civil_war_divisions must be verified from exactly one real TFR source (got ' + $verifiedTemplateHelpers + ')') }

# TFR-only source proof for states, sub-ideology, and the copied authorization flag.
$tfrDescriptor = Get-Content -LiteralPath (Join-Path $Tfr 'descriptor.mod') -Raw -Encoding UTF8
if ($tfrDescriptor -notmatch 'name\s*=\s*"The Fire Rises"' -or $tfrDescriptor -notmatch 'remote_file_id\s*=\s*"3350890356"') {
    Fail 'takeover state/ideology source is not verified as the real The Fire Rises workshop item'
}
$tfrStateText = ''
Get-ChildItem -LiteralPath (Join-Path $Tfr 'history\states') -Recurse -File -Filter '*.txt' | ForEach-Object {
    $tfrStateText += (Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8) + "`n"
}
foreach ($sid in @('941', '932', '931')) {
    if ($tfrStateText -notmatch ('(?m)^\s*id\s*=\s*' + $sid + '\b')) { Fail ('seed state ' + $sid + ' is not defined in real TFR history/states') }
}
$tfrIdeology = Get-Content -LiteralPath (Join-Path $Tfr 'common\ideologies\TFR_ideologies.txt') -Raw -Encoding UTF8
if ($tfrIdeology -notmatch '(?m)^\s*neo_socialism\s*=\s*\{') { Fail 'sub-ideology neo_socialism is not defined in real TFR TFR_ideologies.txt' }
$apaFlagHit = Get-ChildItem -LiteralPath (Join-Path $Tfr 'events') -Recurse -File -Filter '*.txt' |
    Select-String -Pattern 'set_country_flag\s*=\s*APA_politics_unlocked_flag\b' -List | Select-Object -First 1
if (-not $apaFlagHit) { Fail 'APA_politics_unlocked_flag has no real TFR setter' }
if ($errors.Count -eq 0) { Write-Host 'PASS: takeover uses TFR-only state/ideology/authorization proof and exactly one TFR template source' }

# ---------- 15) bound art resources (leader portrait, event 2 picture, CLD flags) ----------
$artVerified = 0
$flagFilesVerified = 0
function Resolve-ArtValue([string]$value, [string]$context) {
    $v = $value.Trim().Trim('"')
    if ($v.StartsWith('GFX_')) {
        if (-not $spriteMap.ContainsKey($v)) { Fail "art sprite '$v' ($context) is not defined in mod .gfx files"; return }
        $tex = $spriteMap[$v]
        if (-not $tex) { Fail "art sprite '$v' ($context) has no texturefile"; return }
        $texFile = Join-Path $root $tex
        if (-not (Test-Path -LiteralPath $texFile)) { Fail "art sprite '$v' texture missing: $tex"; return }
        $script:artVerified++
        return
    }
    if ($v -match '\.(dds|tga|png)$') {
        $artFile = Join-Path $root $v
        if (-not (Test-Path -LiteralPath $artFile)) { Fail "art file missing: $v ($context)"; return }
        $script:artVerified++
        return
    }
    Fail "unrecognized art reference '$v' ($context)"
}
$gfxFiles = @()
$gfxFiles += @(Get-ChildItem -LiteralPath (Join-Path $root 'gfx') -Filter '*.gfx' -Recurse -ErrorAction SilentlyContinue)
$gfxFiles += @(Get-ChildItem -LiteralPath (Join-Path $root 'interface') -Filter '*.gfx' -Recurse -ErrorAction SilentlyContinue)
$spriteMap = @{}
foreach ($gf in $gfxFiles) {
    $gt = Get-Content -LiteralPath $gf.FullName -Raw -Encoding UTF8
    foreach ($sm in [regex]::Matches($gt, 'spriteType\s*=\s*\{')) {
        $brace = $gt.IndexOf('{', $sm.Index)
        $depth = 0; $end = $brace
        for ($i = $brace; $i -lt $gt.Length; $i++) {
            if ($gt[$i] -eq [char]123) { $depth++ }
            elseif ($gt[$i] -eq [char]125) { $depth--; if ($depth -eq 0) { $end = $i; break } }
        }
        $blk = $gt.Substring($brace, $end - $brace + 1)
        $nm = [regex]::Match($blk, 'name\s*=\s*"([^"]+)"')
        $tx = [regex]::Match($blk, 'texturefile\s*=\s*"([^"]+)"')
        if ($nm.Success) {
            if ($tx.Success) { $spriteMap[$nm.Groups[1].Value] = $tx.Groups[1].Value }
            else { $spriteMap[$nm.Groups[1].Value] = '' }
        }
    }
}
if ($spriteMap.Count -eq 0) { Fail 'no mod .gfx sprite definitions found for the bound art' }

$charRootBlock = Get-NamedBlock $charText 'characters'
$claudeBlock = $null
if ($charRootBlock) { $claudeBlock = Get-NamedBlock $charRootBlock 'claude_apla_claude' }
else { $claudeBlock = Get-NamedBlock $charText 'claude_apla_claude' }
if (-not $claudeBlock) { Fail 'claude_apla_claude block not found for portrait verification' }
else {
    $portraitsBlock = Get-NamedBlock $claudeBlock 'portraits'
    if (-not $portraitsBlock) { Fail 'claude_apla_claude has no portraits block after art binding' }
    else {
        if (-not (Test-Regex $portraitsBlock 'large\s*=')) { Fail 'claude_apla_claude portraits block lacks a large portrait' }
        $portraitVals = [regex]::Matches($portraitsBlock, '(?m)^\s*(?:large|small|leader|army)\s*=\s*([^\s#]+)') | ForEach-Object { $_.Groups[1].Value }
        if (@($portraitVals).Count -eq 0) { Fail 'claude_apla_claude portraits block has no resolvable entries' }
        foreach ($pv in $portraitVals) { Resolve-ArtValue $pv 'claude_apla_claude portrait' }
    }
}

$eventBlocks = @()
foreach ($em in [regex]::Matches($eventsText, 'country_event\s*=\s*\{')) {
    $brace = $eventsText.IndexOf('{', $em.Index)
    $depth = 0; $end = $brace
    for ($i = $brace; $i -lt $eventsText.Length; $i++) {
        if ($eventsText[$i] -eq [char]123) { $depth++ }
        elseif ($eventsText[$i] -eq [char]125) { $depth--; if ($depth -eq 0) { $end = $i; break } }
    }
    $eventBlocks += ,($eventsText.Substring($brace, $end - $brace + 1))
}
$ev1Block = $eventBlocks | Where-Object { Test-Regex $_ 'id\s*=\s*claude_apla_takeover\.1\b' } | Select-Object -First 1
$ev2Block = $eventBlocks | Where-Object { Test-Regex $_ 'id\s*=\s*claude_apla_takeover\.2\b' } | Select-Object -First 1
if (-not $ev2Block) { Fail 'claude_apla_takeover.2 event block not found for art verification' }
else {
    $pm = [regex]::Match($ev2Block, 'picture\s*=\s*([^\s#]+)')
    if (-not $pm.Success) { Fail 'claude_apla_takeover.2 has no picture' }
    else {
        $pv2 = $pm.Groups[1].Value
        if (Test-Regex $pv2 '^GFX_report_event_generic_') { Fail "claude_apla_takeover.2 picture is still a base generic placeholder: $pv2" }
        else { Resolve-ArtValue $pv2 'claude_apla_takeover.2 picture' }
    }
}
if ($ev1Block) {
    $pm1 = [regex]::Match($ev1Block, 'picture\s*=\s*([^\s#]+)')
    if ($pm1.Success -and (Test-Regex $pm1.Groups[1].Value '^GFX_report_event_generic_')) {
        Warn "claude_apla_takeover.1 picture is still a base generic placeholder: $($pm1.Groups[1].Value)"
    }
}

foreach ($flag in @('gfx/flags/CLD.tga','gfx/flags/medium/CLD.tga','gfx/flags/small/CLD.tga','gfx/flags/CLD_communist.tga','gfx/flags/medium/CLD_communist.tga','gfx/flags/small/CLD_communist.tga')) {
    if (Test-Path -LiteralPath (Join-Path $root $flag)) { $flagFilesVerified++ }
    else { Fail "CLD flag file missing: $flag" }
}

# ---------- 16) migration guard ordering / success / failure checks ----------
$mainEffect = Get-NamedBlock $effectText 'claude_apla_takeover_execute_effect'
$finishEffect = Get-NamedBlock $effectText 'claude_apla_takeover_finish_transfer_effect'
if (-not $finishEffect -or -not $mainEffect.Contains('id = claude_apla_takeover.90 hours = 1')) { Fail 'Delayed post-switch confirmation missing' }
if (-not $finishEffect.Contains('has_country_flag = claude_apla_takeover_pending_transfer') -or -not $finishEffect.Contains('is_ai = no')) { Fail 'Post-switch confirmation guard missing' }
if ($mainEffect) { $mainEffect += [Environment]::NewLine + $finishEffect }
if (-not $mainEffect) { Fail 'main takeover effect block not found for migration guard checks' }
else {
    $firstTransfer = $mainEffect.IndexOf('transfer_state = PREV')
    $capture941 = $mainEffect.IndexOf('set_country_flag = claude_apla_takeover_src_capital_941_flag')
    $capture932 = $mainEffect.IndexOf('set_country_flag = claude_apla_takeover_src_capital_932_flag')
    $capture931 = $mainEffect.IndexOf('set_country_flag = claude_apla_takeover_src_capital_931_flag')
    if ($firstTransfer -lt 0) { Fail 'no transfer_state found in main takeover effect' }
    foreach ($pair in @(@('941',$capture941), @('932',$capture932), @('931',$capture931))) {
        if ($pair[1] -lt 0) { Fail "capital capture source flag missing: $($pair[0])" }
        elseif ($firstTransfer -ge 0 -and $pair[1] -ge $firstTransfer) { Fail "capital capture $($pair[0]) is not before the first transfer_state" }
    }
    $newCountryIdx = $mainEffect.IndexOf('new_country = yes')
    $copyCapitalIdx = $mainEffect.IndexOf('set_country_flag = claude_apla_takeover_capital_941_flag')
    if ($newCountryIdx -lt 0) { Fail 'new_country = yes missing in main effect' }
    if ($copyCapitalIdx -lt 0) { Fail 'capital marker copy to CLD missing' }
    if ($newCountryIdx -ge 0 -and $copyCapitalIdx -ge 0 -and $copyCapitalIdx -lt $newCountryIdx) { Fail 'capital marker copy runs before new_country' }

    $transfers = [regex]::Matches($mainEffect, 'transfer_state = PREV').Count
    $seedSets = [regex]::Matches($mainEffect, 'set_country_flag = claude_apla_takeover_cld_seeded_flag').Count
    if ($transfers -ne 5) { Fail "expected 5 transfer_state seed attempts, found $transfers" }
    if ($seedSets -ne 5) { Fail "expected 5 guarded seed-success sets, found $seedSets" }
    foreach ($m in [regex]::Matches($mainEffect, 'set_country_flag = claude_apla_takeover_cld_seeded_flag')) {
        $from = [Math]::Max(0, $m.Index - 500)
        $ctx = $mainEffect.Substring($from, $m.Index - $from)
        if (-not ($ctx.Contains('is_owned_by = CLD') -and $ctx.Contains('CLD = { any_owned_state = { always = yes } }'))) {
            Fail 'a seeded flag set is not guarded by owner=CLD and CLD-owns-a-state'
        }
    }
    if ($newCountryIdx -ge 0) {
        $guardStart = $mainEffect.LastIndexOf('has_country_flag = claude_apla_takeover_cld_seeded_flag', $newCountryIdx)
        if ($guardStart -lt 0) { Fail 'new_country entrance has no seeded-flag guard' }
        else {
            $gctx = $mainEffect.Substring($guardStart, $newCountryIdx - $guardStart)
            if (-not $gctx.Contains('CLD = { any_owned_state = { always = yes } }')) { Fail 'new_country entrance guard does not check actual CLD existence' }
        }
    }

    $clearStarted = [regex]::Matches($mainEffect, 'clr_country_flag = claude_apla_takeover_started_flag').Count
    $failFlagSets = [regex]::Matches($mainEffect, 'set_country_flag = claude_apla_takeover_switch_failed_flag').Count
    if ($clearStarted -lt 3) { Fail "expected at least 3 started-flag clears (eligibility/seed/switch failure), found $clearStarted" }
    if ($failFlagSets -lt 2) { Fail "expected at least 2 failure-flag sets (seed/switch failure), found $failFlagSets" }

    if (-not (Test-Regex $mainEffect 'keep_unit_leaders_trigger\s*=\s*\{\s*always\s*=\s*no\s*\}')) { Fail 'transfer_units_fraction does not keep all unit leaders transferable (keep_unit_leaders_trigger always = no)' }
    if (Test-Regex $mainEffect 'is_country_leader') { Fail 'is_country_leader role-based unit leader filter is still present' }
    if (-not (Test-Regex $mainEffect 'every_unit_leader\s*=\s*\{\s*set_nationality\s*=\s*CLD\s*\}')) { Fail 'every_unit_leader does not transfer all remaining unit leaders' }
    $promoteIdx = $mainEffect.IndexOf('add_country_leader_role')
    $everyLeaderIdx = $mainEffect.IndexOf('every_unit_leader')
    $transferIdx = $mainEffect.IndexOf('transfer_units_fraction')
    $annexIdx = $mainEffect.IndexOf('annex_country = { target = APA')
    if ($promoteIdx -lt 0) { Fail 'Claude promote call missing' }
    foreach ($pair in @(@('transfer_units_fraction',$transferIdx), @('every_unit_leader',$everyLeaderIdx), @('annex_country',$annexIdx))) {
        if ($promoteIdx -ge 0 -and $pair[1] -ge 0 -and $promoteIdx -lt $pair[1]) { Fail "Claude promotion occurs before $($pair[0])" }
    }

    $seedFailIdx = $mainEffect.IndexOf('# Seeding / actual CLD existence failed.')
    if ($seedFailIdx -ge 0) {
        $seedClear = $mainEffect.IndexOf('clr_country_flag = claude_apla_takeover_started_flag', $seedFailIdx)
        if ($seedClear -ge 0) {
            $winLen = [Math]::Min(400, $mainEffect.Length - $seedClear)
            $win = $mainEffect.Substring($seedClear, $winLen)
            foreach ($tok in @('new_country = yes','annex_country','transfer_units_fraction','add_to_war','add_to_faction')) {
                if ($win.Contains($tok)) { Fail "seeding-failure branch unexpectedly contains $tok" }
            }
        }
    }
}

Write-Output '--- takeover scoped static validation ---'
Write-Output ("owned text files: {0}; loc files: {1}; loc keys: {2}/{3}" -f $txtFiles.Count, $locs.Count, $enKeys.Count, $zhKeys.Count)
Write-Output ("event ids: {0}" -f (($evIds | Sort-Object) -join ', '))
Write-Output ("USA_civil_war_divisions template-helper sources verified: {0}" -f $verifiedTemplateHelpers)
Write-Output ("art resources verified: GFX/path refs={0}, CLD flag files={1}" -f $artVerified, $flagFilesVerified)
if ($warnings.Count -gt 0) { Write-Output ('WARNINGS (' + $warnings.Count + ')'); $warnings | ForEach-Object { Write-Output ("WARN: " + $_) } }
if ($errors.Count -gt 0) {
    Write-Output ('ERRORS (' + $errors.Count + ')')
    $errors | ForEach-Object { Write-Output ("ERROR: " + $_) }
    exit 1
}
Write-Output 'RESULT: PASS (takeover static checks only; no engine/runtime verification)'
exit 0
