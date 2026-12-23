# Static validation for the Claude: Temporary Authority DEBUG fixtures (TFR build).
# Read-only. Does not launch HOI4 and does not claim engine/runtime validation.
# TFR-only: no LRD / Qianlong paths are consulted.
$ErrorActionPreference = 'Stop'
$Project = Split-Path -Parent $PSScriptRoot
$GameRoot = 'F:\steam\steamapps\common\Hearts of Iron IV'
$Tfr = 'F:\steam\steamapps\workshop\content\394360\3350890356'

$script:Failures = [System.Collections.Generic.List[string]]::new()
function Fail([string]$msg) { $script:Failures.Add($msg); Write-Host ('FAIL: ' + $msg) }
function Pass([string]$msg) { Write-Host ('PASS: ' + $msg) }
function Assert([bool]$ok, [string]$msg) { if ($ok) { Pass $msg } else { Fail $msg } }
function Read-Text([string]$path) { [System.IO.File]::ReadAllText($path) }
function Strip-Comments([string]$text) { [regex]::Replace($text, '(?m)#.*$', '') }

function Get-Block([string]$text, [int]$openIdx) {
	$depth = 0; $inStr = $false; $inComment = $false; $i = $openIdx
	while ($i -lt $text.Length) {
		$c = $text[$i]
		if ($inComment) { if ($c -eq [char]10) { $inComment = $false }; $i++; continue }
		if ($inStr) {
			if ($c -eq [char]92) { $i += 2; continue }
			if ($c -eq [char]34) { $inStr = $false }
			$i++; continue
		}
		if ($c -eq [char]35) { $inComment = $true; $i++; continue }
		if ($c -eq [char]34) { $inStr = $true; $i++; continue }
		if ($c -eq [char]123) { $depth++ }
		elseif ($c -eq [char]125) {
			$depth--
			if ($depth -eq 0) { return $text.Substring($openIdx, $i - $openIdx + 1) }
		}
		$i++
	}
	return $null
}
function Get-BraceError([string]$text) {
	$depth = 0; $inStr = $false; $inComment = $false; $i = 0
	while ($i -lt $text.Length) {
		$c = $text[$i]
		if ($inComment) { if ($c -eq [char]10) { $inComment = $false }; $i++; continue }
		if ($inStr) {
			if ($c -eq [char]92) { $i += 2; continue }
			if ($c -eq [char]34) { $inStr = $false }
			$i++; continue
		}
		if ($c -eq [char]35) { $inComment = $true; $i++; continue }
		if ($c -eq [char]34) { $inStr = $true; $i++; continue }
		if ($c -eq [char]123) { $depth++ }
		elseif ($c -eq [char]125) { $depth--; if ($depth -lt 0) { return "negative brace depth at offset $i" } }
		$i++
	}
	if ($depth -ne 0) { return "unbalanced braces, depth $depth" }
	if ($inStr) { return 'unterminated string' }
	return $null
}
function Get-IdBlock([string]$text, [string]$id) {
	$m = [regex]::Match($text, '(?m)^\s*' + [regex]::Escape($id) + '\s*=\s*\{')
	if (-not $m.Success) { return $null }
	$open = $text.IndexOf('{', $m.Index)
	return Get-Block $text $open
}
function Get-ChildBlock([string]$text, [string]$key) {
	$m = [regex]::Match($text, '(?m)^\s*' + [regex]::Escape($key) + '\s*=\s*\{')
	if (-not $m.Success) { return $null }
	$open = $text.IndexOf('{', $m.Index)
	return Get-Block $text $open
}
function Get-TopEvents([string]$text) {
	$result = @{}
	foreach ($m in [regex]::Matches($text, '(?m)^country_event\s*=\s*\{')) {
		$open = $text.IndexOf('{', $m.Index)
		$block = Get-Block $text $open
		if ($null -eq $block) { continue }
		$idm = [regex]::Match($block, '(?m)^\s*id\s*=\s*([A-Za-z0-9_.]+)')
		if (-not $idm.Success) { continue }
		$id = $idm.Groups[1].Value
		if (-not $result.ContainsKey($id)) { $result[$id] = [System.Collections.Generic.List[string]]::new() }
		$result[$id].Add($block)
	}
	return $result
}
function Get-OptionBlocks([string]$eventBlock) {
	$list = [System.Collections.Generic.List[string]]::new()
	foreach ($m in [regex]::Matches($eventBlock, '(?m)^\s*option\s*=\s*\{')) {
		$open = $eventBlock.IndexOf('{', $m.Index)
		$b = Get-Block $eventBlock $open
		if ($b) { $list.Add($b) }
	}
	return $list
}

$ScriptFiles = @(
	'events/claude_apla_debug_events.txt',
	'common/decisions/claude_apla_debug_decisions.txt',
	'common/decisions/categories/claude_apla_debug_decision_categories.txt',
	'common/scripted_effects/claude_apla_debug_scripted_effects.txt',
	'common/scripted_triggers/claude_apla_debug_scripted_triggers.txt',
	'common/on_actions/claude_apla_debug_on_actions.txt'
)
$LocFiles = @(
	'localisation/english/claude_apla_debug_l_english.yml',
	'localisation/simp_chinese/claude_apla_debug_l_simp_chinese.yml'
)
$DocFile = 'docs/DEBUG_TESTING.md'
$Paths = @{}
foreach ($rel in ($ScriptFiles + $LocFiles + @($DocFile, 'tools/claude_apla_debug_validate.ps1'))) {
	$full = Join-Path $Project $rel
	Assert (Test-Path -LiteralPath $full) ("file exists: $rel")
	$Paths[$rel] = $full
}
if ($script:Failures.Count -gt 0) { Write-Host 'STOP: required debug files are missing.'; exit 1 }

