# PPCR RF4: the laptop's first steps (kit 1), one after another, as KIT1_STEPS.txt describes them, with a log.
# Started on the laptop by "START HERE - RF4 laptop.cmd" from the USB stick. It starts no Nethermind, uses no research
# data, deletes nothing, and asks before it changes a power option.
# -Dest and -Rehearsal are for trying it out on the PC where Claude works: no question is asked, no power option changed.
param([string]$Dest = 'C:\PPCR_C6B7D9_RF4', [switch]$Rehearsal)
$ErrorActionPreference = 'Continue'
$stick = Split-Path -Parent $PSScriptRoot
$kit = Join-Path $stick 'PPCR_C6B7D9_RF4'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$zip = 'python-3.15.3-embed-amd64.zip'

if (-not $Rehearsal -and (Test-Path (Join-Path $env:USERPROFILE 'ai-agent\PPCR_C6B7D9\rf4\dev'))) {
    Write-Host 'This is the PC where Claude works, not the laptop. Nothing was done here.' -ForegroundColor Yellow
    Write-Host 'Plug the stick into the laptop, and start this file there.'
    if ([Environment]::UserInteractive -and -not [Console]::IsInputRedirected) { [void](Read-Host 'Press Enter to close this window') }
    exit 23
}

$out = Join-Path $stick "RF4_RESULTS_$stamp"                # on the stick: nothing has to be copied by hand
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
function Run-Step([string]$name, [string]$exe, [string[]]$arguments) {
    Say ''
    Say "== $name" 'Cyan'
    Add-Content -LiteralPath $log -Value "   $exe $($arguments -join ' ')" -Encoding UTF8
    $code = $null
    try {
        & $exe @arguments 2>&1 | ForEach-Object { Say "$_" }
        $code = $LASTEXITCODE
    } catch { Say "It could not be started: $($_.Exception.Message)" 'Red' }
    $ok = $code -eq 0
    [void]$done.Add([pscustomobject]@{ Name = $name; Ok = $ok })
    Say $(if ($ok) { '   done' } else { "   FAILED (exit code $code)" }) $(if ($ok) { 'Green' } else { 'Red' })
    $script:lastOk = $ok
}

