#!/bin/sh
# Builds a release of `systole` for this system from the last commit into dist/. It publishes nothing. The workflow `release`
# on GitHub runs it on every system, and collects what comes out in a draft.
# The version is in systole/pkg/cli/new.blood.
set -eu
cd "$(dirname "$0")/.."
die() { printf 'release: %s\n' "$*" >&2; exit 1; }

EXE=""; SHARE="$HOME/.blood/toolchains/v@"
case "$(uname -sm)" in
  "Darwin arm64") NAME=systole-macos-arm64.tar.gz ;;
  "Linux x86_64") NAME=systole-linux-x86_64.tar.gz ;;
  # In the shell that comes with Git.
  MINGW64*x86_64) NAME=systole-windows-x86_64.zip; EXE=.exe; SHARE="$(cygpath "$LOCALAPPDATA")/Programs/Blood" ;;
  *) die "releases are for Macs with Apple silicon, and for Linux and Windows on x86-64, and this is $(uname -sm)" ;;
esac
[ -z "$(git status --porcelain)" ] || die "there are changes that aren't committed"
constant() { sed -n "s/^const $1: str = \"\(.*\)\"\$/\1/p" systole/pkg/cli/new.blood; }
VERSION=$(constant VERSION); BLOOD=$(constant BLOOD); COMMIT=$(git rev-parse HEAD)
[ -n "$VERSION" ] && [ -n "$BLOOD" ] || die "can't read the version in systole/pkg/cli/new.blood"
grep -q "toolchain: \"$BLOOD\"" workspace.blood || die "workspace.blood wants another version of Blood than new.blood"
grep -q "^BLOOD=$BLOOD\$" install.sh || die "install.sh wants another version of Blood than new.blood"
grep -q "^    \$blood = '$BLOOD'" install.ps1 || die "install.ps1 wants another version of Blood than new.blood"

WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
git archive HEAD | tar -x -C "$WORK"
NEW="$WORK/systole/pkg/cli/new.blood"
sed "s/^const COMMIT: str = \"\"\$/const COMMIT: str = \"$COMMIT\"/" "$NEW" > "$NEW.changed" && mv "$NEW.changed" "$NEW"
OUT="$WORK/out/systole"; mkdir -p "$OUT/bin" "$OUT/licenses"
(cd "$WORK/systole" && blood build systole_cli.main -o "$OUT/bin/systole$EXE")
"$OUT/bin/systole$EXE" --version | grep -qF "systole $VERSION ($COMMIT)" || die "the built program doesn't know its version"

# The program has the work of others in it, and their licenses ask to be passed on.
git ls-files | grep -E '(^|/)(LICENSE[^/]*|THIRD-PARTY-NOTICES\.md)$' | while read -r f; do cp "$f" "$OUT/licenses/$(printf %s "$f" | tr / -)"; done
for f in LICENSE THIRD-PARTY-NOTICES.md UNICODE-LICENSE.txt; do cp "$(printf %s "$SHARE" | sed "s/@/$BLOOD/")/$f" "$OUT/licenses/blood-$f"; done

# `systole export --web` builds a page from the code of the engine. These are the packages of pkg/cli/web.blood, and the page.
for d in pkg/systole pkg/printed pkg/box pkg/bbox3d pkg/type pkg/sound pkg/view pkg/web bgpu/bgpu-types bgpu/bnaga web/bgpu web/page; do
  mkdir -p "$OUT/engine/${d%/*}"; cp -R "$WORK/systole/$d" "$OUT/engine/$d"
done
find "$OUT/engine" -name '*_tests.blood' -exec rm {} +

rm -rf dist; mkdir dist
case "$NAME" in
  # The tar of Windows itself also makes ZIP files.
  *.zip) /c/Windows/System32/tar.exe -a -cf "dist/$NAME" -C "$(cygpath -w "$WORK/out")" systole ;;
  *macos*) COPYFILE_DISABLE=1 tar --no-xattrs -czf "dist/$NAME" -C "$WORK/out" systole ;;
  *) tar -czf "dist/$NAME" -C "$WORK/out" systole ;;
esac
(cd dist && if command -v sha256sum >/dev/null; then sha256sum "$NAME"; else shasum -a 256 "$NAME"; fi > SHA256SUMS.txt)
ls -l dist
cat <<END

This is systole $VERSION from $COMMIT. Nothing is published yet.
The commit has to be on GitHub first. Then this publishes it, with the tag that new games ask for:

  gh release create v$VERSION dist/$NAME dist/SHA256SUMS.txt --target $COMMIT --title "Systole $VERSION" --generate-notes
END
