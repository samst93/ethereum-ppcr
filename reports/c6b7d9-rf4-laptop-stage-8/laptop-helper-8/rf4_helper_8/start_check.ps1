# PPCR RF4, stage 8, on the offline laptop: the client start check again, with tool-v4 freeze 12 (plan R4, section 9, step 5; CL-11), under the owner's
# new approval AP4. The used record of the first one stays where it is. Nethermind is started twice: "--version", then "--help". No import, no database, no session.
# Started by "START HERE 8 - start check.cmd" from the USB stick. Before anything starts, it checks the laptop; if something is
# not right, it stops, and the approval stays unused. The owner types the approval record's SHA-256 from Claude's message in chat,
# and the runner compares it with the record (CL-6, TR5). It deletes nothing, changes no setting, and never tries a probe again.
# Files a probe leaves in its own folder stay on the laptop (IC7); the records list them.
# The parameters are for trying it out on the PC where Claude works, with a stand-in for Nethermind.
param([string]$Dest = 'C:\PPCR_C6B7D9_RF4', [switch]$Rehearsal, [string]$Kit2Pin = 'F7A02A06907AC81C4D5610B7A4569FCD41A6240B0F1A0C9844C732AC6C36F4E5', [string]$ConfigPin = '450BE80648A9F08C2BFC7B1A5643B130267574567CCA853A17A28CFDB583B33A', [string]$Since = '2026-12-15T22:18:00Z',
      [string]$OfflineTool = 'tool-v4\ppcr_c6b7d9_rf4_setup.py', [string[]]$Runner = @('tool-v4\ppcr_c6b7d9_rf4_runner.py'), [string]$Typed = '')
$ErrorActionPreference = 'Continue'
$stick = Split-Path -Parent $PSScriptRoot
$bring = Join-Path $stick 'RF4_APPROVAL_AP4_FREEZE_12'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$toolPin = 'A34F9ECE621B649373BC4DA5402EF4C08B09E6FD17A1BEBE9240D2D56197AD25'
$queue = New-Object System.Collections.Queue
foreach ($x in ($Typed -split '\|')) { $queue.Enqueue($x) }

if (-not $Rehearsal -and (Test-Path (Join-Path $env:USERPROFILE 'ai-agent\PPCR_C6B7D9\rf4\dev'))) {
    Write-Host 'This is the PC where Claude works, not the laptop. Nothing was done here.' -ForegroundColor Yellow
    Write-Host 'Plug the stick into the laptop, and start this file there.'
    if ([Environment]::UserInteractive -and -not [Console]::IsInputRedirected) { [void](Read-Host 'Press Enter to close this window') }
    exit 23
}

$out = Join-Path $stick "RF4_STAGE8_$stamp"
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
$log = Join-Path $out 'laptop_log.txt'
$done = New-Object System.Collections.ArrayList

