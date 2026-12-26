# Compiles each shader with the compiler of Direct3D and says how long that takes.
fxc=$(ls "/c/Program Files (x86)/Windows Kits/10/bin/"*/x64/fxc.exe | tail -1); echo "$fxc"; ls /c/Windows/System32/dxcompiler.dll
mkdir -p w && cd w && tar xzf ../pack.tgz; export fxc
one() {
  f=$1; b=${f%.hlsl}; stage=${b##*.}; e=${b%.*}; e=${e#*.}; e=${e%-on}; more=""; case $f in od.*) more=-Od;; esac
  s=$(date +%s%N); timeout -k 5 240 "$fxc" -nologo -Ges $more -T ${stage}_5_1 -E $e -Fo "$f.out" "$f" > "$f.log" 2>&1; got=$?
  echo "$(( ($(date +%s%N) - s) / 1000000 )) ms, exit $got: $f $(grep -m1 -i error "$f.log" | cut -c1-200)"
}
export -f one
ls *.hlsl | xargs -P 4 -I{} bash -c 'one {}' | sort -n
