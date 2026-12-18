# Takes Read-Profiles out of the helper, without running the helper, and gives it answers netsh can give.
$ast = [System.Management.Automation.Language.Parser]::ParseFile((Join-Path $PSScriptRoot 'rf4_helper_7\update_tools.ps1'), [ref]$null, [ref]$null)
$f = $ast.Find({ param($x) $x -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $x.Name -eq 'Read-Profiles' }, $true)
. ([scriptblock]::Create($f.Extent.Text))
$top = @('', 'Profiles on interface Wi-Fi:', '', 'Group policy profiles (read only)', '---------------------------------', '    <None>', '', 'User profiles', '-------------')
$bad = 0
function Check($name, $got, $want) { $ok = "$got" -eq "$want" -and ($null -eq $got) -eq ($null -eq $want); if (-not $ok) { $script:bad++ }; "$(if ($ok) {'PASS'} else {'FAIL'}) $name (got '$got')" }
Check 'the laptop''s real answer: none saved, exit code 1' (Read-Profiles ($top + '    <None>') 1) 0
Check 'none saved, exit code 0' (Read-Profiles ($top + '    <None>') 0) 0
Check 'two saved' (Read-Profiles ($top + '    All User Profile     : a' + '    Current User Profile : b') 0) 2
Check 'a saved one with exit code 1' (Read-Profiles ($top + '    All User Profile     : a') 1) $null
Check 'cut short after the heading' (Read-Profiles $top 1) $null
Check 'the Wi-Fi service is not running' (Read-Profiles @('The Wireless AutoConfig Service (wlansvc) is not running.') 1) $null
Check 'another language' (Read-Profiles @('Profile auf Schnittstelle WLAN:', 'Benutzerprofile', '    <Kein>') 1) $null
Check 'no answer' (Read-Profiles @() 0) $null
"$bad failed"; exit $bad
