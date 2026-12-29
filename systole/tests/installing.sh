#!/bin/sh
# Makes a release of a copy of this repository, installs it into an empty home folder, and makes a game with it.
# Needs Blood in ~/.blood, but no network: the game gets the engine from the copy. Run from anywhere: tests/installing.sh
cd "$(dirname "$0")/../.." || exit 1
T=$(cd "$(mktemp -d)" && pwd -P); n=0; bad=0; REAL=$HOME; H="$T/home"
# Nothing here may reach the real home folder. Sockets need a short path.
S=$(mktemp -d /tmp/systole-inst.XXXXXX); trap '"$H/.systole/bin/systole" stop >/dev/null 2>&1; rm -rf "$T" "$S"' EXIT
export TMPDIR="$S"; unset XDG_RUNTIME_DIR SYSTOLE_HOME ZDOTDIR SYSTOLE_BLOOD
# want EXIT TEXT COMMAND...: the command must exit with EXIT and print TEXT.
want() {
  code=$1; text=$2; shift 2; n=$((n+1)); out=$("$@" 2>&1); got=$?
  case "$out" in *"$text"*) found=yes;; *) found=no;; esac
  if [ $got != "$code" ] || [ $found = no ]; then bad=$((bad+1)); echo "WRONG: $*"; echo "  wanted exit $code and: $text"; echo "  got exit $got: $out" | cut -c1-900; fi
}
is() { n=$((n+1)); if [ "$2" != "$3" ]; then bad=$((bad+1)); echo "WRONG: $1: wanted $2, got $3"; fi; }
# Blood is the real one, but its two upper folders can't be links: Blood refuses that.
new_home() { rm -rf "$H"; mkdir -p "$H/.blood/toolchains"; ln -s "$REAL/.blood/bin" "$REAL/.blood/default" "$H/.blood/"; ln -s "$REAL"/.blood/toolchains/v* "$H/.blood/toolchains/"; }
# As in a new terminal of somebody who has nothing yet.
# New terminals are zsh on a Mac, and bash on most of Linux.
if [ "$(uname -s)" = Darwin ]; then SH=zsh; RC=.zshrc; NAME=systole-macos-arm64.tar.gz; else SH=bash; RC=.bashrc; NAME=systole-linux-x86_64.tar.gz; fi
clean() { env -i HOME="$H" TMPDIR="$S" SHELL=/bin/$SH PATH=/usr/bin:/bin:/usr/sbin:/sbin SYSTOLE_ENGINE="file://$T/repo" BLOOD_PKG_ALLOW_LOCAL=1 "$@"; }
# As in a new terminal after the installer has run.
in_shell() { dir=$1; shift; clean $SH -ic "cd '$dir' && $*"; }

mkdir "$T/repo"
git ls-files -co --exclude-standard | tar -cf - -T - | tar -xf - -C "$T/repo"
R="git -C $T/repo -c user.name=test -c user.email=test@example.com"
git -C "$T/repo" init -q; git -C "$T/repo" add -A; $R commit -qm all
VERSION=$(sed -n 's/^const VERSION: str = "\(.*\)"$/\1/p' systole/pkg/cli/new.blood); $R tag "v$VERSION"; COMMIT=$(git -C "$T/repo" rev-parse HEAD)
new_home
echo change >> "$T/repo/README.md"; want 1 "aren't committed" clean "$T/repo/tools/release.sh"; git -C "$T/repo" checkout -q README.md
want 0 "gh release create v$VERSION" env PATH="$REAL/.blood/bin:/usr/bin:/bin:/usr/sbin:/sbin" "$T/repo/tools/release.sh"
A="$T/repo/dist/$NAME"; C="$T/repo/dist/SHA256SUMS.txt"
[ -f "$A" ] || exit 1
is "licenses in the release" "$(git ls-files | grep -cE '(^|/)(LICENSE[^/]*|THIRD-PARTY-NOTICES\.md)$')" "$(tar -tzf "$A" | grep '/licenses/.' | grep -vc '/blood-')"

# Mistakes leave nothing behind.
echo "$(printf '0%.0s' $(seq 64))  $NAME" > "$T/wrong.txt"
want 1 'the download is damaged' clean ./install.sh --archive "$A" --checksums "$T/wrong.txt"
want 1 'there is no option' clean ./install.sh --nonsense
want 1 'needs --checksums' clean ./install.sh --archive "$A"
want 1 'a version looks like' clean ./install.sh --version '1;ls'
is "nothing was installed" no "$([ -e "$H/.systole" ] && echo yes || echo no)"
is "the settings were left alone" no "$([ -e "$H/$RC" ] && echo yes || echo no)"