$Texts = @{}; $Code = @{}
foreach ($rel in $ScriptFiles) {
	$Texts[$rel] = Read-Text $Paths[$rel]
	$Code[$rel] = Strip-Comments $Texts[$rel]
}
$AllCode = ($ScriptFiles | ForEach-Object { $Code[$_] }) -join ([char]10)
$EventsPath = 'events/claude_apla_debug_events.txt'
$DecisionsPath = 'common/decisions/claude_apla_debug_decisions.txt'
$CategoryPath = 'common/decisions/categories/claude_apla_debug_decision_categories.txt'
$EffectsPath = 'common/scripted_effects/claude_apla_debug_scripted_effects.txt'
$TriggersPath = 'common/scripted_triggers/claude_apla_debug_scripted_triggers.txt'
$OnActionsPath = 'common/on_actions/claude_apla_debug_on_actions.txt'
$EventsText = $Texts[$EventsPath]
$DecisionsText = $Texts[$DecisionsPath]
$CategoryText = $Texts[$CategoryPath]
$EffectsText = $Texts[$EffectsPath]
$TriggersText = $Texts[$TriggersPath]
$OnActionsText = $Texts[$OnActionsPath]

# --- 1. braces and strings in every script file ---
foreach ($rel in $ScriptFiles) {
	$err = Get-BraceError $Texts[$rel]
	Assert ($null -eq $err) ("balanced braces/strings: $rel" + $(if ($err) { " ($err)" } else { '' }))
}

# --- 2. localisation: BOM, headers, keys, parity, required keys ---
$LocKeys = @{}
foreach ($rel in $LocFiles) {
	$bytes = [System.IO.File]::ReadAllBytes($Paths[$rel])
	$bom = ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF)
	Assert $bom ("UTF-8 BOM present: $rel")
	$text = (Read-Text $Paths[$rel]).TrimStart([char]0xFEFF)
	$lines = $text -split '\r?\n'
	$header = $lines[0].Trim()
	$want = if ($rel -like '*english*') { 'l_english:' } else { 'l_simp_chinese:' }
	Assert ($header -eq $want) ("loc header $want in $rel")
	$keys = [System.Collections.Generic.List[string]]::new()
	$seen = @{}
	foreach ($line in $lines[1..($lines.Length - 1)]) {
		$m = [regex]::Match($line, '^\s*([A-Za-z0-9_.]+):\d*\s+"')
		if (-not $m.Success) { continue }
		$k = $m.Groups[1].Value
		if ($seen.ContainsKey($k)) { Fail "duplicate loc key $k in $rel" }
		$seen[$k] = $true
		$keys.Add($k)
	}
	$LocKeys[$rel] = $keys
	Assert ($keys.Count -gt 0) ("loc keys parsed: $rel ($($keys.Count))")
	$bad = @($keys | Where-Object { -not $_.StartsWith('claude_apla_debug') })
	Assert ($bad.Count -eq 0) ("all loc keys are debug-prefixed: $rel")
}
if ($LocKeys.Count -eq 2) {
	$en = @($LocKeys[$LocFiles[0]] | Sort-Object)
	$zh = @($LocKeys[$LocFiles[1]] | Sort-Object)
	$diff = @(Compare-Object $en $zh)
	Assert ($diff.Count -eq 0) 'English/Chinese loc key sets match'
}

# --- 3. required loc keys from scripts ---
$Required = [System.Collections.Generic.HashSet[string]]::new()
foreach ($rel in @($EventsPath, $DecisionsPath, $CategoryPath, $EffectsPath)) {
	$strip = $Code[$rel]
	foreach ($m in [regex]::Matches($strip, '(?:title|desc|name|custom_effect_tooltip)\s*=\s*([A-Za-z0-9_.]+)')) {
		[void]$Required.Add($m.Groups[1].Value)
	}
}
[void]$Required.Add('claude_apla_debug_category')
[void]$Required.Add('claude_apla_debug_category_desc')
$probe = Read-Text (Join-Path $Project 'common/decisions/claude_apla_debug_dispatch.txt')
if ($probe -match '(?m)^\s*claude_apla_debug_probe\s*=\s*\{') {
    [void]$Required.Add('claude_apla_debug_probe')
    [void]$Required.Add('claude_apla_debug_probe_desc')
}
$DecisionIds = @('claude_apla_debug_start_phase1_decision','claude_apla_debug_prepare_takeover_decision','claude_apla_debug_prepare_north_decision')
foreach ($id in $DecisionIds) {
	[void]$Required.Add($id); [void]$Required.Add($id + '_desc')
}
foreach ($rel in $LocFiles) {
	$have = [System.Collections.Generic.HashSet[string]]::new([string[]]$LocKeys[$rel])
	$missing = @($Required | Where-Object { -not $have.Contains($_) } | Sort-Object)
	Assert ($missing.Count -eq 0) ("all referenced loc keys exist in $rel" + $(if ($missing.Count -gt 0) { ': ' + ($missing -join ', ') } else { '' }))
	$orphans = @($LocKeys[$rel] | Where-Object { -not $Required.Contains($_) } | Sort-Object)
	Assert ($orphans.Count -eq 0) ("no orphan loc keys in $rel" + $(if ($orphans.Count -gt 0) { ': ' + ($orphans -join ', ') } else { '' }))
}

# --- 4. GFX existence (Base/TFR/own interface) ---
$GfxNames = [System.Collections.Generic.HashSet[string]]::new()
foreach ($dir in @((Join-Path $Project 'interface'), (Join-Path $GameRoot 'interface'), (Join-Path $Tfr 'interface'))) {
	if (-not (Test-Path -LiteralPath $dir)) { continue }
	Get-ChildItem -LiteralPath $dir -Recurse -Filter *.gfx -File | ForEach-Object {
		$t = Read-Text $_.FullName
		foreach ($m in [regex]::Matches($t, 'name\s*=\s*"(GFX_[A-Za-z0-9_]+)"')) { [void]$GfxNames.Add($m.Groups[1].Value) }
	}
}
Assert ($GfxNames.Count -gt 0) 'GFX name index built from Base/TFR/own interface'
foreach ($m in [regex]::Matches($EventsText, 'picture\s*=\s*(GFX_[A-Za-z0-9_]+)')) {
	Assert ($GfxNames.Contains($m.Groups[1].Value)) ("event picture exists: " + $m.Groups[1].Value)
}
foreach ($m in [regex]::Matches($DecisionsText + [char]10 + $CategoryText, 'icon\s*=\s*([A-Za-z0-9_]+)')) {
	$gfx = 'GFX_decision_' + $m.Groups[1].Value
	Assert ($GfxNames.Contains($gfx)) ("decision/category icon exists: $gfx")
}

