# Static validation for Claude: Temporary Authority (Phase 1).
# Does not launch HOI4 and does not claim engine/runtime validation.
$ErrorActionPreference = 'Stop'
$Project = Split-Path -Parent $PSScriptRoot
$ModRoot = Split-Path -Parent $Project
$GameRoot = 'F:\steam\steamapps\common\Hearts of Iron IV'
$Tfr = 'F:\steam\steamapps\workshop\content\394360\3350890356'
$script:Failures = New-Object System.Collections.Generic.List[string]
function Fail([string]$msg) { $script:Failures.Add($msg); Write-Host ('FAIL: ' + $msg) }
function Pass([string]$msg) { Write-Host ('PASS: ' + $msg) }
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
        if ($c -eq "`n") { $line++; continue }
        if ($inString) {
            if ($escaped) { $escaped = $false; continue }
            if ($c -eq '\') { $escaped = $true; continue }
            if ($c -eq '"') { $inString = $false; continue }
            continue
        }
        if ($c -eq '#') {
            while ($i -lt $chars.Length -and $chars[$i] -ne "`n") { $i++ }
            $line++
            continue
        }
        if ($c -eq '"') { $inString = $true; continue }
        if ($c -eq '{') { $depth++ }
        elseif ($c -eq '}') { $depth--; if ($depth -lt 0) { return ('negative depth at line ' + $line) } }
    }
    if ($inString) { return 'unterminated string' }
    if ($depth -ne 0) { return ('unbalanced depth ' + $depth) }
    return 'ok'
}
function Get-BraceBlock([string]$text, [int]$openIndex) {
    $depth = 0; $inString = $false; $escaped = $false
    for ($i = $openIndex; $i -lt $text.Length; $i++) {
        $c = $text[$i]
        if ($inString) {
            if ($escaped) { $escaped = $false; continue }
            if ([int]$c -eq 92) { $escaped = $true; continue }
            if ($c -eq '"') { $inString = $false; continue }
            continue
        }
        if ($c -eq '"') { $inString = $true; continue }
        if ($c -eq '{') { $depth++ }
        elseif ($c -eq '}') { $depth--; if ($depth -eq 0) { return $text.Substring($openIndex, $i - $openIndex + 1) } }
    }
    return $null
}
function Get-ProjectGfxTextureMap([string]$dir) {
    $map = @{}
    if (-not (Test-Path -LiteralPath $dir)) { return $map }
    Get-ChildItem -LiteralPath $dir -Filter '*.gfx' -Recurse | ForEach-Object {
        $t = [System.IO.File]::ReadAllText($_.FullName)
        $ms = [regex]::Matches($t, '(?i)spriteType\s*=\s*\{')
        foreach ($m in $ms) {
            $open = $t.IndexOf('{', $m.Index)
            $block = Get-BraceBlock $t $open
            if ($block) {
                $nm = [regex]::Match($block, '(?i)name\s*=\s*"([^"]+)"')
                $tex = [regex]::Match($block, '(?i)texturefile\s*=\s*"([^"]+)"')
                if ($nm.Success -and $tex.Success) { $map[$nm.Groups[1].Value] = $tex.Groups[1].Value }
            }
        }
    }
    return $map
}
function Test-ProjectTexture([string]$rel) {
    if ([string]::IsNullOrWhiteSpace($rel)) { return $false }
    foreach ($root in @($Project, $Tfr, $GameRoot)) {
        $p = [System.IO.Path]::Combine($root, $rel)
        if (Test-Path -LiteralPath $p) { return $true }
    }
    return $false
}
function Read-Loc([string]$path) {
    $bytes = [System.IO.File]::ReadAllBytes($path)
    $bom = ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF)
    $text = [System.IO.File]::ReadAllText($path)
    $lines = $text -split "`r?`n"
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

# 1. Required files
$required = @(
    'descriptor.mod', 'TASK_PLAN.md',
    'common\on_actions\claude_apla_on_actions.txt',
    'common\scripted_effects\claude_apla_scripted_effects.txt',
    'common\scripted_localisation\claude_apla_scripted_localisation.txt',
    'common\decisions\categories\claude_apla_decision_categories.txt',
    'common\decisions\claude_apla_decisions.txt',
    'common\ideas\claude_apla_ideas.txt',
    'events\claude_apla_events.txt',
    'localisation\english\claude_apla_l_english.yml',
    'localisation\simp_chinese\claude_apla_l_simp_chinese.yml'
)
foreach ($rel in $required) { if (-not (Test-Path -LiteralPath (Join-Path $Project $rel))) { Fail ('missing required file: ' + $rel) } }
$topMod = Join-Path $ModRoot 'claude_apla_expansion.mod'
if (-not (Test-Path -LiteralPath $topMod)) { Fail 'missing top-level claude_apla_expansion.mod' }

