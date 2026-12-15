# PPCR RF4, stage 2: the laptop goes offline, and stays offline until RF4 is over (plan R4, section 9, step 2).
# Started on the laptop by "START HERE 2 - go offline.cmd" from the USB stick. It starts no Nethermind and uses no
# research data. It asks before it forgets the saved Wi-Fi networks, and changes nothing else. The owner turns the
# network off by hand. Network names are never written to the log: only how many are saved.
# -Dest, -Rehearsal and -OfflineTool are for trying it out on the PC where Claude works.
param([string]$Dest = 'C:\PPCR_C6B7D9_RF4', [switch]$Rehearsal, [string]$OfflineTool = 'tool-v4\ppcr_c6b7d9_rf4_setup.py')
$ErrorActionPreference = 'Continue'
$noChanges = $Rehearsal -or [bool]$env:RF4_HELPER_NO_CHANGES
$stick = Split-Path -Parent $PSScriptRoot
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$zip = 'python-3.15.3-embed-amd64.zip'
$pins = [ordered]@{
    'KIT1_MANIFEST.json'               = '720232AAA2463829B33DC357D769A4324BDD8AC54C667097FA3BA241858F5A82'
    'tool-v4\ppcr_c6b7d9_rf4_check.py' = 'BB348C38F5B54E154A031AF5E83CDAE8BE379D241921A0056DCB3ED3A3CF6C1B'
    $zip                               = '7A81E95E5D28752C0A22B3EB6511738CE22749C78D58785BCD41678477B1BE50'
}

if (-not $Rehearsal -and (Test-Path (Join-Path $env:USERPROFILE 'ai-agent\PPCR_C6B7D9\rf4\dev'))) {
    Write-Host 'This is the PC where Claude works, not the laptop. Nothing was done here.' -ForegroundColor Yellow
    Write-Host 'Plug the stick into the laptop, and start this file there.'
    if ([Environment]::UserInteractive -and -not [Console]::IsInputRedirected) { [void](Read-Host 'Press Enter to close this window') }
    exit 23
}

$out = Join-Path $stick "RF4_OFFLINE_$stamp"                # on the stick: nothing has to be copied by hand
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
}
function Run-Tool([string]$name, [string[]]$arguments) {
    Say ''
    Say "== $name" 'Cyan'
    Add-Content -LiteralPath $log -Value "   $py $($arguments -join ' ')" -Encoding UTF8
    $script:code = $null
    try {
        & $py @arguments 2>&1 | ForEach-Object { Say "$_" }
        $script:code = $LASTEXITCODE
    } catch { Say "It could not be started: $($_.Exception.Message)" 'Red' }
}
function Saved-Networks {
    $lines = & netsh.exe wlan show profiles 2>&1
    if ($LASTEXITCODE -ne 0) { return $null }
    return @($lines | Where-Object { "$_" -match '^\s+(All|Current) User Profile\s*:' }).Count
}

