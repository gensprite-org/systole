#!/bin/sh
# Builds a release of `systole` from the last commit into dist/. It publishes nothing: it ends with the command that does.
# The version is in systole/pkg/cli/new.blood.
set -eu
cd "$(dirname "$0")/.."
die() { printf 'release: %s\n' "$*" >&2; exit 1; }

[ "$(uname -sm)" = "Darwin arm64" ] || die "this needs a Mac with Apple silicon"
[ -z "$(git status --porcelain)" ] || die "there are changes that aren't committed"
constant() { sed -n "s/^const $1: str = \"\(.*\)\"\$/\1/p" systole/pkg/cli/new.blood; }
VERSION=$(constant VERSION); BLOOD=$(constant BLOOD); COMMIT=$(git rev-parse HEAD)
[ -n "$VERSION" ] && [ -n "$BLOOD" ] || die "can't read the version in systole/pkg/cli/new.blood"
grep -q "toolchain: \"$BLOOD\"" workspace.blood || die "workspace.blood wants another version of Blood than new.blood"
grep -q "^BLOOD=$BLOOD\$" install.sh || die "install.sh wants another version of Blood than new.blood"

WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
git archive HEAD | tar -x -C "$WORK"
sed -i '' "s/^const COMMIT: str = \"\"\$/const COMMIT: str = \"$COMMIT\"/" "$WORK/systole/pkg/cli/new.blood"
OUT="$WORK/out/systole"; mkdir -p "$OUT/bin" "$OUT/licenses"
(cd "$WORK/systole" && blood build systole_cli.main -o "$OUT/bin/systole")
"$OUT/bin/systole" --version | grep -qF "systole $VERSION ($COMMIT)" || die "the built program doesn't know its version"

# The program has the work of others in it, and their licenses ask to be passed on.
git ls-files | grep -E '(^|/)(LICENSE[^/]*|THIRD-PARTY-NOTICES\.md)$' | while read -r f; do cp "$f" "$OUT/licenses/$(printf %s "$f" | tr / -)"; done
for f in LICENSE THIRD-PARTY-NOTICES.md UNICODE-LICENSE.txt; do cp "$HOME/.blood/toolchains/v$BLOOD/$f" "$OUT/licenses/blood-$f"; done

rm -rf dist; mkdir dist
COPYFILE_DISABLE=1 tar --no-xattrs -czf dist/systole-macos-arm64.tar.gz -C "$WORK/out" systole
(cd dist && shasum -a 256 systole-macos-arm64.tar.gz > SHA256SUMS.txt)
ls -l dist
cat <<END

This is systole $VERSION from $COMMIT. Nothing is published yet.
The commit has to be on GitHub first. Then this publishes it, with the tag that new games ask for:

  gh release create v$VERSION dist/systole-macos-arm64.tar.gz dist/SHA256SUMS.txt --target $COMMIT --title "Systole $VERSION" --generate-notes
END