want 0 "Installed systole $VERSION ($COMMIT)" clean ./install.sh --archive "$A" --checksums "$C"
want 0 'is already here' clean ./install.sh --archive "$A" --checksums "$C"
is "lines in $RC after two times" 1 "$(grep -c '\.systole/bin' "$H/$RC")"
want 0 "systole $VERSION ($COMMIT)" in_shell "$H" systole --version

# A new game asks for the engine of the release, and runs.
want 2 'can'"'"'t fetch the engine' in_shell "$H" SYSTOLE_ENGINE=file:///nowhere systole new no-engine
want 0 'systole start my-game --window' in_shell "$H" systole new my-game
want 0 "tag: \"v$VERSION\"" cat "$H/my-game/package.blood"
want 0 "$COMMIT" cat "$H/my-game/package.lock"
want 0 "https://raw.githubusercontent.com/gensprite-org/systole/v$VERSION/API.md" cat "$H/my-game/AGENTS.md"
want 2 '"already_there"' in_shell "$H" systole new my-game
want 0 '"entities":4' in_shell "$H/my-game" systole start .
want 0 '' in_shell "$H/my-game" systole input right --ticks 60
want 0 '"tick":60' in_shell "$H/my-game" systole step 60
want 0 '"met":true' in_shell "$H/my-game" "systole expect 'player.transform.pos.x > 4.9'"
want 0 '"width":1280' in_shell "$H/my-game" systole shot moved.png
# Blood doesn't let the engine print from another repository, but it can say why it stops a tick. What the game prints is there too.
G="$H/my-game/src/game.blood"; cp "$G" "$T/game.blood"
sed 's/^    let way: f64 = 0.0$/&; let _ = dbg(w.only("sound"))/' "$T/game.blood" > "$G"
want 0 '"ok":true' in_shell "$H/my-game" systole reload
want 4 'the game stopped during tick 60: `w.only(\"sound\")` found' in_shell "$H/my-game" systole step
sed 's/^    let way: f64 = 0.0$/&; let _ = dbg("just before"); let _ = w.only("sound")/' "$T/game.blood" > "$G"
want 0 '"ok":true' in_shell "$H/my-game" systole reload
want 4 'just before' in_shell "$H/my-game" systole step
cp "$T/game.blood" "$G"; want 0 '"ok":true' in_shell "$H/my-game" systole reload
# An exported game has the licenses of the release with it.
want 0 '"ok":true' in_shell "$H/my-game" systole export
is "licenses in the exported game" "$(ls "$H/.systole/licenses" | wc -l)" "$(find "$H/my-game/dist" -path '*/licenses/*' | wc -l)"
# A page is built from the code of the engine that the release has with it.
want 0 '"system":"web"' in_shell "$H/my-game" systole export --web
is "a program for browsers" 0061736d "$(head -c 4 "$H/my-game/dist/my-game-web/game.wasm" | od -An -tx1 | tr -d ' \n')"
# An update while a session is running doesn't disturb it.
want 0 'Installed systole' clean ./install.sh --archive "$A" --checksums "$C"
want 0 '"tick":61' in_shell "$H/my-game" systole step
want 0 '' in_shell "$H/my-game" systole stop
# A folder with other files in it is fine, and they stay.
mkdir "$H/other"; echo mine > "$H/other/.gitignore"; echo ours > "$H/other/AGENTS.md"
want 0 '"My other"' in_shell "$H/other" "mkdir my-other; cp .gitignore AGENTS.md my-other/; systole new my-other >/dev/null; cat my-other/project.json"
want 0 'mine' cat "$H/other/my-other/.gitignore"
is "an AGENTS.md that was there" ours "$(cat "$H/other/my-other/AGENTS.md")"

new_home
want 0 "Add this to your shell's settings" clean SYSTOLE_HOME="$H/else where" ./install.sh --no-path --archive "$A" --checksums "$C"
is "the settings were left alone with --no-path" no "$([ -e "$H/$RC" ] && echo yes || echo no)"
want 0 "systole $VERSION" "$H/else where/bin/systole" --version
echo "installing: $n checks, $bad wrong"; [ $bad = 0 ]