$stopped = $null
try {
    Say 'PPCR RF4, stage 2: the laptop goes offline' 'Green'
    Say 'It must stay offline from here until RF4 is over, probably for days or weeks.' 'Yellow'
    Say 'This takes about 5 minutes. Leave the stick in, and the laptop plugged in.'
    Say "Started $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); PowerShell $($PSVersionTable.PSVersion); helper $((Get-FileHash -LiteralPath $PSCommandPath).Hash)" 'DarkGray'
    if (-not (Test-Path -LiteralPath (Join-Path $Dest 'python\python.exe'))) { throw "The kit of stage 1 is not in $Dest." }
    Set-Location -LiteralPath $Dest
    $py = Join-Path $Dest 'python\python.exe'
    $rel = "results\stage2-$stamp"
    New-Item -ItemType Directory -Path $rel -ErrorAction Stop | Out-Null

    if ((Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired') -or
        (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending')) {
        Say ''
        Say 'Windows on this laptop is waiting to restart after an update.' 'Yellow'
        if (Ask 'Do you want to stop here, restart the laptop, and then start this file again? (If you have just restarted it, answer N.)' $false) {
            throw 'You chose to restart the laptop first. Start this file again afterwards.'
        }
    }

    Say ''
    Say '== The kit is still as it was' 'Cyan'
    $same = $true
    foreach ($f in $pins.Keys) { if ((Get-FileHash -LiteralPath $f -Algorithm SHA256).Hash -ne $pins[$f]) { $same = $false; Say "  changed: $f" 'Red' } }
    Note-Step 'Three files of the kit, by their hashes' $same
    Run-Tool 'Every other file of the kit, checked against its list' @('-I', 'tool-v4\ppcr_c6b7d9_rf4_check.py', '--manifest', 'KIT1_MANIFEST.json', '--root', '.', '--ignore', 'python', 'results')
    Note-Step 'Every other file of the kit' ($code -eq 0)
    $same = $same -and $code -eq 0
    Run-Tool "Python's own files" @('-I', 'tool-v4\ppcr_c6b7d9_rf4_python_record.py', '--zip', $zip, '--dir', 'python', '--out', "$rel\python_record.json")
    Note-Step "Python's own files" ($code -eq 0)
    if (-not $same -or $code -ne 0) { throw 'The kit has changed since stage 1.' }

    Run-Tool "The laptop's setup record, once more while it is online" @('-I', 'tool-v4\ppcr_c6b7d9_rf4_setup.py', 'record', '--needed', 'libs_needed.json', '--root', $Dest, '--out', "$rel\setup_record.json")
    Note-Step "The laptop's setup record" ($code -eq 0)

    # The offline check must be able to see a network: plan R4, section 9, step 1 (TR8). It sends nothing.
    $sees = $false
    for ($i = 1; $i -le 3 -and -not $sees; $i++) {
        Run-Tool 'A test of the offline check: it must say NOT offline now' @('-I', 'tool-v4\ppcr_c6b7d9_rf4_setup.py', 'offline', '--out', "$rel\online_check_$i.json")
        $f = "$rel\online_check_$i.json"
        $sees = $code -eq 1 -and (Test-Path -LiteralPath $f) -and (Get-Content -LiteralPath $f -Raw | ConvertFrom-Json).Status -eq 'NOT_OFFLINE'
        if (-not $sees -and $i -lt 3) { Wait-Enter 'This test needs the laptop online once. Turn Wi-Fi on, and wait until it is connected.' }
    }
    Note-Step 'The offline check sees the network while it is on' $sees
    if (-not $sees) { throw 'The offline check did not see the network, or the laptop was already offline.' }

    Say ''
    Say '== The saved Wi-Fi networks' 'Cyan'
    $n = Saved-Networks
    Say "Saved on this laptop: $(if ($null -eq $n) { 'could not be counted' } else { $n }). Windows joins them again by itself, so RF4's plan asks to forget them."
    if ($n -gt 0) {
        Say 'To go online again after RF4 you will need your Wi-Fi name and password. Make sure that you have them.' 'Yellow'
        if (Ask 'Forget all the Wi-Fi networks saved on this laptop now?') {
            if ($noChanges) { Say '(not done: this is a trial run)' }
            else { & netsh.exe wlan delete profile name=* i=* 2>&1 | Out-Null; Start-Sleep -Seconds 2; $n = Saved-Networks; Say "Saved on this laptop now: $n" }
        }
        if ($n -gt 0 -and -not $noChanges) {
            Wait-Enter 'Please forget them by hand: Settings, Network & internet, Wi-Fi, Manage known networks, Forget (for each one).'
        }
    }

    Say ''
    Say '== Now take the laptop offline' 'Cyan'
    Say '  1. Unplug any network cable, and any phone.' 'White'
    Say '  2. Click the small icons at the right end of the taskbar (network, sound, battery).' 'White'
    Say '  3. Click "Airplane mode" so that it lights up.' 'White'
    Say '  4. Make sure that the Wi-Fi and Bluetooth buttons there are both off (not lit).' 'White'
    Say '  A Bluetooth mouse or keyboard stops working then. Use the touchpad, or one with a cable.'
    Wait-Enter 'Do these four things now.'

    $offline = $false
    $tries = $(if ($Rehearsal) { 2 } else { 15 })
    for ($i = 1; $i -le $tries -and -not $offline; $i++) {
        Run-Tool 'Is the laptop offline?' @('-I', $OfflineTool, 'offline', '--out', "$rel\offline_check_$i.json")
        $f = "$rel\offline_check_$i.json"
        $offline = $code -eq 0 -and (Test-Path -LiteralPath $f) -and (Get-Content -LiteralPath $f -Raw | ConvertFrom-Json).Status -eq 'PASS'
        if (-not $offline -and $i -lt $tries) { Wait-Enter 'Something still connects the laptop. The line above names it. Turn it off.' }
    }
    Note-Step 'The laptop is offline' $offline
    $n = Saved-Networks
    Say "Saved Wi-Fi networks: $(if ($null -eq $n) { 'could not be counted' } else { $n })"
    Set-Content -LiteralPath "$rel\saved_networks.txt" -Value "$(if ($null -eq $n) { 'unknown' } else { $n })" -Encoding ASCII
    if (-not $offline) { throw 'The laptop is still connected to something.' }
} catch {
    $stopped = $_.Exception.Message
    Say ''
    Say "Stopped: $stopped" 'Red'
}

if ($rel -and (Test-Path -LiteralPath (Join-Path $Dest $rel))) { Get-ChildItem -LiteralPath (Join-Path $Dest $rel) -File | Copy-Item -Destination $out }
Say ''
Say '== Summary' 'Cyan'
foreach ($d in $done) { Say ("  {0,-7} {1}" -f $(if ($d.Ok) { 'ok' } else { 'FAILED' }), $d.Name) $(if ($d.Ok) { 'Green' } else { 'Red' }) }
$bad = @($done | Where-Object { -not $_.Ok }).Count
if ($stopped) { Say "  It stopped before the end: $stopped" 'Yellow' }
else {
    Say '  The laptop is offline.' 'Green'
    Say '  Keep it offline until Claude says RF4 is over: no Wi-Fi, no Bluetooth, no cable, no phone, not even for a moment.' 'Yellow'
    Say '  If it happens by accident, tell Claude before anything else runs on it.'
}
Say "Finished $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'). Either way, eject the stick and bring it back to the PC where Claude works."
Set-Location -LiteralPath $env:SystemDrive\
if (-not $Rehearsal) { [void](Read-Host 'Press Enter to close this window') }
exit $(if ($stopped) { 22 } elseif ($bad) { 21 } else { 0 })
