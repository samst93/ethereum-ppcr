# PPCR RF4, stage 3, on the offline laptop: the final tools (kit 1 with freeze 8), their tests, the offline checks, then the
# research inputs (kit 2) and a dry run (plan R4, section 9, steps 3 and 4; TR8). Nethermind is unpacked, and never started.
# Started by "START HERE 3 - final tools.cmd" from the USB stick. Nothing of kit 2 is copied unless everything before it passed.
# It deletes nothing and changes no setting. Network names are never written down: only how many are saved.
# The parameters are for trying it out on the PC where Claude works.
param([string]$Dest = 'C:\PPCR_C6B7D9_RF4', [switch]$Rehearsal, [string]$Kit2Pin = 'F7A02A06907AC81C4D5610B7A4569FCD41A6240B0F1A0C9844C732AC6C36F4E5', [string]$Since = '2026-12-15T22:18:00Z',
      [string]$OfflineTool = 'tool-v4\ppcr_c6b7d9_rf4_setup.py', [string[]]$Runner = @('tool-v4\ppcr_c6b7d9_rf4_runner.py'))
$ErrorActionPreference = 'Continue'
$stick = Split-Path -Parent $PSScriptRoot
$kit = Join-Path $stick 'PPCR_C6B7D9_RF4'
$kit2 = Join-Path $stick 'RF4_KIT2'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$zip = 'python-3.15.3-embed-amd64.zip'
$toolPin = '6fecbf3f80a809d09a995cc1312960b241b9b074212dd526207bfe83bc403cad'
$pins = [ordered]@{ 'KIT1_MANIFEST.json' = '456F605C9A8CBF273DA7F949CE894E4B3F0AD2A201DE586D328E735EDA94DB9B'; 'tool-v4\ppcr_c6b7d9_rf4_check.py' = 'BB348C38F5B54E154A031AF5E83CDAE8BE379D241921A0056DCB3ED3A3CF6C1B'; $zip = '7A81E95E5D28752C0A22B3EB6511738CE22749C78D58785BCD41678477B1BE50' }

if (-not $Rehearsal -and (Test-Path (Join-Path $env:USERPROFILE 'ai-agent\PPCR_C6B7D9\rf4\dev'))) {
    Write-Host 'This is the PC where Claude works, not the laptop. Nothing was done here.' -ForegroundColor Yellow
    Write-Host 'Plug the stick into the laptop, and start this file there.'
    if ([Environment]::UserInteractive -and -not [Console]::IsInputRedirected) { [void](Read-Host 'Press Enter to close this window') }
    exit 23
}

$out = Join-Path $stick "RF4_STAGE3_$stamp"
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
    return
}
function Saved-Networks {
    # the count, and what netsh says otherwise, with every line that could hold a network's name left out
    $lines = @(& netsh.exe wlan show profiles 2>&1 | ForEach-Object { "$_" })
    $script:netshCode = $LASTEXITCODE
    $script:netshSays = (@($lines | Where-Object { $_.Trim() -and $_ -notmatch ':\s*\S' -and $_ -notmatch '^-+$' }) -join ' / ')
    return @($lines | Where-Object { $_ -match '^\s+(All|Current) User Profile\s*:' }).Count
}

