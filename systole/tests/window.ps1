# Opens a window on Windows, presses keys in it, and looks whether F11 fills the screen and goes back. The keys go to the window
# itself, so it doesn't matter which one is in front. Needs bin\systole.exe and `blood` on the PATH.
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class Win {
    [StructLayout(LayoutKind.Sequential)] public struct Rect { public int L, T, R, B; }
    [DllImport("user32.dll", CharSet = CharSet.Ansi)] public static extern IntPtr FindWindowA(string cls, string title);
    [DllImport("user32.dll")] public static extern bool PostMessageA(IntPtr w, uint m, IntPtr a, IntPtr b);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr w, out Rect r);
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int which);
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
}
'@
[void][Win]::SetProcessDPIAware()
$script:wrong = 0; $script:checks = 0
function Check($what, $good, $got) { $script:checks++; if (-not $good) { $script:wrong++; Write-Host "WRONG: $what, got: $got" } }
function Systole { & .\bin\systole.exe @args --session window | ConvertFrom-Json }
function Press([int[]]$codes) { foreach ($c in $codes) { [void][Win]::PostMessageA($w, 0x100, $c, 0); Start-Sleep -Milliseconds 60; [void][Win]::PostMessageA($w, 0x101, $c, 0); Start-Sleep -Milliseconds 60 } }
function Size { $r = New-Object Win+Rect; [void][Win]::GetWindowRect($w, [ref]$r); "$($r.L),$($r.T) $($r.R - $r.L)x$($r.B - $r.T)" }
try {
    $r = Systole start tests/trouble --window; Check 'the game starts in a window' $r.ok ($r | ConvertTo-Json -Compress)
    Check 'it plays' (Systole play).ok
    Start-Sleep 1
    $w = [Win]::FindWindowA('bgpu_window', [NullString]::Value); Check 'there is a window' ($w -ne [IntPtr]::Zero) $w
    # hi,/.-=
    Press 0x48, 0x49, 0xBC, 0xBF, 0xBE, 0xBD, 0xBB; Start-Sleep -Milliseconds 300
    $words = (Systole get match.run.words).data; Check 'letters and signs arrive' ("$words" -like '*hi,/.-=*') $words
    $screen = "0,0 $([Win]::GetSystemMetrics(0))x$([Win]::GetSystemMetrics(1))"; $before = Size
    Press 0x7A; Start-Sleep 1; $full = Size; Check "F11 fills the screen, $screen" ($full -eq $screen) $full
    Press 0x7A; Start-Sleep 1; $after = Size; Check "F11 goes back to $before" ($after -eq $before) $after
    Press 0x4F, 0x4B; Start-Sleep -Milliseconds 300
    $words = (Systole get match.run.words).data; Check 'keys still work' ("$words" -like '*ok*') $words
    $s = Systole status; Check 'the game goes on' ($s.data.state -eq 'playing' -and $s.data.window) ($s | ConvertTo-Json -Compress)
    [void][Win]::PostMessageA($w, 0x10, 0, 0); Start-Sleep 2
    $s = Systole status; Check 'closing the window pauses the game' ($s.data.state -eq 'paused' -and -not $s.data.window) ($s | ConvertTo-Json -Compress)
} finally { [void](Systole stop) }
Write-Host "window: $checks checks, $wrong wrong"
exit [int]($wrong -ne 0)
