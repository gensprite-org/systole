#!/bin/sh
# Many commands at once, callers that give up, and killed sessions. Needs bin/systole, which tests/commands.sh builds.
cd "$(dirname "$0")/.." || exit 1
S="$PWD/bin/systole"; T=$(mktemp -d); export TMPDIR="$T"; unset XDG_RUNTIME_DIR; bad=0
trap '"$S" stop --session busy >/dev/null 2>&1; rm -rf "$T"' EXIT
same() { if [ "$2" != "$3" ]; then bad=$((bad+1)); echo "WRONG: $1: wanted $2, got $3"; fi; }
tick() { "$S" status --session busy | sed 's/.*"tick":\([0-9]*\).*/\1/'; }

"$S" start games/coins --session busy >/dev/null || exit 1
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
same "one built program is left" 1 "$(ls games/coins/.systole | grep -c '^game-busy')"

# Two starts at once: exactly one may win.
"$S" stop --session busy >/dev/null
"$S" start games/coins --session busy > "$T/a" & a=$!; "$S" start games/coins --session busy > "$T/b" & b=$!; wait $a $b
same "one of two starts wins" 1 "$(cat "$T/a" "$T/b" | grep -c '"ok":true')"

# The session itself is killed: its game must end, and a new one can start under the same name.
host=$(pgrep -f -- "--host busy $PWD/games/coins" | head -1); game=$(pgrep -P "$host")
kill -9 "$host"; sleep 0.5
"$S" step --session busy >/dev/null; same "a killed session is reported as gone" 3 $?
kill -0 "$game" 2>/dev/null; same "its game ended too" 1 $?
"$S" start games/coins --session busy >/dev/null; same "the name can be used again" 0 $?
"$S" stop --session busy >/dev/null; same "and stopped" 0 $?
same "no sockets are left" 0 "$(ls "$T"/systole-*/ | grep -c '\.sock$')"
echo "busy: $bad wrong"
[ $bad = 0 ]