$stopped = $null
$finished = $false
try {
    Say 'PPCR RF4, stage 3: the final tools, the research inputs and a dry run' 'Green'
    Say 'Keep the laptop offline and plugged in. This takes about 15 minutes. Leave the stick in.' 'Yellow'
    Say 'Nethermind is unpacked, but not started.'
    Say "Started $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); PowerShell $($PSVersionTable.PSVersion); helper $((Get-FileHash -LiteralPath $PSCommandPath).Hash)" 'DarkGray'
    foreach ($f in (Join-Path $kit 'KIT1_MANIFEST.json'), (Join-Path $kit2 'KIT2_MANIFEST.json')) { if (-not (Test-Path -LiteralPath $f)) { throw "Not on the stick: $f" } }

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
    Say '== Four files on the stick, checked by Windows itself' 'Cyan'
    foreach ($f in $pins.Keys) { Show-Hash (Join-Path $kit $f) $f }
    Show-Hash (Join-Path $kit2 'KIT2_MANIFEST.json') 'KIT2_MANIFEST.json'
    if (-not (Ask "Compare these four with the ones in Claude's message. Are all four the same?")) { throw 'A hash is not the same as in the message.' }
    foreach ($f in $pins.Keys) { if ((Get-FileHash -LiteralPath (Join-Path $kit $f)).Hash -ne $pins[$f]) { throw "This is not the file the helper was made for: $f" } }
    if ((Get-FileHash -LiteralPath (Join-Path $kit2 'KIT2_MANIFEST.json')).Hash -ne $Kit2Pin) { throw 'This is not the kit 2 the helper was made for.' }

    Say ''
    Say '== A fresh copy of the kit' 'Cyan'
    for ($i = 0; (Test-Path -LiteralPath $Dest) -and $i -lt 5; $i++) {
        $old = "$(Split-Path -Leaf $Dest)-old-$stamp"
        try {
            Rename-Item -LiteralPath $Dest -NewName $old -ErrorAction Stop
            Say "The earlier copy was kept, as $old."
        } catch {
            Say "The earlier copy is in use: $($_.Exception.Message)" 'Yellow'
            Wait-Enter 'Close every Python window (>>>) and any other PowerShell window. Leave this one open.'
        }
    }
    if (Test-Path -LiteralPath $Dest) { throw "The earlier copy in $Dest is still in use." }
    Copy-Item -LiteralPath $kit -Destination $Dest -Recurse -ErrorAction Stop
    Set-Location -LiteralPath $Dest
    Expand-Archive -LiteralPath $zip -DestinationPath python -ErrorAction Stop
    New-Item -ItemType Directory -Path results | Out-Null
    $py = Join-Path $Dest 'python\python.exe'
    $checker = 'tool-v4\ppcr_c6b7d9_rf4_check.py'
    Must 'Every other file of the kit, checked against its list' @('-I', $checker, '--manifest', 'KIT1_MANIFEST.json', '--root', '.', '--ignore', 'python', 'results')
    Must "Python's own files" @('-I', 'tool-v4\ppcr_c6b7d9_rf4_python_record.py', '--zip', $zip, '--dir', 'python', '--out', 'results\python_record.json')

    Say ''
    Say '== The saved Wi-Fi networks' 'Cyan'
    for ($i = 0; $i -lt 4; $i++) {
        $n = Saved-Networks
        Say "Saved on this laptop: $n (netsh exit code $netshCode; it says: $netshSays)"
        if ($n -eq 0 -or $Rehearsal) { break }
        Wait-Enter 'Please forget them by hand, with the laptop still offline: Settings, Network & internet, Wi-Fi, Manage known networks, Forget (for each one).'
    }
    Must 'Is the laptop still offline?' @('-I', $OfflineTool, 'offline', '--out', 'results\offline_check.json')
    Run-Step "Windows' network logs since the laptop went offline" @('-I', 'tool-v4\ppcr_c6b7d9_rf4_netevents.py', '--since', $Since, '--out', 'results\network_events.json')
    $ev = (Get-Content -LiteralPath 'results\network_events.json' -Raw | ConvertFrom-Json).status
    if ($ev -ne 'NO_CONNECTION_FOUND') { throw "The network logs say $ev since the laptop went offline. Claude must look at this first." }

    Say ''
    Say 'Now the four tests, about 5 minutes. Two of them show nothing for a minute or two, and small windows may flash.' 'Yellow'
    foreach ($t in 'parts', 'kit', 'runner', 'evaluate') {
        Run-Step "Test: $t" @('-I', "tool-v4\ppcr_c6b7d9_rf4_${t}_test.py", '--out', "results\${t}_test.json")
    }
    if (@($done | Where-Object { -not $_.Ok }).Count) { throw 'A test failed. The research inputs stay off the laptop until Claude has looked at it.' }

    Say ''
    Say '== The research inputs and Nethermind, from the stick (about 2.5 GB)' 'Cyan'
    Get-ChildItem -LiteralPath $kit2 -Force | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $Dest -Recurse -ErrorAction Stop }
    Must 'Kit 2, every file checked against its list' @('-I', $checker, '--manifest', 'KIT2_MANIFEST.json', '--root', '.', '--ignore', 'python', 'results', '--known', 'KIT1_MANIFEST.json')
    Must 'Nethermind unpacked and checked (not started)' @('-I', 'tool-v4\ppcr_c6b7d9_rf4_setup.py', 'client', '--zip', 'nethermind-2.3.0-8b187c8c-windows-x64.zip', '--manifest', 'manifests\client.json', '--dest', (Join-Path $Dest 'client'), '--out', 'results\client_unpacked.json')
    Run-Step 'The dry run: every check of a session, with no node started (about 2 minutes)' (@('-I') + $Runner + @('dry-run', '--config', 'config\rf4_config.json', '--tool-sums', $toolPin, '--no-message-box'))
    $finished = $true
} catch {
    $stopped = $_.Exception.Message
    Say ''
    Say "Stopped: $stopped" 'Red'
}

foreach ($d in 'results', 'sessions') {
    $p = Join-Path $Dest $d
    if ($py -and (Test-Path -LiteralPath $p)) { Copy-Item -LiteralPath $p -Destination $out -Recurse }
}
Say ''
Say '== Summary' 'Cyan'
foreach ($d in $done) { Say ("  {0,-7} {1}" -f $(if ($d.Ok) { 'ok' } else { 'FAILED' }), $d.Name) $(if ($d.Ok) { 'Green' } else { 'Red' }) }
$bad = @($done | Where-Object { -not $_.Ok }).Count
if ($stopped) { Say "  It stopped before the end: $stopped" 'Yellow' } elseif ($bad) { Say "  $bad of these steps failed." 'Yellow' } else { Say '  Every step ran. Claude reads the details from the stick.' 'Green' }
Say "Finished $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'). Either way, eject the stick and bring it back to the PC where Claude works."
Say 'Leave the laptop OFFLINE and plugged in.' 'Yellow'
Set-Location -LiteralPath $env:SystemDrive\
if (-not $Rehearsal) { [void](Read-Host 'Press Enter to close this window') }
exit $(if ($stopped) { 22 } elseif ($bad) { 21 } else { 0 })