# --- 5. decision category ---
$CatBlock = Get-IdBlock $CategoryText 'claude_apla_debug_category'
Assert ($null -ne $CatBlock) 'debug decision category block found'
if ($CatBlock) {
	$allowed = Get-ChildBlock $CatBlock 'allowed'
	$visible = Get-ChildBlock $CatBlock 'visible'
	Assert ($allowed -match 'original_tag\s*=\s*USA' -and $allowed -match 'original_tag\s*=\s*APA' -and $allowed -match 'original_tag\s*=\s*CLD') 'category allowed lists original_tag USA/APA/CLD'
	Assert ($allowed -notmatch 'is_ai') 'category allowed does not use is_ai'
	$vnorm = ($visible -replace '\s+', ' ').Trim()
	Assert ($vnorm -eq '{ is_ai = no }') ('category visible is exactly human-only: ' + $vnorm)
	Assert ($CatBlock -notmatch 'USA_american_civil_war|APA_politics_unlocked|console') 'category has no war/APA/console flag prerequisite'
	Assert (-not ($CatBlock -match 'visible_when_empty')) 'category hides when all debug buttons are hidden'
}

# --- 6. decisions: cost, AI weight, allowed, busy/pending, confirm-only effect ---
$ExpectedDecision = @{
	'claude_apla_debug_start_phase1_decision' = 'claude_apla_debug.1'
	'claude_apla_debug_prepare_takeover_decision' = 'claude_apla_debug.2'
	'claude_apla_debug_prepare_north_decision' = 'claude_apla_debug.3'
}
foreach ($id in $DecisionIds) {
	$b = Get-IdBlock $DecisionsText $id
	Assert ($null -ne $b) "decision block found: $id"
	if (-not $b) { continue }
	Assert ($b -match '(?m)^\s*cost\s*=\s*0\s*$') "cost = 0: $id"
	Assert ($b -match '(?s)ai_will_do\s*=\s*\{\s*base\s*=\s*0\s*\}') "ai_will_do base = 0: $id"
	$allowed = Get-ChildBlock $b 'allowed'
	Assert ($allowed -match 'original_tag') "allowed uses original_tag: $id"
	if ($id -eq 'claude_apla_debug_prepare_north_decision') {
		Assert ($allowed -match 'original_tag\s*=\s*CLD' -and $allowed -notmatch 'original_tag\s*=\s*(USA|APA)') "allowed is CLD-only: $id"
	} else {
		Assert ($allowed -match 'original_tag\s*=\s*USA' -and $allowed -match 'original_tag\s*=\s*APA') "allowed includes USA and APA for later switching: $id"
	}
	$targetTrigger = if ($id -eq 'claude_apla_debug_start_phase1_decision') { 'claude_apla_debug_a_target_trigger' } elseif ($id -eq 'claude_apla_debug_prepare_takeover_decision') { 'claude_apla_debug_b_target_trigger' } else { 'claude_apla_debug_north_target_trigger' }
	$visible = Get-ChildBlock $b 'visible'
	$available = Get-ChildBlock $b 'available'
	Assert ($visible -match [regex]::Escape($targetTrigger)) "visible uses target trigger (no war/APA gate): $id"
	Assert ($available -match [regex]::Escape($targetTrigger)) "available uses target trigger: $id"
	Assert ($available -match 'NOT\s*=\s*\{\s*has_country_flag\s*=\s*claude_apla_debug_pending_flag\s*\}') "available blocks re-entry while pending: $id"
	$ce = Get-ChildBlock $b 'complete_effect'
	Assert ($null -ne $ce) "complete_effect found: $id"
	if ($ce) {
		Assert ($ce -match 'custom_effect_tooltip\s*=\s*claude_apla_debug_[a-z0-9_]+_effect_tt') "decision shows effect tooltip: $id"
		Assert ((([regex]::Matches($ce, 'set_country_flag\s*=')).Count) -eq 1 -and $ce -match 'set_country_flag\s*=\s*claude_apla_debug_pending_flag') "decision only sets pending flag: $id"
		Assert ($ce -notmatch 'set_global_flag|set_variable|change_tag|transfer_|declare_|add_|remove_|annex_|complete_national_focus|set_capital') "decision complete_effect has no world-changing direct effect: $id"
		$evId = $ExpectedDecision[$id]
		Assert ($ce -match ('country_event\s*=\s*\{\s*id\s*=\s*' + [regex]::Escape($evId))) "decision only opens confirmation event $evId for $id"
		Assert ((([regex]::Matches($ce, 'country_event\s*=\s*\{')).Count) -eq 1) "decision opens exactly one confirmation event: $id"
	}
}

