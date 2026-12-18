# PPCR RF4, stage 7, on the offline laptop: tool-v4 freeze 12 takes the place of freeze 10, beside the research inputs that are
# already there (ChatGPT's finding F10-01). Then a look at the 596 files Nethermind unpacked there, freeze 12's tests
# and the dry run again (plan R4, TR8). Nethermind is not started, and no research input is copied, changed or removed.
# Started by "START HERE 7 - update the tools.cmd" from the USB stick. It deletes nothing and changes no setting. Freeze 10's
# files are kept in a folder beside the new ones. Network names are never written down: only how many are saved.
# The parameters are for trying it out on the PC where Claude works.
param([string]$Dest = 'C:\PPCR_C6B7D9_RF4', [switch]$Rehearsal, [string]$Kit2Pin = 'F7A02A06907AC81C4D5610B7A4569FCD41A6240B0F1A0C9844C732AC6C36F4E5', [string]$Since = '2026-12-15T22:18:00Z',
      [string]$OfflineTool = 'tool-v4\ppcr_c6b7d9_rf4_setup.py', [string[]]$Runner = @('tool-v4\ppcr_c6b7d9_rf4_runner.py'))
$ErrorActionPreference = 'Continue'
$stick = Split-Path -Parent $PSScriptRoot
$kit = Join-Path $stick 'RF4_UPDATE_FREEZE_12'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$zip = 'python-3.15.3-embed-amd64.zip'
$toolPin = 'a34f9ece621b649373bc4da5402ef4c08b09e6fd17a1bebe9240d2d56197ad25'
$oldToolPin = '9bf76c7f5c5b3899bd2a3558e0243f124c67b92ae33d2185a553048510e149be'
$pins = [ordered]@{ 'KIT1_MANIFEST.json' = 'A6B8939E587E0D5BCEDE04CD1B24D1ECF6CEABC7B59D347040C8F649A2B5C5B3'; 'tool-v4\ppcr_c6b7d9_rf4_check.py' = '6BF2559E1050916400F5228B8A72A7456BF1B0B92786C05693B11075563C5F7A'; $zip = '7A81E95E5D28752C0A22B3EB6511738CE22749C78D58785BCD41678477B1BE50' }

if (-not $Rehearsal -and (Test-Path (Join-Path $env:USERPROFILE 'ai-agent\PPCR_C6B7D9\rf4\dev'))) {
    Write-Host 'This is the PC where Claude works, not the laptop. Nothing was done here.' -ForegroundColor Yellow
    Write-Host 'Plug the stick into the laptop, and start this file there.'
    if ([Environment]::UserInteractive -and -not [Console]::IsInputRedirected) { [void](Read-Host 'Press Enter to close this window') }
    exit 23
}

$out = Join-Path $stick "RF4_STAGE7_$stamp"
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
$log = Join-Path $out 'laptop_log.txt'
$done = New-Object System.Collections.ArrayList

