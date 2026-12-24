# Systole

A small 2D and 3D game engine in [Blood](https://blood-lang.org), built for coding agents. Scenes are JSON, game code is ordinary Blood, and everything can be run and checked with commands.

> **Experimental, and only for Macs with Apple silicon.** Systole has only been tested on one Mac, with an M2 Pro. Linux, Windows and browsers don't work yet. Blood itself is pre-alpha, and scenes, commands and game code may change from one version of Systole to the next.

[API.md](API.md) lists the functions that games need. [DESIGN.md](DESIGN.md) explains how it all works, what is built and what comes next.

| Folder | What is in it |
|---|---|
| `systole/pkg` | The engine: `systole` (scenes, ticks, interfaces), `box` and `bbox3d` (physics), `view` (pictures), `type` (fonts), `sound`, `cli` (the command) |
| `systole/bgpu` | A fixed copy of [bgpu](https://github.com/Joseluk/bgpu), which draws |
| `systole/demos` | The coin game, a flat game with meteors to shoot, a small level editor, a courtyard with every effect on to start from, and Intel's Sponza |
| `systole/tests` | Tests that use the real command, and `frames.py`, which measures how fast a game is drawn |

## Getting started

Systole needs Blood **0.0.22** exactly. [Blood's installer](https://github.com/anomalyco/blood) puts it into `~/.blood`:

```bash
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh --version 0.0.22
```

`workspace.blood` names this version too, so inside this repository Blood uses it even if you install a newer one later. Then, from the top of the repository:

```bash
cd systole
export PATH="$HOME/.blood/bin:$PWD/bin:$PATH"
mkdir -p bin && blood build systole_cli.main -o bin/systole
systole start demos/coins --window
```

The window opens paused. `systole play` lets the game run with the keyboard, and `systole stop` ends it. `systole help` lists the commands. The end of section 14 of the design says how to run the tests.

## Make your own game

A game is a folder of its own, outside this repository. This one has a cube that moves with the arrow keys. Use the same terminal as above, so that `blood` and `systole` are on the PATH.

```text
my-game/
  package.blood
  project.json
  scenes/main.json
  src/game.blood
```

`package.blood` names the exact versions of Blood and of the engine. Put the output of `git rev-parse HEAD`, run in your copy of Systole, in place of `<commit>`:

```text
Package {
    name: "my_game"
    src: "src"
    entry: "my_game.main"
    toolchain: "0.0.22"
    caps: [.Stdio]
    deps: [Dep { name: "systole", source: .Git { url: "https://github.com/gensprite-org/systole.git", rev: "<commit>", path: "systole/pkg/systole" }, caps: [.Stdio] }]
}
```

`project.json` has the window, the first scene and the keys:

```json
{
  "title": "My game",
  "width": 1280,
  "height": 720,
  "scene": "scenes/main.json",
  "actions": { "left": ["left", "a"], "right": ["right", "d"] }
}
```

`scenes/main.json` says what is in the world. `mover` is a component that the game adds itself:

```json
{
  "version": 1,
  "entities": [
    { "id": "camera", "transform": { "pos": { "y": 4, "z": 10 } }, "camera": { "look_at": "floor" } },
    { "id": "sun", "transform": { "rot": { "x": -50, "y": 30 } }, "light": { "kind": "sun" } },
    { "id": "floor", "transform": { "pos": { "y": -0.5 } }, "mesh": { "shape": "cube", "size": { "x": 12, "y": 1, "z": 6 } } },
    { "id": "player", "transform": { "pos": { "y": 0.5 } }, "mesh": { "shape": "cube", "color": "red" }, "mover": { "speed": 5 } }
  ]
}
```

`src/game.blood` has that component, and what happens in every tick. There are 60 ticks in a second:

```blood
namespace my_game

/// Moves left and right with the keys, by this many meters per second.
@derive(Copy, std.Json, systole.Part) @std.Json(deny_unknown_fields)
pub struct Mover { speed: f64 }

/// The components this game adds to the built-in ones.
@derive(std.Json, systole.Part) @std.Json(deny_unknown_fields)
pub struct Parts {
    @std.Json(omit_empty) mover: Option<Mover> = .None
}

pub fn tick(mut w: systole.World<Parts>, input: systole.Input, mut cmd: systole.Commands) {
    let way: f64 = 0.0
    if input.is_held("right") { way += 1.0 }
    if input.is_held("left") { way -= 1.0 }
    for i in 0..w.entities.len() {
        if w.entities[i].game.mover is .Some(m) { systole.change(mut w.entities[i].transform) { t => t.pos.x += way * m.speed / 60.0 } }
    }
}

pub fn main() -> u8 needs { std.sys.Stdio } { systole.run<Parts>(tick) }
```

Then, in `my-game`, fetch the engine once and start the game:

```bash
blood pkg lock
systole start .
systole play
```

`systole stop` ends it. `blood pkg lock` writes `package.lock`, which belongs in your repository. Run it again whenever you change `<commit>`, and build `bin/systole` from the same version.

A coding agent plays the same game without a window or a clock. `input` holds a key for the next ticks, and `step` lets them pass:

```bash
systole start .
systole input right --ticks 60
systole step 60
systole expect "player.transform.pos.x > 4.9"
systole shot moved.png
systole stop
```

`systole schema` lists every component and field. The [API](API.md) lists the functions, and sections 4 to 6 of the [design](DESIGN.md) explain scenes, components and game code. Two slightly larger games to copy from are `systole/demos/coins`, in 3D with physics, and `systole/demos/meteors`, which is flat and uses the mouse.

## Licenses

Systole is under the [MIT license](LICENSE). bgpu, bbox3d and the parts of Box2D are the work of others, also under the MIT license. Their license files, and the notices of what they include, are beside their code.