# --- 7. target triggers: no positive war/console gate; correct human/tag branches ---
foreach ($m in [regex]::Matches($TriggersText, 'has_global_flag\s*=\s*USA_american_civil_war_global')) {
	$pre = $TriggersText.Substring(0, $m.Index)
	Assert ($pre -match '(?s)NOT\s*=\s*\{\s*$') 'USA_american_civil_war_global is only a NEGATIVE requirement in target triggers'
}
foreach ($m in [regex]::Matches($TriggersText, 'has_global_flag\s*=\s*USA_american_civil_war_over_global')) {
	$pre = $TriggersText.Substring(0, $m.Index)
	Assert ($pre -match '(?s)NOT\s*=\s*\{\s*$') 'USA_american_civil_war_over_global is only a NEGATIVE requirement in target triggers'
}
$aTrig = Get-IdBlock $TriggersText 'claude_apla_debug_a_target_trigger'
$bTrig = Get-IdBlock $TriggersText 'claude_apla_debug_b_target_trigger'
$nTrig = Get-IdBlock $TriggersText 'claude_apla_debug_north_target_trigger'
Assert ($aTrig -match 'is_ai\s*=\s*no' -and $bTrig -match 'is_ai\s*=\s*no' -and $nTrig -match 'is_ai\s*=\s*no') 'all target triggers are human-only'
Assert ($aTrig -match 'NOT\s*=\s*\{\s*country_exists\s*=\s*CLD\s*\}') 'A is unavailable once CLD exists'
Assert ($bTrig -match 'NOT\s*=\s*\{\s*country_exists\s*=\s*CLD\s*\}') 'B is unavailable once CLD exists'
Assert ($aTrig -match 'country_exists\s*=\s*APA' -and $aTrig -match 'tag\s*=\s*APA') 'A accepts/reuses existing APA without rebuilding'
Assert ($bTrig -match 'tag\s*=\s*APA' -and $bTrig -match 'country_exists\s*=\s*APA') 'B accepts/reuses existing APA'
Assert ($aTrig -match 'NOT\s*=\s*\{\s*has_global_flag\s*=\s*claude_apla_debug_bootstrap_attempted_global\s*\}') 'A blocks a second fresh bootstrap after confirmation'
Assert ($bTrig -match 'NOT\s*=\s*\{\s*has_global_flag\s*=\s*claude_apla_debug_bootstrap_attempted_global\s*\}') 'B blocks a second fresh bootstrap after confirmation'
Assert ($bTrig -match 'NOT\s*=\s*\{\s*has_country_flag\s*=\s*claude_apla_debug_prepared_flag\s*\}') 'B blocks repeat after success'
Assert ($bTrig -match 'NOT\s*=\s*\{\s*has_country_flag\s*=\s*claude_apla_debug_prepare_failed_flag\s*\}') 'B blocks repeat after safe failure'
Assert ($nTrig -match 'tag\s*=\s*CLD' -and $nTrig -match 'has_country_flag\s*=\s*claude_apla_takeover_complete_flag') 'North target is CLD + takeover-complete gated'
Assert ($nTrig -match 'claude_apla_northern_risk_assessed_flag' -and $nTrig -match 'claude_apla_military_oath_set_flag') 'North target uses the two prerequisite flags'
Assert ($nTrig -notmatch 'set_country_flag\s*=\s*claude_apla_north_(started|completed|pending)_flag') 'North target never sets North phase flags'
$debugGateFlags = @('claude_apla_debug_bootstrap_attempted_global','claude_apla_debug_prepared_flag','claude_apla_debug_prepare_failed_flag','claude_apla_debug_session_prepared_global','claude_apla_intro_fired_flag')
foreach ($df in $debugGateFlags) {
	foreach ($m in [regex]::Matches($TriggersText, '(has_global_flag|has_country_flag)\s*=\s*' + [regex]::Escape($df))) {
		$pre = $TriggersText.Substring(0, $m.Index)
		Assert ($pre -match '(?s)NOT\s*=\s*\{\s*$') "$df is only a NEGATIVE gate in target triggers"
	}
}