# 2. Descriptor / dependency / path checks
$descPath = Join-Path $Project 'descriptor.mod'
$desc = [System.IO.File]::ReadAllText($descPath)
$topText = [System.IO.File]::ReadAllText($topMod)
if ($desc -match 'replace_path') { Fail 'descriptor.mod contains replace_path' }
if ($topText -match 'replace_path') { Fail 'top-level .mod contains replace_path' }
if ($desc -notmatch 'name\s*=\s*"Claude: Temporary Authority"') { Fail 'descriptor name mismatch' }
$descDeps = [regex]::Match($desc, 'dependencies\s*=\s*\{([^}]*)\}').Groups[1].Value
$descDepList = @([regex]::Matches($descDeps, '"([^"]+)"') | ForEach-Object { $_.Groups[1].Value })
if ($descDepList.Count -ne 1 -or $descDepList[0] -ne 'The Fire Rises') { Fail ('descriptor dependencies must be exactly The Fire Rises (found: ' + ($descDepList -join ', ') + ')') }
if ($desc -match '潜龙|LRD|3504418504') { Fail 'descriptor.mod still names LRD/Qianlong' }
if ($topText -match '潜龙|LRD|3504418504') { Fail 'top-level .mod still names LRD/Qianlong' }
$topDeps = [regex]::Match($topText, 'dependencies\s*=\s*\{([^}]*)\}').Groups[1].Value
$topDepList = @([regex]::Matches($topDeps, '"([^"]+)"') | ForEach-Object { $_.Groups[1].Value })
if ($topDepList.Count -ne 1 -or $topDepList[0] -ne 'The Fire Rises') { Fail ('top-level .mod dependencies must be exactly The Fire Rises (found: ' + ($topDepList -join ', ') + ')') }
$tfrDescriptor = [System.IO.File]::ReadAllText((Join-Path $Tfr 'descriptor.mod'))
if ($tfrDescriptor -notmatch 'name\s*=\s*"The Fire Rises"' -or $tfrDescriptor -notmatch 'remote_file_id\s*=\s*"3350890356"') { Fail 'TFR root descriptor is not The Fire Rises workshop item 3350890356' }
$baseSettings = [System.IO.File]::ReadAllText((Join-Path $GameRoot 'launcher-settings.json'))
if ($baseSettings -notmatch '"rawVersion"\s*:\s*"1\.20\.2\.1"') { Fail 'base game launcher-settings rawVersion is not the expected 1.20.2.1 install' }
if ($desc -notmatch 'supported_version\s*=\s*"1\.20\.\*"') { Fail 'supported_version not 1.20.*' }
$mPath = [regex]::Match($topText, 'path\s*=\s*"([^"]+)"')
if (-not $mPath.Success) { Fail '.mod has no path' }
else {
    $declared = [System.IO.Path]::GetFullPath($mPath.Groups[1].Value)
    $actual = [System.IO.Path]::GetFullPath($Project)
    if ($declared -ne $actual) { Fail ('mod path mismatch: ' + $declared + ' vs ' + $actual) }
}
$installedNames = @{}
Get-ChildItem -LiteralPath $ModRoot -Filter '*.mod' | ForEach-Object {
    $t = [System.IO.File]::ReadAllText($_.FullName)
    $m = [regex]::Match($t, 'name\s*=\s*"([^"]+)"')
    if ($m.Success) { $installedNames[$m.Groups[1].Value] = $true }
}
foreach ($dep in @('The Fire Rises')) { if (-not $installedNames.ContainsKey($dep)) { Fail ('dependency not installed/found: ' + $dep) } }

