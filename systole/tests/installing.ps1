# Installs a release into an empty folder on Windows and makes a game with it. Needs Blood, and dist\ from tools/release.sh.
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$t = Join-Path ([IO.Path]::GetTempPath()) "systole-installing-$PID"; New-Item -ItemType Directory $t | Out-Null
$env:SYSTOLE_HOME = "$t\else where"; $env:TMPDIR = $t
$env:SYSTOLE_ENGINE = 'file:///' + $repo.Replace('\', '/'); $env:BLOOD_PKG_ALLOW_LOCAL = '1'
$zip = "$repo\dist\systole-windows-x86_64.zip"; $sums = "$repo\dist\SHA256SUMS.txt"
$script:wrong = 0; $script:checks = 0
function Check($what, $good, $got) { $script:checks++; if (-not $good) { $script:wrong++; Write-Host "WRONG: $what, got: $got" } }
# As `powershell -File`, the older one that every Windows has.
function Install { $ErrorActionPreference = 'Continue'; (& powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$repo\install.ps1" @args 2>&1 | Out-String) }
$systole = "$env:SYSTOLE_HOME\bin\systole.exe"
$path = [Environment]::GetEnvironmentVariable('Path', 'User')
try {
    "$('0' * 64)  systole-windows-x86_64.zip" | Set-Content "$t\wrong.txt"
    $o = Install -NoPath -Archive $zip -Checksums "$t\wrong.txt"; Check 'a damaged download is refused' ($o -match 'the download is damaged') $o
    Check 'nothing was installed' (-not (Test-Path $env:SYSTOLE_HOME))
    $o = Install -NoPath -Archive $zip -Checksums $sums; Check 'it installs' ($o -match 'Installed systole') $o
    Check 'the PATH was left alone' ([Environment]::GetEnvironmentVariable('Path', 'User') -eq $path)
    $o = & $systole --version; Check 'it knows its commit' ($o -like "*$(git -C $repo rev-parse HEAD)*") $o
    $o = & $systole new "$t\my-game" | ConvertFrom-Json; Check 'it makes a game' $o.ok ($o | ConvertTo-Json -Compress)
    $o = & $systole start "$t\my-game" --session new | ConvertFrom-Json; Check 'the game starts' ($o.data.entities -eq 4) ($o | ConvertTo-Json -Compress)
    # An update while a session is running doesn't disturb it.
    $o = Install -NoPath -Archive $zip -Checksums $sums; Check 'it installs again' ($o -match 'Installed systole') $o
    [void](& $systole input right --ticks 60 --session new); [void](& $systole step 60 --session new)
    $o = & $systole expect 'player.transform.pos.x > 4.9' --session new | ConvertFrom-Json; Check 'the game works' $o.data.met ($o | ConvertTo-Json -Compress)
    [void](& $systole stop --session new)
    $o = & $systole export "$t\my-game" | ConvertFrom-Json; Check 'it exports the game' ($o.ok -and (Test-Path $o.data.start) -and (Test-Path "$($o.data.folder)\game.data\licenses\blood-LICENSE")) ($o | ConvertTo-Json -Compress)
    # A page is built from the code of the engine that the release has with it.
    $o = & $systole export "$t\my-game" --web | ConvertFrom-Json; Check 'it exports a page' ($o.ok -and (Test-Path "$($o.data.folder)\game.wasm") -and (Test-Path $o.data.start)) ($o | ConvertTo-Json -Compress)
    # With the PATH, twice, which is put back afterwards.
    [void](Install -Archive $zip -Checksums $sums); [void](Install -Archive $zip -Checksums $sums)
    $n = @([Environment]::GetEnvironmentVariable('Path', 'User') -split ';' -eq "$env:SYSTOLE_HOME\bin").Count; Check 'it is in the PATH once' ($n -eq 1) $n
} finally {
    [Environment]::SetEnvironmentVariable('Path', $path, 'User')
    if (Test-Path $systole) { [void](& $systole stop --session new) }
    Remove-Item -Recurse -Force $t -ErrorAction SilentlyContinue
}
Write-Host "installing: $checks checks, $wrong wrong"
exit [int]($wrong -ne 0)
