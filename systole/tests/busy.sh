#!/bin/sh
# Many commands at once, callers that give up, killed sessions, and two sessions with one name. Needs bin/systole, which
# tests/commands.sh builds.
cd "$(dirname "$0")/.." || exit 1
S="${SYSTOLE_UNDER_TEST:-$PWD/bin/systole}"; T=$(mktemp -d); export TMPDIR="$T"; unset XDG_RUNTIME_DIR; bad=0
trap '"$S" stop --session busy >/dev/null 2>&1; there stop --session busy >/dev/null 2>&1; rm -rf "$T"' EXIT
same() { if [ "$2" != "$3" ]; then bad=$((bad+1)); echo "WRONG: $1: wanted $2, got $3"; fi; }
case "$(uname -s)" in
  MINGW*)
    processes() { powershell.exe -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $1 } | ForEach-Object ProcessId" | tr -d '\r' | head -1; }
    host_of() { processes "\$_.Name -eq 'systole.exe' -and \$_.CommandLine -like '*--host $1 *'"; }
    child_of() { processes "\$_.ParentProcessId -eq $1 -and \$_.Name -like 'game-*'"; }
    end() { taskkill //F //PID "$1" >/dev/null; }
    runs() { tasklist //NH //FI "PID eq $1" | grep -qw "$1"; } ;;
  *)
    host_of() { pgrep -f -- "--host $1 $PWD/demos/coins" | head -1; }
    child_of() { pgrep -P "$1"; }
    end() { kill -9 "$1"; }
    runs() { kill -0 "$1" 2>/dev/null; } ;;
esac
# A command for sessions in a folder of their own, which know nothing of the others.
there() { TMPDIR="$T/there" "$S" "$@"; }
programs() { ls demos/coins/.systole | grep -c '^game-busy'; }
# Ends the session itself, and waits for its game to end. Some systems take a moment to forget a program that has ended.
# In a browser the game is no process of its own.
kill_session() {
  host=$(host_of busy); game=$(child_of "$host"); [ -z "$SYSTOLE_IN_TAB" ] || game=none
  same "its programs are found" yes "$([ -n "$host" ] && [ -n "$game" ] && echo yes)"
  end "$host"; sleep 0.5
  if [ "$game" != none ]; then
    for i in $(seq 50); do runs "$game" || break; sleep 0.1; done
    runs "$game"; same "its game ended too" 1 $?
  fi
}
tick() { "$S" status --session busy | sed 's/.*"tick":\([0-9]*\).*/\1/'; }

"$S" start demos/coins --session busy >/dev/null || exit 1
pids=""; for i in $(seq 40); do "$S" step --session busy > "$T/out$i" & pids="$pids $!"; done; wait $pids
same "40 commands at once all succeed" 40 "$(cat "$T"/out* | grep -c '"ok":true')"
same "each of them ran one tick" 40 "$(tick)"

# The caller is killed in the middle of a long request. The session must survive and finish the request.
"$S" step 200000 --session busy >/dev/null 2>&1 & p=$!; sleep 0.1; kill -9 $p 2>/dev/null; wait $p 2>/dev/null
same "the session survives a caller that gives up" 200040 "$(tick)"

# Commands keep working during reloads, and two reloads at once don't get in each other's way.
"$S" reload --session busy > "$T/r1" & a=$!; "$S" reload --session busy > "$T/r2" & b=$!
pids=""; for i in $(seq 40); do "$S" step --session busy > "$T/out$i" & pids="$pids $!"; sleep 0.02; done; wait $a $b $pids
same "two reloads at once both succeed" 2 "$(cat "$T/r1" "$T/r2" | grep -c '"ok":true')"
same "all 40 commands around them succeed" 40 "$(cat "$T"/out* | grep -c '"ok":true')"
same "and none of them is lost" 200080 "$(tick)"
same "one built program is left" 1 "$(programs)"

# Two starts at once: exactly one may win.
"$S" stop --session busy >/dev/null
"$S" start demos/coins --session busy > "$T/a" & a=$!; "$S" start demos/coins --session busy > "$T/b" & b=$!; wait $a $b
same "one of two starts wins" 1 "$(cat "$T/a" "$T/b" | grep -c '"ok":true')"
[ $bad = 0 ] || cat "$T/a" "$T/b" | cut -c1-600

# Another session with the same name, of the same game but in another folder, has a program of its own.
mkdir "$T/there"; there start demos/coins --session busy >/dev/null; same "the name is free in another folder" 0 $?
same "each of the two has a program" 2 "$(programs)"
there stop --session busy >/dev/null; same "the other one is stopped" 0 $?
same "only its own program is gone" 1 "$(programs)"
"$S" record "$T/run.json" --session busy >/dev/null; "$S" replay "$T/run.json" --session busy > "$T/a"; same "this one still finds its program" 0 $?
[ $bad = 0 ] || cut -c1-600 "$T/a"

# The session itself is killed: its game must end, and a new one can start under the same name.
kill_session
"$S" step --session busy >/dev/null; same "a killed session is reported as gone" 3 $?
"$S" start demos/coins --session busy >/dev/null; same "the name can be used again" 0 $?
same "nothing is left of the killed one" 1 "$(programs)"
"$S" stop --session busy >/dev/null; same "and stopped" 0 $?
same "no programs are left" 0 "$(programs)"
# If its folder is gone too, a session in another folder cleans up.
there start demos/coins --session busy >/dev/null; kill_session; same "a killed session leaves its program" 1 "$(programs)"
rm -rf "$T/there"; "$S" start demos/coins --session busy >/dev/null; same "the next session removes it" 1 "$(programs)"
"$S" stop --session busy >/dev/null; same "no programs are left then either" 0 "$(programs)"
same "no sockets are left" 0 "$(ls "$T"/systole-*/ | grep -c '\.sock$')"
echo "busy: $bad wrong"
[ $bad = 0 ]
