#!/bin/sh
# Plays the coin game and makes every kind of mistake through the real `systole` command.
# Needs `blood` on the PATH. Run from anywhere: tests/commands.sh
# Its parts don't share anything, so they run at the same time. `tests/commands.sh coins` runs one.
cd "$(dirname "$0")/.." || exit 1
S="${SYSTOLE_UNDER_TEST:-$PWD/bin/systole}"; HOME_DIR="$PWD"
if [ -z "$1" ]; then
  mkdir -p bin && blood build systole_cli.main -o bin/systole || exit 1
  pids=""; for part in coins meteors climb particles pictures made blocks solid tiles models copies materials trouble files reload parts menu keys graphite words sounds prefabs players editor busy; do "$0" $part & pids="$pids $!"; done
  wrong=0; for p in $pids; do wait $p || wrong=1; done
  exit $wrong
fi
# Each part keeps its sessions in a folder of its own.
T=$(mktemp -d); export TMPDIR="$T"; unset XDG_RUNTIME_DIR; bad=0; n=0
# Without this, `ln -s` makes copies on Windows.
export MSYS=winsymlinks:nativestrict
trap 'for s in solid tiles coins meteors climb particles trouble models materials looks beams forest grove made blocks menu keys graphite mouse words sounds prefabs places players trio; do "$S" stop --session $s >/dev/null 2>&1; done; rm -rf "$T"' EXIT
# The saved pictures were made on a Mac. Drivers on Linux smooth textures a little differently, so there 1 pixel in 100 may
# differ, instead of 1 in 1000. MOST says how many in 100 may differ on every system: 1 for pictures that were made on Linux, because
# another version of the same driver draws edges differently too, and more for one that is harder than others.
MOST=0
close_enough() {
  most=$MOST; if [ $most = 0 ] && [ "$(uname -s)" = Linux ]; then most=1; fi
  [ $most != 0 ] || return 1
  set -- $(printf %s "$1" | sed -n 's/.*"different":\([0-9]*\),"pixels":\([0-9]*\),"new":"\([^"]*\)".*/\1 \2 \3/p')
  [ $# = 3 ] && [ $(($1 * 100)) -le $(($2 * most)) ] && rm -f "$3"
}
# A command that hangs is stopped after five minutes, so that the test says which one it was. macOS has no `timeout`.
LIMIT=""; if command -v timeout >/dev/null 2>&1; then LIMIT="timeout -k 5 ${SYSTOLE_LIMIT:-300}"; fi
# want EXIT TEXT ARGUMENTS...: the command must exit with EXIT and its reply must contain TEXT.
want() {
  code=$1; text=$2; shift 2; n=$((n+1)); out=$($LIMIT "$S" "$@" 2>&1); got=$?; [ $got != 124 ] || out="it was stopped because it took too long. $out"
  case "$out" in *"$text"*) found=yes;; *) found=no;; esac
  if [ "$text" = '"met":true' ] && [ $got = 1 ] && close_enough "$out"; then return; fi
  if [ $got != "$code" ] || [ $found = no ]; then
    bad=$((bad+1)); echo "WRONG: systole $*"; echo "  wanted exit $code and: $text"; echo "  got exit $got: $out" | cut -c1-600
    # Nothing can work without a game.
    if [ "$1" = start ] && [ "$code" = 0 ]; then exit 1; fi
  fi
}

coins() {
# The coin game: score 3, twice, with the same fingerprint.
want 3 '"no_session"' status --session coins
want 0 '"entities":9' start demos/coins
want 2 '"already_running"' start demos/coins
want 0 '"tick":60' step 60
want 0 '"met":true' expect 'player.walker.on_ground == true'
want 0 '"tick":60' input right --ticks 120
want 0 '"met":true' until 'match.score.points >= 1' --max 120
want 0 '"met":true' expect 'missing coin-1'
want 0 '"commands":5' snapshot one-coin
want 0 '"tick":113' until 'match.score.points >= 3' --max 200
HASH=$("$S" hash)
want 0 'picked up coin-3' log
want 0 '"messages":[]' log
want 0 '"commands":6' record "$T/run.json"
want 0 '"same":true' replay "$T/run.json"
want 0 '"tick":73' restore one-coin
want 1 '"actual":1' expect 'match.score.points == 3'
# To a tick with a certain number. It ends in the same world, and is recorded like any other step.
want 0 '"tick":113,"data":{"steps":40,' step --to 113
want 0 "$HASH" hash
want 0 '"tick":113,"data":{"steps":0,' step --to 113
want 2 '"tick":113,"error":{"code":"bad_request","at":"112","message":"tick 112 is over: the game is at tick 113"' step --to 112
want 2 'tick 1000114 is 1000001 ticks away, and one command runs at most 1000000' step --to 1000114
want 0 '"commands":7' record "$T/to.json"
want 0 '"same":true' replay "$T/to.json"
want 0 '"tick":73' restore one-coin
want 0 '"tick":113' until 'match.score.points >= 3' --max 200
want 0 "$HASH" hash
want 0 '"same":true' replay demos/coins/checks/three-coins.json
sed 's/"action":"right","ticks":120/"action":"right","ticks":30/' "$T/run.json" > "$T/changed.json"
want 1 '"command":3' replay "$T/changed.json"
echo hello > "$T/notes.txt"
want 2 '"conflict"' record "$T/notes.txt"
want 2 '"bad_recording"' replay "$T/notes.txt"
want 0 '"id":"coin-4"' spawn coin --pos -1,0.5,0
want 0 '"count":2' list --tag coin
want 0 '"count":1' list --near player 5
want 0 '"count":2' list --where 'transform.pos.x > 5'
want 0 '"count":7,"shown":2' list --limit 2
want 0 '"x":3.5' patch player '{"transform":{"pos":{"x":3.5}}}'
want 0 '3.5' get player.transform.pos.x
want 0 '"points":9' patch match '{"score":{"points":9}}'
want 0 '"draws":"mesh cube"' frame
want 0 '"speed":"a number, required"' schema

# Mistakes in requests.
want 2 'did you mean `systole status`' statsu
want 0 'exists ID' help expect
want 2 'two numbers' point 3
want 2 "isn't a key" type --key entr
want 2 'nothing to type' type
want 2 'make it first' shot "$T/none.png" --compare
want 2 "isn't a PNG" shot tests/commands.sh --compare
want 2 'usage: systole step' step ten
want 2 'usage: systole step' step 1 2
want 2 'must be from 1' step 0
want 2 'usage: systole step' step --to ten
want 2 'not both' step 1 --to 200
want 2 '`--max` is needed' until 'match.score.points > 1'
want 2 'needs a value' until 'match.score.points > 1' --max
want 2 'no option `--maks`' until 'match.score.points > 1' --maks 3
want 2 'did you mean `score`' expect 'match.scor.points > 1'
want 0 '"met":true' expect 'player.health.hp > 1'
want 2 'write `player.health.hp`' expect 'player.game.health.hp > 1'
want 2 'write `player.transform.pos.x`' get player.pos.x
want 2 'there is no `state`' get state.score
want 2 'there is no `state`' expect 'state.score == 3'
want 2 'there is no `state`' patch state '{"score":1}'
want 2 '`pos` is inside `transform`' patch player '{"pos":{"x":3}}'
want 2 'both `transform` and `transform_2d`' patch player '{"transform_2d":{}}'
want 2 '"nowhere"' list --near match 5
want 2 'use `==`' expect 'match.score.points = 3'
want 2 'is a number' expect 'match.score.points == many'
want 2 'needs one ID' expect 'exists'
want 2 'holds several values' expect 'player.transform.pos == 3'
want 1 'there is no entity `playr`; did you mean `player`' expect 'playr.transform.pos.x > 3'
want 0 '"met":true' expect 'sun.mesh == null'
want 2 'did you mean `player`' get playr
want 2 '`sun` has no `mesh`' get sun.mesh
want 2 'did you mean `right`' input rihgt
want 2 'did you mean `coin`' spawn coins
want 2 'three numbers' spawn coin --pos 1,2
want 2 'did you mean `health`' patch player '{"healht":{"hp":1}}'
want 2 '`hp` is required' patch sun '{"health":{}}'
want 2 'whole number' patch match '{"score":{"points":-1}}'
want 2 '"not_json"' patch player '{pos}'
want 2 "ID can't be changed" patch player '{"id":"hero"}'
want 2 "can't have a" patch player '{"parent":"floor"}'
want 2 '"not_found"' delete nobody
want 2 '"not_found"' restore nothing
want 2 '"no_file"' load scenes/other.json
want 2 '"bad_path"' load ../../README.md
want 0 '9' get match.score.points
want 0 '"entities":9' load scenes/main.json
want 0 '"commands":0' status
}

models() {
# Models from files, their clips, lights with shadows, and fog.
want 0 '"entities":12' start tests/models
want 0 '"met":true' shot tests/models/checks/models.png --compare
# Each effect changes the picture by itself, and leaves nothing behind.
want 0 '' patch air '{"corners":{"strength":1}}'
want 1 '"met":false' shot tests/models/checks/models.png --compare
want 0 '' patch air '{"corners":null,"tones":{"exposure":2}}'
want 1 '"met":false' shot tests/models/checks/models.png --compare
want 0 '' patch air '{"tones":null,"surroundings":{"sky_shadows":true,"inside":0}}'
want 1 '"met":false' shot tests/models/checks/models.png --compare
want 0 '' patch air '{"surroundings":{"sky_shadows":false}}'
want 0 '' patch camera '{"effects":[{"kind":"bloom","from":0.4,"strength":1}]}'
want 0 '"met":true' shot tests/models/checks/bloom.png --compare
want 0 '' patch camera '{"effects":[{"kind":"bloom","from":0.4,"strength":1},{"kind":"bloom","from":0.4,"strength":1}]}'
want 1 '"met":false' shot tests/models/checks/bloom.png --compare
want 0 '' patch camera '{"effects":[{"kind":"bloom","strength":0}]}'
want 0 '"met":true' shot tests/models/checks/models.png --compare
want 0 '' patch camera '{"effects":null}'
want 0 '"met":true' shot tests/models/checks/models.png --compare
want 0 '' patch table '{"model":{"surface":"full"}}'
want 1 '"met":false' shot tests/models/checks/models.png --compare
want 0 '' patch table '{"model":{"surface":"simple"}}'
want 0 '"met":true' shot tests/models/checks/models.png --compare
# All of them together.
want 0 '' patch air '{"corners":{},"tones":{},"surroundings":{"sky_shadows":true,"inside":0.3}}'
for x in post still-post table table-swapped; do want 0 '' patch $x '{"model":{"surface":"full"}}'; done
for x in ground pillar; do want 0 '' patch $x '{"mesh":{"surface":"full"}}'; done
want 0 '"met":true' shot tests/models/checks/effects.png --compare
want 0 '' load scenes/main.json
want 0 '"met":true' shot tests/models/checks/models.png --compare
want 0 '"draws":"model post.glb"' frame
want 0 '"faces_camera"' schema
want 0 '' step 15
want 0 '"clip":"Bend","time":0.4999' get post.animation
want 0 '' input hop
want 0 '"tick":51' step 36
want 0 '"clip":"Hop","time":0.6' get post.animation
want 0 '"met":true' shot tests/models/checks/hop.png --compare
want 0 '' step 25
want 0 'the clip has ended' log
want 0 '"before":"Hop"' get post.animation
want 0 '' step 6
want 0 '"met":true' shot tests/models/checks/mixed.png --compare
want 0 '' snapshot mixed
want 0 '' step 50
want 0 '"tick":82' restore mixed
want 0 '"met":true' shot tests/models/checks/mixed.png --compare
want 0 '' patch post '{"model":{"hide":["high"]}}'
want 0 '' patch still-post '{"model":{"glow":true,"color":"#ff804080"}}'
want 0 '' patch pillar '{"mesh":{"glow":true,"color":"#4080ff80","fogless":true}}'
want 0 '' patch table '{"model":{"hide":["post"]}}'
want 0 '"met":true' shot tests/models/checks/hidden.png --compare
# Other pictures and turned bones, a light only for one tag, and one that leaves a tag out.
want 0 '' restore mixed
want 0 '' patch post '{"tags":["lit"],"model":{"paint":[{"material":"post","picture":"half tiles.png"}],"turns":[{"bone":"high","rot":{"z":-50}}]}}'
want 0 '' patch table '{"tags":["dark"]}'
want 0 '' patch spot '{"light":{"only_on":"lit"}}'
want 0 '' patch sun '{"light":{"not_on":"dark"}}'
want 0 '"met":true' shot tests/models/checks/chosen.png --compare
want 0 '"not_on":"dark"' get sun.light
want 2 'needs a `model`' patch pillar '{"animation":{"clip":"Bend"}}'
want 2 'is not a color' patch air '{"sky":{"top":"bluish"}}'
want 2 'simple' patch table '{"model":{"surface":"fancy"}}'
want 2 'did you mean `bloom`' patch camera '{"effects":[{"kind":"blom"}]}'
want 2 'need a `camera`' patch air '{"effects":[{"kind":"bloom"}]}'
want 2 'film' patch air '{"tones":{"curve":"fancy"}}'
want 2 'look' patch camera '{"camera":{"look":"full"}}'
want 2 'is not a color' patch air '{"fog":{"color":"foggy"}}'
want 0 '' patch post '{"animation":{"clip":"Swim"}}'
want 0 'has no clip' frame
want 2 'the scene has 10 problems' check tests/models/scenes/broken.json
want 2 'it has Bend, Hop' check tests/models/scenes/broken.json
want 2 'did you mean `high`' check tests/models/scenes/broken.json
want 2 'painted.model.paint.0.material' check tests/models/scenes/broken.json
want 2 'painted.model.paint.0.picture' check tests/models/scenes/broken.json
want 2 'painted.model.turns.0.bone' check tests/models/scenes/broken.json
want 2 'it is cut off' check tests/models/scenes/broken.json
want 2 '`post.obj` isn'"'"'t a glTF file' check tests/models/scenes/broken.json
want 0 '"warnings":[]' check tests/models/scenes/main.json
# A lamp behind a wall, the sky, and what surfaces are like.
want 0 '' load scenes/lamp.json
want 0 '"met":true' shot tests/models/checks/lamp.png --compare
# A lamp that throws shadows can shine on one tag alone.
want 0 '' patch back '{"tags":["lit"]}'
want 0 '' patch lamp '{"light":{"only_on":"lit"}}'
want 0 '"met":true' shot tests/models/checks/lamp-chosen.png --compare
want 0 '' patch lamp '{"light":{"only_on":""}}'
want 0 '"met":true' shot tests/models/checks/lamp.png --compare
want 0 '' patch wall '{"transform":{"pos":{"x":-3}}}'
want 0 '"met":true' shot tests/models/checks/lamp-moved.png --compare
want 0 '' shot "$T/lamp.png"
want 0 '' patch sky '{"tones":{"exposure":0.4}}'
want 1 '"met":false' shot "$T/lamp.png" --compare
want 0 '' stop
# The example scene, and the keys that turn its effects off and on.
want 0 '"warnings":[]' start demos/courtyard
want 0 '"met":true' shot demos/courtyard/checks/evening.png --compare
for x in corners sky_shadows lamp_shadows surfaces tones sky bloom; do
  want 0 '' input $x; want 0 '' step 2; want 1 '"met":false' shot demos/courtyard/checks/evening.png --compare
  want 0 '' input $x; want 0 '' step 2; want 0 '"met":true' shot demos/courtyard/checks/evening.png --compare
done
want 0 '' stop
}

