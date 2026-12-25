Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'systole|game-|blood|clang|lld|python|WerFault' } | ForEach-Object {
    $p = Get-Process -Id $_.ProcessId -ErrorAction SilentlyContinue
    '{0} parent {1} {2} | {3} | cpu {4} | started {5} | {6}' -f $_.ProcessId, $_.ParentProcessId, $_.Name, $_.CommandLine, $p.CPU, $_.CreationDate, (($p.Threads | ForEach-Object { "$($_.ThreadState)/$($_.WaitReason)" }) -join ' ')
}