# --- 8. events: triggered-only, confirm/cancel, continuations, result ---
$EventMap = Get-TopEvents $EventsText
$ExpectedEvents = @('claude_apla_debug.1','claude_apla_debug.2','claude_apla_debug.3','claude_apla_debug.4','claude_apla_debug.10','claude_apla_debug.11','claude_apla_debug.20','claude_apla_debug.21')
Assert ($EventMap.Keys.Count -eq $ExpectedEvents.Count) 'debug event count is exactly the expected set'
foreach ($id in $ExpectedEvents) {
	Assert ($EventMap.ContainsKey($id)) "debug event defined: $id"
	if (-not $EventMap.ContainsKey($id)) { continue }
	Assert ($EventMap[$id].Count -eq 1) "debug event is uniquely defined: $id"
	$b = $EventMap[$id][0]
	Assert ($b -match 'is_triggered_only\s*=\s*yes') "event is trigger-only (no automatic run): $id"
}
foreach ($id in @('claude_apla_debug.1','claude_apla_debug.2','claude_apla_debug.3')) {
	$b = $EventMap[$id][0]
	$opts = Get-OptionBlocks $b
	Assert ($opts.Count -eq 2) "confirmation event has confirm + cancel options: $id"
	if ($opts.Count -ne 2) { continue }
	$confirm = $opts[0]; $cancel = $opts[1]
	Assert ($confirm -match 'custom_effect_tooltip\s*=\s*claude_apla_debug_[a-z0-9_]+_confirm_tt') "confirm option has a warning tooltip: $id"
	Assert ($confirm -match 'trigger\s*=\s*\{\s*claude_apla_debug_[abn][a-z0-9_]*_target_trigger\s*=\s*yes\s*\}') "confirm option re-checks target trigger: $id"
	Assert ($confirm -match 'clr_country_flag\s*=\s*claude_apla_debug_pending_flag') "confirm clears pending: $id"
	if ($id -eq 'claude_apla_debug.1') {
		Assert ($confirm -match 'claude_apla_debug_start_phase1_effect\s*=\s*yes') 'A confirm calls the debug A effect'
	} elseif ($id -eq 'claude_apla_debug.2') {
		Assert ($confirm -match 'claude_apla_debug_prepare_takeover_effect\s*=\s*yes') 'B confirm calls the debug B effect'
	} else {
		Assert ($confirm -match 'set_country_flag\s*=\s*claude_apla_northern_risk_assessed_flag' -and $confirm -match 'set_country_flag\s*=\s*claude_apla_military_oath_set_flag') 'North confirm sets the two prerequisite flags'
	}
	$cancelHidden = Get-ChildBlock $cancel 'hidden_effect'
	$cancelNorm = ($cancelHidden -replace '\s+', ' ').Trim()
	Assert ($cancelNorm -eq '{ clr_country_flag = claude_apla_debug_pending_flag }') "cancel hidden_effect only clears pending: $id"
	Assert ($cancel -match 'custom_effect_tooltip\s*=\s*claude_apla_debug_cancel_tt') "cancel option has no-side-effect tooltip: $id"
	Assert ($cancel -notmatch 'country_event|set_country_flag|set_global_flag|set_variable|change_tag|transfer_|declare_|annex_|complete_national_focus|set_capital') "cancel option has no world-changing effect: $id"
}
foreach ($id in @('claude_apla_debug.4','claude_apla_debug.20','claude_apla_debug.21')) {
	$opts = Get-OptionBlocks $EventMap[$id][0]
	Assert ($opts.Count -eq 1) "result/reminder event has one option: $id"
	Assert ($EventMap[$id][0] -match 'title\s*=' -and $EventMap[$id][0] -match 'desc\s*=' -and $EventMap[$id][0] -match 'picture\s*=') "visible debug event has title/desc/picture: $id"
}
foreach ($id in @('claude_apla_debug.10','claude_apla_debug.11')) {
	$opts = Get-OptionBlocks $EventMap[$id][0]
	Assert ($opts.Count -eq 0) "hidden continuation has no option popup: $id"
	Assert ($EventMap[$id][0] -match 'hidden\s*=\s*yes') "continuation is hidden: $id"
}
$ev10 = $EventMap['claude_apla_debug.10'][0]
$ev11 = $EventMap['claude_apla_debug.11'][0]
Assert ($ev10 -match 'clr_global_flag\s*=\s*claude_apla_debug_continue_a_pending_global') 'A continuation clears its continuation flag'
Assert ($ev10 -match 'USC\s*=\s*\{\s*country_event\s*=\s*\{\s*id\s*=\s*usa\.104\s*\}\s*\}') 'A fires real usa.104 through USC country event'
Assert ($ev10 -match 'country_event\s*=\s*\{\s*id\s*=\s*claude_apla\.1\s*\}') 'A fires the real claude_apla.1 opening event'
Assert ($ev10 -notmatch 'set_global_flag\s*=\s*USA_american_civil_war_global') 'A does not set the TFR civil-war global flag itself'
Assert ($ev11 -match 'clr_global_flag\s*=\s*claude_apla_debug_continue_b_pending_global') 'B continuation clears its continuation flag'
Assert ($ev11 -match 'USC\s*=\s*\{\s*country_event\s*=\s*\{\s*id\s*=\s*usa\.104\s*\}\s*\}') 'B fires real usa.104 through USC country event'
Assert ($ev11 -match 'every_controlled_state\s*=\s*\{' -and $ev11 -match 'transfer_state_to\s*=\s*ROOT') 'B transfers controlled states (California-filtered)'
Assert ($ev11 -match 'USA_is_southern_california_state\s*=\s*yes' -and $ev11 -match 'USA_is_northern_california_state\s*=\s*yes') 'B transfer is filtered to California states only'
foreach ($tag in @('CAL','CLM','AYB','APA','WLF','HLA','BGF','NRT','SRN','RGA','RPP')) {
	Assert ($ev11 -match ('tag\s*=\s*' + $tag + '\b')) "B California transfer list includes $tag"
}
$idx941own = $ev11.IndexOf('owns_state = 941')
$idx941ctl = $ev11.IndexOf('controls_state = 941')
$idxApla22 = $ev11.IndexOf('country_event = { id = apla.22 }')
Assert ($idx941own -gt 0 -and $idx941ctl -gt 0 -and $idxApla22 -gt 0) 'B has 941 ownership/control checks and the real apla.22 call'
Assert ($idx941own -lt $idxApla22 -and $idx941ctl -lt $idxApla22) 'B checks ownership AND control of 941 BEFORE firing apla.22'
Assert ($ev11 -match 'NOT\s*=\s*\{\s*country_exists\s*=\s*CLD\s*\}') 'B continuation refuses once CLD exists'
Assert ($ev11 -match 'has_country_flag\s*=\s*APA_politics_unlocked_flag') 'B reuses an existing real California unlock instead of repeating it'

# --- 9. scripted effects: usa.5 only, continuation flags only after confirmation ---
$effCode = $Code[$EffectsPath]
Assert ($effCode -notmatch 'USA\s*=\s*\{') 'no USA = { } wrapper around TFR helpers'
Assert ($effCode -notmatch 'id\s*=\s*usa\.6') 'no manual usa.6 call; TFR keeps its own four-day queue'
Assert ((([regex]::Matches($effCode, 'country_event\s*=\s*\{\s*id\s*=\s*usa\.5\s*\}')).Count) -eq 2) 'usa.5 is fired from exactly the two confirmed fresh-bootstrap effects'
Assert ((([regex]::Matches($effCode, 'change_tag_from\s*=\s*USA')).Count) -eq 2) 'change_tag_from = USA used in exactly the two switch effects'
Assert ((([regex]::Matches($effCode, 'set_global_flag\s*=\s*claude_apla_debug_continue_a_pending_global')).Count) -eq 1) 'A continuation flag set once, only in the confirmed effect'
Assert ((([regex]::Matches($effCode, 'set_global_flag\s*=\s*claude_apla_debug_continue_b_pending_global')).Count) -eq 1) 'B continuation flag set once, only in the confirmed effect'
Assert ((([regex]::Matches($effCode, 'country_event\s*=\s*\{\s*id\s*=\s*claude_apla_debug\.4\s*\}')).Count) -eq 2) 'the 4-day reminder is fired from the two fresh-bootstrap effects'
Assert ((([regex]::Matches($effCode, 'set_global_flag\s*=\s*play_APA_global')).Count) -eq 2) 'play_APA_global is set only in the two confirmed effects'
$effectBlocks = @('claude_apla_debug_start_phase1_effect','claude_apla_debug_prepare_takeover_effect')
foreach ($eid in $effectBlocks) {
	$eb = Get-IdBlock $effCode $eid
	Assert ($null -ne $eb) "scripted effect block found: $eid"
	if ($eb) {
		Assert ($eb -match 'country_event\s*=\s*\{\s*id\s*=\s*usa\.5\s*\}') "$eid calls real usa.5"
		Assert ($eb -notmatch 'country_event\s*=\s*\{\s*id\s*=\s*usa\.6') "$eid never calls usa.6"
		Assert ($eb -match 'NOT\s*=\s*\{\s*country_exists\s*=\s*APA\s*\}') "$eid only bootstraps when APA does not exist"
		Assert ($eb -match 'set_global_flag\s*=\s*claude_apla_debug_bootstrap_attempted_global') "$eid records the bootstrap attempt"
	}
}