function Say([string]$text, [string]$color = 'Gray') {
    Write-Host $text -ForegroundColor $color
    Add-Content -LiteralPath $log -Value $text -Encoding UTF8
}
function Ask([string]$question, [bool]$whenRehearsing = $true) {
    if ($Rehearsal) { Say "$question  (rehearsal: $(if ($whenRehearsing) { 'Y' } else { 'N' }))"; return $whenRehearsing }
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
function Note-Step([string]$name, [bool]$ok) {
    [void]$done.Add([pscustomobject]@{ Name = $name; Ok = $ok })
    Say $(if ($ok) { '   done' } else { '   FAILED' }) $(if ($ok) { 'Green' } else { 'Red' })
    $script:lastOk = $ok
}
function Run-Step([string]$name, [string[]]$arguments) {
    Say ''
    Say "== $name" 'Cyan'
    Add-Content -LiteralPath $log -Value "   $py $($arguments -join ' ')" -Encoding UTF8
    $code = $null
    try {
        & $py @arguments 2>&1 | ForEach-Object { Say "$_" }
        $code = $LASTEXITCODE
    } catch { Say "It could not be started: $($_.Exception.Message)" 'Red' }
    if ($code -ne 0) { Say "   exit code $code" 'Red' }
    Note-Step $name ($code -eq 0)
}
function Must([string]$name, [string[]]$arguments) {
    Run-Step $name $arguments
    if (-not $script:lastOk) { throw "This step failed: $name" }
}
function Check-State([string]$name, [string]$list, [string]$known, [string[]]$skip) {
    Say ''
    Say "== $name" 'Cyan'
    $file = Join-Path $out "laptop_state_$($done.Count).json"
    & $py @(@('-I', $checker, '--manifest', $list, '--root', '.', '--out', $file, '--known', $known, '--ignore', 'python', 'results', 'sessions', 'client', 'approvals', 'dotnet-extract') + $skip) 2>&1 | ForEach-Object { Say "$_" }
    $stateExit = $LASTEXITCODE
    $odd = @('the check could not be made')
    if (Test-Path -LiteralPath $file -PathType Leaf) {
        $state = Get-Content -LiteralPath $file -Raw -ErrorAction Stop | ConvertFrom-Json -ErrorAction Stop
        if ($null -eq $state.problems -or $state.files -lt 1) { throw 'Incomplete state report.' }
        $odd = @($state.problems | Where-Object { $_ -ne 'not in the manifest: rf4_ledger.jsonl' })
        if (-not (($stateExit -eq 0 -and $state.status -eq 'PASS' -and $state.problems.Count -eq 0) -or
                   ($stateExit -eq 1 -and $state.status -eq 'FAIL' -and $state.problems.Count -eq 1 -and $odd.Count -eq 0))) {
            throw 'The state check failed or its report is inconsistent.'
        }
    }
    [void]$done.Add([pscustomobject]@{ Name = $name; Ok = $odd.Count -eq 0 })
    if ($odd.Count) { throw "Something on the laptop is not as it should be: $($odd[0])" }
    Say "   done (the runner's own ledger is the one file that is not on the lists)" 'Green'
}
function Show-Hash([string]$path, [string]$name) {
    $h = (Get-FileHash -LiteralPath $path -Algorithm SHA256 -ErrorAction Stop).Hash
    Say "  $name"
    Say "    $(($h -split '(.{8})' | Where-Object { $_ }) -join ' ')" 'White'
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

$stopped = $null
$updated = $false
try {
    Say 'PPCR RF4, stage 7: the corrected tools (freeze 12), a look at the unpacked files, the tests and the dry run' 'Green'
    Say 'Keep the laptop offline and plugged in. This takes about 12 minutes. Leave the stick in.' 'Yellow'
    Say 'Nethermind is not started, and the research data stays as it is.'
    Say "Started $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); PowerShell $($PSVersionTable.PSVersion); helper $((Get-FileHash -LiteralPath $PSCommandPath).Hash)" 'DarkGray'
    $py = Join-Path $Dest 'python\python.exe'
    foreach ($f in $py, (Join-Path $Dest 'KIT1_MANIFEST.json'), (Join-Path $Dest 'KIT2_MANIFEST.json'), (Join-Path $Dest 'tool-v4\SHA256SUMS.txt')) {
        if (-not (Test-Path -LiteralPath $f)) { throw "Not on this laptop: $f" }
    }
    if (-not (Test-Path -LiteralPath (Join-Path $kit 'KIT1_MANIFEST.json'))) { throw "Not on the stick: $kit" }
    Set-Location -LiteralPath $Dest -ErrorAction Stop
    if ($toolPin -notmatch '^[0-9a-fA-F]{64}$') { throw 'Unfinished kit. Stop before replacement.' }
    if (Test-Path -LiteralPath 'data' -ErrorAction Stop) { throw 'A database folder already exists.' }
    if (-not $Rehearsal -and (Get-FileHash -LiteralPath 'config\rf4_config.json' -ErrorAction Stop).Hash -ne '450be80648a9f08c2bfc7b1a5643b130267574567cca853a17a28cfdb583b33a') { throw 'Unexpected configuration.' }

    Say "This laptop was last started at $((Get-CimInstance Win32_OperatingSystem).LastBootUpTime.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'))."

    if ((Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired') -or
        (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending')) {
        Say ''
        Say 'Windows on this laptop is waiting to restart after an update.' 'Yellow'
        if (Ask 'Do you want to stop here, restart the laptop (still offline), and then start this file again? (If you have just restarted it, answer N.)' $false) {
            throw 'You chose to restart the laptop first. Start this file again afterwards.'
        }
    }
    Add-Type -AssemblyName System.Windows.Forms
    for ($i = 0; $i -lt 3 -and [System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus -ne 'Online'; $i++) {
        Wait-Enter 'The laptop is not plugged in. Plug in its charger.'
    }
    if (-not $Rehearsal -and [System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus -ne 'Online') { throw 'Mains power is required.' }
    Wait-Enter 'Close the programs you do not need (browsers, games, office programs). Leave the antivirus programs on.'
    $os = Get-CimInstance Win32_OperatingSystem
    Say ("Memory available now: {0:N1} of {1:N1} GB" -f ($os.FreePhysicalMemory * 1KB / 1e9), ($os.TotalVisibleMemorySize * 1KB / 1e9))

    Say ''
    Say '== Three files on the stick, checked by Windows itself' 'Cyan'
    foreach ($f in $pins.Keys) { Show-Hash (Join-Path $kit $f) $f }
    if (-not (Ask "Compare these three with the ones in Claude's message. Are all three the same?")) { throw 'A hash is not the same as in the message.' }
    foreach ($f in $pins.Keys) { if ((Get-FileHash -LiteralPath (Join-Path $kit $f)).Hash -ne $pins[$f]) { throw "This is not the file the helper was made for: $f" } }
    if ((Get-FileHash -LiteralPath 'KIT2_MANIFEST.json').Hash -ne $Kit2Pin) { throw 'The research data on this laptop is not the kit 2 the helper was made for.' }
    $now = (Get-FileHash -LiteralPath 'tool-v4\SHA256SUMS.txt').Hash
    if ($now -ne $oldToolPin -and $now -ne $toolPin) { throw 'The tools on this laptop are neither freeze 10 nor freeze 12.' }

    $checker = 'tool-v4\ppcr_c6b7d9_rf4_check.py'
    $aside = @(Get-ChildItem -LiteralPath . -Directory -Filter 'replaced-*' | ForEach-Object { $_.Name })
    Check-State 'What is on the laptop now: the tools and the research data, unchanged, and no database' 'KIT2_MANIFEST.json' 'KIT1_MANIFEST.json' $aside

    Say ''
    Say '== The saved Wi-Fi networks' 'Cyan'
    for ($i = 0; $i -lt 4; $i++) {
        $n = Saved-Networks
        Say "Saved on this laptop: $n (netsh exit code $netshCode)"
        if ($n -eq 0 -or $Rehearsal) { break }
        Wait-Enter 'Please forget them by hand, with the laptop still offline: Settings, Network & internet, Wi-Fi, Manage known networks, Forget (for each one).'
    }
    if (-not $Rehearsal -and $n -ne 0) { throw 'Saved profiles remain. Nothing was replaced.' }
    Must 'Is the laptop still offline?' @('-I', $OfflineTool, 'offline', '--out', (Join-Path $out 'offline_check.json'))
    Must "Windows' network logs since the laptop went offline" @('-I', 'tool-v4\ppcr_c6b7d9_rf4_netevents.py', '--since', $Since, '--out', (Join-Path $out 'network_events.json'))
    $ev = (Get-Content -LiteralPath (Join-Path $out 'network_events.json') -Raw | ConvertFrom-Json).status
    if ($ev -ne 'NO_CONNECTION_FOUND') { throw "The network logs say $ev since the laptop went offline. Claude must look at this first. Nothing was changed." }

    Say ''
    Say '== The new tools take the place of the old ones, which are kept' 'Cyan'
    if ((Get-FileHash -LiteralPath (Join-Path $kit 'tool-v4\SHA256SUMS.txt') -ErrorAction Stop).Hash -ne $toolPin) { throw 'Wrong replacement tools.' }
    $keep = "replaced-$stamp"
    New-Item -ItemType Directory -Path $keep -ErrorAction Stop | Out-Null
    for ($i = 0; (Test-Path -LiteralPath 'tool-v4') -and $i -lt 5; $i++) {
        try { Move-Item -LiteralPath 'tool-v4' -Destination $keep -ErrorAction Stop } catch {
            Say "The old tools are in use: $($_.Exception.Message)" 'Yellow'
            Wait-Enter 'Close every Python window (>>>) and any other PowerShell window. Leave this one open.'
        }
    }
    if (Test-Path -LiteralPath 'tool-v4') { throw 'The old tools are still in use. Nothing was replaced.' }
    $updated = $true
    foreach ($f in 'KIT1_MANIFEST.json', 'KIT1_STEPS.txt', 'results') { if (Test-Path -LiteralPath $f) { Move-Item -LiteralPath $f -Destination $keep -ErrorAction Stop } }
    Copy-Item -LiteralPath (Join-Path $kit 'tool-v4') -Destination . -Recurse -ErrorAction Stop
    foreach ($f in 'KIT1_MANIFEST.json', 'KIT1_STEPS.txt') { Copy-Item -LiteralPath (Join-Path $kit $f) -Destination . -ErrorAction Stop }
    New-Item -ItemType Directory -Path results | Out-Null
    Say "The old ones are in $keep."
    Check-State 'The new tools and the research data, every file checked against its list' 'KIT1_MANIFEST.json' 'KIT2_MANIFEST.json' (@($keep) + $aside)
    Must "Python's own files" @('-I', 'tool-v4\ppcr_c6b7d9_rf4_python_record.py', '--zip', $zip, '--dir', 'python', '--out', 'results\python_record.json')

    Must 'The 596 files that Nethermind unpacked here, compared with the list (it only looks)' @('-I', 'tool-v4\ppcr_c6b7d9_rf4_bundle.py', '--extract-dir', (Join-Path $Dest 'dotnet-extract'), '--client', (Join-Path $Dest 'client\nethermind.exe'), '--config', 'config\rf4_config.json', '--out', 'results\program_files.json')

    Say ''
    Say 'Now the four tests, about 6 minutes. Two of them show nothing for a minute or two, and small windows may flash.' 'Yellow'
    foreach ($t in 'parts', 'kit', 'runner', 'evaluate') {
        Run-Step "Test: $t" @('-I', "tool-v4\ppcr_c6b7d9_rf4_${t}_test.py", '--out', "results\${t}_test.json")
    }
    if (@($done | Where-Object { -not $_.Ok }).Count) { throw 'A test failed. Claude must look at it before the dry run.' }
    Run-Step 'The dry run: every check of a session, with no node started (about 2 minutes)' (@('-I') + $Runner + @('dry-run', '--config', 'config\rf4_config.json', '--tool-sums', $toolPin, '--no-message-box'))
} catch {
    $stopped = $_.Exception.Message
    Say ''
    Say "Stopped: $stopped" 'Red'
}

foreach ($d in 'results', 'sessions') {
    $p = Join-Path $Dest $d
    if ($updated -and (Test-Path -LiteralPath $p)) { Copy-Item -LiteralPath $p -Destination $out -Recurse }
}
Say ''
Say '== Summary' 'Cyan'
foreach ($d in $done) { Say ("  {0,-7} {1}" -f $(if ($d.Ok) { 'ok' } else { 'FAILED' }), $d.Name) $(if ($d.Ok) { 'Green' } else { 'Red' }) }
$bad = @($done | Where-Object { -not $_.Ok }).Count
if (-not $updated) { Say '  The tools on the laptop were not changed.' 'Yellow' }
if ($stopped) { Say "  It stopped before the end: $stopped" 'Yellow' } elseif ($bad) { Say "  $bad of these steps failed." 'Yellow' } else { Say '  Every step ran. Claude reads the details from the stick.' 'Green' }
Say "Finished $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'). Either way, eject the stick and bring it back to the PC where Claude works."
Say 'Leave the laptop OFFLINE and plugged in.' 'Yellow'
Set-Location -LiteralPath $env:SystemDrive\
if (-not $Rehearsal) { [void](Read-Host 'Press Enter to close this window') }
exit $(if ($stopped) { 22 } elseif ($bad) { 21 } else { 0 })