# almost FILE: the picture must be the same as this one, but for one pixel in ten thousand.
almost() {
  n=$((n+1)); out=$("$S" shot "$1" --compare 2>&1); set -- "$1" $(printf %s "$out" | sed -n 's/.*"different":\([0-9]*\),"pixels":\([0-9]*\).*/\1 \2/p')
  if [ $# != 3 ] || [ $(($2 * 10000)) -gt "$3" ]; then bad=$((bad+1)); echo "WRONG: the picture should be almost the same as $1"; echo "  got: $out" | cut -c1-300; fi
}

copies() {
# Many copies from one file. The world only has the name of that.
want 0 '"entities":6' start tests/forest
want 0 '"draws":"copies fern.glb","color":"white","copies":103,' frame
want 0 '"draws":"copies spruce-far.glb"' frame
want 0 '{"file":"many.copies.json","color":"white","fogless":false,"shadows":"full","surface":"simple"}' get undergrowth.copies
want 0 '"count":1,' list --has copies
want 0 '"copies"' schema
want 2 'there is no field `hide`' patch undergrowth '{"copies":{"hide":["bark"]}}'
want 2 'is not a color' patch undergrowth '{"copies":{"color":"leafy"}}'
want 2 'the scene has 12 problems' check tests/forest/checks/broken.json
want 2 '`places.1`: a place has 8 numbers, not 7' check tests/forest/checks/broken.json
want 2 '`places.3`: there is no kind 5' check tests/forest/checks/broken.json
want 2 '`places.5`: its size must be more than 0' check tests/forest/checks/broken.json
want 2 '`kinds.1.models.1.until`' check tests/forest/checks/broken.json
want 2 'did you mean `fern.glb`' check tests/forest/checks/broken.json
want 2 'the model `mill.glb` has a skeleton or clips' check tests/forest/checks/broken.json
want 2 '`line 2, column 16`: this isn'"'"'t valid JSON' check tests/forest/checks/broken.json
want 2 'there is no file `assets/gone.copies.json`' check tests/forest/checks/broken.json
want 2 'has a material `leafs`","hint":"did you mean `leaves`?' check tests/forest/checks/broken.json
want 2 '"at":"wrong-name.copies.materials.1.uniforms.strenght"' check tests/forest/checks/broken.json
want 0 '"warnings":[]' check tests/forest/scenes/few.json
# Copies that an entity moves, turns and colors look like entities whose parent does that.
want 0 '' load scenes/as-entities.json
want 0 '' shot "$T/entities.png"
want 0 '' load scenes/as-copies.json
almost "$T/entities.png"
want 0 '' shot "$T/copies.png"
# So do copies in a scene that is used as a prefab.
want 0 '' load scenes/as-prefab.json
want 0 '"file":"same.copies.json"' get grove/plants.copies
want 0 '"different":0' shot "$T/copies.png" --compare
want 0 '' load scenes/as-copies.json
for x in '{"copies":{"color":"white"}}' '{"copies":{"color":"#ffd0b0","shadows":"receive"}}' '{"copies":{"shadows":"full","surface":"simple"}}' '{"copies":{"surface":"full","fogless":false}}' '{"copies":{"fogless":true},"tags":[]}' '{"tags":["plant"],"transform":{"pos":{"x":3}}}' '{"transform":{"pos":{"x":1}},"visible":false}'; do
  want 0 '' patch plants "$x"; want 1 '"met":false' shot "$T/copies.png" --compare
done
want 0 '' patch plants '{"visible":true}'
want 0 '"different":0' shot "$T/copies.png" --compare
# The same in haze with a thin beam in front of them.
hazy() {
  want 0 '' load "$1"
  want 0 '' patch air '{"fog":null,"haze":{"amount":0.98,"color":"#dfe8ff"},"tones":{"curve":"camera"}}'
  want 0 '' patch lamp '{"transform":{"pos":{"x":-4,"y":2.4,"z":-3},"rot":{"y":-90}},"light":{"kind":"spot","angle":4,"strength":1500,"range":18,"falloff":1,"in_haze":1,"only_on":""}}'
}
hazy scenes/as-entities.json
for i in $(seq 24); do want 0 '' patch plant-$i '{"model":{"fogless":false}}'; done
want 0 '' shot "$T/hazy.png"
hazy scenes/as-copies.json
want 0 '' patch plants '{"copies":{"fogless":false}}'
almost "$T/hazy.png"
want 0 '' patch lamp '{"light":{"in_haze":0}}'
want 1 '"met":false' shot "$T/hazy.png" --compare
# Shaders of the game do the same to copies as to entities: plants bend in the wind, and stones with moss have holes, also in their shadows.
want 0 '"warnings":[]' load scenes/windy-entities.json
want 0 '' step 30
want 0 '' shot "$T/windy.png"
want 0 '"warnings":[]' load scenes/windy-copies.json
want 0 '' step 30
almost "$T/windy.png"
want 0 '' shot "$T/windy.png"
want 0 '' step 15
want 1 '"met":false' shot "$T/windy.png" --compare
want 0 '' load scenes/windy-copies.json
want 2 'has no uniform `strong`' patch plants '{"copies":{"material":{"uniforms":{"strong":2}}}}'
want 2 'did you mean `materials/wind.wgsl`' patch plants '{"copies":{"material":{"shader":"materials/wnd.wgsl"}}}'
want 0 '' patch plants '{"copies":{"material":null,"materials":[]}}'
want 0 '"different":0' shot "$T/copies.png" --compare
MOST=1
want 0 '' load scenes/between.json
want 0 '"met":true' shot tests/forest/checks/between.png --compare
want 0 '' shot "$T/between.png"
want 0 '"different":0' shot "$T/between.png" --compare
want 0 '' patch camera '{"transform":{"pos":{"z":-1}}}'
want 1 '"met":false' shot "$T/between.png" --compare
want 0 '' patch camera '{"transform":{"pos":{"z":0}}}'
want 0 '' patch plants '{"copies":{"material":{"shader":"materials/wind.wgsl"},"materials":[{"of":"stone","shader":"materials/moss.wgsl"},{"of":"leaves","shader":"materials/wind.wgsl","uniforms":{"strength":2,"through":0.6}}]}}'
want 0 '' step 30
want 0 '"met":true' shot tests/forest/checks/windy.png --compare
want 0 '' shot "$T/windy.png"
want 0 '"different":0' shot "$T/windy.png" --compare
want 0 '' patch plants '{"copies":{"material":null,"materials":[]}}'
want 0 '' patch camera '{"transform":{"pos":{"z":0}},"effects":[{"kind":"steady"}]}'
want 0 '' patch air '{"tones":{"curve":"camera"}}'
want 0 '' shot "$T/steady.png"
want 0 '"different":0' shot "$T/steady.png" --compare
# A small forest with a lamp and light from the sky. The game knows how many plants are near.
want 0 '' load scenes/few.json
want 0 '"met":true' shot tests/forest/checks/few.png --compare
# From the sides all of them are there, also those that are too far away for the camera. The entity moves them, and they are in the middle then.
want 0 '"pixels_per_meter":' shot "$T/sides.png" --view quad
want 0 '"different":0' shot "$T/sides.png" --view quad --compare
want 0 '"pixels_per_meter":' shot "$T/plants.png" --view top --around undergrowth
want 0 '' patch undergrowth '{"transform":{"pos":{"x":500}}}'
want 1 '"met":false' shot "$T/sides.png" --view quad --compare
want 0 '"pixels_per_meter":' shot "$T/moved.png" --view top --around undergrowth
want 0 '' patch undergrowth '{"transform":{"pos":{"x":0}}}'
want 0 '"different":0' shot "$T/sides.png" --view quad --compare
want 0 '"tick":1' step
want 0 '"kinds":[2,3,16]' get ranger
want 0 '' snapshot here
want 0 '' patch camera '{"transform":{"pos":{"x":9}}}'
want 0 '' step 2
want 1 '"met":false' expect 'ranger.nearby.kinds.2 == 16'
want 0 '' record "$T/run.json"
want 0 '"same":true' replay "$T/run.json"
want 0 '"tick":1' restore here
want 0 '"tick":2' step
want 0 '"kinds":[2,3,16]' get ranger
want 0 '' stop

# Another file with the same name counts after a reload. This changes files, so it is done in a copy.
mkdir -p "$T/w/pkg" "$T/w/tests/forest" && cp -R pkg/systole pkg/box pkg/bbox3d "$T/w/pkg/" && cp -R tests/forest/* "$T/w/tests/forest/" && cd "$T/w" || exit 1
echo 'Workspace { members: ["pkg/*", "tests/*"] }' > workspace.blood; B=tests/forest
sed -i.bak 's/many.json/few.json/' $B/project.json
want 0 '"entities":7' start $B
want 0 '' step
want 0 '"kinds":[2,3,16]' get ranger
want 0 '' shot "$T/before.png"
# Without most of its places: the first five lines are about the kinds.
sed 25q $B/assets/few.copies.json | sed '$s/,$//' > "$T/less.json"; echo ']}' >> "$T/less.json"; cp $B/assets/few.copies.json "$T/all.json"; cp "$T/less.json" $B/assets/few.copies.json
want 0 '"tick":1' reload
want 0 '"tick":2' step
want 1 '"met":false' expect 'ranger.nearby.kinds.2 == 16'
want 1 '"met":false' shot "$T/before.png" --compare
cp "$T/all.json" $B/assets/few.copies.json
want 0 '"tick":2' reload
want 0 '"tick":3' step
want 0 '"kinds":[2,3,16]' get ranger
want 0 '"different":0' shot "$T/before.png" --compare
# Light that bounces also bounces off copies.
want 0 '' patch air '{"tones":{"curve":"camera"},"bounced":{"file":"test.light","size":{"x":12,"y":6,"z":12},"step":2}}'
want 0 '"places":108' bake --rays 32
cp $B/assets/test.light "$T/with.light"
want 0 '"places":108' bake --rays 32
n=$((n+1)); cmp -s $B/assets/test.light "$T/with.light" || { bad=$((bad+1)); echo "WRONG: the same scene should give the same light"; }
want 0 '' patch undergrowth '{"visible":false}'
want 0 '"places":108' bake --rays 32
n=$((n+1)); if cmp -s $B/assets/test.light "$T/with.light"; then bad=$((bad+1)); echo "WRONG: light should bounce off copies"; fi
want 0 '' stop
}

materials() {
# Shaders that a game writes itself. In a copy, because some files get broken here.
mkdir -p "$T/w/pkg" "$T/w/tests/materials" && cp -R pkg/systole pkg/box pkg/bbox3d "$T/w/pkg/" && cp -R tests/materials/* "$T/w/tests/materials/" && cd "$T/w" || exit 1
echo 'Workspace { members: ["pkg/*", "tests/*"] }' > workspace.blood; M=tests/materials; A=$M/assets/materials
want 0 '' start $M
# The game goes to a scene with materials by itself. `tests/browser.cjs` does the same, with as many ticks.
want 0 '' step
want 0 '' input go
want 0 '' step
want 0 '"entities":17' status
want 0 '"met":true' shot $M/checks/start.png --compare
want 0 '' input dye
want 0 '' step
want 0 '"met":true' shot $M/checks/dyed.png --compare
# The same kind of material on particles, smoke in the light, words, a sprite, and what the game draws in code.
want 0 '"entities":11,"warnings":[]' check $M/scenes/all.json
want 0 '' input more
want 0 '' step 71
MOST=1
want 0 '"met":true' shot $M/checks/all.png --compare
MOST=0
want 0 '' patch rings '{"particles":{"material":null}}'
want 1 '"met":false' shot $M/checks/all.png --compare
want 2 'did you mean `materials/ring.wgsl`' patch rings '{"particles":{"material":{"shader":"materials/rings.wgsl"}}}'
want 2 'the material `materials/flame.wgsl` has no uniform `hot`' patch words '{"text":{"material":{"uniforms":{"hot":1}}}}'
want 0 '' patch maker '{"drawn":{"wrong":"file"}}'
want 2 'draw the mesh `mistake`: there was no material `materials/swoy.wgsl`' shot "$T/mistake.png"
want 2 'materials/swoy.wgsl' shot "$T/s.png" --view top
want 0 '' patch maker '{"drawn":{"wrong":"uniform"}}'
want 2 'did you mean `strength`' shot "$T/mistake.png"
want 0 '' stop
want 0 '' start $M
want 0 '"entities":17,"warnings":[]' load scenes/shaders.json
# Vertex, fragment and light functions, bones, holes in shadows, glass, bumps, sprites, and things without light.
want 0 '' step 20
want 0 '"met":true' shot $M/checks/later.png --compare
want 0 '' step 10
want 1 '"met":false' shot $M/checks/later.png --compare
# The same time gives the same picture.
want 0 '' shot "$T/later.png"
want 0 '' snapshot later
want 0 '' step 10
want 0 '' restore later
want 0 '"different":0' shot "$T/later.png" --compare
# With all effects.
want 0 '' patch sun '{"tones":{"curve":"camera"},"haze":{},"sky":{"real":true},"corners":{"strength":1},"surroundings":{"sky_shadows":true}}'
want 0 '' patch camera '{"effects":[{"kind":"steady"},{"kind":"bloom"}]}'
want 0 '' patch lamp '{"light":{"shadows":true,"in_haze":1}}'
# Smaller, because all of this takes a while without a graphics card.
want 0 '' shot "$T/all.png" --window 480x270
want 0 '' patch ghost '{"mesh":{"material":null}}'
want 1 '"met":false' shot "$T/all.png" --compare --window 480x270
# Values from the game's code, and wrong ones.
want 0 '"steps":5' get other-ball.mesh.material
want 0 '' input dye
want 0 '' step
want 0 '"uniforms":{"paint":"gold","steps":2,"shiny":false}' get other-ball.mesh.material
want 0 '' input misdye
want 4 'the material of `other-ball` has no uniform `pant`' step
want 2 'did you mean `steps`' patch ball '{"mesh":{"material":{"uniforms":{"stepz":3}}}}'
want 2 'this must be a whole number, 0 or more, not -3' patch ball '{"mesh":{"material":{"uniforms":{"steps":-3}}}}'
want 2 'did you mean `materials/toon.wgsl`' patch ball '{"mesh":{"material":{"shader":"materials/tooon.wgsl"}}}'
for x in '"code":"no_material","at":"lost.mesh.material.shader"' '"at":"ball.mesh.material.uniforms.step",' '"at":"ball.mesh.material.uniforms.shiny","message":"this must be true or false, not 1"' '"at":"ball.mesh.material.uniforms.paint"' '"code":"no_picture","at":"flag.sprite.material.uniforms.pattern"' 'has no bone or material `pots`' '"at":"post.model.materials.0.uniforms.many","message":"this must be an object like {\"x\": 1, \"y\": 0}, not {\"x\":3,\"z\":3}"' 'has no uniform `color`'; do
  want 2 "$x" check $M/wrong/scene.json
done
# In a scene that others use as a prefab, and for one part of a copy.
echo '{"version":1,"prefabs":{"pair":"scenes/pair.json"},"entities":[{"id":"camera","transform":{},"camera":{}},{"id":"two","prefab":"pair","parts":{"ball":{"mesh":{"material":{"uniforms":{"steps":2}}}}}}]}' > $M/scenes/pairs.json
pair() { echo '{"version":1,"entities":[{"id":"stand","transform":{}},{"id":"ball","parent":"stand","transform":{},"mesh":{"shape":"sphere","material":{"shader":"materials/toon.wgsl","uniforms":{"'$1'":4}}}}]}' > $M/scenes/pair.json; }
pair steps; want 0 '"entities":3,"warnings":[]' check $M/scenes/pairs.json
pair stepz; want 2 'scenes/pair.json: ball.mesh.material.uniforms.stepz' check $M/scenes/pairs.json
pair steps; sed -i.bak 's/"steps":2/"steps":true/' $M/scenes/pairs.json; want 2 '"at":"two/ball.mesh.material.uniforms.steps"' check $M/scenes/pairs.json
rm $M/scenes/pair.json $M/scenes/pairs.json*
# Corners can go anywhere. So something that is out of sight by itself is drawn if its shader brings it into the picture.
echo 'uniform by: f32 = 0.0;
fn vertex() { VERTEX.x += by; }' > $A/far.wgsl
far() { echo '{"version":1,"entities":[{"id":"camera","transform":{"pos":{"y":1,"z":7}},"camera":{}},{"id":"sun","transform":{"rot":{"x":-50,"y":35}},"light":{},"corners":{}},{"id":"ground","mesh":{"shape":"plane","size":{"x":30,"y":1,"z":30}}},
{"id":"box","transform":{"pos":{"x":'$(($1 - 1))',"y":0.5}},"mesh":{"shape":"cube","shadows":"off","material":{"shader":"materials/far.wgsl","uniforms":{"by":-'$1'}}}},
{"id":"post","transform":{"pos":{"x":'$(($1 + 1))'}},"model":{"file":"post.glb","shadows":"off","material":{"shader":"materials/far.wgsl","uniforms":{"by":-'$1'}}}}]}' > $M/scenes/far.json; want 0 '"entities":5,"warnings":[]' load scenes/far.json; }
far 0; want 0 '' shot "$T/far.png"
far 40; almost "$T/far.png"
want 0 '' patch box '{"mesh":{"material":{"uniforms":{"by":0}}}}'
want 1 '"met":false' shot "$T/far.png" --compare
want 0 '' patch box '{"mesh":{"material":{"uniforms":{"by":-40}}}}'
want 0 '' patch post '{"model":{"material":{"uniforms":{"by":0}}}}'
want 1 '"met":false' shot "$T/far.png" --compare
rm $A/far.wgsl $M/scenes/far.json
# A shader is changed while the game runs. One with a mistake changes nothing.
want 0 '' load scenes/shaders.json
want 0 '' step 20
sed -i.bak 's/f32(steps)/float(steps)/' $A/toon.wgsl
want 2 '"at":"assets/materials/toon.wgsl line 10"' reload
want 2 'everything keeps running as before' reload
want 2 '"code":"bad_material"' check $M/scenes/shaders.json
mv $A/toon.wgsl.bak $A/toon.wgsl; sed -i.bak 's/ALBEDO = paint.rgb/ALBEDO = paint.bgr/' $A/toon.wgsl
want 0 '"tick":20' reload
want 1 '"met":false' shot $M/checks/later.png --compare
mv $A/toon.wgsl.bak $A/toon.wgsl
want 0 '' reload
want 0 '"met":true' shot $M/checks/later.png --compare
rm $A/toon.wgsl
want 2 '"code":"no_material"' reload
want 0 '' stop
cd "$HOME_DIR" || exit 1
# The example: trees, grass and a pond in a wind that the game can turn up.
want 0 '"warnings":[]' start demos/grove
want 0 '' step 60
# This picture is full of thin blades and leaves, whose edges every driver draws a little differently: two of them
# on the same computer disagree about 4 pixels in 100, also without any shader of the game. One tick of wind changes 10 in 100.
MOST=5
want 0 '"met":true' shot demos/grove/checks/windy.png --compare
want 0 '' input stormier --ticks 50
want 0 '' step 50
want 0 '"strength":2' get tree-1.model.materials.0.uniforms
want 1 '"met":false' shot demos/grove/checks/windy.png --compare
if close_enough "$out"; then bad=$((bad+1)); echo "WRONG: a stronger wind hardly changes the picture: $out"; fi
MOST=0
want 0 '' stop
}

pictures() {
# What is drawn against pictures that were looked at and saved.
want 0 '"entities":15' start tests/looks
want 0 '"met":true' shot tests/looks/looks.png --compare
want 0 '"width":960,"height":540' shot "$T/a.png"
want 0 '"different":0' shot "$T/a.png" --compare
# In a window of the same shape it is the same, and in others there are bars.
want 0 '"different":0' shot "$T/a.png" --compare --window 960x540
want 0 '"width":1200,"height":540' shot "$T/w.png" --window 1200x540
want 2 'like 1920x1080' shot "$T/w.png" --window 1200
want 2 'from 1 to 8192' shot "$T/w.png" --window 0x540
want 0 '' patch ball '{"mesh":{"color":"lime"}}'
want 1 '"met":false' shot "$T/a.png" --compare
want 0 '"different":0' shot "$T/a.png.new.png" --compare
want 0 '' patch walker '{"sprite":{"frame":2}}'
# The world from its sides. That changes nothing, and is the same every time. The ball is 1.4 meters high.
HASH=$("$S" hash)
want 0 '' patch ball '{"mesh":{"color":"purple"}}'
want 0 '' patch walker '{"sprite":{"frame":0}}'
MOST=1
want 0 '"met":true' shot tests/looks/sides.png --view quad --compare
MOST=0
want 0 '"width":960,"height":540,"pixels_per_meter":' shot "$T/s.png" --view quad
want 0 '"different":0' shot "$T/s.png" --view quad --compare
want 1 '"met":false' shot "$T/s.png" --view quad --around ball --compare
want 0 '"different":0' shot "$T/s.png.new.png" --around ball --compare
want 0 '"width":308,"height":308,"pixels_per_meter":200.0' shot "$T/s.png" --view front --around ball --window 308x308
want 0 '"different":0' shot "$T/s.png" --view=front --around=ball --window 308x308 --compare
want 1 '"met":false' shot "$T/s.png" --view back --around ball --window 308x308 --compare
for side in left right top bottom iso; do want 0 '"pixels_per_meter":' shot "$T/s.png" --view $side; done
want 2 'did you mean `--view top`' shot "$T/s.png" --view tob
want 2 'did you mean `ball`' shot "$T/s.png" --around bal
want 2 'needs the ID of an entity' shot "$T/s.png" --around ""
want 0 '' patch ball '{"mesh":{"color":"lime"}}'
want 0 '' patch walker '{"sprite":{"frame":2}}'
want 0 "$HASH" hash
want 0 '' delete camera
want 2 '"no_camera"' shot "$T/b.png"
want 0 '"pixels_per_meter":' shot "$T/b.png" --view top
want 0 '' stop
want 0 '"entities":9' start demos/coins
want 0 '"met":true' shot demos/coins/checks/start.png --compare
want 0 '' input right --ticks 120
want 0 '"tick":113' step 113
want 0 '"met":true' shot demos/coins/checks/three-coins.png --compare
want 0 '' stop
# The camera curve, and light that bounces. Its pictures are the same every time too.
want 0 '"entities":15' start tests/looks
want 2 'no entity has `bounced` light' bake
want 0 '' patch ball '{"tones":{"curve":"camera","adapts":0.5},"haze":{},"sky":{"real":true},"bounced":{"file":"baked-by-a-test.light","size":{"x":12,"y":8,"z":12},"step":1}}'
want 0 '' patch camera '{"effects":[{"kind":"steady"},{"kind":"grain"},{"kind":"bloom"}]}'
want 0 '' shot "$T/dark.png"
want 0 '"places":1152' bake --rays 64
want 1 '"met":false' shot "$T/dark.png" --compare
want 0 '' shot "$T/c.png"
want 0 '"different":0' shot "$T/c.png" --compare
want 2 "can't hold light" patch ball '{"bounced":{"file":"../../API.md"}}'
want 0 '' stop
rm -f tests/looks/assets/baked-by-a-test.light
# Lamps that show in haze: a beam that a pillar cuts, a bulb, and a lamp that lights only things.
want 0 '"warnings":[]' start tests/beams
want 0 '"entities":7,"warnings":[]' load scenes/pillar.json
want 0 '"met":true' shot tests/beams/checks/pillar.png --compare
want 0 '' shot "$T/beams.png"
want 0 '"different":0' shot "$T/beams.png" --compare
want 0 '' patch plain-lamp '{"light":{"in_haze":1}}'
want 1 '"met":false' shot "$T/beams.png" --compare
want 0 '' patch plain-lamp '{"light":{"in_haze":0}}'
want 0 '"different":0' shot "$T/beams.png" --compare
want 0 '' patch beam '{"light":{"shadows":false}}'
want 1 '"met":false' shot "$T/beams.png" --compare
want 2 'this must be a number' patch beam '{"light":{"in_haze":"much"}}'
# A street with eight of them, with pictures put together, is the same every time too. A key turns their beams off.
want 0 '"entities":' load scenes/main.json
want 0 '' shot "$T/street.png"
want 0 '"different":0' shot "$T/street.png" --compare
want 0 '' input beams
want 0 '' step 2
want 0 '"in_haze":0.0' get flashlight.light
want 1 '"met":false' shot "$T/street.png" --compare
want 0 '' stop
}

made() {
# Meshes that a game makes in code: against a saved picture, after a change, and with mistakes in them.
want 0 '"entities":3' start tests/made
want 0 '"met":true' shot tests/made/made.png --compare
want 0 '' shot "$T/a.png"
want 0 '' patch maker '{"meshes":{"blocks":3}}'
want 1 '"met":false' shot "$T/a.png" --compare
want 0 '' patch maker '{"meshes":{"wrong":"tile"}}'
want 2 'the mesh `mistake`: it asks for tile 16 of a sheet with 4 by 4 tiles' shot "$T/b.png"
want 0 '' patch maker '{"meshes":{"wrong":"corner"}}'
want 2 '"bad_mesh"' shot "$T/b.png"
want 0 '' patch maker '{"meshes":{"blocks":6,"wrong":""}}'
want 0 '"different":0' shot "$T/a.png" --compare
# From above all of them are in the picture, and the mistakes are found there too.
want 0 '"pixels_per_meter":' shot "$T/top.png" --view top
want 0 '' patch maker '{"meshes":{"blocks":3}}'
want 1 '"met":false' shot "$T/top.png" --view top --compare
want 0 '' patch maker '{"meshes":{"wrong":"corner"}}'
want 2 '"bad_mesh"' shot "$T/top.png" --view top
want 0 '' patch maker '{"meshes":{"blocks":6,"wrong":""}}'
want 0 '"different":0' shot "$T/top.png" --view top --compare
# Light bounces off them too, and gets through their holes.
want 0 '' patch maker '{"corners":{},"surroundings":{"sky_shadows":true},"tones":{"curve":"camera"},"bounced":{"file":"baked-by-a-test.light","size":{"x":12,"y":4,"z":12},"step":2}}'
want 0 '' shot "$T/dark.png"
want 0 '"places":72' bake --rays 64
want 1 '"met":false' shot "$T/dark.png" --compare
want 0 '' stop
rm -f tests/made/assets/baked-by-a-test.light
}

blocks() {
# The world of blocks: walk, dig a block out and put another one there. Its land follows from the seed.
want 0 '"warnings":[]' start demos/blocks
want 0 '"tick":10' step 10
want 0 '"met":true' expect 'player.walker.on_ground == true'
want 0 '' shot "$T/a.png"
want 0 '' snapshot before
want 0 '' point 640,360 --click
want 0 '' step
want 0 '' point 0,0 --by 0,300
want 0 '' step
want 0 '{"seed":7}' get land.land
want 0 '' point 0,0 --click
want 0 '' step
want 0 '"block":"air"' get land.land.edits
want 1 '"met":false' shot "$T/a.png" --compare
want 0 '' input two
want 0 '' point 0,0 --right
want 0 '' step 10
want 0 '"block":"bricks"' get land.land.edits
want 0 '"met":true' expect 'player.walker.holds == bricks'
# It takes a step of one block with a jump, and a wall stops it.
want 0 '' input forward --ticks 200
want 0 '' input jump --ticks 200
want 0 '' step 200
want 0 '"met":true' expect 'player.transform.pos.z < 48'
want 0 '' record "$T/walk.json"
want 0 '"same":true' replay "$T/walk.json"
want 0 '' restore before
want 0 '"different":0' shot "$T/a.png" --compare
want 0 '"messages":[]' log
want 0 '' stop
}

meteors() {
# The flat game: aim with the mouse, hit a meteor, which breaks into three, and lose without doing anything.
want 0 '"warnings":[]' start demos/meteors
want 0 '"tick":150' step 150
want 0 '' point 940,519 --press
want 0 '"met":true' until 'match.round.points == 1' --max 60
want 0 '"count":4' list --has meteor
want 0 '' point 940,519 --release
want 0 '"tick":' step 10
want 1 'there is no entity `meteor-1`' expect 'exists meteor-1'
want 0 '"points":2' get match.round
MOST=1
want 0 '"met":true' shot demos/meteors/checks/first-meteor.png --compare
MOST=0
want 0 '"same":true' replay demos/meteors/checks/first-meteor.json
want 0 '"met":true' until 'match.round.lives == 0' --max 5000
want 0 '"id":"again"' frame
want 0 '' act again
want 0 '' step
want 0 '"met":true' expect 'match.round.lives == 3'
want 0 '"messages":[]' log
want 0 '' stop
# The example of its help works in the coin game.
want 0 '"warnings":[]' start demos/coins
want 0 '"transform.pos":{"x":4.0' list --tag coin --where 'transform.pos.x > 3' --fields transform.pos,spin
want 0 '' stop
}

climb() {
# Characters: up the stairs, onto the lift, over to the ferry and to the ball, without a jump. Then what stops them.
go() { want 0 '' input $1 --ticks $2; want 0 '' step $2; }
on() { want 0 '"met":true' expect "player.character.on_floor == true"; want 0 '"met":true' expect "player.character.floor == $1"; }
want 0 '"warnings":[]' start demos/climb
want 0 '"tick":5' step 5
want 0 '"stood":{"at":{"x":0.0,"y":0.002,"z":4.0}' get player.character
go left 48
on ground
want 0 '' input up --ticks 200
want 0 '"met":true' until 'player.character.floor == stair-4' --max 200
want 0 '"met":true' expect 'player.transform.pos.y > 1.8'
MOST=1
want 0 '"met":true' shot demos/climb/checks/stairs.png --compare
MOST=0
want 0 '"met":true' until 'player.transform.pos.z < -12' --max 200
want 0 '' input up --ticks 0
on deck
want 0 '"met":true' until 'lift.transform.pos.y < 1.853' --max 500
go up 18
on lift
want 0 '' snapshot lift
want 0 '"met":true' until 'lift.transform.pos.y > 4.849' --max 500
want 0 '"met":true' expect 'player.transform.pos.y > 5.9'
HASH=$("$S" hash)
want 0 '' restore lift
want 0 '"met":true' until 'lift.transform.pos.y > 4.849' --max 500
want 0 "$HASH" hash
go up 36
go right 46
want 0 '"met":true' until 'ferry.transform.pos.x < 1.302' --max 600
go right 20
on ferry
want 0 '"met":true' until 'ferry.transform.pos.x > 7.999' --max 600
want 0 '"met":true' expect 'player.transform.pos.x > 7'
want 0 '' input right --ticks 60
want 0 '"met":true' until 'missing ball' --max 60
want 0 'reached the ball after' log
want 0 '"falls":0' get course
want 0 '' record "$T/climb.json"
want 0 '"same":true' replay "$T/climb.json"
# The red slope is too steep, and the two crates in front of it are light.
want 0 '' load scenes/main.json
go right 48
want 0 '' input up --ticks 200
want 0 '"met":true' until 'crate-3.transform.pos.z < -2.5' --max 100
for i in 1 2 3; do want 0 '' delete crate-$i; done
want 0 '' step 80
want 0 '"met":true' expect 'player.character.on_wall == true'
want 0 '"met":true' expect 'player.transform.pos.y < 1'
want 2 '"conflict"' patch player '{"body":{}}'
want 2 '"conflict"' patch player '{"parent":"lift"}'
want 2 'needs a `collider`' patch player '{"collider":null}'
want 0 '"slope"' schema
# With a `slope` that is large enough it can go there after all.
want 0 '' patch player '{"character":{"slope":60}}'
want 0 '' input up --ticks 60
want 0 '"met":true' until 'player.character.floor == deck' --max 60
want 0 '' stop
}

particles() {
# Particles of every kind. A rocket is gone, but its smoke isn't, and what bursts goes when its last one has gone out.
MOST=1
want 0 '"warnings":[]' start tests/particles
want 0 '"draws":"particles 0"' frame
want 0 '"tick":150' step 150
want 0 '"met":true' shot tests/particles/flying.png --compare
want 0 '' snapshot flying
want 0 '' input pop
want 0 '' input shoot
want 0 '"tick":164' step 14
want 0 '"met":true' shot tests/particles/burst.png --compare
want 0 '"draws":"particles 40"' frame
want 1 'there is no entity `rocket`' expect 'exists rocket'
want 0 '"met":true' expect 'exists particles-2'
HASH=$("$S" hash)
want 0 '' record "$T/burst.json"
want 0 '"same":true' replay "$T/burst.json"
# Back in time they fly the same way again.
want 0 '"tick":150' restore flying
want 0 '"met":true' shot tests/particles/flying.png --compare
want 0 '' input pop
want 0 '' input shoot
want 0 '' step 14
want 0 "$HASH" hash
want 0 '"met":true' until 'missing pop-1' --max 60
want 0 '"met":true' until 'missing particles-2' --max 120
# An entity can get some while the game runs, and lose them.
want 0 '"rate":30' patch middle '{"particles":{"rate":30}}'
want 0 '"tick"' step 30
want 0 '"count":6' list --has particles
want 0 '' patch middle '{"particles":null}'
want 0 '"count":5' list --has particles
want 2 'did you mean `soft`' patch smoke '{"particles":{"dot":"sof"}}'
want 0 '' stop
}

trouble() {
# A second game, which causes trouble inside its own code.
export SYSTOLE_PATIENCE=2
want 0 '"entities":7' start tests/trouble
want 0 '"session":"second"' start tests/trouble --session second
want 2 '"which_session"' status
t() { code=$1; text=$2; shift 2; want "$code" "$text" "$@" --session trouble; }
# What a game remembers is still there after its session has ended, and only for a session of the same name.
rm -f tests/trouble/.systole/saves/trouble/best.json tests/trouble/.systole/saves/second/best.json
t 0 '' input fetch
t 0 '' step 2
t 0 'null' get match.run.words
t 0 '' patch match '{"run":{"level":7}}'
t 0 '' input keep
t 0 '' step
t 0 '' input keep-wrong
t 2 '"code":"bad_name"' step
t 0 '' record "$T/kept.json"
t 0 '' stop
want 0 '"entities":7' start tests/trouble
t 0 '' input fetch
t 0 '' step 2
t 0 ':7' get match.run.words
t 0 '' record "$T/recalled.json"
t 0 '' input keep
t 0 '' step
t 0 '"same":true' replay "$T/recalled.json"
t 0 '' stop
want 0 '"entities":7' start tests/trouble
want 0 '' input fetch --session second
want 0 '' step 2 --session second
want 0 'null' get match.run.words --session second
t 0 '"tick":0' input count --ticks 3
t 0 '"tick":5' step 5
t 0 '"presses":1,"held":3' get match.run
t 0 '"tick":5' snapshot ok
t 0 '' input spawn
t 0 '' step
t 0 '"count":1' list --where 'timer.left >= 0'
t 0 '' step 4
t 0 '"count":0' list --has timer
t 0 '' restore ok
t 0 '' input spawn-wrong
t 2 'did you mean `ball`' step 5
t 0 '"tick":5' status
t 0 '' input spawn-wrong --ticks 0
t 0 '"tick":6' step
t 0 '' input divide
t 2 '"code":"broken_number","at":"eye.transform.pos"' step 3
t 0 'about to divide' log
t 0 '' restore ok
t 0 '' input divide-state
t 0 '' step
t 2 '"code":"cannot_save","at":"match.run.luck"' snapshot broken
t 0 '' restore ok
t 0 '' input orphan
t 0 '' step
t 2 '"cannot_save"' snapshot orphan
t 0 '' restore ok
t 0 '' input next-level
t 0 '"tick":6' step
t 0 '"id":"door"' get door
t 0 '"level":2,"luck":0.0,"presses":1' get match.run
t 0 '' restore ok
t 0 '' input no-level
t 2 "can't read" step
t 0 '' restore ok
t 0 '' input outside
t 2 "isn't inside the game's folder" step
t 0 '' restore ok
t 0 '["body","arm","hand"]' delete body
t 0 '' restore ok
# `w.only` stops the tick unless there is exactly one.
t 0 '' input two
t 4 'the game stopped during tick 5: `w.only(\"run\")` found more than one: `match` and `eye` both have a `run`' step
t 0 '' restore ok
t 0 '' input none
t 4 'no entity has a `run`' step 2
t 4 'add one to the scene' step 2
t 0 '' restore ok
t 0 '' input nowhere
t 4 '`w.only(\"rnu\")` found nothing' step
t 0 '' restore ok
# A crash or an endless loop takes the world back to where it was before the command.
t 0 '' input count --ticks 9
t 0 '"tick":8' step 3
HASH=$("$S" hash --session trouble)
t 0 '' input crash
t 4 'during tick 8: bounds_check in trouble' step 4
t 4 'printed before that:\nsystole/tests/trouble/src/trouble.blood:22: about to crash"' step 4
t 4 'the world is back at tick 8' step 4
t 0 '"tick":8' status
t 0 '' input crash --ticks 0
t 0 "$HASH" hash
t 0 '"tick":9' step
t 0 '' input hang
t 4 'for 2 seconds during tick 9' step
t 0 '' input hang --ticks 0
t 0 '"tick":10' step
t 0 '' record "$T/before.json"
t 0 '"same":true' replay "$T/before.json"
t 0 '"state":"paused"' status
t 0 '"tick":10' stop
want 0 '"session":"second"' status
want 0 '' stop
want 3 '"no_session"' step
}

files() {
# Mistakes in files.
# They are made in a copy, so that broken code can't get in the way of the other parts.
mkdir -p "$T/w/pkg" "$T/w/demos/coins" && cp -R pkg/systole pkg/box pkg/bbox3d "$T/w/pkg/" && cp -R demos/coins/* "$T/w/demos/coins/" && cd "$T/w" || exit 1
echo 'Workspace { members: ["pkg/*", "demos/*"] }' > workspace.blood; B=demos/coins
want 0 '"entities":9' check $B/scenes/main.json
echo '{"version":1,"entities":[{"id":"a","mesh":{"shpe":"cube"}},{"id":"a","sprite":{"image":"no.png"}}]}' > $B/scenes/bad.json
want 2 '3 problems' check $B/scenes/bad.json
echo '{"version":1,"entities":[{"id":"a","sprite":{"image":"no.png"}}]}' > $B/scenes/bad.json
want 2 '"no_picture","at":"a.sprite.image"' check $B/scenes/bad.json
echo '{"version":1,"entities":[]}' > $B/scenes/empty.json
want 0 '"no_camera"' check $B/scenes/empty.json
echo '{"version":1,"state":{"score":0},"entities":[{"id":"a","pos":{"x":1},"game":{"health":{"hp":1}}},{"id":"b","transform":{},"transform_2d":{}}]}' > $B/scenes/bad.json
want 2 '4 problems' check $B/scenes/bad.json
want 2 'there is no `state`' check $B/scenes/bad.json
want 2 '`pos` is inside `transform`' check $B/scenes/bad.json
want 2 "aren't inside \`game\`" check $B/scenes/bad.json
want 2 'both `transform` and `transform_2d`' check $B/scenes/bad.json
printf '{"version":1,\n"entities":[}' > $B/scenes/bad.json
want 2 'line 2, column 13' check $B/scenes/bad.json
sed -i.bak 's/"title"/"titel"/' $B/project.json
want 2 'did you mean `title`' start $B
mv $B/project.json.bak $B/project.json
sed -i.bak 's/vel.x += WALK/vel.q += WALK/' $B/src/game.blood
want 5 '"build_failed"' start $B
mv $B/src/game.blood.bak $B/src/game.blood
sed -i.bak 's/walker: Option<Walker>/sprite: Option<Walker>/; s/game\.walker/game.sprite/g' $B/src/game.blood
want 2 'the engine already uses that name' start $B
mv $B/src/game.blood.bak $B/src/game.blood
want 2 '"no_project"' start pkg
}

reload() {
# Changing a game's code while it runs, in a copy.
mkdir -p "$T/w/pkg" "$T/w/demos/coins" && cp -R pkg/systole pkg/box pkg/bbox3d "$T/w/pkg/" && cp -R demos/coins/* "$T/w/demos/coins/" && cd "$T/w" || exit 1
echo 'Workspace { members: ["pkg/*", "demos/*"] }' > workspace.blood; B=demos/coins; G=$B/src/game.blood
want 0 '"entities":9' start $B
want 0 '' step 60
want 0 '' input right --ticks 500
want 0 '"tick":74' step 14
want 0 '"commands":3' snapshot old-code
HASH=$("$S" hash | sed 's/.*"hash":"\([0-9a-f]*\)".*/\1/')

# Different rules, same world.
sed -i.bak 's/WALK: f64 = 6.0/WALK: f64 = 15.0/' $G
want 0 "\"tick\":74,\"data\":{\"entities\":8,\"hash\":\"$HASH\"}" reload
want 0 '"points":1' get match.score
want 0 'picked up coin-1' log
want 0 '"commands":0' status
want 0 '"tick":78' step 4
want 0 '"met":true' expect 'player.transform.pos.x > 2.39'
want 0 '"commands":2' record "$T/new.json"
want 0 '"same":true' replay "$T/new.json"

# Code that doesn't compile.
cp $G "$T/good"; sed -i.bak 's/points += 1/points += "one"/' $G
want 5 '"tick":78,"error":{"code":"build_failed"' reload
want 5 'the old code keeps running' reload
want 0 '"tick":79' step
# What it says is about the code as it was written.
cp "$T/good" $G; sed -i.bak 's/points += 1/points += dbg("one")/' $G
want 5 'points += dbg(' reload
cp "$T/good" $G

# Code that crashes: fix it and carry on.
sed -i.bak 's/points += 1/points = 1 \/ (points - points)/' $G
want 0 '"tick":79' reload
want 1 'the game crashed during tick 6' replay $B/checks/three-coins.json
want 4 'the world is back at tick 79' step 60
want 0 '"tick":79' status
# The same in another package that the game uses, which prints something first.
mkdir pkg/lucky; echo 'Package { name: "lucky", src: "code" }' > pkg/lucky/package.blood; mkdir pkg/lucky/code
printf 'namespace lucky\npub fn number(n: u64) -> u64 {\n    dbg(n) / (n - n)\n}\n' > pkg/lucky/code/number.blood
cp $B/package.blood "$T/package.good"; sed -i.bak 's/deps: \[/deps: [Dep { name: "lucky" }, /' $B/package.blood
cp "$T/good" $G; sed -i.bak 's/points += 1/points += lucky.number(7)/' $G
want 0 '"tick":79' reload
want 4 'division_by_zero in ' step 60
want 4 'printed before that:\npkg/lucky/code/number.blood:3: 7"' step 60
cp "$T/good" $G; cp "$T/package.good" $B/package.blood
want 0 '"tick":79' reload
want 0 '"met":true' until 'match.score.points >= 3' --max 60

want 0 '' stop
}

parts() {
# Changing what the world is made of, in a copy.
mkdir -p "$T/w/pkg" "$T/w/demos/coins" && cp -R pkg/systole pkg/box pkg/bbox3d "$T/w/pkg/" && cp -R demos/coins/* "$T/w/demos/coins/" && cd "$T/w" || exit 1
echo 'Workspace { members: ["pkg/*", "demos/*"] }' > workspace.blood; B=demos/coins; G=$B/src/game.blood
want 0 '"entities":9' start $B
want 0 '' snapshot old-code
want 0 '' step 60
want 0 '' input right --ticks 500
want 0 '"met":true' until 'match.score.points >= 3' --max 60

# New fields and components. The world gets the defaults.
sed -i.bak 's/{ points: u64 = 0/{ points: u64 = 0, lives: u64 = 3/' $G
want 0 '' reload
want 0 '"points":3,"lives":3' get match.score
cp $G "$T/good"; sed -i.bak 's/lives: u64 = 3/lives: u64 = 3, mood: str/' $G
want 2 '"code":"missing_field","at":"match.score.mood"' reload
want 2 'give new fields a default' reload
cp "$T/good" $G

# A component that is gone, though the world still has it.
sed -i.bak '/^\/\/\/ Turns the entity/,/^pub struct Spin/d; /spin: Option/d; /game.spin is/d' $G
want 2 '"code":"unknown_field","at":"prefabs.coin.spin"' reload
want 2 'add --drop' reload
want 0 '"speed":2' get big-coin.spin
want 2 "doesn't take a value" reload --drop=yes
want 0 '"dropped":["prefabs.coin.spin","big-coin.spin"]' reload --drop
want 0 '' step
want 0 '"points":3,"lives":3' get match.score
want 0 '"id":"coin-4"' spawn coin
want 2 'made with older code' restore old-code
want 0 '"id":"coin-4"' get coin-4

# project.json is read again too.
want 2 '"unknown_action"' input wave
sed -i.bak 's/"jump"/"wave"/' $B/project.json
want 0 '' reload
want 0 '' input wave
sed -i.bak 's/"title"/"titel"/' $B/project.json
want 2 'did you mean `title`' reload
want 0 '' step

# The scene file still has the component that is gone.
want 2 '"at":"prefabs.coin.spin"' load scenes/main.json
sed -i.bak '/"spin"/d; s/"trigger": true },/"trigger": true }/' $B/scenes/main.json
want 0 '"entities":9' load scenes/main.json
want 0 '"tick":0' stop
# The code that a tab's game is built from stays, so that the next build is quick.
n=$((n+1)); left=$(ls $B/.systole | grep -v '^tab$'); if [ -n "$left" ]; then bad=$((bad+1)); echo "WRONG: programs were left behind: $left"; fi
}

menu() {
# An interface that a scene describes: drawn, used with commands and with the mouse, and checked.
want 0 '"entities":4' start tests/menu
want 0 '"met":true' shot tests/menu/settings.png --compare
# Its project lets it show more in a window of another shape.
want 0 '"met":true' shot tests/menu/wide.png --compare --window 1800x720
want 0 '' act volume 0.25
want 2 'did you mean `volume`' act volum 1
want 2 '"wrong_value"' act volume 7
want 2 'did you mean `hard`' act level hrd
want 0 '' act level hard
want 0 '' step
want 0 '"level":"hard"' get data.menu
want 0 '"met":true' expect 'data.menu.volume == 0.25'
want 0 '' point 709,32 --click
want 0 '' step
want 0 '"met":true' shot tests/menu/shop.png --compare
want 0 '' act buy-1
want 0 '"met":true' until 'data.menu.coins == 11' --max 5
want 0 '' act settings
want 0 '' step
want 2 '"unknown_control"' act buy-1
want 0 '' point 500,167 --click
want 0 '' step
want 0 '' type Bo --key enter
want 0 '' step
want 0 '"Bo"' get data.menu.name
want 2 'did you mean `bg-slate-800`' patch top '{"ui":{"class":"bg-slte-800"}}'
want 0 '' record "$T/menu.json"
want 0 '"same":true' replay "$T/menu.json"
want 0 '' stop
}

players() {
# Two players in one world. project.json has keys for the second one, on the same keyboard.
want 0 '"entities":13' start tests/players
want 0 '' step 30
want 0 '"hero.name":"Player 1"},{"id":"hero-5","hero.name":"Player 2"}' list --has hero --fields hero.name
want 0 '"players":[{"player":1,"held":[]},{"player":2,"held":[]}]' status
want 0 '{"actions":["right"]}' press d --ticks 20
want 0 '{}' input left --ticks 20
want 0 '' step 20
want 0 '"met":true' expect 'hero-4.transform.pos.x < -4.5'
want 0 '"met":true' expect 'hero-5.transform.pos.x > 0.5'
want 0 '{"actions":[]}' press d --player 1
want 0 '{"actions":["jump"]}' press space --player 2
want 0 '' step 5
want 0 '"met":true' expect 'hero-5.transform.pos.y > 0.7'
want 0 '"met":true' expect 'hero-4.transform.pos.y < 0.6'
want 2 'there is no player 3, only players 1 to 2' input left --player 3
want 2 '`--player` must be a whole number' press d --player two
# Each has an interface and a camera of their own, and both have what belongs to nobody.
want 0 '"camera":"camera"' frame
want 0 '' input eye --player 2
want 0 '' step
want 0 '"camera":"camera"' frame
want 0 '"camera":"hero-5/eye"' frame --player 2
want 0 '"text":"Player 2: 0"' frame --player 2
want 0 '{}' act wave --player 2
want 0 '{}' act again
want 0 '{}' act name Ann --player 2
want 0 '' step
want 0 '"text":"Player 1 wants to play again"},{"tick":56,"text":"Ann waves"}' log
want 0 '"hero.name":"Player 1"},{"id":"hero-5","hero.name":"Ann"}' list --has hero --fields hero.name
want 0 '' shot "$T/one.png"
want 1 '"met":false' shot "$T/one.png" --compare --player 2
want 2 'leave the camera out' shot "$T/side.png" --view top --player 2
# The mouse and the letters belong to one player, and so does the next key that is chosen.
want 0 '' point 480,270 --click --player 2
want 0 '' step
want 0 '"player":2,"held":[]' status
want 0 '' type k --player 2
want 0 '' step
want 0 '"player":2,"held":[],"listening":"jump"' status
want 0 '{"actions":["jump"]}' press right
want 0 '' step
want 0 'Ann jumps with right' log
want 0 '"rebound":[{"name":"jump","keys":["right"]}]' status
want 0 '{"actions":["right","jump"]}' press right --ticks 9
want 0 '' step 30
want 0 '' snapshot later
want 0 '' step 30
HASH=$("$S" hash | sed 's/.*"hash":"\([0-9a-f]*\)".*/\1/')
want 0 '' restore later
want 0 '' step 30
want 0 "$HASH" hash
want 0 '' record "$T/two.json"
want 0 '"same":true' replay "$T/two.json"
want 0 "$HASH" reload
want 0 '"player":2,"held":[],"rebound":[{"name":"jump","keys":["right"]}]' status
want 0 '' stop
# More players than project.json knows have no keys, but the same actions. A recording knows how many there were.
want 0 '' start tests/players --players 3 --session trio
want 0 '"same":true' replay "$T/two.json"
want 0 '' step 30
want 0 '{}' input up --player 3 --ticks 20
want 0 '' step 20
want 0 '"met":true' expect 'hero-6.transform.pos.z < 0.5'
want 0 '"count":3' list --has hero
want 0 '' stop
want 0 '' start tests/players --players 1 --session trio
want 0 '"same":true' replay "$T/two.json"
want 0 '' step
want 0 '"count":1' list --has hero
want 0 '"held":[],"commands":1' status
want 0 '' stop
# With a lag, the game guesses what player 2 does and goes back. In the end everything is as it is without one.
for late in 0 130; do
  want 0 '"entities":13' start tests/players --lag $late --session trio
  want 0 '{}' input right --player 2 --ticks 70
  want 0 '{}' input up --ticks 40
  want 0 '' step 50
  want 0 '{"actions":["jump"]}' press space
  want 0 '' step 3
  want 0 '{}' act wave --player 2
  want 0 '{}' input down --player 2 --ticks 90
  want 0 '{}' input right --ticks 100
  want 0 '' step 120
  want 0 '"text":"Player 2 waves"' log
  want 0 '{}' input up --player 2 --ticks 400
  want 0 '"met":true' until 'hero-5.transform.pos.z < 0' --max 400
  want 0 '' step 200
  if [ $late = 0 ]; then HASH=$("$S" hash --session trio); else want 0 '"guessed":{"times":3,"ticks":19,"most":8}' status; fi
  want 0 "$HASH" hash
  want 0 '' record "$T/late.json"
  want 0 '"same":true' replay "$T/late.json"
  want 0 '' stop
done
want 2 'this game has only one. Add `--players 2`' start tests/players --players 1 --lag 100
want 2 'a lag can be 1000 milliseconds at most' start tests/players --lag 1001
want 2 'from 1 to 16 players' start tests/players --players 0
want 2 'from 1 to 16 players' start tests/players --players 17
# Mistakes in project.json.
mkdir -p "$T/p/scenes" && echo '{"version":1,"entities":[]}' > "$T/p/scenes/main.json"
echo '{"actions":{"jump":["space"]},"more_players":[{"jmup":["w"]},{"jump":["spcae"]},7]}' > "$T/p/project.json"
want 2 '"at":"more_players.0.jmup","message":"there is no action `jmup`","hint":"did you mean `jump`?"' start "$T/p"
want 2 '"at":"more_players.1.jump.0","message":"there is no key `spcae`"' start "$T/p"
want 2 '"at":"more_players.2","message":"this must be an object, not a number"' start "$T/p"
echo '{"more_players":2}' > "$T/p/project.json"
want 2 '"at":"more_players","message":"this must be a list, not a number"' start "$T/p"
}
keys() {
# Keys and mouse buttons for actions, and a player who chooses others. It gets a copy, because project.json is changed.
mkdir -p "$T/w/pkg" "$T/w/tests/keys" && cp -R pkg/systole pkg/box pkg/bbox3d "$T/w/pkg/" && cp -R tests/keys/* "$T/w/tests/keys/" && cd "$T/w" || exit 1
echo 'Workspace { members: ["pkg/*", "tests/*"] }' > workspace.blood; K=tests/keys; GOOD="$HOME_DIR/tests/keys"
want 0 '"entities":3' start $K
want 2 'did you mean `space`' press spcae
want 2 'letters are lowercase' press A
want 0 '{"actions":["up"]}' press w --ticks 10
want 0 '{"actions":["right"]}' press d --ticks 10
want 0 '{"actions":[]}' press k
want 0 '' step 10
# Going diagonally isn't faster: 10 ticks of 0.1, times the root of a half.
want 0 '"x":0.707106' get ship.transform_2d
want 0 '' press space --ticks 3
want 0 '' step 3
want 0 '"jumps":1,"landings":0' get ship.play
want 0 '' step
want 0 '"jumps":1,"landings":1' get ship.play
want 0 '' point 10,10 --click --scroll 1
want 0 '' step
want 0 '"shots":1,"zooms":1' get ship.play
# The menu: a click on a control, and then the next key, which does nothing else.
want 0 '' press escape
want 0 '' step
want 0 '"value":["space"]' frame
want 0 '' point 470,315 --click
want 0 '' step
want 0 '"listening":"jump"' status
want 0 '"shots":1' get ship.play
want 0 '"met":true' shot "$GOOD/menu.png" --compare
want 0 '{"actions":["jump"]}' press w
want 0 '' step
want 0 '"rebound":[{"name":"jump","keys":["w"]}]' status
want 0 '"jumps":1' get ship.play
want 0 'W is for up and jump' get ship.play.note
want 0 '{"actions":["up","jump"]}' press w
want 0 '' step
want 0 '"jumps":2' get ship.play
# Escape leaves everything as it is.
want 0 '' point 470,315 --click
want 0 '' step
want 0 '' press escape
want 0 '' step
want 0 'Nothing changed' get ship.play.note
want 0 '"is_open":true' get ship.play
# By name, as an agent does it.
want 2 'did you mean `mouse_middle`' act key-jump mouse_midle
want 0 '' act key-jump mouse_middle
want 0 '' step
# Over the menu, a button of the mouse is no action.
want 0 '{"actions":["jump"]}' press mouse_middle
want 0 '' step
want 0 '"jumps":2' get ship.play
want 0 '' point 10,10
want 0 '' press mouse_middle
want 0 '' step
want 0 '"jumps":3' get ship.play
want 0 '' record "$T/keys.json"
want 0 '"same":true' replay "$T/keys.json"
# The keys are there again the next time.
want 0 '' stop
want 0 '' start $K
want 0 '' step
want 0 '"rebound":[{"name":"jump","keys":["mouse_middle"]}]' status
# A recording still means the same when project.json has other keys. Here `left` and `jump` have others.
sed 's/"left": \["left", "a"\]/"left": ["j"]/; s/"space"/"enter"/' "$GOOD/project.json" > "$K/project.json"
want 0 '' stop
want 0 '' start $K
want 0 '{"actions":["left"]}' press j
want 0 '"same":true' replay "$T/keys.json"
want 0 '' press escape
want 0 '' step
want 0 '' act reset
want 0 '' step 2
want 0 '{"actions":["jump"]}' press enter
want 0 '' step 2
# Gamepads: a trigger presses from half of its way on, and a stick moves the ship as fast as it is pushed.
want 2 'did you mean `pad_left_trigger`' press pad_lef_trigger
want 2 'a strength must be from 0 to 1' press pad_left_trigger --strength 1.5
want 0 '' act key-jump pad_left_trigger
want 0 '' step
want 0 '' act key-right pad_left_stick_right
want 0 '' step 2
want 0 '"rebound":[{"name":"jump","keys":["enter","pad_left_trigger"]},{"name":"right","keys":["right","d","pad_left_stick_right"]}]' status
want 0 '' patch ship '{"transform_2d":{"pos":{"x":0,"y":0}},"play":{"jumps":0,"is_open":false}}'
want 0 '{"actions":["jump"]}' press pad_left_trigger --ticks 2 --strength 0.3
want 0 '' step 2
want 0 '"jumps":0' get ship.play
want 0 '' press pad_left_trigger --ticks 9 --strength 0.8
want 0 '' step 2
want 0 '' press pad_left_trigger --ticks 9 --strength 0.6
want 0 '' step 2
want 0 '"jumps":1' get ship.play
want 0 '"met":true' expect 'ship.transform_2d.pos.x == 0'
want 0 '' press pad_left_stick_right --ticks 10 --strength 0.5
want 0 '' step 10
want 0 '"met":true' expect 'ship.transform_2d.pos.x > 0.499'
want 0 '"met":true' expect 'ship.transform_2d.pos.x < 0.501'
want 0 '' record "$T/pads.json"
want 0 '"same":true' replay "$T/pads.json"
want 0 '' stop
want 0 '' start $K
want 0 '' step
want 0 '{"actions":["jump"]}' press enter
want 0 '' stop
# Mistakes are found before the game starts.
sed 's/"space"/"spaec"/' "$GOOD/project.json" > "$K/project.json"
want 2 'did you mean `space`' start $K
cp "$GOOD/project.json" "$K/project.json"
sed 's/"action": "{item}"/"action": "jmup"/' "$GOOD/scenes/main.json" > "$K/scenes/main.json"
want 2 'did you mean `jump`' start $K
sed 's/, "action": "{item}"//' "$GOOD/scenes/main.json" > "$K/scenes/main.json"
want 2 'a key needs an `action`' start $K
}

graphite() {
# The same controls as the theme has them: drawn, open, and a slider that is as wide as it looks.
want 0 '"entities":4' start tests/graphite
want 0 '"met":true' shot tests/graphite/controls.png --compare
want 0 '' point 252,206 --press
want 0 '' step
want 0 '"met":true' expect 'data.panel.bloom == 0.25'
want 0 '"met":true' shot tests/graphite/held.png --compare
want 0 '' point 252,206 --release
want 0 '' step
want 0 '' point 400,278 --click
want 0 '' step
want 0 '' point 300,325
want 0 '' step
want 0 '"met":true' shot tests/graphite/open.png --compare
want 2 'did you mean `bg-panel`' patch top '{"ui":{"class":"bg-pannel"}}'
want 0 '' stop
mkdir "$T/odd"; echo '{ "theme": "grafite" }' > "$T/odd/project.json"
want 2 'did you mean `graphite`' start "$T/odd"
echo '{ "stretch": { "aspect": "keep_widht" } }' > "$T/odd/project.json"
want 2 'did you mean `keep_width`' start "$T/odd"
echo '{ "stretch": { "scale": 0 } }' > "$T/odd/project.json"
want 2 '`stretch.scale` must be from 0.1 to 10' start "$T/odd"
echo '{ "theme": "slate" }' > "$T/odd/project.json"
want 2 'there is no theme `slate`' start "$T/odd"
}

editor() {
# The level editor, on two copies of the coin game: a coin is moved once with the mouse and once with commands.
mkdir -p "$T/w/pkg" "$T/a/pkg" "$T/b/pkg" "$T/w/demos/level-editor" && cp -R pkg/systole pkg/box pkg/bbox3d "$T/w/pkg/" && cp -R demos/level-editor/* "$T/w/demos/level-editor/" && cd "$T/w" || exit 1
echo 'Workspace { members: ["pkg/*", "demos/*"] }' > workspace.blood
for c in a b; do cp -R pkg/systole pkg/box pkg/bbox3d "$T/$c/pkg/"; mkdir -p "$T/$c/demos/coins"; cp -R "$HOME_DIR"/demos/coins/* "$T/$c/demos/coins/"; echo 'Workspace { members: ["pkg/*", "demos/*"] }' > "$T/$c/workspace.blood"; done
# One game has models of its own. The editor has another one with the name of the second.
mkdir -p "$T/b/demos/coins/assets" "$T/w/demos/level-editor/assets"
MODELS="$HOME_DIR/tests/models/assets"; cp "$MODELS/post.glb" "$T/b/demos/coins/assets/post.glb"; cp "$MODELS/surfaces.glb" "$T/b/demos/coins/assets/both.glb"; cp "$MODELS/post.glb" "$T/w/demos/level-editor/assets/both.glb"
echo '{"version":1,"entities":[{"id":"post","transform":{},"model":{"file":"post.glb"}},{"id":"both","transform":{"pos":{"x":7}},"model":{"file":"both.glb"}}]}' > "$T/b/demos/coins/scenes/models.json"
FIRST="$HOME_DIR/demos/coins/scenes/main.json"; A="$T/a/demos/coins/scenes/main.json"; B="$T/b/demos/coins/scenes/main.json"
"$S" start demos/level-editor --session mouse --edit "$T/a/demos/coins" > "$T/m" & "$S" start demos/level-editor --session words --edit "$T/b/demos/coins" > "$T/n" & wait
if ! grep -q '"ok":true' "$T/m" || ! grep -q '"ok":true' "$T/n"; then cat "$T/m" "$T/n" | cut -c1-900; exit 1; fi
m() { code=$1; text=$2; shift 2; want "$code" "$text" "$@" --session mouse; }
w() { code=$1; text=$2; shift 2; want "$code" "$text" "$@" --session words; }
check() { n=$((n+1)); if ! cmp -s "$2" "$3"; then bad=$((bad+1)); echo "WRONG: $1"; diff "$2" "$3" | head -5; fi; }
m 0 '' step 2
m 0 '' point 640,370 --click
m 0 '' step
m 0 '"coin-2"' get editor.work.selected
m 0 '' point 700,370 --press
m 0 '' step
for x in 715 735 746; do m 0 '' point $x,370; m 0 '' step; done
m 0 '' point 746,370 --release
m 0 '' step
m 0 '"x":5.0' get coin-2.transform.pos
m 0 '' point 369,24 --click
m 0 '' step 2
m 0 '"Saved"' get editor.work.note

w 0 '' step 2
w 0 '' act pick coin-2
w 0 '' step
w 0 '' act x 5
w 0 '' step
w 0 '' act save
w 0 '' step 2
w 0 '"Saved"' get editor.work.note
check "the mouse and the commands save the same file" "$A" "$B"
n=$((n+1)); if [ "$(diff "$FIRST" "$B" | grep -c '^>')" != 1 ]; then bad=$((bad+1)); echo "WRONG: more than one line changed"; diff "$FIRST" "$B" | head; fi

# Undo goes back to the file as it was, and a bad scene isn't saved.
w 0 '' act undo
w 0 '' step
w 0 '"x":4.0' get coin-2.transform.pos
w 0 '' act redo
w 0 '' step
w 0 '"x":5.0' get coin-2.transform.pos
w 0 '' act pick match
w 0 '' step
w 2 '"unknown_control"' act x 1
w 2 '"nowhere"' act handle '{"x":1}'
w 0 '' act pick player
w 0 '' step
w 0 '' act delete
w 0 '' step
w 0 '' act save
w 0 '' step 2
w 0 'there is no entity `player`' get editor.work.note
check "a bad scene leaves the file alone" "$A" "$B"
for i in 1 2; do w 0 '' act undo; w 0 '' step; done
w 0 '' act save
w 0 '' step 2
check "undoing everything gives the first file again" "$FIRST" "$B"
w 0 '' act add
w 0 '' step
w 0 '"coin-new"' get editor.work.selected
for path in ../a.json project.json scenes/../../x.json scenes/main.txt /etc/hosts.json; do
  w 0 '' act file "$path"; w 0 '' act open; w 0 '' step 2; w 0 "can't use" get editor.work.note
done

# Other data can be opened and saved too, but a link can't lead out of the game's folder.
mkdir -p "$T/b/demos/coins/data"; echo '{"walk":[1,2]}' > "$T/b/demos/coins/data/moves.json"; echo '{"secret":1}' > "$T/secret.json"; ln -s "$T/secret.json" "$T/b/demos/coins/data/link.json"
w 0 '' act file data/link.json; w 0 '' act open; w 0 '' step 2; w 0 "isn't inside the game's folder" get editor.work.note
w 0 '' act file data/moves.json; w 0 '' act open; w 0 '' step 2; w 0 '"walk":[1,2]' get editor.work.doc.value
w 0 '' act save; w 0 '' step 2; w 0 '"Saved"' get editor.work.note

# Models that only the edited game has can be clicked on, and an outline fits around them. Of two with the same name, the
# editor's is drawn, so it is also the one to click on: the game's isn't this high.
models_of_game() {
  w 0 '' act file scenes/models.json; w 0 '' act open; w 0 '' step 2
  w 0 '' point 466,345 --click; w 0 '' step 2; w 0 '"post"' get editor.work.selected
  w 0 '' point 776,320 --click; w 0 '' step 2; w 0 '"both"' get editor.work.selected
}
models_of_game
w 0 '"draws":"model post.glb","color":"white","distance":14.87,"box":{"x":441.0,"y":303.0,"width":38.0,"height":92.0}}' frame

# A replay has no need of the files, and doesn't touch them.
w 0 '' record "$T/editing.json"
echo changed > "$B"
w 0 '"same":true' replay "$T/editing.json"
n=$((n+1)); if [ "$(cat "$B")" != changed ]; then bad=$((bad+1)); echo "WRONG: a replay wrote a file"; fi
cp "$A" "$B"
# New code for the game that is edited is noticed too.
sed -i.bak 's/speed: f64/speed: f64, extra: f64 = 1.0/' "$T/b/demos/coins/src/game.blood"
w 0 '' reload
w 0 '' step
models_of_game
w 0 '' stop
m 0 '' stop
n=$((n+1)); left=$(ls demos/level-editor/.systole "$T/a/demos/coins/.systole" "$T/b/demos/coins/.systole" | grep '^edited\|^game'); if [ -n "$left" ]; then bad=$((bad+1)); echo "WRONG: programs were left behind: $left"; fi
}

words() {
# A font of the project, in every way that letters can look.
want 0 '"entities":4' start tests/words
want 0 '"met":true' shot tests/words/words.png --compare
want 0 '' patch talk '{"say":{"letters":0}}'
want 1 '"met":false' shot tests/words/words.png --compare
# Words in the world shine, and those of the interface stay as they are.
want 0 '' patch talk '{"say":{"letters":3}}'
want 0 '' patch eye '{"effects":[{"kind":"bloom","from":0.3,"strength":1}]}'
want 0 '"met":true' shot tests/words/glow.png --compare
want 0 '' patch eye '{"effects":[]}'
want 0 '' patch sign '{"text":{"weight":900}}'
want 1 '"met":false' shot tests/words/words.png --compare
want 2 '"at":"poster.text.font","message":"there is no font `sens`"' check tests/words/scenes/wrong.json
want 2 'did you mean `sans`' check tests/words/scenes/wrong.json
want 2 '"no_sound"' check tests/words/scenes/wrong.json
want 0 '' stop
}

sounds() {
# What would be heard, without a window. `tests/hearing.py` listens to what a window plays.
want 0 '"entities":2' start tests/sounds
want 0 '' input beep
want 0 '' step 2
want 0 '"file":"beep.wav","volume":0.4,"pitch":2.0' frame
want 0 '"file":"hum.ogg"' frame
want 0 '' step 60
want 0 '"entities":2' status
want 0 '' patch music '{"sound":{"playing":false}}'
want 0 '"items":[],"off_screen"' frame
# One that comes from a place: on the right of the camera, and then too far away.
want 0 '' input knock
want 0 '"tick":64' step 2
want 0 '"pitch":3.0,"loops":false,"time":0.1,"low_pass":0.0,"left":0.2,"right":1.0' frame
want 0 '' patch eye '{"transform":{"pos":{"x":3,"z":10}}}'
want 0 '"left":0.556,"right":0.556' frame
want 0 '' patch eye '{"transform":{"pos":{"x":3,"z":40}}}'
want 0 '"items":[],"off_screen"' frame
want 2 '"at":"music.sound.range"' patch music '{"sound":{"range":0}}'
want 0 '' input wrong
want 2 'did you mean `beep.wav`' step
want 0 '' stop
}

solid() {
# Colliders with the triangles of a model: a hill to walk over, a wall, and bowls that come while the game runs.
want 0 '"warnings":[]' check tests/solid/scenes/main.json
want 0 '"entities":6' start tests/solid
WRONG=tests/solid/.systole/wrong-$$.json
echo '{"version":1,"entities":[{"id":"a","collider":{"shape":"mesh","file":"lnd.glb"},"body":{}},{"id":"b","collider":{"shape":"mesh"}}]}' > $WRONG
want 2 '"code":"missing_field","at":"b.collider.file"' check $WRONG
want 2 'never moves by itself' check $WRONG
rm -f $WRONG
want 0 '"tick":60' step 60
want 0 '"met":true' expect 'player.walker.on_ground == true'
MOST=1; want 0 '"met":true' shot tests/solid/checks/start.png --compare; MOST=0
want 0 '"met":true' expect 'crate.transform.pos.y > 0.49'
want 0 '' input right --ticks 160
want 0 '' step 160
want 0 '"met":true' expect 'player.walker.ground > 1.9'
want 0 '"met":true' expect 'player.transform.pos.y > 2.8'
MOST=1; want 0 '"met":true' shot tests/solid/checks/hill.png --compare; MOST=0
want 0 '' snapshot hill
want 0 '' input back --ticks 400
want 0 '' step 400
want 0 '"met":true' expect 'player.walker.walls > 100'
want 0 '"met":true' expect 'player.transform.pos.z > -8.71'
want 0 '"met":true' expect 'player.transform.pos.y > 0.88'
want 0 '' input drop
want 0 '' step 200
want 0 '"met":true' expect 'marble-2.transform.pos.y > 1.14'
HASH=$("$S" hash)
want 0 '' record "$T/solid.json"
want 0 '"same":true' replay "$T/solid.json"
want 0 '"hash"' reload
[ "$HASH" = "$("$S" hash)" ] || { bad=$((bad+1)); echo "WRONG: reloading changed the world"; }
want 0 '' step 30
want 0 '"met":true' expect 'marble-2.transform.pos.y > 1.14'
want 0 '' restore hill
want 0 '' input wrong
want 2 'the game gave `player` a `mesh` collider and a `body`' step
want 0 '' restore hill
want 0 '' patch land '{"collider":{"file":"lnd.glb"}}'
want 2 'did you mean `land.glb`' step
# A character climbs the same hill and stops at the same wall.
want 0 '' restore hill
want 0 '' patch player '{"body":null,"character":{}}'
want 0 '' input right --ticks 40
want 0 '' step 40
want 0 '"on_floor":true,"on_wall":false' get player.character
want 0 '"floor":"land"' get player.character
want 0 '"met":true' expect 'player.transform.pos.y > 2.9'
want 0 '' input back --ticks 300
want 0 '' step 300
want 0 '"on_floor":true,"on_wall":true' get player.character
want 0 '"met":true' expect 'player.transform.pos.z < -8.69'
want 0 '"met":true' expect 'player.transform.pos.z > -8.71'
want 0 '' record "$T/hike.json"
want 0 '"same":true' replay "$T/hike.json"
want 0 '' restore hill
want 0 '' patch land '{"collider":null}'
want 0 '' step 60
want 0 '"met":true' expect 'crate.transform.pos.y < -3'
want 0 '' stop
}

tiles() {
# Levels made of tiles: walking over them, collecting and digging, another map, and files with mistakes.
want 0 '"warnings":[]' check tests/tiles/scenes/main.json
want 0 '"entities":3' start tests/tiles
want 0 '' step 40
MOST=1; want 0 '"met":true' shot tests/tiles/checks/start.png --compare; MOST=0
want 0 '"draws":"tiles level.json"' frame
# The whole level from its side, and what is around the player.
want 0 '"width":720,"height":120,"pixels_per_meter":9.091' shot "$T/side.png" --view front --window 720x120
MOST=1; want 0 '"met":true' shot tests/tiles/checks/side.png --view front --window 720x120 --compare; MOST=0
want 0 '"pixels_per_meter":' shot "$T/near.png" --view front --around player
want 0 '"met":true' expect 'player.hero.on_ground == true'
want 0 '' input right --ticks 500
want 0 '' step 100
want 0 '"changed":[{"x":6,"y":3,"to":""},{"x":7,"y":3,"to":""},{"x":8,"y":3,"to":""}]' get level.tiles
want 0 '"met":true' expect 'player.hero.coins == 3'
want 0 '' step 200
want 0 '"met":true' expect 'player.transform_2d.pos.x < 19.61'
want 0 '"met":true' expect 'player.hero.stuck > 50'
MOST=1; want 0 '"met":true' shot tests/tiles/checks/wall.png --compare; MOST=0
want 0 '' snapshot wall
# A material goes on from one block of tiles to the next.
want 0 '' patch player '{"transform_2d":{"pos":{"x":31,"y":3.8}}}'
want 0 '' input left
want 0 '' step
want 0 '' patch level '{"tiles":{"material":{"shader":"materials/hills.wgsl"}}}'
MOST=1; want 0 '"met":true' shot tests/tiles/checks/hills.png --compare; MOST=0
want 2 'did you mean `materials/hills.wgsl`' patch level '{"tiles":{"material":{"shader":"materials/hill.wgsl"}}}'
want 2 'did you mean `high`' patch level '{"tiles":{"material":{"uniforms":{"hihg":1}}}}'
want 0 '' restore wall
# Over the wall, from the first block of tiles into the second, and into the pit.
want 0 '' input jump
want 0 '' step 200
want 0 '' input jump
want 0 '' input right --ticks 600
want 0 '"met":true' until 'player.hero.hurt == true' --max 600
want 0 '"met":true' expect 'player.transform_2d.pos.x > 43'
want 0 '"met":true' expect 'player.hero.coins == 4'
want 0 '' record "$T/tiles.json"
want 0 '"same":true' replay "$T/tiles.json"
want 0 '' restore wall
want 0 '' input dig
want 0 '' step 60
want 0 '"met":true' expect 'player.transform_2d.pos.y < 2.81'
# The same with a character: up to the wall, over it and on into the next block of tiles, and into a hole that it digs.
want 0 '' restore wall
want 0 '' patch player '{"body":null,"character":{}}'
want 0 '' step 2
want 0 '"on_floor":true,"on_wall":true' get player.character
want 0 '' input right --ticks 600
want 0 '' input jump
want 0 '"met":true' until 'player.transform_2d.pos.x > 33' --max 400
want 0 '"on_floor":true,"on_wall":false' get player.character
want 0 '' restore wall
want 0 '' patch player '{"body":null,"character":{}}'
want 0 '' step 2
want 0 '' input dig
want 0 '' step 60
want 0 '"met":true' expect 'player.transform_2d.pos.y < 2.81'
want 0 '' restore wall
want 0 '' input cave
want 0 '' step 30
want 0 '"met":true' expect 'player.transform_2d.pos.y < 1.81'
want 0 '' input wrong
want 2 'did you mean `cave`' step 2
want 0 '' restore wall
want 0 '' stop
# A level that changes while the game runs is there after a reload. That is done to a copy of the game.
mkdir -p "$T/w/pkg" "$T/w/demos/tiles" && cp -R pkg/systole pkg/box pkg/bbox3d "$T/w/pkg/" && cp -R tests/tiles/* "$T/w/demos/tiles/"
cd "$T/w" || exit 1
echo 'Workspace { members: ["pkg/*", "demos/*"] }' > workspace.blood; P=demos/tiles
want 0 '' start $P
want 0 '' step 60
want 0 '"met":true' expect 'player.transform_2d.pos.y > 3.79'
sed -i.old 's/"frame": 0, "solid": true/"frame": 0, "solid": false/' $P/assets/level.json
want 0 '' reload
want 0 '' step 60
want 0 '"met":true' expect 'player.transform_2d.pos.y < 2.81'
want 0 '' stop
# Mistakes in such files.
echo '{"version":1,"entities":[{"id":"a","transform_2d":{},"tiles":{"file":"bad.json","map":"man"}},{"id":"b","tiles":{"file":"levl.json"}}]}' > $P/scenes/wrong.json
echo '{ "image": "tils.png", "kinds": { "#": {} }, "maps": { "main": ["#"] } }' > $P/assets/bad.json
want 2 'in `assets/bad.json`, `image`: there is no picture `assets/tils.png`' check $P/scenes/wrong.json
want 2 '"at":"a.tiles.map","message":"there is no map `man`' check $P/scenes/wrong.json
want 2 'there are no tiles `assets/levl.json`' check $P/scenes/wrong.json
echo '{ "image": "tiles.png", "kinds": { "#": {} }, "maps": { "main": ["#?"] } }' > $P/assets/bad.json
want 2 '`maps.main.0`: `?` isn' check $P/scenes/wrong.json
}

prefabs() {
# Scenes that are used as prefabs. The guards of this game have an arm with a lamp, which is a scene again, and a bell.
want 0 '"entities":17,"warnings":[]' check tests/prefabs/scenes/main.json
want 0 '"no_camera"' check tests/prefabs/scenes/guard.json
# Every mistake is told once, in this file and in others.
want 2 'this scene has 6: `camera`, `sun`, `floor`, `guard-1`, `guard-2`, `boss`' check tests/prefabs/scenes/wrong.json
want 2 'the scene has 4 problems' check tests/prefabs/scenes/wrong.json
want 2 '"no_file","at":"prefabs.gone"' check tests/prefabs/scenes/wrong.json
want 2 '`scenes/wrong.json` would be inside of itself' check tests/prefabs/scenes/wrong.json
want 2 '"at":"guard.parts.bel","message":"there is no `bel` in the prefab","hint":"did you mean `bell`?"' check tests/prefabs/scenes/wrong.json

want 0 '"entities":17' start tests/prefabs
want 0 '"parent":"guard-1/arm"' get guard-1/lamp
want 0 '"red"' get boss/lamp/bulb.mesh.color
want 0 '"yellow"' get guard-2/lamp/bulb.mesh.color
want 0 '"met":true' expect 'missing boss/bell'
want 0 '"tick":30' step 30
want 0 '45.0' get guard-1/arm.transform.rot.z
want 0 '"data":0.0' get boss/arm.transform.rot.z
# Each bell lifts the lamp of its own guard.
want 0 '' patch guard-2/bell '{"bell":null}'
want 0 '' input ring --ticks 10
want 0 '' step 10
want 0 '"met":true' expect 'guard-1/lamp.transform.pos.y > 0.9'
want 0 '"met":true' expect 'guard-2/lamp.transform.pos.y == 0'
want 0 '' snapshot before
HASH=$("$S" hash)
want 0 '"id":"guard-3"' spawn guard --pos 0,0.5,3
want 0 '"entities":22' status
want 0 '"deleted":["guard-3","guard-3/arm","guard-3/bell","guard-3/lamp","guard-3/lamp/bulb"]' delete guard-3
want 0 '' input call
want 0 '' input alarm
want 0 '' step
want 0 'found guard-4/lamp/bulb' log
want 0 '"data":"guard-5/lamp"' get guard-5/bell.bell.lifts
want 0 '' restore before
want 0 "$HASH" hash
want 2 '"unknown_field"' patch guard-1/lamp '{"parts":{}}'
want 0 '' input leave
want 0 '' step
want 0 '"met":true' expect 'exists last/lamp/bulb'
want 0 '' step 20
want 0 '' record "$T/prefabs.json"
want 0 '"same":true' replay "$T/prefabs.json"
want 0 '' stop

# In a copy, a prefab and the code change while the game runs.
mkdir -p "$T/w/pkg" "$T/w/demos/prefabs" "$T/w/demos/level-editor" && cp -R pkg/systole pkg/box pkg/bbox3d "$T/w/pkg/" && cp -R tests/prefabs/* "$T/w/demos/prefabs/" && cp -R demos/level-editor/* "$T/w/demos/level-editor/"
cd "$T/w" || exit 1
echo 'Workspace { members: ["pkg/*", "demos/*"] }' > workspace.blood; P=demos/prefabs
want 0 '"entities":17' start $P
want 0 '' step 5
sed -i.bak 's/"yellow"/"green"/' $P/scenes/lamp.json
# What runs stays as it is until the scene is loaded again.
want 0 '"tick":5' reload
want 0 '"yellow"' get guard-1/lamp/bulb.mesh.color
want 0 '' load scenes/main.json
want 0 '"green"' get guard-1/lamp/bulb.mesh.color
want 0 '"red"' get boss/lamp/bulb.mesh.color
sed -i.bak 's/swing: f64 = 90.0/turn: f64 = 90.0/; s/g\.swing/g.turn/g' $P/src/prefabs.blood
want 2 '"boss.guard.swing"' reload
want 0 '"dropped":["guard-1.guard.swing","guard-2.guard.swing","boss.guard.swing"]' reload --drop
want 0 '' step
want 0 '"met":true' expect 'guard-1/arm.transform.rot.z == 1.5'
echo '{ "version": 1, "entities": [{ "id": "pole", "transfrom": {} }] }' > $P/scenes/lamp.json
want 2 '"at":"scenes/lamp.json: pole.transfrom"' check $P/scenes/two.json
want 2 '"at":"scenes/lamp.json: pole.transfrom"' load scenes/two.json
want 0 '"met":true' expect 'exists guard-1/lamp/bulb'
want 0 '' stop
for f in $P/scenes/lamp.json $P/src/prefabs.blood; do cp "$HOME_DIR/tests/prefabs/${f#$P/}" $f; done

# In the level editor, a click on something in a copy means the whole copy, and moving it changes one line.
want 0 '' start demos/level-editor --session places --edit $P
p() { code=$1; text=$2; shift 2; want "$code" "$text" "$@" --session places; }
p 0 '' step 2
p 0 '["camera","sun","floor","guard-1","guard-2","boss"]' get editor.work.things
p 0 '"shown-part"' get guard-2/lamp/bulb
p 0 '' act pick guard-2
p 0 '' step
p 2 "can't be picked" act pick guard-2/lamp
p 0 '' act x 0.5
p 0 '' step
p 0 '' act pick boss
p 0 '' step
p 0 '' act add
p 0 '' step
p 0 '"guard-new"' get editor.work.selected
p 0 '' get guard-new/bell
p 0 '' act save
p 0 '' step 2
p 0 '"Saved"' get editor.work.note
n=$((n+1)); if [ "$(diff "$HOME_DIR/tests/prefabs/scenes/main.json" $P/scenes/main.json | grep -c '^>')" != 3 ]; then bad=$((bad+1)); echo "WRONG: more than the guards changed"; diff "$HOME_DIR/tests/prefabs/scenes/main.json" $P/scenes/main.json; fi
want 0 '"entities":22' check $P/scenes/main.json
# A prefab can be edited by itself. Then the others show the change.
p 0 '' act file scenes/lamp.json
p 0 '' act open
p 0 '' step 2
p 0 '' act pick bulb
p 0 '' step
p 0 '' act y 2
p 0 '' step
p 0 '' act save
p 0 '' step 2
p 0 '' act file scenes/main.json
p 0 '' act open
p 0 '' step 2
p 0 '"y":2.0' get boss/lamp/bulb.transform.pos
want 0 '' record "$T/places.json" --session places
want 0 '"same":true' replay "$T/places.json" --session places
want 0 '' stop --session places
}

case "$1" in coins|meteors|climb|particles|pictures|made|blocks|solid|tiles|models|copies|materials|trouble|files|reload|parts|menu|keys|graphite|words|sounds|prefabs|players|editor) "$1";; busy) exec tests/busy.sh;; *) echo "parts: coins, meteors, climb, particles, pictures, made, blocks, solid, tiles, models, copies, materials, trouble, files, reload, parts, menu, keys, graphite, words, sounds, prefabs, players, editor, busy"; exit 2;; esac
echo "$1: $n commands, $bad wrong"
[ $bad = 0 ]