# --- 10. debug on_daily_APA callback ---
$oaCode = $Code[$OnActionsPath]
Assert ($oaCode -match '(?m)^on_actions\s*=\s*\{') 'debug on_actions file uses on_actions = { ... }'
$hookNames = @([regex]::Matches($oaCode, '(?m)^\s*(on_[A-Za-z0-9_]+)\s*=') | ForEach-Object { $_.Groups[1].Value } | Where-Object { $_ -ne 'on_actions' })
Assert ($hookNames.Count -eq 1 -and $hookNames[0] -eq 'on_daily_APA') 'debug on_actions defines exactly one custom hook: on_daily_APA'
Assert ($oaCode -match 'is_ai\s*=\s*no' -and $oaCode -match 'tag\s*=\s*APA' -and $oaCode -match 'NOT\s*=\s*\{\s*country_exists\s*=\s*CLD\s*\}') 'debug callback is human APA only and stops after CLD exists'
Assert ($oaCode -match 'has_global_flag\s*=\s*claude_apla_debug_continue_a_pending_global' -and $oaCode -match 'has_global_flag\s*=\s*claude_apla_debug_continue_b_pending_global') 'debug callback only runs while a confirmed continuation flag is set'
$oaEvents = @([regex]::Matches($oaCode, 'country_event\s*=\s*\{\s*id\s*=\s*([A-Za-z0-9_.]+)') | ForEach-Object { $_.Groups[1].Value })
Assert ($oaEvents.Count -eq 2 -and ($oaEvents -contains 'claude_apla_debug.10') -and ($oaEvents -contains 'claude_apla_debug.11')) 'debug callback only fires the two hidden continuations'
Assert ($oaCode -notmatch 'set_country_flag|set_global_flag|set_variable|clr_|transfer_|declare_|annex_|set_capital|complete_national_focus') 'debug callback itself has no direct world effect'
foreach ($rel in $ScriptFiles) {
	if ($rel -eq $OnActionsPath) { continue }
	$hooks = @([regex]::Matches($Code[$rel], '(?m)^\s*(on_[A-Za-z0-9_]+)\s*=') | ForEach-Object { $_.Groups[1].Value } | Where-Object { $_ -ne 'on_actions' })
	Assert ($hooks.Count -eq 0) ("no on_action hook in $rel")
}
$normalOa = Join-Path $Project 'common\on_actions\claude_apla_on_actions.txt'
Assert (Test-Path -LiteralPath $normalOa) 'normal Phase-1 on_actions file still exists'
if (Test-Path -LiteralPath $normalOa) {
	Assert ((Read-Text $normalOa) -match 'on_daily_APA\s*=') 'normal Phase-1 on_daily_APA hook remains present'
}

# --- 11. forbidden direct effects and fake completion, safe flag/variable whitelists ---
$Forbidden = @(
	'set_country_flag\s*=\s*claude_apla_takeover_complete_flag',
	'set_country_flag\s*=\s*claude_apla_takeover_started_flag',
	'claude_apla_start_core_circle_effect',
	'complete_national_focus\s*=',
	'annex_country\s*=',
	'declare_war_on\s*=',
	'set_capital\s*=',
	'force_peace\s*=',
	'set_global_flag\s*=\s*USA_american_civil_war_global',
	'set_global_flag\s*=\s*USA_american_civil_war_over_global',
	'set_global_flag\s*=\s*USA_shattered_union_global',
	'set_country_flag\s*=\s*APA_politics_unlocked_flag',
	'claude_apla_takeover_authorization_hearing_decision',
	'claude_apla_takeover_execute_effect',
	'id\s*=\s*claude_apla_takeover\.',
	'replace_path',
	'set_country_flag\s*=\s*claude_apla_north_(pending|started|completed)_flag',
	'id\s*=\s*usa\.6',
	'USA\s*=\s*\{'
)
foreach ($pat in $Forbidden) {
	Assert (-not [regex]::IsMatch($AllCode, $pat)) "debug code avoids: $pat"
}
Assert ($AllCode -notmatch 'LRD|\u6F5C\u9F99') 'debug script files contain no LRD/Qianlong references'

$FlagSets = @{
	'set_country_flag' = @('claude_apla_debug_bootstrap_done_flag','claude_apla_debug_california_secured_flag','claude_apla_debug_pending_flag','claude_apla_debug_prepare_failed_flag','claude_apla_debug_prepared_flag','claude_apla_event3_fired_flag','claude_apla_intro_fired_flag','claude_apla_ledger_published_flag','claude_apla_military_oath_set_flag','claude_apla_northern_risk_assessed_flag')
	'set_global_flag' = @('claude_apla_debug_bootstrap_attempted_global','claude_apla_debug_continue_a_pending_global','claude_apla_debug_continue_b_pending_global','claude_apla_debug_session_prepared_global','claude_apla_debug_session_started_global','claude_apla_event3_fired_global','claude_apla_intro_fired_global','play_APA_global')
}
foreach ($kind in $FlagSets.Keys) {
	$actual = @([regex]::Matches($AllCode, $kind + '\s*=\s*([A-Za-z0-9_]+)') | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique)
	$extra = @($actual | Where-Object { $FlagSets[$kind] -notcontains $_ })
	Assert ($extra.Count -eq 0) ("$kind names stay inside the debug whitelist" + $(if ($extra.Count -gt 0) { ': ' + ($extra -join ', ') } else { '' }))
}
$actualClrCountry = @([regex]::Matches($AllCode, 'clr_country_flag\s*=\s*([A-Za-z0-9_]+)') | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique)
Assert ((@($actualClrCountry | Where-Object { $_ -notin @('claude_apla_debug_pending_flag','claude_apla_debug_california_secured_flag') })).Count -eq 0) 'clr_country_flag only clears the pending/california temporary debug flags'
$actualClrGlobal = @([regex]::Matches($AllCode, 'clr_global_flag\s*=\s*([A-Za-z0-9_]+)') | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique)
Assert ((@($actualClrGlobal | Where-Object { $_ -notin @('claude_apla_debug_continue_a_pending_global','claude_apla_debug_continue_b_pending_global') })).Count -eq 0) 'clr_global_flag only clears the two continuation flags'
$actualVars = @([regex]::Matches($AllCode, '(?:set_variable|clamp_variable|set_temp_variable)\s*=\s*\{[^}]*?var\s*=\s*([A-Za-z0-9_]+)') | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique)
Assert ($actualVars.Count -eq 1 -and $actualVars[0] -eq 'claude_apla_influence_var') 'only claude_apla_influence_var is modified'
$ev3 = $EventMap['claude_apla_debug.3'][0]
$ev3Flags = @([regex]::Matches($ev3, 'set_country_flag\s*=\s*([A-Za-z0-9_]+)') | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique)
Assert ($ev3Flags.Count -eq 2 -and ($ev3Flags -contains 'claude_apla_northern_risk_assessed_flag') -and ($ev3Flags -contains 'claude_apla_military_oath_set_flag')) 'North confirm sets exactly the two prerequisite flags'