# 3. Brace balance (only the Phase-1 files owned by this task; parallel DP files are ignored)
$ownedRelTxt = @(
    'common\\on_actions\\claude_apla_on_actions.txt',
    'common\\scripted_effects\\claude_apla_scripted_effects.txt',
    'common\\scripted_localisation\\claude_apla_scripted_localisation.txt',
    'common\\decisions\\categories\\claude_apla_decision_categories.txt',
    'common\\decisions\\claude_apla_decisions.txt',
    'common\\ideas\\claude_apla_ideas.txt',
    'events\\claude_apla_events.txt'
)
$txtFiles = @()
foreach ($rel in $ownedRelTxt) {
    $p = Join-Path $Project $rel
    if (-not (Test-Path -LiteralPath $p)) { Fail ('missing owned Phase-1 script: ' + $rel) } else { $txtFiles += Get-Item -LiteralPath $p }
}
foreach ($f in $txtFiles) {
    $r = Test-Braces $f.FullName
    if ($r -ne 'ok') { Fail ('brace/string problem in ' + $f.Name + ': ' + $r) }
}
Pass ('brace/string scan of ' + $txtFiles.Count + ' script files')

# 4. Localisation
$locEn = Read-Loc (Join-Path $Project 'localisation\english\claude_apla_l_english.yml')
$locZh = Read-Loc (Join-Path $Project 'localisation\simp_chinese\claude_apla_l_simp_chinese.yml')
$locEnText = [System.IO.File]::ReadAllText((Join-Path $Project 'localisation\english\claude_apla_l_english.yml'))
$locZhText = [System.IO.File]::ReadAllText((Join-Path $Project 'localisation\simp_chinese\claude_apla_l_simp_chinese.yml'))
if (-not $locEn.Bom) { Fail 'English loc lacks UTF-8 BOM' } else { Pass 'English loc BOM present' }
if (-not $locZh.Bom) { Fail 'Chinese loc lacks UTF-8 BOM' } else { Pass 'Chinese loc BOM present' }
if (-not $locEn.HeaderOk) { Fail 'English loc header not l_english:' }
if (-not $locZh.HeaderOk) { Fail 'Chinese loc header not l_simp_chinese:' }
if ($locEn.Dups.Count -gt 0) { Fail ('English duplicate loc keys: ' + ($locEn.Dups -join ', ')) }
if ($locZh.Dups.Count -gt 0) { Fail ('Chinese duplicate loc keys: ' + ($locZh.Dups -join ', ')) }
$diff = Compare-Object ($locEn.Keys | Sort-Object) ($locZh.Keys | Sort-Object)
if ($diff) { foreach ($d in $diff) { Fail ('loc key parity difference: ' + $d.SideIndicator + ' ' + $d.InputObject) } }
else { Pass ('English/Chinese loc key parity (' + $locEn.Keys.Count + ' keys each)') }
foreach ($k in $locEn.Keys) { if ($k -notlike 'claude_apla*') { Fail ('non-prefixed loc key: ' + $k) } }

$refs = New-Object System.Collections.Generic.List[string]
$eventFile = Join-Path $Project 'events\claude_apla_events.txt'
$eventText = [System.IO.File]::ReadAllText($eventFile)
$decFile = Join-Path $Project 'common\decisions\claude_apla_decisions.txt'
$decText = [System.IO.File]::ReadAllText($decFile)
$catFile = Join-Path $Project 'common\decisions\categories\claude_apla_decision_categories.txt'
$catText = [System.IO.File]::ReadAllText($catFile)
$ideaFile = Join-Path $Project 'common\ideas\claude_apla_ideas.txt'
$ideaText = [System.IO.File]::ReadAllText($ideaFile)
$sLocFile = Join-Path $Project 'common\scripted_localisation\claude_apla_scripted_localisation.txt'
$sLocText = [System.IO.File]::ReadAllText($sLocFile)
foreach ($m in (Find-All $eventText '(?m)^\s*(?:title|desc|name|custom_effect_tooltip)\s*=\s*(claude_apla\.[A-Za-z0-9_.]+)' 'm')) { $refs.Add($m.Groups[1].Value) }
foreach ($m in (Find-All ($decText + "`n" + $eventText) 'custom_effect_tooltip\s*=\s*(claude_apla_[A-Za-z0-9_]+)')) { $refs.Add($m.Groups[1].Value) }
foreach ($m in (Find-All $catText '(?m)^\s*(claude_apla_[A-Za-z0-9_]+)\s*=\s*\{' 'm')) { $id = $m.Groups[1].Value; $refs.Add($id); $refs.Add($id + '_desc') }
foreach ($m in (Find-All $decText '(?m)^\s*(claude_apla_[A-Za-z0-9_]+_decision)\s*=\s*\{' 'm')) { $id = $m.Groups[1].Value; $refs.Add($id); $refs.Add($id + '_desc') }
foreach ($m in (Find-All $ideaText '(?m)^\s*(claude_apla_[A-Za-z0-9_]+_idea)\s*=\s*\{' 'm')) { $id = $m.Groups[1].Value; $refs.Add($id); $refs.Add($id + '_desc') }
foreach ($m in (Find-All $sLocText 'localization_key\s*=\s*(claude_apla_[A-Za-z0-9_]+)')) { $refs.Add($m.Groups[1].Value) }
$uniqueRefs = $refs | Sort-Object -Unique
foreach ($k in $uniqueRefs) {
    if (-not $locEn.Set.ContainsKey($k)) { Fail ('missing English loc key: ' + $k) }
    if (-not $locZh.Set.ContainsKey($k)) { Fail ('missing Chinese loc key: ' + $k) }
}
Pass ('script-to-loc references checked: ' + $uniqueRefs.Count + ' keys')

