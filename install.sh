#!/bin/sh
# Installs Systole on a Mac or on Linux, and Blood if the version that Systole needs isn't there. Running it again updates
# Systole.
#
#   curl -fsSL https://github.com/gensprite-org/systole/raw/main/install.sh | sh
set -eu

BLOOD=0.0.23
RELEASES=https://github.com/gensprite-org/systole/releases

usage() {
  cat <<'END'
usage: install.sh [--version X.Y.Z] [--no-path] [--archive FILE --checksums FILE]
  --version X.Y.Z    Installs this version instead of the newest
  --no-path          Doesn't add anything to the shell's settings
  --archive FILE     Installs a file that is already here, which --checksums has to list
Systole goes into ~/.systole, or into the folder SYSTOLE_HOME. Blood goes into ~/.blood.
END
}
say() { printf '%s\n' "$*"; }
die() { printf 'systole-install: %s\n' "$*" >&2; exit 1; }
fetch() { curl -fL --proto '=https' --tlsv1.2 --connect-timeout 30 --progress-bar -o "$2" "$1" || die "can't download $1"; }

# All of it is a function that is called in the last line, so that half a download does nothing.
main() {
  version=""; archive=""; checksums=""; path=yes
  while [ $# -gt 0 ]; do
    case "$1" in
      --version|--archive|--checksums) [ $# -ge 2 ] || die "$1 needs a value" ;;
    esac
    case "$1" in
      --version) version=${2#v}; shift 2 ;;
      --archive) archive=$2; shift 2 ;;
      --checksums) checksums=$2; shift 2 ;;
      --no-path) path=no; shift ;;
      -h|--help) usage; exit 0 ;;
      *) usage >&2; die "there is no option $1" ;;
    esac
  done
  case "$version" in *[!0-9.]*) die "a version looks like 0.1.0, not $version" ;; esac
  if [ -n "$archive" ]; then
    [ -n "$checksums" ] || die "--archive needs --checksums"
    [ -z "$version" ] || die "--archive and --version don't go together"
  fi

  case "$(uname -s)" in
    Darwin)
      NAME=systole-macos-arm64.tar.gz
      # A shell that runs under Rosetta calls the machine x86_64.
      [ "$(uname -m)" = arm64 ] || [ "$(sysctl -n hw.optional.arm64 2>/dev/null || true)" = 1 ] || die "Systole needs a Mac with Apple silicon"
      macos=$(sw_vers -productVersion)
      [ "${macos%%.*}" -ge 15 ] || die "Systole needs macOS 15 or newer, and this is $macos"
      # Blood builds games with Apple's clang, and fetches the engine with git.
      xcrun --find clang >/dev/null 2>&1 || die "Apple's command line tools are missing. Run \`xcode-select --install\`, and then this again" ;;
    Linux)
      NAME=systole-linux-x86_64.tar.gz
      [ "$(uname -m)" = x86_64 ] || die "Systole needs an x86-64 processor on Linux, and this is $(uname -m)"
      # Blood builds games with clang and lld, and fetches the engine with git.
      for tool in clang ld.lld git curl; do command -v $tool >/dev/null 2>&1 || die "\`$tool\` is missing. Install clang (16 or newer), lld, git and curl from your distribution's packages, and then run this again"; done
      clang=$(clang -dumpversion); [ "${clang%%.*}" -ge 16 ] || die "Blood needs clang 16 or newer, and this is $clang" ;;
    *) die "this installer is for Macs and Linux. For Windows there is install.ps1" ;;
  esac

  root=${SYSTOLE_HOME:-$HOME/.systole}
  case "$root" in /*) ;; *) die "SYSTOLE_HOME must be a full path, not $root" ;; esac
  work=$(mktemp -d); trap 'rm -rf "$work"' EXIT; trap 'exit 1' HUP INT TERM

  if [ -n "$archive" ]; then
    cp "$archive" "$work/$NAME"; cp "$checksums" "$work/SHA256SUMS.txt"
  else
    from=$RELEASES/latest/download
    [ -z "$version" ] || from=$RELEASES/download/v$version
    say "Downloading Systole"
    fetch "$from/$NAME" "$work/$NAME"; fetch "$from/SHA256SUMS.txt" "$work/SHA256SUMS.txt"
  fi
  want=$(awk -v name="$NAME" '$2 == name { print $1 }' "$work/SHA256SUMS.txt")
  got=$(if command -v sha256sum >/dev/null; then sha256sum "$work/$NAME"; else shasum -a 256 "$work/$NAME"; fi | awk '{ print $1 }')
  [ -n "$want" ] && [ "$got" = "$want" ] || die "the download is damaged: its checksum isn't the one in SHA256SUMS.txt"
  tar -xzf "$work/$NAME" -C "$work" || die "can't unpack the download"
  told=$("$work/systole/bin/systole" --version) || die "the downloaded program doesn't run on this computer"
  case "$told" in *"for Blood $BLOOD") ;; *) die "this installer is for Blood $BLOOD, but it got: $told" ;; esac

  if [ -x "$HOME/.blood/toolchains/v$BLOOD/blood" ] && [ -x "$HOME/.blood/bin/blood" ]; then
    say "Blood $BLOOD is already here"
  else
    say "Installing Blood $BLOOD. This can take a few minutes"
    fetch "https://github.com/anomalyco/blood/raw/v$BLOOD/tools/install/install.sh" "$work/blood.sh"
    # Somebody who already uses another version keeps it. Blood takes the right one for each game by itself.
    if [ -x "$HOME/.blood/bin/blood" ]; then sh "$work/blood.sh" --version "$BLOOD" --no-default; else sh "$work/blood.sh" --version "$BLOOD"; fi >"$work/blood.log" 2>&1 || { cat "$work/blood.log" >&2; die "Blood couldn't be installed"; }
  fi

  # The new program takes the place of the old one in one step, so sessions that are running aren't disturbed.
  mkdir -p "$root/bin"
  cp "$work/systole/bin/systole" "$root/bin/.systole.new" && chmod 755 "$root/bin/.systole.new"
  mv -f "$root/bin/.systole.new" "$root/bin/systole"
  # Releases up to 0.2.0 have no `engine`.
  for d in licenses engine; do rm -rf "${root:?}/$d"; [ ! -d "$work/systole/$d" ] || cp -R "$work/systole/$d" "$root/$d"; done
  say "Installed $told"
  say "  in $root/bin"

  line="export PATH=\"$root/bin:$HOME/.blood/bin:\$PATH\""
  found=yes
  [ "$(command -v systole 2>/dev/null || true)" = "$root/bin/systole" ] && command -v blood >/dev/null 2>&1 || found=no
  if [ $found = no ]; then
    file=""
    case "${SHELL:-}" in */zsh) file=${ZDOTDIR:-$HOME}/.zshrc ;; */bash) if [ "$(uname -s)" = Darwin ]; then file=$HOME/.bash_profile; else file=$HOME/.bashrc; fi ;; esac
    if [ $path = yes ] && [ -n "$file" ]; then
      if ! { [ -f "$file" ] && grep -qxF "$line" "$file"; }; then printf '\n# Systole and Blood\n%s\n' "$line" >> "$file"; say "Added both to the PATH in $file"; fi
      say ""; say "Open a new terminal, or run this in the one you have:"
    else
      say ""; say "Add this to your shell's settings:"
    fi
    say "  $line"
  fi
  say ""; say "Then make a game:"
  say "  systole new my-game"
  say "  systole start my-game --window"
  say "  systole play"
}

main "$@"