# --- 12. external TFR references that actually exist ---
$TfrEventsUsa = Join-Path $Tfr 'events\TFR_events_USA.txt'
$TfrEventsApa = Join-Path $Tfr 'events\TFR_events_APA.txt'
$TfrEffectsUsa = Join-Path $Tfr 'common\scripted_effects\TFR_scripted_effects_USA.txt'
$TfrTriggersUsa = Join-Path $Tfr 'common\scripted_triggers\TFR_scripted_triggers_USA.txt'
$TfrDecisionsApa = Join-Path $Tfr 'common\decisions\TFR_decisions_APA.txt'
$TfrFocusApa = Join-Path $Tfr 'common\national_focus\TFR_national_focus_APA.txt'
foreach ($f in @($TfrEventsUsa,$TfrEventsApa,$TfrEffectsUsa,$TfrTriggersUsa,$TfrDecisionsApa,$TfrFocusApa)) {
	Assert (Test-Path -LiteralPath $f) ("TFR source exists: " + (Split-Path $f -Leaf))
}
if ($script:Failures.Count -eq 0) {
	$tfrUsaEvents = Get-TopEvents (Read-Text $TfrEventsUsa)
	$tfrApaEvents = Get-TopEvents (Read-Text $TfrEventsApa)
	$tfrEffectsText = Read-Text $TfrEffectsUsa
	$tfrTriggersText = Read-Text $TfrTriggersUsa
	$tfrDecisionsText = Read-Text $TfrDecisionsApa
	$tfrFocusText = Read-Text $TfrFocusApa

	Assert ($tfrUsaEvents.ContainsKey('usa.5')) 'TFR usa.5 exists'
	$usa5 = if ($tfrUsaEvents.ContainsKey('usa.5')) { $tfrUsaEvents['usa.5'][0] } else { '' }
	Assert ($usa5 -match 'fire_only_once\s*=\s*yes') 'TFR usa.5 is fire_only_once'
	Assert ($usa5 -match '(?s)country_event\s*=\s*\{\s*id\s*=\s*usa\.6\s*days\s*=\s*4\s*\}') 'TFR usa.5 itself queues usa.6 for 4 days'
	Assert ($tfrUsaEvents.ContainsKey('usa.6')) 'TFR usa.6 exists'
	$usa6 = if ($tfrUsaEvents.ContainsKey('usa.6')) { $tfrUsaEvents['usa.6'][0] } else { '' }
	Assert ($usa6 -match 'fire_only_once\s*=\s*yes') 'TFR usa.6 is fire_only_once'
	Assert ($usa6 -match 'USA_civil_war_outbreak_effect\s*=\s*yes') 'TFR usa.6 calls USA_civil_war_outbreak_effect'
	Assert ($tfrUsaEvents.ContainsKey('usa.104')) 'TFR usa.104 exists'
	$usa104 = if ($tfrUsaEvents.ContainsKey('usa.104')) { $tfrUsaEvents['usa.104'][0] } else { '' }
	Assert ($usa104 -match 'fire_only_once\s*=\s*yes') 'TFR usa.104 is fire_only_once'
	Assert ($usa104 -match '(?s)NOT\s*=\s*\{\s*has_global_flag\s*=\s*USA_american_civil_war_global\s*\}') 'TFR usa.104 trigger refuses when the civil-war global flag already exists'
	Assert ($usa104 -match 'USA_civil_war_begins\s*=\s*yes') 'TFR usa.104 calls USA_civil_war_begins'
	Assert ($tfrEffectsText -match 'set_global_flag\s*=\s*USA_american_civil_war_global') 'TFR USA_civil_war_begins sets USA_american_civil_war_global'
	Assert ($tfrEffectsText -match 'has_global_flag\s*=\s*play_APA_global') 'TFR outbreak checks play_APA_global'
	Assert ($tfrEffectsText -match 'change_tag_from\s*=\s*USA') 'TFR outbreak switches the player with change_tag_from = USA'
	Assert ($tfrEffectsText -match 'transfer_state\s*=\s*941') 'TFR outbreak transfers state 941'
	Assert ($tfrTriggersText -match 'USA_is_southern_california_state\s*=\s*\{' -and $tfrTriggersText -match 'USA_is_northern_california_state\s*=\s*\{') 'TFR California state helpers exist'
	Assert ($tfrApaEvents.ContainsKey('apla.22')) 'TFR apla.22 exists'
	$apla22 = if ($tfrApaEvents.ContainsKey('apla.22')) { $tfrApaEvents['apla.22'][0] } else { '' }
	Assert ($apla22 -match '(?s)set_capital\s*=\s*\{\s*state\s*=\s*941\b') 'TFR apla.22 sets capital to state 941'
	Assert ($apla22 -match 'set_country_flag\s*=\s*APA_politics_unlocked_flag') 'TFR apla.22 sets APA_politics_unlocked_flag'
	Assert ($tfrDecisionsText -match 'APA_annex_cali_decision\s*=\s*\{') 'TFR APA_annex_cali_decision debug decision exists'
	$annexDecision = Get-IdBlock $tfrDecisionsText 'APA_annex_cali_decision'
	Assert ($null -ne $annexDecision -and $annexDecision -match 'country_event\s*=\s*\{\s*id\s*=\s*apla\.22\s*\}') 'TFR APA_annex_cali_decision fires apla.22'
	$focusIdIdx = $tfrFocusText.IndexOf('id = APA_form_cabinet')
	Assert ($focusIdIdx -ge 0) 'TFR APA_form_cabinet focus exists'
	if ($focusIdIdx -ge 0) {
		$focusWindow = $tfrFocusText.Substring($focusIdIdx, [Math]::Min(5000, $tfrFocusText.Length - $focusIdIdx))
		Assert ($focusWindow -match '(?s)NOT\s*=\s*\{\s*has_global_flag\s*=\s*USA_american_civil_war_global\s*\}') 'TFR APA_form_cabinet guards against a second war-begins chain'
		Assert ($focusWindow -match '(?s)USC\s*=\s*\{\s*country_event\s*=\s*\{\s*id\s*=\s*usa\.104\s*\}\s*\}') 'TFR APA_form_cabinet fires usa.104 on USC'
	}
	$beginsCallers = @(& findstr /s /n /c:"USA_civil_war_begins = yes" (Join-Path $Tfr 'events\*.txt') (Join-Path $Tfr 'common\*.txt') 2>$null)
	Assert ($beginsCallers.Count -eq 1 -and $beginsCallers[0] -match 'TFR_events_USA\.txt:2433') 'USA_civil_war_begins = yes has exactly one TFR caller (usa.104)'
	$overSetters = @(& findstr /s /n /c:"set_global_flag = USA_american_civil_war_over_global" (Join-Path $Tfr 'events\*.txt') (Join-Path $Tfr 'common\*.txt') 2>$null)
	Assert ($overSetters.Count -ge 1) 'TFR sets USA_american_civil_war_over_global (the over flag exists)'
}