# 5. GFX references
$gfxSet = @{}
$projectSprites = @{}
$projectInterface = Join-Path $Project 'interface'
foreach ($dir in @($projectInterface, (Join-Path $Tfr 'interface'), (Join-Path $GameRoot 'interface'))) {
    if (Test-Path -LiteralPath $dir) {
        Get-ChildItem -LiteralPath $dir -Filter '*.gfx' -Recurse | ForEach-Object {
            $t = [System.IO.File]::ReadAllText($_.FullName)
            foreach ($m in (Find-All $t 'name\s*=\s*"(GFX_[A-Za-z0-9_]+)"')) {
                $gfxSet[$m.Groups[1].Value] = $true
                if ($dir -eq $projectInterface) { $projectSprites[$m.Groups[1].Value] = $true }
            }
        }
    }
}
$projectTextures = Get-ProjectGfxTextureMap $projectInterface
if ($gfxSet.Count -eq 0) { Fail 'could not read any GFX definitions' }
$referencedGfx = New-Object System.Collections.Generic.List[string]
foreach ($m in (Find-All $eventText 'picture\s*=\s*(GFX_[A-Za-z0-9_]+)')) {
    $sprite = $m.Groups[1].Value
    $referencedGfx.Add($sprite)
    if (-not $gfxSet.ContainsKey($sprite)) { Fail ('missing event GFX: ' + $sprite) }
}
$iconText = $catText + "`n" + $decText
foreach ($m in (Find-All $iconText '(?m)^\s*icon\s*=\s*([A-Za-z0-9_]+)' 'm')) {
    $sprite = 'GFX_decision_' + $m.Groups[1].Value
    $referencedGfx.Add($sprite)
    if (-not $gfxSet.ContainsKey($sprite)) { Fail ('missing decision/category GFX: ' + $sprite) }
}
foreach ($m in (Find-All $ideaText 'picture\s*=\s*([A-Za-z0-9_]+)')) {
    $raw = $m.Groups[1].Value
    $sprite = if ($raw -like 'GFX_*') { $raw } else { 'GFX_idea_' + $raw }
    $referencedGfx.Add($sprite)
    if (-not $gfxSet.ContainsKey($sprite)) { Fail ('missing idea GFX: ' + $sprite) }
}
$projectTexturesChecked = 0
foreach ($sprite in ($referencedGfx | Sort-Object -Unique)) {
    if ($projectSprites.ContainsKey($sprite)) {
        if (-not $projectTextures.ContainsKey($sprite)) { Fail ('project GFX has no parsed texturefile: ' + $sprite) }
        elseif (-not (Test-ProjectTexture ($projectTextures[$sprite]))) { Fail ('missing project GFX texture: ' + $sprite + ' -> ' + $projectTextures[$sprite]) }
        else { $projectTexturesChecked++ }
    }
}
Pass ('GFX references checked against ' + $gfxSet.Count + ' sprite definitions (project interface included); project textures verified: ' + $projectTexturesChecked)

