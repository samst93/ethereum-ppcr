# PPCR RF4, stage 5, on the offline laptop: tool-v4 freeze 10 takes the place of freeze 9, beside the research inputs that are
# already there (ChatGPT's review of freeze 9: the tests and the dry run again under the corrected pin). Then freeze 10's tests
# and the dry run again (plan R4, TR8). Nethermind is not started, and no research input is copied, changed or removed.
# Started by "START HERE 5 - update the tools.cmd" from the USB stick. It deletes nothing and changes no setting. Freeze 9's
# files are kept in a folder beside the new ones. Network names are never written down: only how many are saved.
# The parameters are for trying it out on the PC where Claude works.
param([string]$Dest = 'C:\PPCR_C6B7D9_RF4', [switch]$Rehearsal, [string]$Kit2Pin = 'F7A02A06907AC81C4D5610B7A4569FCD41A6240B0F1A0C9844C732AC6C36F4E5', [string]$Since = '2026-12-15T22:18:00Z',
      [string]$OfflineTool = 'tool-v4\ppcr_c6b7d9_rf4_setup.py', [string[]]$Runner = @('tool-v4\ppcr_c6b7d9_rf4_runner.py'))
$ErrorActionPreference = 'Continue'
$stick = Split-Path -Parent $PSScriptRoot
$kit = Join-Path $stick 'RF4_UPDATE_FREEZE_10'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$zip = 'python-3.15.3-embed-amd64.zip'
$toolPin = '9bf76c7f5c5b3899bd2a3558e0243f124c67b92ae33d2185a553048510e149be'
$oldToolPin = 'aeb4341fc428e7e23371055bcf994b280fb3491530e4b0d39b8bcbb81375eebf'
$pins = [ordered]@{ 'KIT1_MANIFEST.json' = '5D52AE9DAA4D00DF23843D2DCDBF1439ECD14DC8701083B5C84D043613738185'; 'tool-v4\ppcr_c6b7d9_rf4_check.py' = 'BB348C38F5B54E154A031AF5E83CDAE8BE379D241921A0056DCB3ED3A3CF6C1B'; $zip = '7A81E95E5D28752C0A22B3EB6511738CE22749C78D58785BCD41678477B1BE50' }

if (-not $Rehearsal -and (Test-Path (Join-Path $env:USERPROFILE 'ai-agent\PPCR_C6B7D9\rf4\dev'))) {
    Write-Host 'This is the PC where Claude works, not the laptop. Nothing was done here.' -ForegroundColor Yellow
    Write-Host 'Plug the stick into the laptop, and start this file there.'
    if ([Environment]::UserInteractive -and -not [Console]::IsInputRedirected) { [void](Read-Host 'Press Enter to close this window') }
    exit 23
}

$out = Join-Path $stick "RF4_STAGE5_$stamp"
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
function Show-Hash([string]$path, [string]$name) {
    $h = (Get-FileHash -LiteralPath $path -Algorithm SHA256 -ErrorAction Stop).Hash
    Say "  $name"
    Say "    $(($h -split '(.{8})' | Where-Object { $_ }) -join ' ')" 'White'
}
function Saved-Networks {
    # the count, and what netsh says otherwise, with every line that could hold a network's name left out
    $lines = @(& netsh.exe wlan show profiles 2>&1 | ForEach-Object { "$_" })
    $script:netshCode = $LASTEXITCODE
    $script:netshSays = (@($lines | Where-Object { $_.Trim() -and $_ -notmatch ':\s*\S' -and $_ -notmatch '^-+$' }) -join ' / ')
    return @($lines | Where-Object { $_ -match '^\s+(All|Current) User Profile\s*:' }).Count
}