# --- 13. existing runtime targets the fixture hands off to still exist (read-only) ---
$runtimeTargets = @(
	@{ Path = 'events\claude_apla_events.txt'; Pattern = '(?m)^\s*id\s*=\s*claude_apla\.1\s*$' },
	@{ Path = 'common\decisions\claude_apla_takeover_decisions.txt'; Pattern = 'claude_apla_takeover_authorization_hearing_decision\s*=\s*\{' },
	@{ Path = 'common\scripted_effects\claude_apla_takeover_scripted_effects.txt'; Pattern = 'claude_apla_takeover_execute_effect\s*=\s*\{' },
	@{ Path = 'events\claude_apla_takeover_events.txt'; Pattern = '(?m)^\s*id\s*=\s*claude_apla_takeover\.2\s*$' },
	@{ Path = 'events\claude_apla_takeover_events.txt'; Pattern = 'claude_apla_start_core_circle_effect\s*=\s*yes' },
	@{ Path = 'common\decisions\claude_apla_north_decisions.txt'; Pattern = 'claude_apla_north_launch_decision\s*=\s*\{' },
	@{ Path = 'common\national_focus\claude_apla_cld_focus.txt'; Pattern = 'set_country_flag\s*=\s*claude_apla_northern_risk_assessed_flag' },
	@{ Path = 'common\national_focus\claude_apla_cld_focus.txt'; Pattern = 'set_country_flag\s*=\s*claude_apla_military_oath_set_flag' }
)
foreach ($rt in $runtimeTargets) {
	$full = Join-Path $Project $rt.Path
	$ok = (Test-Path -LiteralPath $full) -and ((Read-Text $full) -match $rt.Pattern)
	Assert $ok ("existing runtime hand-off target exists: $($rt.Path) / $($rt.Pattern)")
}

# --- 14. runtime isolation: no existing runtime file references the debug module ---
$runtimeDirs = @('events','common','localisation','interface','gfx')
$hits = [System.Collections.Generic.List[string]]::new()
foreach ($d in $runtimeDirs) {
	$dir = Join-Path $Project $d
	if (-not (Test-Path -LiteralPath $dir)) { continue }
	Get-ChildItem -LiteralPath $dir -Recurse -File | Where-Object {
		$_.Extension -in '.txt','.yml','.gfx' -and -not $_.Name.StartsWith('claude_apla_debug_')
	} | ForEach-Object {
		$hit = Select-String -LiteralPath $_.FullName -SimpleMatch 'claude_apla_debug' -List
		if ($hit) { $hits.Add($_.FullName) }
	}
}
Assert ($hits.Count -eq 0) ('no existing runtime file references the debug module' + $(if ($hits.Count -gt 0) { ': ' + ($hits -join '; ') } else { '' }))

# --- 15. docs ---
$docText = Read-Text $Paths[$DocFile]
Assert ($docText -match 'usa\.104') 'docs describe the real usa.104 chain'
Assert ($docText -match 'fire_only_once') 'docs record usa.104 re-entry protection'
Assert ($docText -match 'four-day') 'docs explain the native ~4-day usa.6 queue'
Assert ($docText -match 'claude_apla_debug_validate\.ps1') 'docs name the static validator'
Assert ($docText -match 'untested') 'docs contain an explicit untested-boundary section'
Assert ($docText -match 'on_daily_APA') 'docs explain the debug-only callback'
Assert ($docText -match 'takeover_complete') 'docs mention takeover-complete is not set'

# --- summary ---
if ($script:Failures.Count -gt 0) {
	Write-Host ''
	Write-Host ("FAILURES: " + $script:Failures.Count)
	$script:Failures | ForEach-Object { Write-Host (' - ' + $_) }
	exit 1
}
Write-Host ''
Write-Host 'ALL DEBUG STATIC CHECKS PASSED (source inspection only; no HOI4 engine test was run).'
exit 0