function Say([string]$text, [string]$color = 'Gray') {
    Write-Host $text -ForegroundColor $color
    Add-Content -LiteralPath $log -Value $text -Encoding UTF8
}
function Ask([string]$question) {
    if ($Rehearsal) { Say "$question  (rehearsal: Y)"; return $true }
    while ($true) {
        $a = Read-Host "$question  Type Y or N, then press Enter"
        Add-Content -LiteralPath $log -Value "$question -> $a" -Encoding UTF8
        if ($a -match '^\s*y(es)?\s*$') { return $true }
        if ($a -match '^\s*no?\s*$') { return $false }
    }
}
function Wait-Enter([string]$text) {
    Say $text 'Yellow'
    if (-not $Rehearsal) { [void](Read-Host 'Press Enter when that is done') }
}
function Run-Step([string]$name, [string[]]$arguments) {
    Say ''
    Say "== $name" 'Cyan'
    Add-Content -LiteralPath $log -Value "   $py $($arguments -join ' ')" -Encoding UTF8
    $script:code = $null
    try {
        & $py @arguments 2>&1 | ForEach-Object { Say "$_" }
        $script:code = $LASTEXITCODE
    } catch { Say "It could not be started: $($_.Exception.Message)" 'Red' }
    $ok = $script:code -eq 0
    if (-not $ok) { Say "   exit code $($script:code)" 'Red' }
    [void]$done.Add([pscustomobject]@{ Name = $name; Ok = $ok })
    Say $(if ($ok) { '   done' } else { '   FAILED' }) $(if ($ok) { 'Green' } else { 'Red' })
    $script:lastOk = $ok
}
function Must([string]$name, [string[]]$arguments) {
    Run-Step $name $arguments
    if (-not $script:lastOk) { throw "This step failed: $name" }
}
function Read-Profiles($lines, $code) {
    # How many networks netsh lists, or $null if its answer does not show that. Exit code 1 is also its answer when none is saved:
    # this laptop gave it in stages 4 to 6, with "<None>" under "User profiles".
    $n = @($lines | Where-Object { $_ -match '^\s+(All|Current) User Profile\s*:' }).Count
    $user = $false; $none = $false
    foreach ($x in $lines) { if ($x -match '^User profiles') { $user = $true } elseif ($user -and $x -match '^\s+<None>\s*$') { $none = $true } }
    if ($user -and (($code -eq 0 -and $n -gt 0 -and -not $none) -or ($n -eq 0 -and $none -and ($code -eq 0 -or $code -eq 1)))) { return $n }
    return $null
}
function Saved-Networks {
    # Only the count and exit code leave this function.
    $lines = @(& netsh.exe wlan show profiles 2>&1 | ForEach-Object { "$_" })
    $script:netshCode = $LASTEXITCODE
    $n = Read-Profiles $lines $netshCode
    if ($null -eq $n) {
        if (-not $Rehearsal) { throw 'Saved networks could not be verified.' }
        $n = 0
    }
    return $n
}
function Read-Code([string]$want) {
    # the owner types the SHA-256 from Claude's message, a group at a time; what was typed goes to the runner, which checks it itself
    $got = ''
    for ($n = 0; $n -lt 8; $n++) {
        for ($try = 1; ; $try++) {
            if ($try -gt 8) { throw 'The code was not typed as in the message. Nothing was started, and the approval is unused.' }
            $a = if ($Rehearsal) { "$($queue.Dequeue())" } else { Read-Host ('  Group {0} of 8' -f ($n + 1)) }
            $a = ($a -replace '[\s-]', '').ToLower()
            if ($a -eq $want.Substring(8 * $n, 8)) { $got += $a; break }
            if ($a -notmatch '^[0-9a-f]{8}$') { Say '  Eight characters are needed: only the numbers 0 to 9 and the letters A to F.' 'Yellow' }
            else { Say '  This is not the group in the record. Look at the message again, and type this group once more.' 'Yellow' }
        }
    }
    return $got
}

