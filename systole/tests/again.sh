#!/bin/bash
# Repeats a test on Windows until it hangs, and says what is left then. Only for looking into this.
cd "$(dirname "$0")/.."; export PYTHONUTF8=1; end=$(($(date +%s) + 780)); i=0
left() { powershell.exe -NoProfile -Command 'Get-CimInstance Win32_Process | Where-Object { $_.Name -match "systole|game-|blood|clang|lld|python" } | ForEach-Object { $p = Get-Process -Id $_.ProcessId -ErrorAction SilentlyContinue; "{0} parent {1} {2} | {3} | cpu {4} | {5}" -f $_.ProcessId, $_.ParentProcessId, $_.Name, $_.CommandLine, $p.CPU, (($p.Threads | ForEach-Object { "$($_.ThreadState)/$($_.WaitReason)" }) -join " ") }'; }
while [ $(date +%s) -lt $end ]; do
  i=$((i+1))
  if [ $i = 8 ]; then echo "from now on with a busy processor"; for k in 1 2 3; do (while [ $(date +%s) -lt $end ]; do :; done) & done; fi
  t=$(date +%s); PLAYING_PATIENCE=100 python -u tests/playing.py > out.txt 2>&1; code=$?
  echo "$i: exit $code, $(($(date +%s) - t)) s, $(tail -1 out.txt | cut -c1-200)"
  if [ $code != 0 ]; then cat out.txt | cut -c1-500; echo "--- left:"; left; taskkill //F //IM systole.exe; taskkill //F //IM game-trouble.exe; bad=$((bad+1)); [ "$bad" -ge 3 ] && break; fi
done
exit 0
