# Systole

A small 2D and 3D game engine in [Blood](https://blood-lang.org), built for coding agents. Scenes are JSON, game code is ordinary Blood, and everything can be run and checked with commands.

> **Experimental.** It runs on Macs with Apple silicon, and on Linux and Windows on x86-64. People have only played it on one Mac (M2 Pro) and one Linux PC (Hyprland, Radeon). On Windows only automatic tests have run, on a computer without a graphics card or speakers. In browsers, automatic tests have run in Chromium, and one game in Chrome on that Linux PC. Nobody has tried Firefox or Safari. Blood itself is pre-alpha, and scenes, commands and game code may change from one version of Systole to the next.

[API.md](API.md) lists the functions that games need. [DESIGN.md](DESIGN.md) explains how it all works, what is built and what comes next.

| Folder | What is in it |
|---|---|
| `systole/pkg` | The engine: `systole` (scenes, ticks, interfaces), `box` and `bbox3d` (physics), `view` (pictures), `type` (fonts), `sound`, `pad` (gamepads), `web` and `printed` (browsers), `cli` (the command) |
| `systole/bgpu` | A fixed copy of [bgpu](https://github.com/Joseluk/bgpu), which draws |
| `systole/web` | What makes a page for browsers out of a game |
| `systole/demos` | The coin game, a flat game with meteors to shoot, a world of blocks to dig and build in, a small level editor, a course with stairs, slopes and a lift to climb, a courtyard with every effect on to start from, trees and grass in the wind with shaders of their own, and Intel's Sponza |
| `systole/tests` | Tests that use the real command, and `frames.py`, which measures how fast a game is drawn |

## Getting started

On a Mac or on Linux, this installs Systole:

```bash
curl -fsSL https://github.com/gensprite-org/systole/raw/main/install.sh | sh
```

This puts `systole` into `~/.systole` and adds it to the PATH. If you don't have Blood **0.0.26**, the exact version that Systole needs, it also installs that into `~/.blood`. Run it again to update. To remove Systole, delete `~/.systole` and the line that the installer added to your shell's settings.

- A Mac needs macOS 15 and Apple's command line tools (`xcode-select --install`).
- Linux has to be as new as Ubuntu 24.04 or Debian 13 (glibc 2.38). It needs Clang 16 or newer, lld, git and curl from your distribution's packages, and a graphics driver with Vulkan.

On Windows 10 or 11, run this in PowerShell:

```powershell
irm https://github.com/gensprite-org/systole/raw/main/install.ps1 | iex
```

It needs Git, LLVM and Microsoft's C++ build tools, and says how to install the ones that are missing. Systole goes into `%LOCALAPPDATA%\Programs\Systole`, and Blood into `Blood` next to it. To remove Systole, delete its folder and its entry in your PATH.

Then, in a new terminal, make a game and play it:

```bash
systole new my-game
systole start my-game --window
systole play
```

It has a cube that moves with the arrow keys or the left stick of a gamepad. The window opens paused, and `systole play` lets the game run. `systole stop` ends it, and `systole help` lists all commands.

## Your game

`systole new` makes these files:

| File | What is in it |
|---|---|
| `package.blood` | The versions of Blood and of the engine that the game is built with |
| `package.lock` | What exactly was fetched for that. It belongs in your repository. |
| `project.json` | The window, [what it shows in other shapes](DESIGN.md#windows-of-other-shapes), the first scene and the keys |
| `scenes/main.json` | What is in the world |
| `src/game.blood` | The game's code |
| `AGENTS.md` | What coding agents read first: links to the documentation for this version of the engine, and how to try a change. If the folder has one already, it stays as it is. |

This is the scene. `mover` is a component that the game adds itself:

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
namespace game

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

A coding agent plays the same game without a window or a clock. `input` holds a key for the next ticks, and `step` lets them pass:

```bash
cd my-game
systole start .
systole input right --ticks 60
systole step 60
systole expect "player.transform.pos.x > 4.9"
systole shot moved.png
systole stop
```

To give the game to others, export it:

```bash
systole export my-game
```

This makes a folder in `my-game/dist` that people can play without installing anything. It works on computers like yours: export on Windows for Windows, on a Mac for Macs, and on Linux for Linux. With `--web` it makes a [page for browsers](#in-a-browser) instead. "Exported games" in section 9 of the [design](DESIGN.md) says what is in the folder and what players need.

After an update of Systole, `systole --version` shows its version and the one of Blood that it needs. In the game's `package.blood`, set the engine's `tag` to the first and `toolchain` to the second. Set the tag in the links of `AGENTS.md` too, and run `blood pkg lock` in the game's folder.

Every scene can also be a prefab in others, as in Godot: name its file in `prefabs`, and use it as often as you like. [Prefabs](DESIGN.md#prefabs) in the design shows how.

`systole schema` lists every component and field. The [API](API.md) lists the functions, and sections 4 to 6 of the [design](DESIGN.md) explain scenes, components and game code. Four slightly larger games to copy from are `systole/demos/coins`, in 3D with physics, `systole/demos/climb`, where [somebody walks](API.md#characters) up stairs and rides on a lift, `systole/demos/meteors`, which is flat and uses the mouse, and `systole/demos/blocks`, a world of blocks in the first person whose [meshes are made in code](API.md#meshes-made-in-code).

## In a browser

```bash
systole start my-game --web
systole play
```

This starts the game in a tab of your browser instead of on your computer, and the tab is its window. You work with it as with any other game: `systole reload` puts new code into the running game, and `step`, `input`, `get`, `shot`, `record` and all other commands do the same as always. If you close the tab, `systole window` opens it again, and the game goes on where it was.

To give the game to others, export it as a page:

```bash
systole export my-game --web --serve
```

This makes a page in `my-game/dist/my-game-web` that plays the game, without a change to its code. `--serve` then shows it on <http://localhost:8000>, or at the address that the command prints, until you press Ctrl+C. To give the page to others, put the folder on any web server with https: browsers offer WebGPU, which the page draws with, only there and on `localhost`.

A Mac needs `brew install llvm lld` for both, because Apple's tools can't make WebAssembly.

A game can do the same in a browser as on a computer, and use other Blood packages, too. These things differ:

- Browsers play sound and give a game the mouse only after a click in the page.
- A page loads the whole game before it begins, so large `assets/` keep players waiting.
- What an exported game saves with `cmd.remember` stays in the player's browser. If they delete the site's data, it is gone.
- `cmd.log` writes to the browser's console, and so does `dbg` with `start --web`.

It has been tested in Chromium without a graphics card, and in Chrome on Linux with one. Nobody has tried Firefox or Safari.

## With others

Several people can play a game at their own computers, or in browsers. A game made for [several players](API.md#several-players) needs no more code for that:

```bash
systole host my-game --lan
systole join ws://192.168.1.20:4000 my-game --window
```

The first command opens a room, and the second one joins it from another computer in the same network. [Rooms](DESIGN.md#rooms) in the design says how to play over the internet, how it works, and what it can't do.

## Work on the engine

To build `systole` from this repository instead, install Blood 0.0.26 with [its own installer](https://github.com/anomalyco/blood):

```bash
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh --version 0.0.26
```

On Linux, Blood also needs Clang 16 or newer and lld, from your distribution's packages. On Windows, Blood has `tools/install/install.ps1`, the program has to be called `bin/systole.exe`, and the commands below work in Git Bash.

`workspace.blood` names this version too, so inside this repository Blood uses it even if you install a newer one later. Then, from the top of the repository:

```bash
cd systole
export PATH="$PWD/bin:$HOME/.blood/bin:$PATH"
mkdir -p bin && blood build systole_cli.main -o bin/systole
systole start demos/coins --window
```

With a `systole` that was built this way, `systole new` makes games that use the engine of your last commit, which has to be on GitHub. Set `SYSTOLE_ENGINE` to the address of your fork if you have one.

The end of section 14 of the design says how to run the tests and how to make a release.

## Licenses

Systole is under the [MIT license](LICENSE). bgpu, bbox3d and the parts of Box2D are the work of others, also under the MIT license. The letters of the theme `graphite` are made from IBM Plex, under the [SIL Open Font License](systole/pkg/view/LICENSE-IBM-Plex). Their license files, and the notices of what they include, are beside their code.