# 6. Namespace / event references
$ns = Find-All $eventText 'add_namespace\s*=\s*([A-Za-z0-9_]+)'
if ($ns.Count -ne 1 -or $ns[0].Groups[1].Value -ne 'claude_apla') { Fail 'event namespace is not exactly add_namespace = claude_apla' }
else { Pass 'event namespace add_namespace = claude_apla' }
$hookText = [System.IO.File]::ReadAllText((Join-Path $Project 'common\\on_actions\\claude_apla_on_actions.txt'))
if ($hookText -notmatch 'on_daily_APA\s*=\s*\{') { Fail 'on_daily_APA hook missing' } else { Pass 'on_daily_APA hook present' }
foreach ($needle in @('tag = APA', 'country_exists = APA', 'has_global_flag = USA_american_civil_war_global', 'has_global_flag = claude_apla_intro_fired_global', 'has_country_flag = claude_apla_intro_fired_flag', 'has_country_flag = claude_apla_ledger_published_flag', 'value = 50', 'compare = greater_than_or_equals')) {
    if ($hookText -notmatch [regex]::Escape($needle)) { Fail ('hook missing expected gate: ' + $needle) }
}
# Human-only gates: both player-event limits must be is_ai = no; the intro limit must also require the war not be over.
$hookLimitAi = (Find-All $hookText '(?s)limit\s*=\s*\{\s*tag = APA\s+is_ai = no').Count
if ($hookLimitAi -lt 2) { Fail ('on_daily_APA player-event limits need is_ai = no; found ' + $hookLimitAi) }
if ($hookText -notmatch '(?s)limit\s*=\s*\{\s*tag = APA\s+is_ai = no\s+has_global_flag = USA_american_civil_war_global\s+NOT\s*=\s*\{\s*has_global_flag = USA_american_civil_war_over_global\s*\}\s+country_exists = APA') { Fail 'intro hook lacks is_ai = no + war-over exclusion in the same intro limit' }
$tagTriggers = (Find-All $eventText 'tag\s*=\s*APA').Count
if ($tagTriggers -lt 3) { Fail ('expected at least 3 event trigger tag = APA checks, found ' + $tagTriggers) }
$e1Trigger = [regex]::Match($eventText, '(?s)id\s*=\s*claude_apla\.1.*?immediate\s*=\s*\{').Value
if ($e1Trigger -match 'NOT\s*=\s*\{\s*has_country_flag\s*=\s*claude_apla_intro_fired_flag') { Fail 'event 1 trigger is blocked by the flag its own hook sets' }
# Human-only gates on all three event triggers; event 1 also excludes an already-ended civil war.
foreach ($n in @('1', '2', '3')) {
    $block = [regex]::Match($eventText, '(?s)id = claude_apla\.' + $n + '.*?immediate = \{').Value
    if (-not $block -or $block -notmatch 'is_ai = no') { Fail ('event ' + $n + ' trigger lacks is_ai = no') }
}
if ($e1Trigger -notmatch 'NOT\s*=\s*\{\s*has_global_flag = USA_american_civil_war_over_global') { Fail 'event 1 trigger lacks war-over exclusion' }
# Event 2 closed-state branch: A/B require the temporary authorization to be open;
# C is the only option after unification/war end and must be record-only.
$e2Block = [regex]::Match($eventText, '(?s)id = claude_apla\.2.*?# Event 3').Value
if (-not $e2Block) { Fail 'could not locate event 2 block for closed-state assertions' }
foreach ($opt in @('a', 'b')) {
    $ob = [regex]::Match($e2Block, '(?s)option\s*=\s*\{\s*name = claude_apla\.2\.' + $opt + '\s+trigger\s*=\s*\{').Value
    if ($ob) { $ob = Get-BraceBlock $e2Block ($e2Block.IndexOf($ob) + $ob.Length - 1) }
    if (-not $ob -or $ob -notmatch 'NOT\s*=\s*\{\s*has_country_flag = APA_politics_unlocked_flag\s*\}' -or $ob -notmatch 'NOT\s*=\s*\{\s*has_global_flag = USA_american_civil_war_over_global\s*\}') { Fail ('event 2 option ' + $opt + ' lacks the pre-unification/pre-war-end gate') }
}
$cStart = $e2Block.IndexOf('name = claude_apla.2.c')
$cBlock = if ($cStart -ge 0) { $e2Block.Substring($cStart) } else { '' }
if (-not $cBlock -or -not [regex]::IsMatch($cBlock, 'trigger\s*=\s*\{\s*OR\s*=\s*\{[^}]*APA_politics_unlocked_flag[^}]*USA_american_civil_war_over_global', [System.Text.RegularExpressions.RegexOptions]::Singleline)) { Fail 'event 2 option c is not limited to the closed state (unification or war over)' }
if ($cBlock -notmatch 'custom_effect_tooltip\s*=\s*claude_apla\.2\.c_effect_tt') { Fail 'event 2 closed-state option lacks its record tooltip' }
foreach ($bad in @('add_to_variable', 'add_timed_idea', 'add_stability', 'add_ideas', 'set_country_flag', 'set_variable', 'clamp_variable', 'hidden_effect', 'set_global_flag', 'add_political_power', 'add_war_support')) {
    if ($cBlock -match ('\b' + $bad + '\b')) { Fail ('event 2 closed-state option must not apply mechanical effects: ' + $bad) }
}
$e2EventTrigger = [regex]::Match($eventText, '(?s)id = claude_apla\.2.*?immediate = \{').Value
if ($e2EventTrigger -match 'APA_politics_unlocked_flag|USA_american_civil_war_over_global') { Fail 'event 2 must still fire when the temporary authorization is closed' }
$e2OptionCount = (Find-All $e2Block 'option\s*=\s*\{').Count
if ($e2OptionCount -ne 3) { Fail ('expected event 2 to have 3 options, found ' + $e2OptionCount) }
if ($e2Block -notmatch 'set_country_flag = claude_apla_event2_fired_flag') { Fail 'event 2 lost its fired de-duplication flag' }
Pass 'event 2 closed-state branch checked: A/B require pre-unification/pre-war-end, C record-only option requires unification or war over'
if ($sLocText -notmatch 'name = claude_apla_continuity_hearing_status') { Fail 'continuity hearing scripted loc name missing' }
if ($sLocText -notmatch 'original_tag = APA' -or $sLocText -notmatch 'APA_politics_unlocked_flag' -or $sLocText -notmatch 'has_country_flag = claude_apla_ledger_published_flag' -or $sLocText -notmatch 'value = 60') { Fail 'continuity hearing gate missing original_tag/unification flag/ledger flag/value 60' }
if ($sLocText -match 'claude_apla_phase2_debug_status' -or $locEnText -match 'claude_apla_phase2_debug_status' -or $locZhText -match 'claude_apla_phase2_debug_status') { Fail 'old internal-debug status id still present' }
foreach ($bad in @('Internal debug', 'not implemented', 'Phase-1 debug', 'belongs to a later phase', '内部调试', '尚未实装', '后续阶段', '阶段一调试值', '阶段一不会发生接管')) {
    if ($locEnText -match [regex]::Escape($bad) -or $locZhText -match [regex]::Escape($bad)) { Fail ('player-facing loc still contains removed debug/later-phase wording: ' + $bad) }
}
if ($locEnText -notmatch '\[claude_apla_continuity_hearing_status\]' -or $locZhText -notmatch '\[claude_apla_continuity_hearing_status\]') { Fail 'category description does not reference the continuity hearing status line' }
if ($locEnText -notmatch '§Y60§!' -or $locZhText -notmatch '§Y60§!') { Fail 'continuity hearing guidance does not state threshold 60' }
Pass 'hook gates, event-country triggers, and continuity-hearing threshold gate (60) checked'
$definedEvents = @{}
foreach ($m in (Find-All $eventText '(?m)^\s*id\s*=\s*(claude_apla\.[0-9]+)' 'm')) { $definedEvents[$m.Groups[1].Value] = $true }
if ($definedEvents.Count -ne 3) { Fail ('expected 3 defined events, found ' + $definedEvents.Count) }
$callerText = ''
foreach ($rel in @('common\on_actions\claude_apla_on_actions.txt', 'common\scripted_effects\claude_apla_scripted_effects.txt', 'common\decisions\claude_apla_decisions.txt')) { $callerText += [System.IO.File]::ReadAllText((Join-Path $Project $rel)) + "`n" }
$calledEvents = @{}
foreach ($m in (Find-All $callerText '(?s)country_event\s*=\s*\{\s*id\s*=\s*(claude_apla\.[0-9]+)')) { $calledEvents[$m.Groups[1].Value] = $true; if (-not $definedEvents.ContainsKey($m.Groups[1].Value)) { Fail ('event call without definition: ' + $m.Groups[1].Value) } }
foreach ($need in @('claude_apla.1', 'claude_apla.2', 'claude_apla.3')) {
    if (-not $definedEvents.ContainsKey($need)) { Fail ('missing event definition ' + $need) }
    if (-not $calledEvents.ContainsKey($need)) { Fail ('event never called ' + $need) }
}
Pass ('event definitions/calls checked: ' + (($definedEvents.Keys | Sort-Object) -join ', '))

