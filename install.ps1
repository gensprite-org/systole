#Requires -Version 5.1
# Installs Systole on Windows, and Blood if it isn't there. Running it again updates Systole.
#
#   irm https://github.com/gensprite-org/systole/raw/main/install.ps1 | iex
#
# -Version X.Y.Z installs this version instead of the newest. -Archive FILE -Checksums FILE installs a file that is already here.
# -NoPath leaves the PATH alone. Systole goes into %LOCALAPPDATA%\Programs\Systole, or into the folder SYSTOLE_HOME.
param([string]$Version = '', [string]$Archive = '', [string]$Checksums = '', [switch]$NoPath)

# All of it is a function that is called in the last line, so that half a download does nothing.
function Install-Systole {
    $ErrorActionPreference = 'Stop'
    # Windows PowerShell shows progress so often that downloads become many times slower.
    $ProgressPreference = 'SilentlyContinue'
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $blood = '0.0.23'
    $releases = 'https://github.com/gensprite-org/systole/releases'
    $name = 'systole-windows-x86_64.zip'

    $Version = $Version -replace '^v', ''
    if ($Version -and $Version -notmatch '^[0-9.]+$') { throw "a version looks like 0.1.0, not $Version" }
    if ($Archive -and -not $Checksums) { throw '-Archive needs -Checksums' }
    if ($Archive -and $Version) { throw "-Archive and -Version don't go together" }
    if (-not [Environment]::Is64BitOperatingSystem) { throw 'Systole needs 64-bit Windows' }

    # Blood builds games with these, and fetches the engine with git.
    $missing = @()
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { $missing += 'winget install Git.Git' }
    if (-not (Get-Command clang -ErrorAction SilentlyContinue) -and -not (Test-Path "$env:ProgramFiles\LLVM\bin\clang.exe")) { $missing += 'winget install LLVM.LLVM' }
    $where = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
    $tools = if (Test-Path $where) { & $where -products * -latest -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath }
    if (-not $tools) { $missing += 'winget install Microsoft.VisualStudio.2022.BuildTools --override "--passive --wait --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"' }
    if ($missing) { throw "Blood needs some programs that aren't here. Run this, and then the installer again in a new terminal:`n  $($missing -join "`n  ")" }

    $root = if ($env:SYSTOLE_HOME) { $env:SYSTOLE_HOME } else { "$env:LOCALAPPDATA\Programs\Systole" }
    if (-not [IO.Path]::IsPathRooted($root)) { throw "SYSTOLE_HOME must be a full path, not $root" }
    $work = Join-Path ([IO.Path]::GetTempPath()) "systole-$([Guid]::NewGuid())"
    New-Item -ItemType Directory $work | Out-Null
    try {
        if ($Archive) {
            Copy-Item $Archive "$work\$name"; Copy-Item $Checksums "$work\SHA256SUMS.txt"
        } else {
            $from = if ($Version) { "$releases/download/v$Version" } else { "$releases/latest/download" }
            Write-Host 'Downloading Systole'
            foreach ($file in $name, 'SHA256SUMS.txt') { Invoke-WebRequest -UseBasicParsing "$from/$file" -OutFile "$work\$file" }
        }
        $want = Get-Content "$work\SHA256SUMS.txt" | ForEach-Object { $sum, $of = $_ -split '\s+\*?', 2; if ($of -eq $name) { $sum } }
        $got = (Get-FileHash "$work\$name" -Algorithm SHA256).Hash
        if (-not $want -or $want -ne $got) { throw "the download is damaged: its checksum isn't the one in SHA256SUMS.txt" }
        Expand-Archive "$work\$name" $work
        $told = & "$work\systole\bin\systole.exe" --version
        if ($LASTEXITCODE -ne 0) { throw "the downloaded program doesn't run on this computer" }
        if ($told -notlike "*for Blood $blood") { throw "this installer is for Blood $blood, but it got: $told" }

        $bloodBin = "$env:LOCALAPPDATA\Programs\Blood\bin"
        $has = if (Test-Path "$bloodBin\blood.exe") { & "$bloodBin\blood.exe" --version } else { '' }
        if ("$has" -match "\b$([regex]::Escape($blood))\b") {
            Write-Host "Blood $blood is already here"
        } elseif ($has) {
            throw "Systole needs Blood $blood, and this is $has. On Windows there can only be one: remove $env:LOCALAPPDATA\Programs\Blood if you don't need it, and run this again"
        } else {
            Write-Host "Installing Blood $blood"
            Invoke-WebRequest -UseBasicParsing "https://github.com/anomalyco/blood/raw/v$blood/tools/install/install.ps1" -OutFile "$work\blood.ps1"
            $options = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "$work\blood.ps1", '-Version', $blood)
            if ($NoPath) { $options += '-NoPathUpdate' }
            & powershell.exe @options
            if ($LASTEXITCODE -ne 0) { throw "Blood couldn't be installed" }
        }

        # Windows doesn't replace a program that is running, but it lets it have another name.
        New-Item -ItemType Directory -Force "$root\bin" | Out-Null
        Get-ChildItem "$root\bin\systole.old-*.exe" | Remove-Item -ErrorAction SilentlyContinue
        if (Test-Path "$root\bin\systole.exe") { Rename-Item "$root\bin\systole.exe" "systole.old-$([Guid]::NewGuid()).exe" }
        Copy-Item "$work\systole\bin\systole.exe" "$root\bin\systole.exe"
        # Releases up to 0.2.0 have no `engine`.
        foreach ($folder in 'licenses', 'engine') {
            if (Test-Path "$root\$folder") { Remove-Item -Recurse "$root\$folder" }
            if (Test-Path "$work\systole\$folder") { Copy-Item -Recurse "$work\systole\$folder" "$root\$folder" }
        }
        Write-Host "Installed $told"
        Write-Host "  in $root\bin"

        if (-not $NoPath) {
            # As it is written, with names such as %USERPROFILE% in it.
            $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
            $path = [string]$key.GetValue('Path', '', 'DoNotExpandEnvironmentNames')
            if (($path -split ';') -notcontains "$root\bin") {
                $key.SetValue('Path', (@($path.TrimEnd(';'), "$root\bin") -ne '' -join ';'), 'ExpandString')
                # Setting any variable this way tells other programs that the PATH is new.
                [Environment]::SetEnvironmentVariable('SYSTOLE_INSTALLER', $null, 'User')
                Write-Host 'Added it to your PATH'
            }
            $key.Close()
        }
        Write-Host "`nThen, in a new terminal, make a game:`n  systole new my-game`n  systole start my-game --window`n  systole play"
    } finally {
        Remove-Item -Recurse -Force $work
    }
}

Install-Systole