$stopped = $null
$ran = $false
$folder = $null
try {
    Say 'PPCR RF4, stage 8: the client start check with the corrected tools (new approval AP4)' 'Green'
    Say 'Nethermind starts twice: once to show its version, once to show its help text. It imports nothing.'
    Say 'This takes about 5 minutes, and at most 15. Leave the stick in, and do not close this window.' 'Yellow'
    Say "Started $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); PowerShell $($PSVersionTable.PSVersion); helper $((Get-FileHash -LiteralPath $PSCommandPath).Hash)" 'DarkGray'
    $py = Join-Path $Dest 'python\python.exe'
    foreach ($f in $py, (Join-Path $Dest 'KIT1_MANIFEST.json'), (Join-Path $Dest 'KIT2_MANIFEST.json'), (Join-Path $Dest 'tool-v4\SHA256SUMS.txt'), (Join-Path $Dest 'config\rf4_config.json'), (Join-Path $Dest 'client\nethermind.exe')) {
        if (-not (Test-Path -LiteralPath $f)) { throw "Not on this laptop: $f" }
    }
    $record, $list = (Join-Path $bring 'approvals\ap4.json'), (Join-Path $bring 'APPROVALS_MANIFEST_ap4_freeze_12.json')
    foreach ($f in $record, $list) { if (-not (Test-Path -LiteralPath $f)) { throw "Not on the stick: $f" } }
    Set-Location -LiteralPath $Dest

    Say ''
    Wait-Enter 'Make sure that Wi-Fi and Bluetooth are OFF and that no network cable is plugged in. If the check sees a network, RF4 is over.'
    Add-Type -AssemblyName System.Windows.Forms
    for ($i = 0; $i -lt 3 -and [System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus -ne 'Online'; $i++) {
        Wait-Enter 'The laptop is not plugged in. Plug in its charger.'
    }
    Wait-Enter 'Close the programs you do not need (browsers, games, office programs). Leave the antivirus programs on.'
    $os = Get-CimInstance Win32_OperatingSystem
    Say ("Memory available now: {0:N1} of {1:N1} GB. Last started at {2}." -f ($os.FreePhysicalMemory * 1KB / 1e9), ($os.TotalVisibleMemorySize * 1KB / 1e9), $os.LastBootUpTime.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'))

    foreach ($p in @('tool-v4\SHA256SUMS.txt', $toolPin, 'The tools'), @('config\rf4_config.json', $ConfigPin, 'The configuration'), @('KIT2_MANIFEST.json', $Kit2Pin, 'The list of the research data')) {
        if ((Get-FileHash -LiteralPath $p[0]).Hash -ne $p[1]) { throw "$($p[2]) on this laptop: not the approved one." }
    }
    Say 'The tools and the configuration are the approved ones (checked by Windows itself).' 'Green'
    $checker = 'tool-v4\ppcr_c6b7d9_rf4_check.py'
    $aside = @(Get-ChildItem -LiteralPath . -Directory -Filter 'replaced-*' | ForEach-Object { $_.Name })
    # the runner's own ledger is there after a first attempt; anything else that is not on the lists, a database above all, is not allowed
    $state = Join-Path $out 'laptop_state.json'
    Say ''
    Say '== What is on the laptop: unchanged, and no database' 'Cyan'
    & $py @(@('-I', $checker, '--manifest', 'KIT2_MANIFEST.json', '--root', '.', '--out', $state, '--known', 'KIT1_MANIFEST.json', '--ignore', 'python', 'results', 'sessions', 'client', 'approvals', 'dotnet-extract') + $aside) 2>&1 | ForEach-Object { Say "$_" }
    $odd = @('the check could not be made')
    if (Test-Path -LiteralPath $state) { $odd = @((Get-Content -LiteralPath $state -Raw | ConvertFrom-Json).problems | Where-Object { $_ -and $_ -ne 'not in the manifest: rf4_ledger.jsonl' }) }
    [void]$done.Add([pscustomobject]@{ Name = 'What is on the laptop: unchanged, and no database'; Ok = $odd.Count -eq 0 })
    if ($odd.Count) { throw "Something on the laptop is not as it should be: $($odd[0])" }
    Say '   done' 'Green'

    Say ''
    Say '== The saved Wi-Fi networks' 'Cyan'
    $n = Saved-Networks
    Say "Saved on this laptop: $n (netsh exit code $netshCode)"
    if ($n -ne 0 -and -not $Rehearsal) { throw 'A Wi-Fi network is saved on this laptop again. Claude must look at this first.' }
    Must 'Is the laptop offline?' @('-I', $OfflineTool, 'offline', '--out', (Join-Path $out 'offline_check.json'))
    Run-Step "Windows' network logs since the laptop went offline" @('-I', 'tool-v4\ppcr_c6b7d9_rf4_netevents.py', '--since', $Since, '--out', (Join-Path $out 'network_events.json'))
    $ev = (Get-Content -LiteralPath (Join-Path $out 'network_events.json') -Raw | ConvertFrom-Json).status
    if ($ev -ne 'NO_CONNECTION_FOUND') { throw "The network logs say $ev since the laptop went offline. Claude must look at this first." }

    Say ''
    Say '== Your approval record' 'Cyan'
    $mine = 'approvals\ap4-freeze-12'
    if (-not (Test-Path -LiteralPath $mine)) { New-Item -ItemType Directory -Path $mine -ErrorAction Stop | Out-Null }
    if (-not (Test-Path -LiteralPath "$mine\ap4.json")) { Copy-Item -LiteralPath $record -Destination "$mine\ap4.json" -ErrorAction Stop }
    Must 'The record, checked against its list' @('-I', $checker, '--manifest', $list, '--root', $mine)
    $r = Get-Content -LiteralPath "$mine\ap4.json" -Raw | ConvertFrom-Json
    Say "It says: $($r.Approval), given at $($r.GivenUTC). Your words: ""$($r.OwnerWords)"""
    Say ''
    Say "Now type the code from Claude's message: 8 groups of 8 characters. Press Enter after each group." 'Yellow'
    Say 'Capital or small letters are both fine. 0 is always the number zero. If a group is wrong, you can type it again.'
    $code64 = Read-Code ((Get-FileHash -LiteralPath "$mine\ap4.json").Hash.ToLower())
    Say 'The code is complete.' 'Green'
    if (-not (Ask 'Start the check now? Nethermind will start twice, offline.')) { throw 'You chose not to start it now. The approval is unused, and you can start this file again.' }

    $before = @(Get-ChildItem -LiteralPath 'sessions' -Directory -Filter 'start-check-*' | ForEach-Object { $_.Name })
    $ran = $true
    Say ''
    Say 'If your antivirus shows a message, do not change anything there. Take a picture of it, and let this go on.' 'Yellow'
    Run-Step 'The client start check' (@('-I') + $Runner + @('start-check', '--config', 'config\rf4_config.json', '--approval', "$mine\ap4.json", '--sha256', $code64, '--no-message-box'))
    $folder = Get-ChildItem -LiteralPath 'sessions' -Directory -Filter 'start-check-*' | Where-Object { $before -notcontains $_.Name } | Sort-Object Name | Select-Object -Last 1
} catch {
    $stopped = $_.Exception.Message
    Say ''
    Say "Stopped: $stopped" 'Red'
}

$verdict = $null
if ($folder) {
    # everything but the files a probe left in its own folder (IC7)
    $to = Join-Path $out 'sessions'
    $files = @(Get-ChildItem -LiteralPath $folder.FullName -Recurse -File)
    $kept = @($files | Where-Object { $_.FullName.Substring($folder.FullName.Length) -match '^\\probe-[a-z]+-work\\' })
    foreach ($f in $files) {
        if ($kept.FullName -contains $f.FullName) { continue }
        $target = Join-Path (Join-Path $to $folder.Name) $f.FullName.Substring($folder.FullName.Length + 1)
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
        Copy-Item -LiteralPath $f.FullName -Destination $target
    }
    Say ''
    Say "Files the two probes left in their own folders, which stay on the laptop: $($kept.Count)"
    foreach ($x in 'dotnet-extract', 'data') {
        $c = if (Test-Path -LiteralPath $x) { "$(@(Get-ChildItem -LiteralPath $x -Recurse -File).Count) files" } else { 'not there' }
        Say "The folder ${x}: $c"
    }
    $f = Join-Path $folder.FullName 'session_record.json'
    if (Test-Path -LiteralPath $f) {
        $s = Get-Content -LiteralPath $f -Raw | ConvertFrom-Json
        $verdict = if ($s.StartCheck) { $s.StartCheck.status } else { $s.Status }
        foreach ($p in @($s.StartCheck.probes)) { if ($p) { Say ("  nethermind {0,-10} {1}" -f $p.option, $(if ($p.passed) { "worked, in $($p.seconds) seconds" } else { "did NOT work: $($p.why) exit code $($p.exitCode)" })) $(if ($p.passed) { 'Green' } else { 'Red' }) } }
        Say ("  offline the whole time: {0}" -f $(if ($s.ContainmentState.containmentEvidenceComplete) { 'yes, with complete records' } elseif ($s.ContainmentState.containmentFailed) { 'NO: a network was seen' } else { 'not shown: ' + ($s.ContainmentState.containmentWhy -join '; ') })) $(if ($s.ContainmentState.containmentEvidenceComplete) { 'Green' } else { 'Red' })
    }
}
if (Test-Path -LiteralPath (Join-Path $Dest 'rf4_ledger.jsonl')) { Copy-Item -LiteralPath (Join-Path $Dest 'rf4_ledger.jsonl') -Destination $out }
Say ''
Say '== Summary' 'Cyan'
foreach ($d in $done) { Say ("  {0,-7} {1}" -f $(if ($d.Ok) { 'ok' } else { 'FAILED' }), $d.Name) $(if ($d.Ok) { 'Green' } else { 'Red' }) }
# whether the approval was used up, by the runner's own ledger: it is written just before the first probe starts
$used = $false
if ($ran -and (Test-Path -LiteralPath (Join-Path $Dest 'rf4_ledger.jsonl'))) { $used = @(Get-Content -LiteralPath (Join-Path $Dest 'rf4_ledger.jsonl') | ForEach-Object { $_ | ConvertFrom-Json } | Where-Object { $_.type -eq 'approvalUsed' -and $_.sha256 -eq $code64 }).Count -gt 0 }
$good = $verdict -eq 'PASS' -and -not $stopped -and -not @($done | Where-Object { -not $_.Ok }).Count
if ($stopped) { Say "  It stopped before the end: $stopped" 'Yellow' }
if (-not $used) { Say '  Nethermind was not started, and your approval is unused. Please bring the stick back before you try again.' 'Yellow' }
elseif (-not $folder) { Say '  The runner did not begin: this approval was used before. Please do not start it again.' 'Yellow' }
elseif ($good) { Say '  Nethermind started and answered both times. Claude checks the details.' 'Green' }
else { Say "  The check did not pass ($verdict). RF4 pauses here. Please do not start it again." 'Yellow' }
Say "Finished $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'). Either way, eject the stick and bring it back to the PC where Claude works."
Say 'Leave the laptop OFFLINE and plugged in.' 'Yellow'
Set-Location -LiteralPath $env:SystemDrive\
if (-not $Rehearsal) { [void](Read-Host 'Press Enter to close this window') }
exit $(if ($stopped) { 22 } elseif (-not $good) { 21 } else { 0 })