# 7. Decision category consistency
$catDefs = @()
foreach ($m in (Find-All $catText '(?m)^([A-Za-z0-9_]+)\s*=\s*\{' 'm')) { $catDefs += $m.Groups[1].Value }
$decCats = @()
foreach ($m in (Find-All $decText '(?m)^([A-Za-z0-9_]+)\s*=\s*\{' 'm')) { $decCats += $m.Groups[1].Value }
if ($catDefs.Count -ne 1) { Fail ('expected 1 category, found ' + $catDefs.Count) }
foreach ($c in $decCats) { if ($catDefs -notcontains $c) { Fail ('decision category not defined: ' + $c) } }
if ($decCats.Count -ne 1) { Fail ('decision file should contain exactly 1 category block, found ' + $decCats.Count) }
Pass ('decision category block consistency: ' + ($catDefs -join ', '))

# 7b. Human-only / closure decision gates.
foreach ($id in @('claude_apla_ration_dispatch_decision', 'claude_apla_infrastructure_dispatch_decision')) {
    $block = [regex]::Match($decText, '(?s)' + [regex]::Escape($id) + '\s*=\s*\{.*?complete_effect').Value
    if (-not $block -or $block -notmatch 'NOT\s*=\s*\{\s*has_country_flag = APA_politics_unlocked_flag\s*\}' -or $block -notmatch 'NOT\s*=\s*\{\s*has_global_flag = USA_american_civil_war_over_global\s*\}') { Fail ($id + ' lacks post-unification/war-over closing gates') }
}
$humanBlock = [regex]::Match($decText, '(?s)claude_apla_human_review_decision\s*=\s*\{.*?complete_effect').Value
if (-not $humanBlock -or $humanBlock -notmatch 'check_variable\s*=\s*\{\s*var = claude_apla_influence_var\s+value = 6\s+compare = greater_than_or_equals') { Fail 'human review decision lacks influence >= 6 availability gate' }
if ($humanBlock -match 'APA_politics_unlocked_flag|USA_american_civil_war_over_global') { Fail 'human review decision must remain available after unification/war end' }
$ledgerBlock = [regex]::Match($decText, '(?s)claude_apla_publish_ledger_decision\s*=\s*\{.*?complete_effect').Value
if (-not $ledgerBlock -or $ledgerBlock -match 'APA_politics_unlocked_flag|USA_american_civil_war_over_global') { Fail 'ledger decision missing or incorrectly closed after unification/war end' }
Pass 'human-only gates, post-unification/war-end closures, and human-review influence 6 gate checked'

