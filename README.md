# Systole

A small 2D and 3D game engine in [Blood](https://blood-lang.org), built for coding agents. Scenes are JSON, game code is ordinary Blood, and everything can be run and checked with commands.

[DESIGN.md](DESIGN.md) explains how it works, what is built and what comes next.

| Folder | What is in it |
|---|---|
| `systole/pkg` | The engine: `systole` (scenes, ticks, interfaces), `box` and `bbox3d` (physics), `view` (pictures), `cli` (the command) |
| `systole/bgpu` | A fixed copy of [bgpu](https://github.com/Joseluk/bgpu), which draws |
| `systole/games`, `systole/demos` | The coin game, a small level editor, a courtyard with every effect on to start from, and Intel's Sponza |
| `systole/tests` | Tests that use the real command, and `frames.py`, which measures how fast a game is drawn |
| `pictures` | Pictures made with the examples of bgpu |

## Getting started

So far it has only been tested on a Mac with an M2 Pro. It needs Blood **0.0.22** exactly. Unpack `blood-0.0.22-macos-arm64.tar.gz` from [Blood's releases](https://github.com/anomalyco/blood/releases) into `blood-toolchain/`, then:

```bash
cd systole
export PATH="$PWD/../blood-toolchain:$PWD/bin:$PATH"
mkdir -p bin && blood build systole_cli.main -o bin/systole
systole start games/coins --window
```

`systole help` lists the commands. The end of section 14 of the design says how to run the tests.

## Licenses

bgpu, bbox3d and the parts of Box2D are under the MIT license. Their license files are beside their code.