$stopped = $null
try {
    Say 'PPCR RF4: the first steps on the laptop' 'Green'
    Say 'This copies the kit to the laptop, checks it, runs its tests and saves the results on this stick.'
    Say 'It starts no Nethermind and uses no research data. It takes about 5 minutes. Leave the stick in.'
    Say "Started $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); PowerShell $($PSVersionTable.PSVersion); helper $((Get-FileHash -LiteralPath $PSCommandPath).Hash)" 'DarkGray'
    if (-not (Test-Path -LiteralPath (Join-Path $kit 'KIT1_MANIFEST.json'))) { throw "The folder PPCR_C6B7D9_RF4 is not on the stick beside this file." }

    if ((Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired') -or
        (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending')) {
        Say ''
        Say 'Windows on this laptop is waiting to restart after an update.' 'Yellow'
        if (Ask 'Do you want to stop here, restart the laptop, and then start this file again? (If you have just restarted it, answer N.)' $false) {
            throw 'You chose to restart the laptop first. Start this file again afterwards.'
        }
    }

    Add-Type -AssemblyName System.Windows.Forms
    for ($i = 0; $i -lt 3 -and [System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus -ne 'Online'; $i++) {
        Wait-Enter 'The laptop is not plugged in. Plug in its charger.'
    }
    Say "Power source: $([System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus)"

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
    Say "Copied to $Dest."

    Say ''
    Say '== Three files, checked by Windows itself' 'Cyan'
    foreach ($f in 'KIT1_MANIFEST.json', 'tool-v4\ppcr_c6b7d9_rf4_check.py', $zip) {
        $h = (Get-FileHash -LiteralPath $f -Algorithm SHA256 -ErrorAction Stop).Hash
        Say "  $f"
        Say "    $(($h -split '(.{8})' | Where-Object { $_ }) -join ' ')" 'White'
    }
    if (-not (Ask "Compare these three with the ones in Claude's message. Are all three the same?")) { throw 'A hash is not the same as in the message.' }

    Expand-Archive -LiteralPath $zip -DestinationPath python -ErrorAction Stop
    New-Item -ItemType Directory -Path results | Out-Null
    $py = Join-Path $Dest 'python\python.exe'
    Run-Step 'Every other file of the kit, checked against its list' $py @('-I', 'tool-v4\ppcr_c6b7d9_rf4_check.py', '--manifest', 'KIT1_MANIFEST.json', '--root', '.', '--ignore', 'python', 'results')
    if (-not $script:lastOk) { throw 'The kit is not as it should be.' }

    foreach ($q in @('SUB_SLEEP', 'STANDBYIDLE'), @('SUB_SLEEP', 'HIBERNATEIDLE'), @('SUB_BUTTONS', 'LIDACTION')) {
        Add-Content -LiteralPath $log -Value "power option $($q[1]) before:" -Encoding UTF8
        & powercfg.exe /qh SCHEME_CURRENT $q[0] $q[1] 2>&1 | Select-String 'Current .. Power' | ForEach-Object { Add-Content -LiteralPath $log -Value "  $("$_".Trim())" -Encoding UTF8 }
    }
    Say ''
    if ((Ask 'Set this laptop never to sleep while plugged in, and to do nothing when its lid is closed while plugged in?') -and -not $Rehearsal) {
        Run-Step 'Never sleep while plugged in' 'powercfg.exe' @('/change', 'standby-timeout-ac', '0')
        Run-Step 'Never hibernate while plugged in' 'powercfg.exe' @('/change', 'hibernate-timeout-ac', '0')
        Run-Step 'Do nothing when the lid is closed while plugged in' 'powercfg.exe' @('/setacvalueindex', 'SCHEME_CURRENT', 'SUB_BUTTONS', 'LIDACTION', '0')
        Run-Step 'Use these settings now' 'powercfg.exe' @('/setactive', 'SCHEME_CURRENT')
    }

    Run-Step "Python's own files recorded" $py @('-I', 'tool-v4\ppcr_c6b7d9_rf4_python_record.py', '--zip', $zip, '--dir', 'python', '--out', 'results\python_record.json')
    Say ''
    Say 'Now the four tests. One of them shows nothing for a minute or more, and small windows may flash.' 'Yellow'
    foreach ($t in 'parts', 'kit', 'runner', 'evaluate') {
        Run-Step "Test: $t" $py @('-I', "tool-v4\ppcr_c6b7d9_rf4_${t}_test.py", '--out', "results\${t}_test.json")
    }
    Run-Step "The laptop's setup record" $py @('-I', 'tool-v4\ppcr_c6b7d9_rf4_setup.py', 'record', '--needed', 'libs_needed.json', '--root', $Dest, '--out', 'results\setup_record.json')
} catch {
    $stopped = $_.Exception.Message
    Say ''
    Say "Stopped: $stopped" 'Red'
}

$results = Join-Path $Dest 'results'
if (Test-Path -LiteralPath $results) { Get-ChildItem -LiteralPath $results -File | Copy-Item -Destination $out }
Say ''
Say '== Summary' 'Cyan'
foreach ($d in $done) { Say ("  {0,-7} {1}" -f $(if ($d.Ok) { 'ok' } else { 'FAILED' }), $d.Name) $(if ($d.Ok) { 'Green' } else { 'Red' }) }
$bad = @($done | Where-Object { -not $_.Ok }).Count
if ($stopped) { Say "  It stopped before the end: $stopped" 'Yellow' } elseif ($bad) { Say "  $bad of these steps failed." 'Yellow' } else { Say '  Every step ran. Claude reads the details from the stick.' 'Green' }
Say "Finished $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'). Either way, eject the stick and bring it back to the PC where Claude works."
Say 'Leave the laptop on, plugged in and online.'
Set-Location -LiteralPath $env:SystemDrive\
if (-not $Rehearsal) { [void](Read-Host 'Press Enter to close this window') }
exit $(if ($stopped) { 22 } elseif ($bad) { 21 } else { 0 })