$stopped = $null
$updated = $false
try {
    Say 'PPCR RF4, stage 5: the corrected tools (freeze 10), their tests and the dry run' 'Green'
    Say 'Keep the laptop offline and plugged in. This takes about 12 minutes. Leave the stick in.' 'Yellow'
    Say 'Nethermind is not started, and the research data stays as it is.'
    Say "Started $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); PowerShell $($PSVersionTable.PSVersion); helper $((Get-FileHash -LiteralPath $PSCommandPath).Hash)" 'DarkGray'
    $py = Join-Path $Dest 'python\python.exe'
    foreach ($f in $py, (Join-Path $Dest 'KIT1_MANIFEST.json'), (Join-Path $Dest 'KIT2_MANIFEST.json'), (Join-Path $Dest 'tool-v4\SHA256SUMS.txt')) {
        if (-not (Test-Path -LiteralPath $f)) { throw "Not on this laptop: $f" }
    }
    if (-not (Test-Path -LiteralPath (Join-Path $kit 'KIT1_MANIFEST.json'))) { throw "Not on the stick: $kit" }
    Set-Location -LiteralPath $Dest

    Say ''
    Say '== First, one reading of the network adapters, before anything else is done' 'Cyan'
    $boot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    Say "This laptop was last started at $boot."
    $first = Join-Path $out 'first_reading.json'
    & $py -I $OfflineTool offline --out $first 2>&1 | ForEach-Object { Say "$_" }
    if (Test-Path -LiteralPath $first) {
        $g = (Get-Content -LiteralPath $first -Raw | ConvertFrom-Json).Gate
        $routes = @($g.defaultRoutes | Where-Object { $_.family -eq 'IPv6' })
        foreach ($r in $routes) {
            $m = ([double]$g.epoch + [double]$r.validLifetime) % 3600
            Say ("Route test: {0} seconds left; runs out at {1:0.0} modulo 3600. Predicted: 1882 to 1886. {2}" -f $r.validLifetime, $m, $(if ($m -ge 1882 -and $m -le 1886) { 'As predicted.' } else { 'Not as predicted. This alone proves nothing.' }))
        }
        if (-not $routes.Count) { Say 'Route test: no such route is listed, so it cannot be made.' }
    } else { Say 'Route test: there is no reading, so it cannot be made.' }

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
    if ($now -ne $oldToolPin -and $now -ne $toolPin) { throw 'The tools on this laptop are neither freeze 9 nor freeze 10.' }

    $checker = 'tool-v4\ppcr_c6b7d9_rf4_check.py'
    $aside = @(Get-ChildItem -LiteralPath . -Directory -Filter 'replaced-*' | ForEach-Object { $_.Name })
    Must 'What is on the laptop now: the tools and the research data, unchanged' (@('-I', $checker, '--manifest', 'KIT2_MANIFEST.json', '--root', '.', '--known', 'KIT1_MANIFEST.json', '--ignore', 'python', 'results', 'sessions', 'client') + $aside)

    Say ''
    Say '== The saved Wi-Fi networks' 'Cyan'
    for ($i = 0; $i -lt 4; $i++) {
        $n = Saved-Networks
        Say "Saved on this laptop: $n (netsh exit code $netshCode; it says: $netshSays)"
        if ($n -eq 0 -or $Rehearsal) { break }
        Wait-Enter 'Please forget them by hand, with the laptop still offline: Settings, Network & internet, Wi-Fi, Manage known networks, Forget (for each one).'
    }
    Must 'Is the laptop still offline?' @('-I', $OfflineTool, 'offline', '--out', (Join-Path $out 'offline_check.json'))
    Run-Step "Windows' network logs since the laptop went offline" @('-I', 'tool-v4\ppcr_c6b7d9_rf4_netevents.py', '--since', $Since, '--out', (Join-Path $out 'network_events.json'))
    $ev = (Get-Content -LiteralPath (Join-Path $out 'network_events.json') -Raw | ConvertFrom-Json).status
    if ($ev -ne 'NO_CONNECTION_FOUND') { throw "The network logs say $ev since the laptop went offline. Claude must look at this first. Nothing was changed." }

    Say ''
    Say '== The new tools take the place of the old ones, which are kept' 'Cyan'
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
    Must 'The new tools and the research data, every file checked against its list' (@('-I', $checker, '--manifest', 'KIT1_MANIFEST.json', '--root', '.', '--known', 'KIT2_MANIFEST.json', '--ignore', 'python', 'results', 'sessions', 'client', $keep) + $aside)
    Must "Python's own files" @('-I', 'tool-v4\ppcr_c6b7d9_rf4_python_record.py', '--zip', $zip, '--dir', 'python', '--out', 'results\python_record.json')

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