# 8. Prefix and variable checks
$prefixAllow = @('APA_politics_unlocked_flag', 'USA_american_civil_war_global', 'USA_american_civil_war_over_global')
$flagSetters = @{
    'APA_politics_unlocked_flag' = 'set_country_flag'
    'USA_american_civil_war_global' = 'set_global_flag'
    'USA_american_civil_war_over_global' = 'set_global_flag'
}
foreach ($flag in $flagSetters.Keys) {
    $setter = $flagSetters[$flag]
    $hit = Get-ChildItem -LiteralPath (Join-Path $Tfr 'events'), (Join-Path $Tfr 'common\scripted_effects') -Recurse -File -Filter '*.txt' |
        Select-String -Pattern ($setter + '\s*=\s*' + [regex]::Escape($flag) + '\b') -List | Select-Object -First 1
    if (-not $hit) { Fail ('external whitelist flag has no real TFR setter: ' + $setter + ' = ' + $flag) }
}
Pass ('external whitelist flags resolved to real TFR setters: ' + (($flagSetters.Keys | Sort-Object) -join ', '))
$allScriptText = ''
foreach ($f in $txtFiles) { $allScriptText += [System.IO.File]::ReadAllText($f.FullName) + "`n" }
if ($allScriptText -match '\b(remove_ideas|remove_timed_idea|remove_idea)\b') { Fail 'phase-1 scripts remove ideas; already-granted timed effects must run to expiry' }
foreach ($m in (Find-All $allScriptText '(set_country_flag|has_country_flag|set_global_flag|has_global_flag|has_variable)\s*=\s*([A-Za-z0-9_]+)')) {
    $v = $m.Groups[2].Value
    if ($v -notlike 'claude_apla*' -and ($prefixAllow -notcontains $v)) { Fail ('non-prefixed flag/variable trigger: ' + $v) }
}
foreach ($m in (Find-All $allScriptText 'var\s*=\s*([A-Za-z0-9_]+)')) {
    if ($m.Groups[1].Value -notlike 'claude_apla*') { Fail ('non-prefixed variable: ' + $m.Groups[1].Value) }
}
foreach ($m in (Find-All $allScriptText 'idea\s*=\s*([A-Za-z0-9_]+)')) {
    if ($m.Groups[1].Value -notlike 'claude_apla*') { Fail ('non-prefixed idea: ' + $m.Groups[1].Value) }
}
if ($ideaText -notmatch '(?s)claude_apla_infrastructure_cost_idea\s*=\s*\{.*?production_speed_infrastructure_factor\s*=\s*0\.10.*?consumer_goods_factor\s*=\s*0\.05') { Fail 'infrastructure dispatch idea lacks both production_speed_infrastructure_factor = 0.10 and consumer_goods_factor = 0.05' } else { Pass 'infrastructure dispatch idea has production_speed_infrastructure_factor +0.10 and consumer_goods_factor +0.05' }
$addCount = (Find-All $allScriptText '(?s)add_to_variable\s*=\s*\{\s*var\s*=\s*claude_apla_influence_var').Count
$setCount = (Find-All $allScriptText '(?s)set_variable\s*=\s*\{\s*var\s*=\s*claude_apla_influence_var').Count
$clampCount = (Find-All $allScriptText '(?s)clamp_variable\s*=\s*\{\s*var\s*=\s*claude_apla_influence_var').Count
$clampGood = (Find-All $allScriptText '(?s)clamp_variable\s*=\s*\{\s*var\s*=\s*claude_apla_influence_var\s+min\s*=\s*0\s+max\s*=\s*100\s*\}').Count
if ($addCount -eq 0) { Fail 'no influence additions found' }
$setNonZero = @((Find-All $allScriptText '(?s)set_variable\s*=\s*\{\s*var\s*=\s*claude_apla_influence_var\s+value\s*=\s*(-?[0-9]+)') | Where-Object { [int]$_.Groups[1].Value -ne 0 }).Count
$expectedClamps = $addCount + $setNonZero
if ($clampCount -ne $expectedClamps) { Fail ('influence change/clamp count mismatch: adds=' + $addCount + ' non-zero sets=' + $setNonZero + ' clamps=' + $clampCount + ' expected=' + $expectedClamps) }
if ($clampGood -ne $clampCount) { Fail ('clamp range is not min 0 max 100 in all ' + $clampCount + ' clamps') }
if ($setCount -eq 0) { Fail 'influence variable is never initialized/set' }
foreach ($m in (Find-All $allScriptText '(?s)set_variable\s*=\s*\{\s*var\s*=\s*claude_apla_influence_var\s+value\s*=\s*(-?[0-9]+)')) {
    $n = [int]$m.Groups[1].Value
    if ($n -lt 0 -or $n -gt 100) { Fail ('set_variable literal outside 0..100: ' + $n) }
}
Pass ('influence variable: adds=' + $addCount + ', sets=' + $setCount + ', clamps=' + $clampCount + ', clamp(0..100)=' + $clampGood)

# 9. Boundary checks (Phase-1 owned scripts only; other DPs own separate files)
if ($allScriptText -match '\bCLD\b') { Fail 'CLD tag appears in Phase-1 owned scripts' }
foreach ($id in @('claude_apla_claude', 'claude_apla_cld_tree', 'claude_apla_takeover_complete_flag', 'claude_apla_start_core_circle_effect')) {
    if ($allScriptText -match [regex]::Escape($id)) { Fail ('Phase-2 shared interface used in Phase-1 owned scripts: ' + $id) }
}
Pass 'Phase-1 owned scripts contain no CLD/takeover/core-circle Phase-2 interface'

# 10. Report
if ($script:Failures.Count -gt 0) {
    Write-Host ('STATIC VALIDATION FAILED (' + $script:Failures.Count + ' problems)')
    exit 1
}
Write-Host 'STATIC VALIDATION PASSED (Phase 1 only; not an engine runtime test)'
exit 0
