# Systole design

Systole (SIS-tuh-lee) is a small 2D and 3D game engine in Blood, built so that coding agents can make, run and check games without a person at the screen.

Status, 24 December 2026: steps 1 to 6 of section 12 are built and tested on a Mac: scenes, commands, code reloading, physics, pictures and a window, interfaces, parts for editors, and all data as components. It also runs on Linux and Windows. Since 26 December 2026 games also run in browsers, and since 29 December 2026 several people can play together. Next come better pictures (section 10).

Systole is the part of a heartbeat that pushes blood forward. Here, every tick is one beat that moves the world on. The command is `systole`, always written in full, because a short form like `sys` could clash with other tools.

## 1. The idea

- **Scenes are data.** A level is a JSON file of entities. Agents build levels by editing it, without compiling.
- **Game code is ordinary Blood.** One `tick` function changes the world. There is no separate scripting language.
- **The engine owns the loop.** An agent can pause, step, rewind and replay any game.
- **The API is small and flat**, in the spirit of raylib: plain functions, few concepts, examples as documentation.
- **Everything an agent needs to see is text first**, with pictures when text isn't enough.

### Not in scope

One big editor that does everything (section 11 describes parts for small ones instead), systems for one kind of game such as character animation or city generation (a game or a demo can build those from the parts), an ECS with queries and a scheduler, and running untrusted game code. Game code is compiled and trusted like any other program.

## 2. Main decisions

| Decision | Reason |
|---|---|
| An entity is one struct with optional components | "Has a mesh and health" is two `if`s. An entity can be read, saved and changed as one piece of JSON. |
| Entities have text IDs, such as `coin-3` | Agents, scene files and game code all use the same name for the same thing. |
| Unknown fields are errors | By default Blood skips a misspelled component without a word. We turn that off everywhere. |
| Your game and `systole` are separate programs | See section 3. |
| bgpu draws | It already covers Metal, Vulkan and Direct3D 12 in Blood. We keep a fixed copy in the project. |
| Physics is written in Blood: bbox3d for 3D, and our own port of Box2D for 2D | Both follow engines that are proven in many games. No C code is left in a game, so a game needs no special permission for it, and there is one language to read and debug. |
| Interfaces are part of the scene, styled with Tailwind classes | Agents already know both HTML-like trees and Tailwind, so there is no new style language to learn. |
| Data goes into components, abilities go through `needs` and `provide` | One place for all data means that saves, replays, commands and editors see everything. Blood checks abilities when it compiles, and a test can provide a fake one. So there are no separate resources, no hidden global variables and no other way of injecting things. |
| The engine only has general parts | An editor, a generator or an animation system for one game belongs to that game. `demos/` shows how to build one. |

So there are two dependencies outside Blood's standard library, both in Blood: bgpu and bbox3d. Both are copied into the project under the MIT license, and nothing is downloaded when building. Our 2D physics is made from parts of Box2D, also under the MIT license.

## 3. Two programs

```text
agent ──commands──▶ SYSTOLE ──ticks, input, changes──▶ GAME
                    sessions, snapshots,               world, your tick,
                    viewer (bgpu)                      physics, no GPU code
person ◀──window──▶         ◀──replies, what to draw──
```

**`systole`** is the engine's own program, built once. It answers the agent, keeps snapshots, and turns descriptions into pixels. It only touches the GPU when a window or picture is needed.

**The game** is your code plus a small engine library. It holds the world, and `systole` starts it, talks to it and restarts it.

Splitting them has four benefits:

1. **Fast edits.** On an M2 Pro, `systole start` or `reload` takes about 2 seconds after an edit to the coin game, building included. Building `systole` itself, with bgpu, takes about 20 to 35.
2. **Safe crashes.** If game code crashes, `systole` keeps running, tells the agent, and starts the game again where it was.
3. **No GPU for most work.** Rules, movement and scoring can be checked without drawing anything.
4. **Safer game code.** Game code has no access to files, the network or the clock. In a room, `systole` is the one that talks to others. It contains no C code, physics included.

The cost is sending a description each frame. It is JSON, which is easy to inspect. With 5,000 moving coins it still manages about 52 frames per second, so there is no binary form yet.

In a browser, the game runs in a worker of the page and the page draws, so the two halves stay apart. Only an exported page has both in one program. The end of section 9 says how.

### Project layout

```text
my-game/
  project.json      title, window size and how it stretches, first scene, input actions, fonts, rooms
  package.blood
  AGENTS.md         what coding agents read first, with links to the documentation
  src/game.blood    your components and tick
  scenes/main.json
  data/             other JSON files, for the game's own editors
  assets/           pictures, models, fonts and sounds
  checks/           recorded agent checks
  .systole/         the built game; made by the engine, safe to delete
  dist/             the exported game; made by `systole export`, safe to delete
```

A game can be in a repository of its own. Its `package.blood` then names the engine's repository and the exact version that it was made with, and `blood pkg lock` writes that down in a lock file:

```text
deps: [Dep { name: "systole", source: .Git { url: "https://github.com/gensprite-org/systole.git", rev: "<commit>", path: "systole/pkg/systole" }, caps: [.Stdio] }]
```

For that to work, `workspace.blood` is at the top of the engine's repository. Blood also doesn't let code from another repository print anything, except in a check that fails. So the engine stops a tick with such a check, whose text says why.

## 4. Scene format

```json
{
  "version": 1,
  "prefabs": {
    "coin": {
      "tags": ["coin"],
      "mesh": { "shape": "sphere", "size": { "x": 0.5, "y": 0.5, "z": 0.5 }, "color": "gold" },
      "collider": { "shape": "sphere", "size": { "x": 0.5, "y": 0.5, "z": 0.5 }, "trigger": true },
      "spin": { "speed": 2 }
    }
  },
  "entities": [
    { "id": "match", "keep": true, "score": { "points": 0 } },
    { "id": "camera", "transform": { "pos": { "y": 5, "z": 10 } }, "camera": { "look_at": "player" } },
    { "id": "sun", "transform": { "rot": { "x": -50, "y": 30 } }, "light": { "kind": "sun" } },
    { "id": "floor", "transform": { "pos": { "y": -0.5 } }, "mesh": { "shape": "cube", "size": { "x": 20, "y": 1, "z": 20 } }, "collider": { "size": { "x": 20, "y": 1, "z": 20 } } },
    { "id": "player", "transform": { "pos": { "y": 3 } }, "mesh": { "shape": "cube", "color": "red" }, "collider": {}, "body": { "friction": 0, "turns": false }, "health": { "hp": 10 }, "walker": {} },
    { "id": "coin", "prefab": "coin", "at": [{ "x": 2, "y": 0.5 }, { "x": 4, "y": 0.5 }, { "x": 6, "y": 0.5 }] },
    { "id": "big-coin", "prefab": "coin", "transform": { "pos": { "x": 9, "y": 1 }, "scale": { "x": 2, "y": 2, "z": 2 } }, "mesh": { "color": "orange" } }
  ]
}
```

| Field | Meaning |
|---|---|
| `version` | Format version. Required. The engine refuses versions it doesn't know. |
| `seed` | Optional. Starting point for `w.random`, 1 by default. The same seed gives the same "random" results in every run, which `replay` depends on. Change it to get a different run. A game that uses no random numbers doesn't need it. |
| `prefabs` | What can be copied, by name: another scene, or a single entity written right here. |
| `entities` | Everything in the level, in order, and also data that isn't a thing, such as the score. Order is kept and is part of the result. |

### IDs

- Every entity needs an `id`. It may use lowercase letters, digits, `-` and `_`. What is inside the copy of a prefab has the copy's ID in front, as in `guard-1/lamp`, and only copies have a `/`.
- IDs are unique within the world. A duplicate is an error.
- Entities spawned while running get `<prefab>-<number>`. The number comes from one counter that is saved with the world and skips IDs already in use, so an ID is never given to a second entity. It starts above the highest number in the scene: after `coin-3`, the first spawned coin is `coin-4`, even if `coin-3` is gone.
- `parent`, `look_at` and your own references all hold an ID. In your own components, use the type `systole.Id` for them: see "IDs in a copy" below.

### Prefabs

As in Godot, **every scene can be a prefab**, and there is no other kind of file for them. Something that is a single entity can also be written right into `prefabs`, like the coin above:

```json
{
  "version": 1,
  "prefabs": {
    "guard": "scenes/guard.json",
    "coin": { "mesh": { "shape": "sphere", "color": "gold" } }
  },
  "entities": [
    { "id": "guard", "prefab": "guard", "at": [{ "x": -4 }, { "x": -1 }] },
    { "id": "boss", "prefab": "guard", "mesh": { "color": "red" }, "parts": { "lamp": { "light": { "color": "red" } }, "bell": null } }
  ]
}
```

`"prefab": "coin"` starts from the template, then merges the entity's own fields over it:

- objects merge field by field
- `null` removes a component
- anything else, including a list, replaces the old value

This is the standard JSON Merge Patch rule (RFC 7386). The `systole patch` command uses the same rule, so there is only one to learn.

`at` makes one copy per position. Above, it creates `coin-1`, `coin-2` and `coin-3`. `at` fills in the position of whichever transform the entity has, so an entity can't have both `at` and a `pos`.

**A scene as a prefab.** `scenes/guard.json` is an ordinary scene. It can be loaded, played and checked by itself:

```json
{
  "version": 1,
  "entities": [
    { "id": "guard", "transform": {}, "mesh": { "shape": "cube" }, "collider": {}, "body": {}, "health": { "hp": 3 } },
    { "id": "lamp", "parent": "guard", "transform": { "pos": { "x": 0.9 } }, "light": { "kind": "point" } },
    { "id": "bell", "parent": "guard", "transform": { "pos": { "y": 0.7 } }, "mesh": { "shape": "sphere" } }
  ]
}
```

- Exactly one of its entities has no `parent`. That is the root, as in Godot. A copy is this root, so `boss` above has the health, and its own fields go over those of the root. A level usually has many entities without a `parent`. To use it as a prefab, add one that the others belong to, such as `{ "id": "room" }`.
- Everything else comes along: `guard-1`, `guard-1/lamp`, `guard-1/bell`, `guard-2`, and so on. Commands and conditions use these names like any others: `guard-1/lamp.light.color`.
- `parts` says what is different inside of one copy, by the names in the prefab and with the same rule for merging. `null` leaves something out, together with what belongs to it. To add something, write an entity with `"parent": "boss"`.
- A copy with `"keep": true` is kept with everything in it when another scene is loaded.
- Deleting a copy deletes all of it, because everything in it has the root as a parent, or something else in the copy.
- A scene that is a prefab can have prefabs itself. The lamp of a guard is then `guard-1/lamp`, and its bulb `guard-1/lamp/bulb`. If the root has a `prefab`, the scene is that one with something added or changed, as with an inherited scene in Godot.
- Only the file's `prefabs` and `entities` count. A copy doesn't bring the `seed`, and game code can only spawn what is in the `prefabs` of the scene that it runs in.
- The files have to be in `scenes/`. If one changes, `systole load` uses the new one. What is in the world already stays as it is, also after `systole reload`.
- An entity with a `body` can't have a parent, so only the root of a prefab can have one. A pile of loose crates can't be a prefab yet.

**IDs in a copy.** In a copy, whatever leads to something in the prefab leads to the same thing in the copy: `parent`, `look_at`, everything an interface shows, changes or works on, and each `systole.Id` in your own components. What leads to something that isn't in the prefab stays as it is. A plain text also stays, because the engine can't know that it is an ID:

```blood
pub struct Bell { lifts: systole.Id = systole.Id {} }
```

In a scene this is written like any text: `"bell": { "lifts": "lamp" }`. If there is no such entity, `check` gives a warning, not a mistake, because it may come later. What a scene writes on a copy or in its `parts` is about its own entities, so there it says `"guard-1/lamp"`.

### Units and directions

- Distances are in meters, angles in degrees, time in seconds.
- Coordinates are right-handed: x is right, y is up, and an unrotated camera looks toward -z.
- In 3D, `rot` turns around y, then x, then z, each time around the entity's own axes as already turned. So y turns a camera left or right, and x then tilts it up or down.
- 2D games use the same world: x is right, y is up, and a higher `layer`, which is simply z, is drawn in front. They use an `orthographic` camera.

### Checking

`systole check` and `systole load` apply the same rules and list every problem they find, not just the first:

- unknown or misspelled fields, wrong types, missing required fields
- an entity that is in 2D and in 3D, and a component of the game with a name that the engine uses
- anything in the form from before step 6 of section 12, such as `state` or a `pos` outside `transform`, with how to write it now
- duplicate IDs, unknown prefabs, `parent` or `look_at` that points nowhere, parent loops
- prefabs whose scene isn't there, has several roots, or is inside of itself
- picture files that don't exist, and mistakes in files with places for `copies` or with `tiles`, with the row
- models that don't exist or can't be read, for drawing and for `mesh` colliders
- shaders that don't exist or have a mistake, with its line, and values that don't fit their uniforms
- in interfaces: unknown Tailwind classes, conditions and paths that lead nowhere, and controls without a name
- no camera (a warning, because a game can run without one). A scene with only an interface needs none.

Each problem names the entity and field:

```json
{ "code": "unknown_field", "at": "player.healht", "message": "there is no field `healht`", "hint": "did you mean `health`?" }
```

If it is in a scene that is used as a prefab, that comes first, as in `scenes/guard.json: lamp.lihgt`. Then it is listed once, not again for every copy.

### Snapshots

A snapshot is the same format with everything filled in, plus `tick`, `next_id`, the random number state, the actions and keys being held, the keys that the player has chosen, what the interface is in the middle of, and how things press on each other. Prefab copies are written out in full, and the prefabs themselves are kept so that spawning still works. One that is a scene becomes the list of its entities, so a snapshot or a recording doesn't need the file. Snapshots live in the session's memory and end with it. They are for saving and restoring a run; the scene file remains the thing you edit.

## 5. Built-in components

### On every entity

| Field | Type | Default | Meaning |
|---|---|---|---|
| `id` | text | required | See IDs |
| `parent` | ID | none | Moves with the parent. Deleting a parent deletes its children. |
| `tags` | list of text | empty | Labels for finding things |
| `visible` | true/false | true | Hides it and its children; game code and physics still see them |
| `keep` | true/false | false | Stays when game code loads another scene, unless that scene has an entity with the same ID |

Everything else is a component, and all of them are optional. A game's own components are written next to the built-in ones.

### Where something is

An entity has one of these, or neither:

| Component | Fields |
|---|---|
| `transform` | `pos` x, y, z; `rot` x, y, z in degrees; `scale` x, y, z |
| `transform_2d` | `pos` x, y; `rot`, a single number in degrees; `scale` x, y; `layer`, where a higher one is drawn in front |

```json
{ "id": "rock", "transform": { "pos": { "x": 2, "y": 1, "z": -4 } }, "mesh": { "shape": "cube" } }
```

```json
{ "id": "hero", "transform_2d": { "pos": { "x": 2, "y": 1 }, "rot": 15, "layer": 3 }, "sprite": { "image": "hero.png" } }
```

```json
{ "id": "menu", "ui": { "items": [] } }
```

- Positions, turns and sizes are relative to the parent. What is left out is 0, and 1 for `scale`.
- Godot also has nodes without a transform, with a 2D one and with a 3D one. Bevy has one optional transform for both, and uses its z for the drawing order in 2D. Two kinds are clearer in a scene file, and a mistake such as tilting a 2D sprite around x can be reported.
- Both kinds live in the same world, so a 2D label can hang in a 3D scene.
- Something that has to be somewhere, which is a `mesh`, `model`, `copies`, `sprite`, `tiles`, `particles`, `text`, `camera`, `light`, `collider`, `body`, `character` or a `sound` with a `range`, gets a `transform` with the defaults if it has neither. That also holds for what a tick adds.
- A `parent` without a transform moves nothing; its children stay where they are. It can still hide and delete them.
- `physics` moves things with a `transform`, and `physics_2d` those with a `transform_2d`. They don't feel each other.

### Data that exists once

A score or a setting is a component on an ordinary entity:

```json
{ "id": "match", "keep": true, "score": { "points": 0 }, "settings": { "volume": 0.6 } }
```

- `get`, `patch`, `list`, conditions and interfaces work the same for all data: `match.score.points`.
- In game code, `w.only("score")` finds the one entity that has this component. If there are none or two, the tick stops with a clear message instead of picking one. `w.find_only` leaves that decision to you.
- `version`, `seed` and `prefabs` are at the top of the file, because they describe the file and the run, not something in the world. The tick, held keys and random numbers of a running world are there too.

### Optional components

**`mesh`: a 3D shape**

| Field | Default | Meaning |
|---|---|---|
| `shape` | required | `cube`, `sphere`, `plane` or `cylinder` |
| `size` | 1, 1, 1 | Full width, height and depth |
| `color` | `white` | A basic color name, `#rrggbb` or `#rrggbbaa` |
| `texture` | none | A PNG in `assets/` |
| `tiles` | 1, 1 | How many times the texture is repeated across it |
| `unlit` | false | Ignores lights |
| `glow` | false | Adds its light to what is behind it instead of hiding that, like a beam in the air. Nothing shines on it, and it throws no shadow. |
| `fogless` | false | Can be seen through the `fog`: the sky, the lights of a city, a lamp |
| `shadows` | `full` | `cast` only throws them, `receive` only gets them, `off` does neither |
| `surface` | `simple` | `full` gives it a dull shine, like stone or paint |
| `material` | none | A shader that the game wrote: `{ "shader": "materials/toon.wgsl", "uniforms": { "steps": 3 } }`. See [Your own materials](API.md#your-own-materials). |

**`model`: a 3D model from a file**

| Field | Default | Meaning |
|---|---|---|
| `file` | required | A `.glb` or `.gltf` file in `assets/` |
| `color` | `white` | Multiplied with the model's own colors |
| `unlit`, `glow`, `fogless`, `shadows` | false, false, false, `full` | As for a `mesh` |
| `surface` | `simple` | `simple` only uses the colors of its materials. `full` also uses their bumps, roughness, metal and glass. |
| `material` | none | A shader that the game wrote, as for a `mesh`, for all of it |
| `materials` | none | The same for single materials of the file: `[{ "of": "Leaves", "shader": "materials/tree.wgsl", "uniforms": {} }]` |
| `hide` | none | Names of bones and materials that aren't shown. What hangs on a hidden bone is hidden too, such as a guitar. A wrong name is answered with those that exist. |
| `paint` | none | Other pictures for its materials, such as another face: `[{ "material": "Face", "picture": "faces/angry.png" }]` |
| `turns` | none | Bones that are turned on top of what the clip does, such as a head that looks up: `[{ "bone": "Head", "rot": { "x": 20 } }]`, in degrees around the bone's own axes |

glTF is the only format, because Blender and most other programs can write it. Read are shapes, their colors and PNG pictures, bumps, roughness, metal, glass, glow, clear and cut-out parts, skeletons, and clips that move, turn or size things. A file with something that can't be drawn, such as compressed shapes, JPEG pictures or bare lines, is refused when the scene is checked, with the reason.

**`copies`: many copies of models that stand still**, such as the plants and stones of a forest

| Field | Default | Meaning |
|---|---|---|
| `file` | required | A JSON file in `assets/` with the models and the places, such as `forest.copies.json` |
| `color`, `fogless`, `shadows`, `surface` | `white`, false, `full`, `simple` | As for a `model`, for all copies |
| `material`, `materials` | none | Shaders of the game, as for a `model`: one for everything, or for each material with the name `of` in any of the models |

```json
{ "id": "undergrowth", "copies": { "file": "forest.copies.json", "shadows": "receive" } }
```

The world only has this component, never the places. So 10,000 copies cost a tick, a snapshot, a fingerprint and the description of a picture no more than 10 do. The entity's transform moves all of them together, and lights with `only_on` and `not_on` go by its tags. The file is made for scripts to write:

```json
{ "kinds": [
    { "models": [{ "file": "spruce.glb", "until": 28 }, { "file": "spruce-far.glb", "until": 90 }] },
    { "models": [{ "file": "fern.glb", "until": 26 }] } ],
  "places": [
    [0, 1.5, 0.2, -8, 0, 140, 0, 1.1],
    [1, 3, 0, -6.5, 0, 20, 0, 0.8] ] }
```

- **A place is a row of 8 numbers:** which kind it is, counted from 0; x, y and z; how it is turned around x, y and z, in degrees and in the same order as `rot`; and its size, where 1 is that of the model. Messages about a row count from 0 too: `places.17` is the 18th.
- **The `models` of a kind go from near to far.** Each is for copies that are less than `until` meters away from the camera. Farther away than the last `until`, a copy isn't drawn and throws no shadow. A kind has 1 to 8 of them. Models for far away aren't made automatically.
- **Nothing pops.** For the last 4 meters before an `until`, a copy is shown partly as the one model and partly as the next one, dot by dot, and so is its shadow. If a model is for less than 8 meters, half of its way is used for that. With `steady` in the camera's `effects` the dots blend into each other.
- **Copies have no colliders,** so everything goes through them. What somebody can bump into stays an entity, or gets a few entities with only a `collider`. Game code can [read the places](API.md#copies) for rules of its own, such as which berries are near the player.
- **One copy can't be changed by itself,** and `pick` doesn't find any. Something that moves, is picked up or falls over is an entity with a `model`. So is everything with a skeleton or clips: `systole check` refuses such a model here.
- **A `material` moves all of them,** such as a forest in the wind, and each copy knows where it stands, so they don't all move alike. One for `needles` is for every model in the file that has `needles`. If the model for far away calls them something else, it needs its own entry, or trees stand still from there on.
- `systole reload` reads a changed file again. `systole bake` counts copies as part of the scene, always with their first model.

**`animation`: what a model is doing**

| Field | Default | Meaning |
|---|---|---|
| `clip` | required | The name of one of the model's clips. A wrong name is answered with those that exist. |
| `time` | 0 | Seconds into the clip |
| `speed` | 1 | |
| `once` | false | Stays at the end instead of starting over |
| `before`, `before_time`, `before_once`, `fade`, `fading` | none | What it did before, while that is still mixed in |

Game code uses `play("Walk")`, which goes over from the last clip within 0.2 seconds, `play_once("Jump")` and `w.clip_ended(i)`. All of it is data, so a snapshot in the middle of a step goes on exactly there.

**`sprite`: a flat picture**

| Field | Default | Meaning |
|---|---|---|
| `image` | required | A PNG in `assets/` |
| `width`, `height` | 1, 1 | Size in meters |
| `color` | `white` | Tint |
| `columns`, `rows` | 1, 1 | How a sprite sheet is divided |
| `frame` | 0 | Which cell to show, counted along the rows from the top left |
| `flip_x` | false | Mirrors it |
| `faces_camera` | false | Always turns to the camera |
| `glow` | false | Adds its light to what is behind it, for lamps and sparks |
| `fogless` | false | Can be seen through the `fog` |
| `material` | none | A shader that the game wrote, as for a `mesh` |

**`tiles`: a level made of tiles**

The ground of a platformer, a dungeon, a town. One entity holds a whole level:

```json
{ "id": "level", "transform_2d": {}, "tiles": { "file": "level.json" }, "collider": { "shape": "tiles" } }
```

| Field | Default | Meaning |
|---|---|---|
| `file` | required | A JSON file in `assets/` with the tiles |
| `map` | the first one | Which map of that file |
| `color` | `white` | Tint |
| `material` | none | A shader that the game wrote, as for a `mesh` |
| `changed` | none | The tiles that are not as in the file: `{ "x": 6, "y": 3, "to": "" }`. `w.set_tile` writes them. |

The file has a picture, what each letter stands for, and the level as rows of letters:

```json
{
  "image": "tiles.png", "columns": 4, "rows": 2, "size": 1,
  "kinds": {
    "#": { "frame": 0, "solid": true },
    "o": { "frame": 4 },
    "P": {}
  },
  "maps": {
    "main": [
      "........oo....",
      "..P....####...",
      "##########..##"
    ]
  }
}
```

- **A letter is a kind of tile.** `frame` is the cell of the picture, counted as for a `sprite`. `solid` ones block, if the entity has a `tiles` collider. A kind without a `frame` can't be seen: it marks a place that the game looks for, such as where the player begins. `.` and a space are no tile. A letter can be any single sign, also `é` or `╔`.
- **`size` is how many meters a tile is wide and high.** The lower left corner of the map is where the entity is. Cells are counted from there, from 0: `x` to the right and `y` up. The entity can also be moved, turned and stretched.
- **A sheet needs no edges between its tiles.** Nothing of a neighbor shows, whatever the camera does.
- **What a tile does is up to the game.** It asks for the one at a place, and changes it: see [Tiles](API.md#tiles) in the API. The file stays as it is. The world only remembers what is different, so a snapshot of a large level is small.
- **Tiles look like sprites:** no light falls on them, and dots can be half clear. What has the same `layer` is drawn in the order of the scene, so put the level first, or on a lower layer than who walks there. For something in front of the player use a second entity with another `map`.
- **A `material` sees the level as one thing.** `VERTEX` goes from the lower left corner of the map, in meters, so waves go on from tile to tile. Each tile has four corners that it can move. As with sprites, light falls on tiles only if the material says how.
- **`systole check` reads the file.** It names mistakes by their place: `maps.main.3` is the fourth row from the top.
- **Large levels cost nothing extra.** Only tiles that the camera sees are drawn, and only those near something that moves take part in physics. A tick took as long with 1,000,000 tiles, the most that a map can have, as with 864. A map can be 4,096 tiles wide or high.

As with a [`mesh` collider](#what-colliders-can-be), the file is not in a snapshot or a recording, so an old recording may go another way after a change of the level. The game reads the file again after `systole reload` or `load`.

Not built: platforms that one can jump through from below, slopes, tiles that choose the right edge by their neighbors, tiles that move by themselves, and files of the editor Tiled.

**`particles`: many small pictures that fly and fade**

Sparks, smoke, fire, rain, a trail. One entity holds all of its particles:

```json
{ "id": "smoke", "transform": {}, "particles": { "rate": 14, "life": 3, "speed": 0.9, "sizes": [0.3, 1.3], "colors": ["#6a6a6a90", "#8d8d8d00"] } }
```

| Field | Default | Meaning |
|---|---|---|
| `rate` | 0 | How many come out in a second |
| `burst` | 0 | So many come out at once on the next tick, which sets it back to 0. A game can set it again at any time. |
| `on` | true | If false, nothing new comes out, and what is in the air lives on |
| `stops_in` | 0 | Counts down the seconds until `on` becomes false. 0 is never. |
| `once` | false | The whole entity goes when the last particle is gone, as with a `sound`. It waits for what hangs on it, if that has particles that are there `once`, too. |
| `linger` | false | What is in the air stays when the entity is deleted, such as the smoke of a rocket that hit something |
| `life`, `life_varies` | 1, 0.2 | How many seconds each lives |
| `area` | 0, 0, 0 | The box in which they start, around the entity |
| `direction`, `spread` | up, 40 | Where they fly, as the entity is turned, and how wide the cone is in degrees. 360 is all around. |
| `speed`, `speed_varies` | 1, 0.2 | Meters per second at the start |
| `gravity` | 0 | 1 falls like a `body`, and less than 0 rises |
| `drag` | 0 | How much the air holds them back. With 1, a third of the speed is left after a second. |
| `wind` | 0, 0, 0 | The speed that `drag` brings them to |
| `sway` | 0 | How many meters they drift from side to side, like leaves |
| `attached` | false | They move along with the entity. Otherwise they stay where they came out. Only attached ones stay out of the motion blur of a camera that they hang on. |
| `sizes`, `size_varies` | `[0.2]`, 0.2 | Sizes in meters that each goes through in its life, evenly spread |
| `colors` | `["white", "#ffffff00"]` | The same for its colors, so they fade out unless told otherwise |
| `tints` | none | Each gets one of these on top, such as the colors of confetti |
| `dot` | `soft` | What they look like without an `image`: `soft`, `round` or `square` |
| `image`, `columns`, `rows` | none, 1, 1 | A PNG in `assets/`, and how it is divided |
| `cells` | `life` | `life` plays the cells of the picture in its life, and `random` gives each one of them |
| `rot_varies`, `spin` | 0, 0 | By how many degrees they are turned at the start, and turn per second, at most, to either side |
| `stretch` | 0 | Makes each as much longer as it flies in so many seconds, in the direction that it flies: sparks, rain |
| `glow`, `fogless` | false, false | As for a `sprite` |
| `seed` | 0 | What decides how they differ. With 0 it comes from the entity's ID. |
| `material` | none | A shader that the game wrote, as for a `mesh`. It knows how old each particle is, and a number by chance for each. |

- What ends in `_varies` is a part: with 0.2, each has up to a fifth less or more.
- They are only something to look at. They touch nothing, and no light shines on them, unless their `material` has a `light()`.
- An effect such as an explosion is a prefab with `burst` and `once`. `cmd.spawn("sparks", pos)` is all that a game does for it. One with several kinds of particles, such as sparks and slower smoke, is a scene as a prefab.
- Where a particle is follows from its number and the time, so the world doesn't keep them. It keeps `time`, `born` and `path`, which say when and where they came out. Snapshots, replays and going back in time are exact, and a world with 20,000 particles is as small as one with 20.
- The viewer works out all of them for each picture, at most the newest 20,000 of an entity. All of an entity are drawn where it is among other see-through things, and among each other from far to near.
- `systole frame` lists them as one thing, such as `particles 42`, with the box around all of them.

**`text`: words in the world**

| Field | Default | Meaning |
|---|---|---|
| `value` | required | The text |
| `size` | 0.5 | Letter height in meters |
| `color` | `white` | |
| `font` | `sans` | One of the fonts in `project.json` |
| `weight` | 400 | 700 for bold letters, if the font has several weights |
| `material` | none | A shader that the game wrote, as for a `mesh` |

**`camera`**

| Field | Default | Meaning |
|---|---|---|
| `kind` | `perspective` | Or `orthographic` |
| `fov` | 60 | Vertical angle, for perspective |
| `height` | 10 | Meters visible from top to bottom, for orthographic |
| `near`, `far` | 0.1, 1000 | Closest and farthest distance drawn |
| `look_at` | none | An entity to face. Overrides `rot`. |
| `background` | `#a9c1d6` | The color behind everything, unless there is a `sky` |
| `resolution` | 1 | In how many of the pixels that there are, each way, the world is drawn: 0.7 draws half as many pixels, and makes the picture larger then. At least 0.1. The interface always has all of them. |

The first visible camera in the list is used.

A lower `resolution` is for a graphics card that is too slow for a large window. Game code can change it at any time, such as from a menu: see [API.md](API.md#a-lower-resolution).

**`effects`: what a camera does to its picture.** A list next to the `camera`, done in this order after the world is drawn. Interfaces are drawn afterwards, so they stay as they are.

```json
{ "id": "camera", "transform": {}, "camera": {}, "effects": [{ "kind": "bloom", "strength": 0.6 }] }
```

| Field | Default | Meaning |
|---|---|---|
| `kind` | required | `bloom` lets bright things shine over what is around them. The others need the `camera` curve of `tones`: `steady` makes edges smooth and calm, `motion_blur` blurs what the camera moves past, `vignette` darkens the edges of the picture, and `grain` adds that of film. |
| `strength` | 0.5 | How bright that is |
| `from` | 0.8 | Only what is brighter than this shines, 0 to 1 |
| `reach` | 0.6 | How far it spreads, 0 to 1 |

`from` and `reach` are for `bloom`. With the `camera` curve the order in the list doesn't matter: they are done in the order in which they happen in a camera.

For `motion_blur`, `strength` is the part of the time between two ticks for which the shutter is open: 0.5 is like film, and with 1 it never closes. So a trace is as long on a screen with 120 pictures a second as on one with 60. **Everything leaves the trace of its own way over the screen.** Somebody whom the camera follows stays sharp in front of a world that rushes by, and something that passes a camera that stands still is blurred in front of a sharp one. [Between two ticks](#between-two-ticks) says how that is known, and when it isn't.

**What is attached to the camera always stays sharp,** such as a tool in the player's hand, however it moves there. For that its `parent` is the camera, or something whose parent is, and so on. The world behind glass is blurred as the world is, unless the glass covers more than half of it.

**`light`**

| Field | Default | Meaning |
|---|---|---|
| `kind` | `sun` | `sun` shines along the entity's -z direction; `point` shines all around; `spot` shines in a cone along -z |
| `color` | `white` | |
| `strength` | 1 | |
| `range` | 10 | Reach in meters, for `point` and `spot` |
| `falloff` | 0 | 0 fades evenly up to `range`; 1 to 2 gets weaker with the distance, as real lamps do |
| `angle` | 60 | How wide the cone of a `spot` is, in degrees |
| `edge` | 0.2 | How much of the cone is its soft edge, 0 to 1 |
| `size` | none | For a `sun`, in degrees: its shadows are sharp near what throws them, and get softer farther away. The real sun is half a degree wide. |
| `in_haze` | 0 | For `point` and `spot`: how much the light shows in the scene's `haze`, like the beam of a flashlight in fog. With 1 it is as strong next to the haze in the sun as in nature. With `shadows`, things cut dark streaks into it. |
| `shadows` | false | Throws shadows. At most 4 of the kinds `sun` and `spot` at once, and 24 of the kind `point`. The others shine without. |
| `only_on` | none | A tag. The light shines only on entities that have it, like a lamp that only the actors on a stage need. It makes no difference for `in_haze`. |
| `not_on` | none | A tag. The light leaves out entities that have it. A scene can use 15 tags for this and for `only_on`. |

**`surroundings`: light from everywhere.** One entity has it for the whole scene.

| Field | Default | Meaning |
|---|---|---|
| `top`, `bottom` | from the `sky`, or `#95979e` and `#6f6f79` without one | The light that falls on what faces up, and on what faces down |
| `strength` | 1 | |
| `sky_shadows` | false | Less of it gets to places that see little of the sky, such as those under a roof |
| `inside` | 0.3 | With `sky_shadows`, how much of it is left where nothing of the sky can be seen, 0 to 1. It stands for light that bounces off walls. |

**`sky`: what is behind everything.** One entity has it for the whole scene. Without it there is the camera's `background`. If the scene has no `surroundings`, light comes from the sky.

| Field | Default | Meaning |
|---|---|---|
| `top`, `horizon`, `ground` | `#4f86bf`, `#c9d8e4`, `#6b665e` | Its colors straight up, at the horizon and below it |
| `strength` | 1 | How strongly it lights the scene, if that has no `surroundings`, and how strong its light is in `bounced` |
| `sun` | true | Shows a disc where each light of the kind `sun` comes from |
| `real` | false | Shows what the air makes of the light of the first sun, instead of `top` and `horizon`. Needs the `camera` curve. |
| `clouds` | 0.3 | How much of a `real` sky has clouds, 0 to 1 |

**`corners`: darker corners.** One entity has it for the whole scene. Without it there are none.

| Field | Default | Meaning |
|---|---|---|
| `strength` | 1 | How dark they get |
| `reach` | 0.6 | How near things have to be to darken each other, in meters |

**`tones`: how bright light looks in the picture.** One entity has it for the whole scene. It doesn't change things that are `unlit`, sprites, text or interfaces.

| Field | Default | Meaning |
|---|---|---|
| `exposure` | 1 | Makes the picture brighter or darker, like the exposure of a real camera |
| `curve` | `film` | With `film`, very bright places fade to white. With `none`, or without `tones`, what is too bright is cut off. With `camera`, the picture is finished the way a camera does it: brightness has no limit until the very end. |
| `white` | 16 | With `film`, how many times brighter than a white page something has to be to be as bright as the picture gets |
| `adapts` | 0 | With `camera`, how much the exposure follows how bright the picture is, as eyes do, 0 to 1 |
| `contrast`, `saturation` | 1, 1 | With `camera`: 1 changes nothing |
| `warmth` | 0 | With `camera`: from -1, bluish, to 1, yellowish |

**`fog`: fog.** One entity has it for the whole scene. Without it there is none.

| Field | Default | Meaning |
|---|---|---|
| `color` | `#a9c1d6` | The same as the camera's `background` by default, so that far things fade into it |
| `near`, `far` | 10, 50 | Where it starts, and where nothing can be seen any more, in meters |

**`haze`: air that isn't quite clear.** One entity has it for the whole scene. It shines in the light of the first sun, and in that of lamps with `in_haze`, so beams can be seen between shadows. It needs the `camera` curve of `tones`.

| Field | Default | Meaning |
|---|---|---|
| `amount` | 0.2 | The part of the light that it takes away over 100 meters, 0 to 1 |
| `ground`, `height` | 0, 40 | It is thickest at `ground`, and has a third of that `height` meters farther up |
| `glow` | 0.7 | How much more it shines when looking toward the sun or a lamp, 0 to 0.95 |
| `color` | `#ffffff` | |

**`bounced`: light that bounces from surface to surface.** One entity has it for the whole scene. A red wall makes the shade next to it a little red, and smooth surfaces show what is around them. It needs the `camera` curve too.

| Field | Default | Meaning |
|---|---|---|
| `file` | required | Where `systole bake` keeps it in `assets/`. The name ends with `.light`. |
| `size` | 40, 16, 40 | The box around the entity in which it is known. Outside of it there is the light from `surroundings`. |
| `step` | 2 | It is known at places this far apart, in meters. There are at most 256 each way. |

`systole bake` follows the light through the scene as it is at that moment, and has to be run again after something that stands still, the sun or the sky has changed. Things that move get this light, but don't change it. Until there is a file, the scene looks as it does without `bounced`, and `systole check` says so.

**`collider`: takes up space**

| Field | Default | Meaning |
|---|---|---|
| `shape` | `box` | Or `sphere`, `capsule`, `convex`, `mesh` or `tiles` |
| `size` | 1, 1, 1 | Matches `mesh.size`, so a default cube fits a default box. Multiplied by `scale`. |
| `trigger` | false | Reports touches without blocking |
| `points` | none | The corners of a `convex` one, around the entity |
| `file` | none | The model with the triangles of a `mesh` one. Without it, they are those of the entity's own `model`. |
| `layers` | none | The names of the layers that it is on. Without one it is on `default`. |
| `mask` | none | The names of the layers that it touches. Without one it touches all. |

#### What colliders can be

- A `box` is as large as `size`.
- A `sphere` has `size.x` as its diameter. Like a capsule, it doesn't catch on the edges between the tiles of a floor.
- A `capsule` is a post with round ends, and stands along `y`: `size.x` is how wide it is, and `size.y` how high, with its ends. If it isn't higher than wide, it is a ball. It suits characters: it doesn't catch on the edges between the tiles of a floor. There is no `mesh` of this shape, so draw a model or a `cylinder` with it.
- A `convex` one is wrapped tightly around `points`, like a cloth that is pulled tight. So it has no dents. It takes 4 to 32 points in 3D and 3 to 8 in 2D, in any order. They are multiplied by `size`, so `size` 2, 2, 2 makes it twice as large. This is a ramp:

```json
{ "id": "ramp", "transform": {}, "collider": { "shape": "convex", "points": [{ "z": -1 }, { "x": 4, "z": -1 }, { "x": 4, "y": 2, "z": -1 }, { "z": 1 }, { "x": 4, "z": 1 }, { "x": 4, "y": 2, "z": 1 }] } }
```

Something with dents that moves takes several entities, each with a convex part of it. If it has to move as one, that isn't possible yet, because a body can't have a parent.

- A `mesh` has the triangles of a model, whatever their shape: hills, caves, a whole level. It takes nothing but this:

```json
{ "id": "land", "transform": {}, "model": { "file": "land.glb" }, "collider": { "shape": "mesh" } }
```

- **It never moves by itself.** So it can't have a `body`, and it is only for 3D. Game code can move it, but it doesn't push things then.
- **Only the front of a triangle stops something,** which is the side that glTF calls so. What comes from behind goes through. There is nothing between the triangles, so a mesh can't be a trigger, and what is inside of one is free.
- **A simpler model is better.** What nobody can touch needn't be there. With a `file` such as `"land-solid.glb"` the collider has other triangles than the `model` that is drawn. A model that can move is taken as it is at rest.
- **Nothing catches on the edges between its triangles,** neither balls nor boxes, because neighbors know each other. For that, their corners have to be in the same places.
- **It costs little.** In a game built as usual, a tick with a mesh of 1,154 triangles took 0.15 milliseconds, and one with 100,352 took 0.6. Reading that large one took a third of a second, once.

The world only has the name of the file. `systole` reads it, and the game makes a tree of the triangles that finds those near something. Neither is in a snapshot or a recording, so after a change of the file an old recording may go another way. The game reads the file again after `systole reload` or `load`.

- `tiles` are the solid ones of the entity's [`tiles`](#optional-components), for flat games. They have no `size` of their own and can't have a `body`. Neighbors count as one piece, so nothing catches on the edges between them, and something that touches the ground and a wall touches the level twice. As a `trigger`, the solid ones are touched without blocking.

A `convex` body turns around the middle of its weight, wherever its points are. Its `vel` is the speed of that middle.

#### Layers

A layer is just a name, such as `ground`, `player` or `enemy`. It needs no list anywhere: it is there as soon as a collider is on it. Two things touch if each of them has a layer that is in the `mask` of the other, or the other has no `mask`. So it is enough if one of the two leaves the other out. Here, enemies walk through each other but stand on the ground, and touch the player:

```json
"collider": { "shape": "capsule", "layers": ["enemy"], "mask": ["ground", "player"] }
```

A trigger reports only what it would touch in this way. [Rays](API.md#rays) can be told which layers they hit. These layers have nothing to do with the `layer` of a `transform_2d`, which says what is drawn in front of what.

All masks of a world together can name up to 63 layers. A misspelled name isn't noticed, because any name is allowed.

**`body`: moves under physics**

| Field | Default | Meaning |
|---|---|---|
| `vel` | 0, 0, 0 | Meters per second |
| `spin` | 0, 0, 0 | Degrees per second |
| `gravity` | 1 | Multiplier; 0 floats |
| `bounce` | 0 | 0 stops, 1 bounces back fully |
| `friction` | 0.5 | 0 slides |
| `density` | 1 | Its weight is this times its size |
| `turns` | true | Off, it can't tip over, which is what characters need |

A collider without a body never moves by itself. Things with a body fall, slide, tip over and push each other.

Limits: a `body` can't have a parent, piles stay steady up to about 15 boxes, and nothing moves faster than 600 meters per second.

**`character`: walks, jumps and falls**

A body goes where forces push it. A character goes where the game wants: it stops at walls and slides along them, walks up slopes and steps, and nothing pushes it around. It is what Godot calls `CharacterBody3D` and `CharacterBody2D`, and works with both kinds of transform and with every shape of `collider`, which it needs.

```json
{ "id": "hero", "transform": { "pos": { "y": 0.9 } }, "collider": { "shape": "capsule", "size": { "x": 0.6, "y": 1.8 } }, "character": {} }
```

| Field | Default | Meaning |
|---|---|---|
| `vel` | 0, 0, 0 | Where the game wants it to go, in meters per second |
| `gravity` | 1 | How strongly it falls. Platform games often use 2 or 3. With 0 it flies, or is seen from above, and nothing is a floor to it. |
| `slope` | 45 | The steepest floor that it can stand on, in degrees |
| `step` | 0.3 | The highest step that it walks up and down, in meters |
| `density` | 1 | How hard it pushes things with a `body`: as if it had this `density` itself. 0 pushes nothing. |
| `on_floor`, `on_wall`, `on_ceiling` | false | Written by the engine: whether it stands on something, and whether it ran into something in this tick |
| `floor`, `floor_normal` | none | The ID of what is under its feet, and which way that faces. If there is one and it isn't `on_floor`, that is too steep, and it slides down. |
| `stood` | none | Where its feet were, in the world and on the floor. If the floor moves, it goes along. |

- `physics` and `physics_2d` move it, before all bodies and in the order of the scene. [API.md](API.md#characters) has an example.
- On the ground it is as fast as `vel` says, uphill and downhill too, and `vel.y` is 0. A slope that is too steep is a wall from below. What falls on one slides down.
- It keeps 2 millimeters away from everything. So it never catches on the edges between the tiles of a floor, and stands completely still on slopes.
- **Any floor can move:** the game sets the place of a lift, or of its parent, before it calls `physics`. Who stands on it goes along, also around, but isn't turned. Who jumps off keeps the speed of the floor.
- A door that closes on it pushes it away. Something that it can't get out of, such as a press, ends up in it, and nothing breaks.
- It also walks on the triangles of a [`mesh` collider](#what-colliders-can-be) and on `tiles`, and goes the same way on them as among boxes of that shape. It can't have such a collider itself. On ground with 100,352 triangles, each about 10 centimeters wide, one character took 1.4 milliseconds a tick, and on ground with 1,154 less than 0.2 with everything else.
- What hangs on it, such as a shield with a collider of its own, isn't in its way, but in that of others.
- With a `trigger` for a collider it goes through everything, as a body does.

`demos/climb` is a course with stairs, slopes, a lift, a ferry and crates.

Limits: it can't have a `body` or a `parent`, and stands upright, because up is always `y`. A mesh that is [made in code](#meshes-made-in-code) has no collider, so a game of blocks still walks by itself, as `demos/blocks` does.

**`sound`: something that can be heard**

```json
"sound": { "file": "music/room.ogg", "volume": 0.5, "loops": true }
```

`file` is a WAV or Ogg Vorbis file in `assets/`. `pitch` 2 is twice as fast and as high. `playing` and `time`, in seconds, can be read and changed like everything else. `low_pass` 500 leaves little of what vibrates more than 500 times a second, as if the sound came through a wall.

With a `range` the sound comes from its entity. Without one, like music, it is as loud everywhere:

```json
{ "id": "stream", "transform": { "pos": { "x": 6 } }, "sound": { "file": "stream.ogg", "loops": true, "range": 25 } }
```

- **It is heard from the camera.** Up to a tenth of its `range`, here 2.5 meters, it is as loud as its `volume` says. Farther away it gets softer about as in the open, where twice as far is half as loud, and at the end of its `range` nothing is left.
- **It comes from its side.** The ear on the other side still hears a fifth of it. With an `orthographic` camera, sides are those of the picture, and only what is seen counts, not how far the camera is in front of it.
- **It is worked out for each picture,** so a tick, a snapshot and a fingerprint don't know of it. `systole frame` says for each such sound how much gets to the `left` and to the `right`, from 0 to 1, and leaves out what is too far away. So it can be checked without ears.
- Walls don't stop it. A game can cast a [ray](API.md#rays) and set `low_pass` and `volume`.

Effects need no entity of their own: `cmd.play_sound("sfx/door.wav", 0.8)` plays a file once, and `cmd.play_sound_at("sfx/door.wav", pos, 20.0)` does it at a place, with a range of 20 meters. A name that doesn't exist fails with a hint.

The game only knows which sounds play and how far they are, so it stays repeatable, and `systole frame` lists them. The window mixes them and plays them. Set `SYSTOLE_SOUND` before `systole start` to `off` for silence, or to the name of a WAV file to write down what would be heard instead of playing it. With `--web` there is only `off`, and an exported page has no such setting.

**`seat`: whom something belongs to**

| Field | Default | Meaning |
|---|---|---|
| `number` | 1 | The number of the player, counted from 1 |

Game code steers it with that player's input. A camera or an interface that belongs to a player, itself or by its parent, is only for that player: see [Several players](#several-players).

**`ui`: an interface on the screen**, described in the next section.

### Interfaces

A `ui` is a tree of elements, like HTML, and Tailwind classes say where each one is and how it looks:

```json
{ "id": "shop", "ui": { "show": "data.menu.page == shop", "class": "right-4 top-4 w-64 p-4 gap-2 rounded-xl bg-slate-900", "items": [
  { "kind": "text", "text": "{data.menu.coins} coins", "class": "text-2xl text-amber-300" },
  { "kind": "slider", "id": "volume", "text": "Volume", "value": "data.menu.volume" },
  { "each": "data.menu.shop", "items": [
    { "kind": "button", "id": "buy-{index}", "text": "{item.name}", "class": "hover:bg-blue-600" }
  ] }
] } }
```

| Kind | What it is |
|---|---|
| `div` | Holds other elements, one below the other, or side by side with `flex`. The default. |
| `text`, `image` | Words, which break into lines where they have to, and pictures |
| `button`, `checkbox`, `slider`, `number`, `input`, `choice`, `list`, `color` | Controls |
| `key` | A control that shows the keys of an `action`. After a click, the next key is the one for it. |
| `timeline`, `curve` | Values that change over time, with marks to drag |
| `pick`, `handles`, `outline`, `fly` | Tools that work in the world behind the interface; see section 11 |

| Field | Meaning |
|---|---|
| `class` | Tailwind classes, and the only way to style |
| `id` | The name of a control, for `input.did(id)` and `systole act` |
| `value` | The path of the value that a control shows and changes, such as `match.settings.volume` or `player.transform.pos.x` |
| `show` | A condition, as in section 8. The element is there only while it is true. |
| `each` | The path of a list. `items` are repeated for each `item`, and `{index}` counts them. |
| `options`, `options_from` | What a `choice` or `list` offers |
| `min`, `max`, `step` | Limits of a number |
| `action` | The action of `project.json` that a `key` is about |

`{match.score.points}` in a text or class shows a value of the world. `reveal` on a text says how many of its letters can be seen, like `"reveal": "{talk.speech.letters}"`. The others keep their room, so nothing moves while a text appears.

The classes are those of Tailwind 3 for flexbox, spacing, size, position, text, colors, borders, rounding, opacity and scrolling, with values in brackets such as `w-[120px]`, and with `hover:`, `active:` and `focus:`. The palette is Tailwind's. A class that Systole doesn't have, such as `grid`, `shadow-lg` or `md:flex`, is reported as a mistake with a hint, never silently ignored.

Colors that can be seen through are mixed as in a browser, which looks darker than mixing light.

**Fonts.** `project.json` names them, and `sans` is the one that everything uses at first:

```json
"fonts": { "sans": ["fonts/Rubik.ttf", "fonts/Extra.ttf"], "sans-italic": ["fonts/Rubik-Italic.ttf"], "display": ["fonts/Dela.ttf"] }
```

They are TrueType files in `assets/`, for any alphabet that is written from left to right in single letters. A letter that isn't in the first file is taken from the next. `font-display` chooses a font, `font-bold` a weight, if the file has several, and `italic` the font called `-italic`, or else leaning letters. Beyond Tailwind there are `stroke-4 stroke-red-600` for a line around letters, and `rotate-[-4deg]`, `skew-x-6`, `scale-110` and `scale-x-50` turn any element with all that is in it, but clicks go by where it was before. Letters keep their distance from each other in every pair, because kerning isn't read.

A project that names no fonts gets those of the theme.

**The theme.** It is called `graphite`, and it is how everything looks where its classes say nothing: controls, open lists, marks, and words. It is made for tools: gray and small, with red only for what is chosen, held or typed in, and yellow for danger. Every project has it. `project.json` may say `"theme": "graphite"`, but there is no other. A class always wins over the theme.

Classes can also name a color by what it is for, as in `bg-panel`, `text-dim` or `border-danger/40`:

| Name | For | Color |
|---|---|---|
| `ground` | What is behind panels | `#121010` |
| `panel` | Panels | `#211d1d` |
| `field` | Buttons and boxes with values | `#2a2626` |
| `hover` | What the mouse is over | `#363030` |
| `line` | Borders | `#3b3535` |
| `soft` | A checkbox that is on | `#857b78` |
| `dim` | Captions | `#a59c99` |
| `text` | Words | `#e8e2e0` |
| `value` | Values and headings | `#f4efed` |
| `active` | The border of what is held or typed in | `#e5484d` |
| `selected` | What is behind something chosen | `#5c2328` |
| `danger` | Mistakes, and buttons that delete | `#f2b63c` |

The theme brings its own letters, 13 pixels high at first: `sans` for words and `mono` for the values of controls, for Latin, Greek and Cyrillic alphabets. They are in the program `systole`, so a project needs no files for them. A project that names fonts uses only its own, with its `sans` for values if it has no `mono`. A slider is one block with its number on it.

One thing differs from a browser: the outermost elements are always placed on the screen by `left`, `top`, `right` and `bottom`, from the top left if nothing is said.

### Later

Better light and effects have their own plan in section 10.

## 6. Game code

This section explains the ideas. [API.md](API.md) lists the functions with their arguments.

Your components and one function:

```blood
@derive(Copy, std.Json, systole.Part) @std.Json(deny_unknown_fields)
pub struct Health { hp: i64 }

@derive(Copy, std.Json, systole.Part) @std.Json(deny_unknown_fields)
pub struct Spin { speed: f64 }

@derive(std.Json, systole.Part) @std.Json(deny_unknown_fields)
pub struct Score { points: u64 = 0 }

@derive(std.Json, systole.Part) @std.Json(deny_unknown_fields)
pub struct Parts {
    @std.Json(omit_empty) health: Option<Health> = .None
    @std.Json(omit_empty) spin: Option<Spin> = .None
    @std.Json(omit_empty) score: Option<Score> = .None
}

pub fn tick(mut w: systole.World<Parts>, input: systole.Input, mut cmd: systole.Commands) {
    for i in 0..w.entities.len() {
        if w.entities[i].game.spin is .Some(s) { systole.change(mut w.entities[i].transform) { t => t.rot.y += s.speed } }
        if w.entities[i].id == "player" {
            let vel = w.entities[i].vel()
            vel.x = if input.is_held("right") { 6.0 } else { 0.0 }
            w.entities[i].set_vel(vel)
        }
    }
    for hit in systole.physics(mut w) {
        if hit.is_between("player", "coin") {
            cmd.delete(hit.other)
            systole.change(mut w.entities[w.only("score")].game.score) { s => s.points += 1 }
        }
    }
}

pub fn main() -> u8 needs { std.sys.Stdio } { systole.run<Parts>(tick) }
```

`systole.physics` moves things in 3D. A 2D game calls `systole.physics_2d` instead, which leaves the `layer` of a `transform_2d` alone. A game without physics calls neither. `pkg/box` holds both: `flat/` is the port of Box2D, and `solid.blood` hands 3D things to bbox3d.

In game code, your own components are under `game`, because `Parts` is a type of your own: `e.game.spin`. In scenes, commands and conditions there is no `game`.

`systole.change` changes a component where it is, and does nothing if it isn't there. `pos()`, `rot()`, `scale()` and `set_pos(...)`, `set_rot(...)`, `set_scale(...)` work for both kinds of transform, like `vel()` and `set_vel(...)` for a `body` or a `character`. `e.has("mesh")` tells whether a component is there.

Every component and `Parts` derive `systole.Part`. It tells the engine their fields, which is how `check` and `schema` can list them. Fields can be numbers, true/false, text, lists, optional values, plain enums, and other structs that derive it. Keep the names as they are in Blood: a field renamed with `@std.Json(rename)` isn't recognized.

The world also offers `index_of(id)`, `part(i, name)`, `only(component)`, `tagged(tag)`, `distance(a, b)`, `place(i)` and `is_shown(i)`. The last three take parents into account. Between two flat things, `distance` ignores their layers.

### Order of one tick

1. Input for this tick is fixed. The world looks up which actions the keys are for. Controls write the values they stand for, and what was done to them is in `input.acts`.
2. Your `tick` runs. Physics happens when you call `physics`, and it returns what touched.
3. `cmd` requests are applied in the order they were made: `spawn`, `delete`, `load_scene`, `play_sound`, `play_sound_at`, `log`, `open`, `save`, `remember`, `recall`, `close_window`, `toggle_full_screen`, `bind`, `reset_keys`, `listen`, `save_keys`, `load_keys`.
4. The tick number goes up by one.

If a tick fails, for example because it spawns a prefab that doesn't exist or a position stops being a number, the whole command is undone. Its log messages are kept, since they help to find the cause.

`cmd.load_scene` keeps the tick number, held actions and the player's keys, and every entity with `"keep": true`, so a score survives a change of level. If the new scene has an entity with the same ID, that one is used. Something kept can't have a parent that is gone.

**What a game remembers.** `cmd.remember("place", value)` keeps any JSON value under a name, even after the session has ended, and `cmd.recall("place")` asks for it. The answer comes in the next tick as the act `recalled`, whose value is `{ "name": "place", "value": … }`, with `null` if nothing was kept. The files are in `.systole/saves/SESSION/`, so sessions of the same game don't disturb each other. An exported game keeps them in the player's own folder. A recording keeps the answers that the game got, so replaying it gives the same result and changes no files.

**The window.** `cmd.close_window()` closes it, which pauses the game like closing it by hand and ends an exported one, and `cmd.toggle_full_screen()` fills the screen or goes back. Without a window, both only leave a message in the log. Full screen works everywhere but in X11 windows on Linux. `f11` can be used as a key for it.

`hit.is_between(a, b)` accepts IDs or tags, and `hit.other` is the entity that matched `b`.

`cmd.spawn` and `cmd.delete` wait until step 3 so that the list doesn't change while your loop is going through it. `w.spawn` adds something at once, at the end of the list, and answers its ID. It is for things that need more than a place, such as the speed of a shot.

### Drawing

Anything with a `mesh`, `model`, `sprite`, `text` or `ui` is drawn automatically. An optional second function adds extras, such as a score or debug lines:

```blood
pub fn draw(w: systole.World<Parts>, mut d: systole.Draw) {
    if w.entities[w.only("score")].game.score is .Some(s) { d.label("Score ${s.points}", 16.0, 16.0) }
}

pub fn main() -> u8 needs { std.sys.Stdio } { systole.run_drawn<Parts>(tick, draw) }
```

`d` has `box`, `rounded`, `frame`, `picture`, `label`, `text` and `line` for the screen, `write` and `width_of` for words in one of the project's fonts, and `shape`, `words` and `world_line` for the world.

`draw` can't change the world, so looking at a game never affects it.

### Meshes made in code

A game can also make shapes of its own, such as the ground of a world of blocks. [API.md](API.md#meshes-made-in-code) has the functions, and `demos/blocks` is a game that is made of them:

```blood
d.made("rock ${r.seed}", w.place(i), texture: "stone.png") { s => fill(r, mut s) }
```

**A mesh isn't data of the world; it follows from it.** The world only has what the mesh is made from, here a seed. So snapshots and recordings stay small, `reload` shows what new code makes of the same world, and an agent can change a mesh with `systole patch`. In `demos/blocks` the land follows from a seed too, and a component has the list of blocks that somebody has changed.

**The name is what keeps it fast.** The window tells the game with each picture which meshes it has, and `made` calls `fill` only for others. That works without any state in the game, so `systole shot`, which has none, gets all of them and draws the same picture. It is why a mesh that has changed needs another name. The viewer lets go of a mesh that wasn't in 30 pictures, one after the other.

A mesh may use one tile of a picture for each corner. The shader keeps to that tile, whatever the distance and the angle, so tiles need no edges between them.

Not built: colliders in the shape of a mesh that a game has made. A [`mesh` collider](#what-colliders-can-be) needs a model in a file. `demos/blocks` works out by itself what somebody walks into.

### Windows of other shapes

`width` and `height` in `project.json` are the size that a game is made for. `stretch` says what a window, a tab or an exported page of another size shows, with the names that Godot uses:

```json
"stretch": { "mode": "canvas_items", "aspect": "expand", "scale": 1, "scale_mode": "fractional" }
```

| `aspect` | In a window of another shape |
|---|---|
| `keep` | The picture keeps its shape, with bars beside it in the color of the background. This is the default. |
| `ignore` | The picture is pulled out of shape until it fills the window. |
| `keep_height` | A wider window shows more to the sides. A taller one has bars. |
| `keep_width` | A taller window shows more above and below. A wider one has bars. |
| `expand` | Both, so there are never bars. |

| `mode` | What is made larger |
|---|---|
| `canvas_items` | Everything, drawn as finely as the window can show it. This is the default. |
| `viewport` | A picture that was drawn in the project's own pixels, dot by dot. This is for pixel art. |
| `disabled` | Nothing: a pixel of the game is one of the screen, and a larger window shows more. `aspect` doesn't matter then. |

`scale` from 0.1 to 10 makes the interface and everything else that is measured in pixels larger, but not the world. With `"scale_mode": "integer"` things only get larger by whole numbers, so that all pixels of pixel art are as large.

Whatever a camera shows in a window of the project's shape, it also shows in one that shows more; only with `disabled` a narrow window cuts off its sides. A picture shows at most 8 times as much in each direction, and then has bars.

Interfaces in scenes find their place by themselves, because their classes go by the edges of the picture. In `draw`, `d.width` and `d.height` are the size of the picture, which may now differ from `project.json`. The mouse is always in pixels of that picture.

A window's size can decide what a click hits, so it is a part of the world, and a recording has a `canvas` command wherever it changed. The world hears of it when the game plays. While a game stands still, a window shows as much as it should, but nothing changes in the world. `systole shot FILE --window 2560x1080` shows what a window of any size would, without opening one.

Godot's defaults are others: there `disabled` is the default mode, and its bars are black.

### Input

`project.json` maps keys to named actions, and game code only sees the names:

```json
{ "title": "Coins", "width": 1280, "height": 720, "scene": "scenes/main.json",
  "actions": { "left": ["left", "a"], "right": ["right", "d"], "jump": ["space"] } }
```

The names of keys are

- letters, digits and the signs `` , . / - = ; ' [ ] \ ` ``
- `space`, `enter`, `escape`, `tab`, `backspace`, `shift`, `control`, `alt`
- `left`, `right`, `up`, `down`, `home`, `end`, `page_up`, `page_down`, `insert`, `delete`
- `f1` to `f12`. In a browser, those that no action has stay with the browser.
- those of a [gamepad](#gamepads), such as `pad_a`
- `mouse_left`, `mouse_right`, `mouse_middle`, `wheel_up` and `wheel_down`. A turn of the wheel is down for two ticks, and one that goes on is one press.

`input` offers `is_held`, `was_pressed`, `was_released`, `axis` and `vector` for actions, `pointer` for the mouse, `typed` for letters, and `did(id)` and `act(id)` for controls. `w.sight(width, height)` turns a pixel into a place in the world, see [API.md](API.md#from-the-mouse-to-the-world). A click on the interface doesn't also count as a click in the world. Each `systole input` counts as a new press. People press keys and agents send actions, and the game can't tell the difference.

**Rebinding.** The keys in `project.json` are where a game starts. A player can choose others in a menu, with a control of the kind `key` or with `cmd.listen`, `cmd.bind` and `cmd.reset_keys`, and `cmd.save_keys` keeps them for the next time: see [API.md](API.md#keys-that-the-player-chooses). A choice is part of the world, as `rebound`, with only the actions that differ from `project.json`. So a snapshot has it, and a recording that is replayed uses the same keys. A recording also has the keys of `project.json` at the time, so it can still be replayed when those change.

The world itself turns keys into actions, not the window. So `systole press space` does what the space bar does, also while the game waits for a new key, and a window, a tab and an exported page can't differ.

There are no combinations of keys yet, such as Control and S.

### Gamepads

A gamepad needs no setup: it is there as soon as it is plugged in or connected, also while a game runs. Its buttons are keys, with the names of an Xbox gamepad. On others, the button in the same place has that name, so `pad_a` is always the lowest of the four, and on a PlayStation the cross.

- `pad_a`, `pad_b`, `pad_x`, `pad_y`, `pad_up`, `pad_down`, `pad_left`, `pad_right`
- `pad_left_shoulder`, `pad_right_shoulder`, `pad_left_trigger`, `pad_right_trigger`, `pad_back`, `pad_start`, `pad_home`
- `pad_left_stick` and `pad_right_stick`, for pressing on a stick, and `pad_left_stick_up`, `_down`, `_left` and `_right` for pushing it, the same for the right one

**Sticks and triggers can be down a little.** The world keeps how far, in steps of a hundredth, and `input.strength`, `axis` and `vector` tell it. An action counts as held from half of the way on, and until less than 0.4 is left, so that a stick that is held there doesn't press again and again. Around the middle of a stick, up to 0.15, nothing happens, and from 0.95 on it is at its end.

**It is the same for agents:** `systole press pad_a`, and `systole press pad_left_stick_right --ticks 30 --strength 0.6`. Recordings have what a gamepad did as such presses.

All gamepads of a computer count as one, so two players at one computer can't have one each yet. In a [room](#rooms) everybody uses their own, and how far a stick is pushed goes over the network like any key. They don't rumble, and can't move from control to control in an interface.

| System | How | What works |
|---|---|---|
| Linux | Files of the kernel in `/dev/input` | All that the kernel knows as a gamepad, if the person at the computer may read them, as is usual |
| Windows | XInput | Those that work like an Xbox gamepad. One of a PlayStation needs a program such as Steam that makes it look like one. |
| macOS | GameController | Those of Xbox, PlayStation, Nintendo and others that macOS supports, while the game's window is in front |
| Browser | The Gamepad API | Those that the browser gives its standard layout, after somebody has pressed a button on it |

Nobody has tried any of them with a real gamepad yet. Tests cover how the numbers of each system are read, and pretend to be a gamepad in a window and in Chromium.

### Several players

One world can have up to 16 players. `more_players` in `project.json` has the keys of player 2 and of those after them, for playing at one keyboard. Player 1 has those of `actions`:

```json
"actions": { "left": ["left"], "right": ["right"], "jump": ["up"] },
"more_players": [{ "left": ["a"], "right": ["d"], "jump": ["w"] }]
```

`systole start --players 3` starts it for another number of players. Those that `project.json` doesn't know have no keys, but commands can play for them.

- **A game asks for the input of a player:** `input.of(2).is_held("left")`. The component `seat` says whose an entity is. [API.md](API.md#several-players) shows how both go together.
- **What a player does is in the world,** as everything is that can change the future: the actions and keys that are down, the keys that they chose, their mouse, what they type, what the interface is in the middle of for them, and the size of their window. The world has a list of these, one for each player. In a snapshot of a game for one, all this is where it always was. So the same scenes and recordings still have the same fingerprints.
- **Each has a view of their own.** A player looks through the first visible camera with their `seat`, or else through the first one that belongs to nobody. The same goes for interfaces, but those of nobody are there for all. A seat counts for everything below it, so a hero that is a prefab with a camera and a display needs only one.
- **`tick` doesn't know who sits at this computer,** because it has to do the same everywhere. Only `draw` does: `d.player`.
- **Commands take `--player N`:** `input`, `press`, `point`, `type`, `act`, `frame` and `shot`. Without it they are for player 1. Only `press` is then for everybody who has the key, as on a shared keyboard.
- **The mouse and the letters of a shared computer belong to player 1.** If somebody is to choose a new key, the next one is for them alone.
- **The window shows what player 1 sees.** There is no split screen yet, so several people at one computer share a camera that belongs to nobody.

### Guessing and going back

Over a network, everybody hears late of what the others do. A game that waits for them feels slow. So it goes on and takes them to do nothing new: a key that is down stays down. If it then hears that somebody did something in a tick that has run already, it goes back to the world before that tick and runs everything since again. This is called rollback, and it needs no code in the game, because a snapshot is complete and the same input gives the same result.

`systole start --players 2 --lag 120` does this with everybody at one computer. Of player 2 and those after them, the game hears 120 milliseconds late. So one can see how a game feels over a network, and test it:

- **In the end everything is as it is without a lag,** fingerprint included. `systole replay` runs a recording without one, so it shows that.
- **Commands see what is certain.** A `step` ends only once the game has heard of everything. Only a window or a tab sees guesses.
- **What a tick asks for outside of the world waits until it is certain:** messages, what is remembered, and what the window is to do. A sound that began by a wrong guess stops.
- `systole status` says under `guessed` how often the game went back, how many ticks ran again, and the most at once.

**What it costs.** Keeping a world takes a few microseconds, because it is copied within the program. Running ticks again takes as long as it took before. Measured on a rented Linux computer with 4 cores, for going back 8 ticks, which is 133 milliseconds:

| Game | Time |
|---|---|
| `demos/coins` | 0.35 milliseconds |
| `demos/meteors` | 0.6 |
| `demos/blocks` | 0.9 |
| 108 bodies that tumble in 3D | 20, or 11 with `--release` |

A picture has 16.7 for everything. So this suits small worlds, and not those with a lot of physics.

### Rooms

`systole host` opens a room, and `systole join` goes there with the same game, from another computer or from a browser:

```bash
systole host my-game --lan
systole join ws://192.168.1.20:4000 my-game --window
```

**Every computer runs the whole game, and only what players do goes over the network.** That is about 2.4 kilobytes a second to each guest and 0.3 back, however large the world is. Most of it says only that another tick is over. The game needs no code for it but what [several players](#several-players) need. The usual other way, a server that sends where everything is, needs such code in every game. It pays off for dozens of players, or if players must not know what the others see.

- **The room decides which tick something counts for.** It takes what comes in time for its next tick, tells everybody, and goes on. What comes too late counts for the next one. So a slow connection only slows down the one who has it.
- **A guest is a little ahead of the room,** by as much as its messages need to get there. It guesses what the others do and goes back if it was wrong, as described above. So what players do themselves is on their screen at once. The room says how early each message came, and by that a guest goes a little faster or slower, one tick in four at most. It is ahead by 40 ticks at most, and then waits.
- **The room runs the game, too,** without a picture. So it can give the world to those who come later, and to those who were away for more than 300 ticks. Every 2 seconds, everybody compares the fingerprint of a tick that is certain. Whoever has another one gets the world of the room. `systole status` counts that as `repaired`, which should stay 0.
- **Seats.** `input.joined` and `input.gone` say who comes and goes. The seats of a room that nobody has are `away`. If a connection is lost, everything that this player holds is let go of, and after 5 seconds the seat is empty. The guest calls again by itself every second, and gets the same seat. In an empty room, time stands still.
- **What belongs to a player stays at their computer:** the size of their window, the keys that they save, and what `cmd.remember(name, value, player)` keeps for them. `cmd.recall` asks the computer of that player, and the answer comes over the network like everything else that they do.
- **A room and a guest are sessions,** so `get`, `list`, `expect`, `log`, `shot`, `record` and the others work on both. `until` waits as time passes. A guest plays for its own player with `input`, `press` and the like. The world of everybody is changed in the session of the room: `patch`, `spawn`, `delete`, `load` and `restore`. There, `pause` and `play` stop and start its time. A recording of either can be repeated without a network.
- **All need exactly the same game:** the same version of Systole, code, scenes and assets. While you work on it, `systole reload` gives new code to the room first and then to each guest.
- **Trouble.** If a tick fails or crashes, the room goes on with the world from up to a second before, and gives it to everybody. If that happens twice within 5 seconds, it stands still until `play` or `reload`.

`project.json` can say more:

```json
"room": { "players": 4, "guess": true, "delay": 0, "address": "wss://play.example.com" }
```

| Field | Default | Meaning |
|---|---|---|
| `players` | 4 | How many seats a room has, unless `--players` says so |
| `guess` | true | Without it, guests don't go ahead. Nothing ever runs again, but players see what they do only when the room has answered. This is for worlds that are too slow to go back in. |
| `delay` | 0 | After so many ticks something counts that a player does. 2 or 3 give the others less to guess. |
| `address` | none | The room that an exported game joins by itself |

**To let others play over the internet,** put a room on a server and the page that `systole export --web` made on any web server:

- The room is `systole host my-game --lan --stay`, or the exported game itself with `--host --lan`, which needs neither Systole nor Blood. `--port` names another port than 4000.
- A page with https may only talk to a room with `wss://`. The room itself doesn't encrypt, so a web server such as Caddy or nginx has to do that in front of it. Whoever opens the address in a browser reads which game it is, which also tells a server's watchdog that it is alive.
- Programs on computers can only join with `ws://`. Nothing is encrypted then, because Blood's encryption hasn't been checked by experts yet. So don't let players type in secrets.
- A page takes another room from its address: `?room=wss://other.example.com`. An exported game takes `--join ADDRESS`, or `--alone` to join none.

**What it can't do.** Every computer knows the whole world, so somebody who changes their copy of the game can see what others hide, but not do anything that a player can't. One program is one room, and there is no list of rooms. A game can't join a room from its own menu yet.

**Why WebSocket and not WebTransport.** With WebSocket, one lost packet holds up everything behind it until it was sent again. WebTransport doesn't have that, and all major browsers have had it since March 2026. But the game doesn't wait for packets, it guesses, so little of that can be seen. Measured with two guests on one computer, through a program that delays messages as TCP does when packets are lost, for 12 seconds each:

| There and back | Lost packets | Ahead of the room, usually and at most | The game stood still for more than 0.1 seconds |
|---|---|---|---|
| 80 milliseconds | none | 8 and 8 ticks | never |
| 80 | 1 in 100 | 8 and 25 | never |
| 80 | 3 in 100 | 14 and 35 | never |
| 80 | 5 in 100 | 16 and 40 | once |
| 200 | none | 17 and 18 | never |
| 200 | 3 in 100 | 24 and 40 | never |

What lost packets do cost is more guessing, so others jump a little more often. That was a model, not a real network with losses.

On the other side, Blood 0.0.26 has QUIC only through a piece of C code with ngtcp2 1.16 and OpenSSL 3.5 or newer. It doesn't support Windows, and Ubuntu 24.04 comes with ngtcp2 0.12 and OpenSSL 3.0. So it isn't built. Only `pkg/cli/line.blood` and the class `Line` in `web/page/page.js` know what the messages travel on, so it can be added there. Messages that may get lost would have to be sent more than once then.

How it all works is in three files: `rollback.blood` guesses and goes back, `room.blood` is what a room and a guest say to each other, and `pkg/cli/together.blood` connects them with a session.

## 7. Same input, same result

- Time moves in fixed steps, 60 per second. A slow computer runs slower; it doesn't take bigger steps.
- `tick` has no access to the clock, files, network or outside random numbers. In Blood a function must declare such services, so the compiler enforces this. Random numbers come from `w.random`.
- Everything that affects the future is in the world, so a snapshot is complete.
- `systole hash` gives a short fingerprint of the world for comparing runs.

This holds for the same build on the same kind of computer. Different processors can round decimals differently, so matching results between a Mac and a PC are not promised. A new version of Blood can change the last digits too: since 0.0.26 its sines, cosines, `exp` and `atan2` are more exact. So a recording made with Systole 0.3.0 may have other fingerprints in 0.4.0, and has to be made again.

They have matched so far, though, which is what [rooms](#rooms) rely on. If they ever don't, the room notices and puts it right. The tests compare the same numbers and recordings on macOS, Linux, Windows and in Chromium, and the sine and the other functions of Blood's library are written in Blood instead of coming with the system. 600 ticks with 108 bodies that tumble, pushed by sines, powers and luck, had the same fingerprint on Linux as in Chromium.

## 8. Agent commands

`systole new DIR` makes a small game to begin with, and `systole --version` prints which systole this is.

`systole start` launches a game in the background and gives it a session name. Later commands talk to it through a local socket that only the same user can open. Nothing listens on the network but a [room](#rooms), and that only if it is told to with `--lan`. The session holds a file lock for as long as it lives, so a session that was killed is noticed and its name can be used again.

The sockets and locks are in the folder that `XDG_RUNTIME_DIR` or else `TMPDIR` names, on Windows `TMPDIR` or else `LOCALAPPDATA`. Sessions in different folders know nothing of each other, so they can have the same name, even in the same game: the program that `start` builds in `.systole/` has a number in its name that stands for the folder. `stop` removes the program. If the session was killed, the next `start` with its name does, from the same folder or, once that is gone, from any other.

Every command prints one line of JSON:

```json
{ "ok": true, "tick": 120, "data": { "points": 2 } }
```

```json
{ "ok": false, "tick": 120, "error": { "code": "not_found", "at": "coin-9", "message": "there is no entity `coin-9`", "hint": "closest: `coin-1`" } }
```

A command that fails changes nothing.

A game that doesn't answer for 60 seconds is stopped with the code `stuck`. The reply says which tick it was in. Set `SYSTOLE_PATIENCE` to another number of seconds before `systole start` to change that. One command runs at most 1,000,000 ticks.

| Exit code | Meaning |
|---|---|
| 0 | It worked |
| 1 | A check was false |
| 2 | The request or file is wrong |
| 3 | No such session |
| 4 | The game crashed, or somebody closed its tab |
| 5 | The build failed |

Use `--session NAME` when more than one game is running. `systole help COMMAND` prints a short description and an example.

### Run

| Command | Does |
|---|---|
| `systole start [DIR]` | Builds and starts a game, paused at tick 0. `--window` shows it in a window. `--web` runs it in a tab of the browser, which is its window. `--players N` starts it for so many players, and `--lag MS` lets the game hear late of all but the first. `--edit GAME` lets an editor work on that game's files. |
| `systole host [DIR]` | Opens a [room](#rooms) in which others play this game, too. `--port N` names its port, 4000 by default. `--lan` opens it for other computers, `--players N` says how many can play, and with `--stay` the command only ends with the room. |
| `systole join ADDRESS [DIR]` | Joins a room. `--window` and `--web` show it, as for `start`. |
| `systole window` | Shows the session in a window, or in its tab, still paused |
| `systole status` | Scene, tick, entity count, and whether it is running. While it plays in a window, also [how many pictures](#between-two-ticks) that draws. |
| `systole stop` | Ends the session |
| `systole load SCENE` | Replaces the world with a scene |
| `systole step [N]` | Runs N ticks, 1 by default, as fast as it can. `systole step --to TICK` runs as many as are left until the game is at that tick. |
| `systole until CONDITION --max N` | Steps until something is true, or exits with 1 after N ticks |
| `systole play` / `systole pause` | Runs in real time in a window, with keyboard and mouse. Other commands keep working. |
| `systole input ACTION [--ticks N]` | Holds an action for the next N ticks, 1 by default; 0 lets go |
| `systole press KEY [--ticks N] [--strength X]` | Holds a key, or a button of the mouse or of a gamepad, in the same way, for whatever actions have it now. `--strength` is how far a stick or a trigger is pushed, from 0 to 1. |
| `systole act CONTROL [VALUE]` | Uses a control by name, as if by hand: `systole act volume 0.5` |
| `systole point X,Y [--click]` | Moves the mouse. Also `--press`, `--release`, `--right` and `--scroll N`. |
| `systole type TEXT [--key KEY]` | Types letters, or a key such as `enter` |

`--player N` does all this for another player than the first: see [Several players](#several-players).

### Look

| Command | Does |
|---|---|
| `systole get PATH` | One entity, component or value: `player`, `player.transform.pos.x`, `match.score` |
| `systole list [filters]` | Entities matching all filters: `--has mesh`, `--tag coin`, `--near player 5`, `--where "health.hp < 5"`. Each comes with its position, tags and component names; `--fields health.hp,tags` picks others. |
| `systole frame` | What would be drawn, as text: each object, its color, distance and box on the screen, nearest first, and every element of the interface. Of `copies` it says how many of each model are in sight, not each one. What the game's `draw` function adds is only in `systole shot`. |
| `systole shot FILE` | Saves a PNG. `--view SIDE` and `--around ID` show the world [from its sides](#pictures-from-the-sides) instead of through the camera. `--window 2560x1080` draws what a window of that size would show. `--compare` compares with that file instead, and exits with 1 if more than one pixel in a thousand differs. |
| `systole bake [--rays N] [--without FILE,FILE]` | Follows light through the scene as it is now, `copies` included, for its `bounced` light, and saves it. `--without` leaves out models that move. It needs a GPU. |
| `systole log` | Messages from the game since the last call |
| `systole schema` | Every component and field, including the game's own |

`systole frame` needs no GPU. It says whether something is on the screen, but not whether something else covers it; use `systole shot` for that.

`systole list` returns at most 50 entities unless told otherwise, and always gives the full count.

#### Pictures from the sides

Whether a crate stands on the floor or floats behind the table is hard to see through the camera of a game. `--view` leaves that out and shows the world from its sides:

```text
systole shot sides.png --view quad
systole shot table.png --view top --around table
```

- The sides are `front`, `back`, `left`, `right`, `top`, `bottom` and `iso`, which is from above a corner. `quad` is front, right, top and iso in one picture. In `front`, x goes right and y up, and each picture says in its corner which way is which.
- Nothing gets smaller with the distance, and all four pictures of a `quad` have the same scale. The reply says it as `pixels_per_meter`, so distances can be measured.
- `--around ID` puts one entity in the middle, with everything that hangs on it. **What is in front of it is cut away,** so a roof or a wall doesn't hide what is in a room. Without `--view` it is a `quad`.
- Without `--around`, everything is in the picture that is drawn in the world, also meshes made in code. All `copies` are shown, however far away they are, with the model that is good enough for the scale. Of a ground that is much larger than what stands on it, only the part around that is shown.
- The interface, whatever a `draw` function puts over the picture, fog, haze and the effects of the camera are left out, and dark scenes get a little more light. No camera is needed.

Looking changes nothing, so it isn't in recordings. Moving the camera with `systole patch` to see more would be.

### Change

| Command | Does |
|---|---|
| `systole patch ID JSON` | Merges changes into an entity. `null` takes a component away. |
| `systole spawn PREFAB [--pos X,Y,Z]` | Adds an entity and returns its ID |
| `systole delete ID` | Removes an entity and its children |

These change the running game only. To change a level for good, edit its scene file and run `systole load`.

### Check and repeat

| Command | Does |
|---|---|
| `systole check SCENE` | Checks a scene file without a session |
| `systole expect CONDITION` | Exits with 0 if true, or 1 and the actual value if not |
| `systole snapshot NAME` / `systole restore NAME` | Saves and returns to a moment |
| `systole hash` | Fingerprint of the world |
| `systole record FILE` / `systole replay FILE` | Saves everything done since the scene was loaded or the code was reloaded, then repeats it in a separate copy of the game and compares |
| `systole reload` | Rebuilds the game code and carries on from the same tick; `--drop` leaves out what the new code no longer has |

`record` can be decided on afterwards, because a session always remembers what was done. It keeps `step`, `until`, `input`, `press`, `act`, `point`, `type`, `canvas`, `patch`, `spawn`, `delete` and `expect`, and the files that an editor opened. `replay` compares the tick, the fingerprint and the outcome of each check, reports the first difference, and exits with 1 if there is one. `record` only overwrites files that are recordings.

### Conditions

A condition is `PATH OP VALUE`, with `==`, `!=`, `<`, `<=`, `>` or `>=`, or it is `exists ID` or `missing ID`. Examples: `match.score.points >= 3`, `player.transform.pos.y < -10`, `missing coin-1`.

A condition that isn't met is a normal answer: `"met": false` with the actual value, and exit code 1. An entity or component that isn't there counts as not met. A field that can't exist, such as `match.scor`, is a mistake and exits with 2.

### Give it to others

| Command | Does |
|---|---|
| `systole export [DIR] [--to FOLDER] [--web] [--serve]` | Packs a game so that others can play it, into `dist/` or into FOLDER. `--web` makes a page for browsers, and `--serve` then shows it on this computer until you stop the command. The end of section 9 explains both. |

### A typical session

```text
systole start my-game
systole input right --ticks 120
systole until "match.score.points >= 1" --max 120
systole expect "missing coin-1"
systole shot after-coin.png
systole stop
```

## 9. Reloading code

`systole reload` does this:

1. Builds the new game program next to the old one. The game can be used during the build. If the build fails, the old code keeps running and the compiler's message is returned.
2. Reads `project.json` and the shaders of the game again, and starts the new program. If a shader has a mistake, the old code and the old shaders keep running.
3. Gives it the running world, checked like a scene.
4. Switches over if the world fits. Otherwise the old code keeps running.

The tick, the world, held actions, snapshots and unread log messages all carry over.

| Change in the code | What happens |
|---|---|
| Different rules | The same world carries on with them |
| A new component, or a new field with a default | Just works; the world gets the default |
| A new field without a default | Refused. Give it one. |
| A component or field is gone, but the world still has it | Refused, with a list of every place. `--drop` leaves them out and lists what was dropped. |
| A renamed component or field | The same as removing one and adding another, so its values are lost with `--drop` |

`--drop` only changes the running world. The scene file has to be edited too, or `systole load` will refuse it.

A recording made after a reload starts at the reload, because the new code can't be expected to repeat what the old code did. Snapshots from before a reload can be restored if they fit the new code. To find out whether a code change altered the game, replay an older recording.

### After a crash

If game code crashes or never finishes, `systole` starts the game again with the world as it was before that command. The reply has exit code 4, the tick, the line in the code, and up to ten lines that the game printed with `dbg` before it. A tick that `w.only` stopped is reported the same way, with its reason. Held actions come back as well, so the same step crashes again until the code is fixed or the action is let go with `--ticks 0`.

Messages from `cmd.log` survive, except those of the command that crashed. Use `dbg(...)` to look into a crash.

The one exception is a world that already holds something that can't be saved, such as a number divided by zero in a component. Then the session waits for `reload`, `load` or `restore`.

### Exported games

`systole export` makes a folder that people can play without Systole and without Blood. It is called after the game's folder and the system, such as `my-game-linux-x86_64`:

| System | What people start | Where the game is |
|---|---|---|
| macOS | `My game.app` | In the app |
| Windows | `My game.exe` | `game.data\` beside it |
| Linux | `my-game` | `game.data/` beside it |

What people start is a copy of `systole` itself. When it finds a packed game beside it, it is session and window in one, without sockets and commands, and plays from the first picture on. The game's code is still a program of its own. It is the same build that `systole start` makes, so what was tested is what people get. Built without `--dev` it would be about a third faster per tick, but Blood then leaves out `dbg`, and with it the reason why the engine stopped a tick.

- **What is packed:** `project.json`, `scenes/`, `data/` and `assets/` without hidden files, the built code, and the licenses of the engine and of Blood. A game can't load anything else.
- **Before that, every file in `scenes/` is checked,** as with `systole check`. A mistake in any of them stops the export, and the last export stays as it was.
- **It works on computers like the one that made it.** A game for Windows is exported on Windows. GitHub's computers can do that for the systems you don't have.
- **What the game remembers** goes into a folder with the game's title, so a new title starts from nothing: `~/Library/Application Support` on macOS, `%APPDATA%` on Windows, and `$XDG_DATA_HOME` or `~/.local/share` on Linux.
- **If the game crashes,** the window says so, and the reason is in `trouble.txt` in that folder, with the last 20 messages of `cmd.log`.

Players need macOS 15 on Apple silicon, or a processor with AVX2, which is most since 2013. On Linux they also need glibc 2.38 and a graphics driver with Vulkan. The app for macOS is signed without a name, so people who download it have to allow it once in the system settings under Privacy & Security. Only an account with Apple changes that. Nothing has an icon of its own yet.

### In a browser

There are two ways into a browser. `systole start --web` is for whoever makes the game, and `systole export --web` for whoever plays it.

**A session in a tab.** Working with a game in a browser is no different from working with one on the computer: `--web` is said once, at the start, and every other command stays as it is.

- **The session stays on the computer.** Only the game moves: it is built as WebAssembly and runs in a worker of the page, and gets the same lines of JSON as a game that is a program of its own. So the history, snapshots, recordings, reloading and files work as always, and a recording made on the computer repeats in a tab with the same fingerprints.
- **The tab is the window.** The page sends what a window sends and draws what it gets back, with the painter that an exported page has too. While it isn't on the screen, browsers draw nothing, so the game stands still.
- **A door for one browser.** The session answers a browser on `localhost`, and only at an address with a random key in it, so other pages and other users of the computer can't reach it. Browsers can't be called, so the page always has a question open: `next` for what to start and stop, and one for each game's next line. After 20 seconds without news it gets an empty answer and asks again.
- **A game can wait, a page can't.** A game that opens a file in the middle of a tick needs the answer at once. A worker may wait for one, and that is why games don't run in the page itself. It is also why a game that hangs can be stopped: the page ends its worker.
- **It sounds the same.** The game's own program mixes the sounds with the code that a window uses, in a worker, so that a slow picture can't make them stutter. Another worker reads the files. The browser fetches what is mixed 60 milliseconds ahead, as in a window.
- **A tab can go at any time.** Then the game is gone, but not its world. When there is a tab again, the session starts the game there with the world that it kept last, and does again what came after it. Until then, commands are refused with the code `no_tab` and exit code 4. A page that is opened twice leaves the game to the newer one.
- **Opening it.** `start`, `window` and `play` open the address in your browser. `SYSTOLE_BROWSER` names another program for that, or is `off` if you open it yourself. The address is printed on the error output, and `status` has it as `url`.
- **What a game prints.** `dbg` of Blood prints nothing in WebAssembly. So the copy of the game that is built for the tab calls `systole_printed.line` wherever the game says `dbg`, with the place in the code. Game code can't reach the page, so the lines wait in a box until the worker takes them after each answer. It puts them into the console of the browser, and the last ones into the reply to a crash. If that copy doesn't compile, the game is built once more as it was written, and the reply names the mistake in that.
- **What is different.** A crash names the function but not the line. Browsers insist on a click before a game can be heard or hold the mouse, so the page asks for one when there is something to hear.

**A page of its own.** `systole export --web` makes the folder `my-game-web` with a page that plays the game. The game has all in it that it has on a computer.

- **One program.** The game and what draws it are one WebAssembly file, because a page can't start a second program and wait for it. Its world is a `systole.Running`, as in a session, but gets its requests as values and not as text. The page calls the program once for each picture that the browser shows, and in between the program keeps its state.
- **The same painter.** `web/bgpu` is a package with the name of bgpu and the functions of it that `pkg/view` uses. The page carries them out with WebGPU, in `web/page/gpu.js`. What the GPU is to make goes there as JSON. What it is to draw goes there as one list of numbers for each command encoder, so a picture takes few calls.
- **Slow pictures don't pile up.** The page measures how long a picture takes the graphics card. Above 17 milliseconds, no more than two wait for it, and above 50 only one. Pictures in between are left out, and the ticks go on. Browsers let up to five wait by themselves, so everything that a player did was seen late. On GitHub's Macs, which have no graphics card, other pages of the browser even waited for theirs as long as a game played: 7 of 55 new pages did, for more than 25 seconds.
- **What a window does,** `pkg/web` does here. What passes on keys, what decides which ticks are due, and what draws between them, is the same code: `systole.Hands`, `systole.Pace` and `systole_view.Reel`. So here, too, a game catches up on four ticks at most, and a slow computer plays slower.
- **All files come first.** `game.json` lists what belongs to the game: its size on the screen, its actions with their keys, and each file with its length. The page brings all of it before the game begins and shows how far it is, because a tick that opens a file can't wait for it. The program finds files by their names in the page.
- **Mouse, sound and typing** go through the same scripts as in the tab of a session. The sounds are mixed by the game's own program there too, in a worker.
- **What a game keeps** is in the `localStorage` of the browser, under the title of the game. What `cmd.save` writes belongs to one build of the game and hides the file that came with it. What `cmd.remember` keeps is for all builds. If a browser keeps nothing, in a private window for example, it is kept until the page is closed.
- **If the game crashes,** the page says so and names the function. The reason is in the browser's console.
- **A workspace of copies.** Blood finds a package by its name, and only inside the workspace. So `systole` copies the engine and the game into the game's `.systole/web`, where `bgpu` is the one for browsers. To the copy of the game it adds the functions that the page calls, because only they know its `Parts` and `tick`. It finds those in the `main` of the game, which has to call `systole.run` or `systole.run_drawn` with their names. Packages that the game uses are copied too, and what those use. `blood pkg info` says where each one is.
- **The engine is the one of `systole`,** not the one that the game's `package.blood` names, because a page needs more of its code than a game gets. A release has that code beside the program, in `engine/`.
- **Showing it.** A browser doesn't load a program from a file that was opened by itself. With `--serve`, `systole` answers browsers on the same computer, and gives them nothing but the files of the page.
- **Nothing waits.** A browser lets no program wait for the GPU, so the page opens it before the program starts, and nothing can be read back from it. Mistakes in what is drawn are reported a little later. The page then stops the game and shows them.

The program of the coin game is 2.6 MB, and 1.0 MB as a server sends it with gzip. Most of that is the engine.

## 10. Rendering

The viewer supports the components in section 5 and nothing more: light with shadows and fog, models with skeletons, textures, transparency sorted by distance, sprites and text. Shaders are written once in WGSL, and bgpu translates them for each system. Objects with the same shape and picture are drawn together, so "20 coins" is one draw. The same holds for copies of a model without a skeleton, and of a mesh that the game has made.

**What can't be seen isn't drawn.** Around each thing there is a ball, and before the picture and before each shadow map it is looked up which balls are in what the camera or the light sees. The others are left out, so a thing behind the camera costs nothing in the picture, but still throws its shadow into it. Those next to each other in the list are drawn together. Of large parts of a model, with more than 10,000 triangles, only the pieces that can be seen are drawn. Models that move are always drawn, because they can leave the ball that they are in at rest. So is everything with a [shader of the game](#shaders-of-a-game) that moves corners, because nobody knows how far. Only `copies` are too many for that, so theirs may move 2 meters out of their ball.

**`copies` are looked at by the cell.** The viewer sorts the places of a file by kind and by cell, with cells that are near each other mostly next to each other, and puts them into a buffer. It is only written again when the entity is moved, or when `systole reload` has read the file again. Which models are drawn of a cell follows from how far away its nearest and its farthest copy are. The GPU works out the rest: a copy that goes over from one model to another leaves out a part of its dots, by its own distance from the camera, and the other model draws exactly those. Shadow maps go by the distance from the camera, too, not from the light. Those of a lamp and of the sky are kept as long as the same cells show the same models. Only while copies within their reach are going over they are drawn again: those of a lamp whenever the camera has moved half a meter, and those of the sky every 4 meters, because their dots are large. If a material moves copies with the time, their shadows move too: the maps of lamps that reach them are drawn again for every picture, and of those of the sky a few at a time.

A light with shadows first draws what it sees into a map of 2,048 by 2,048 dots. A spot sees its cone. A sun sees what the camera sees, up to 60 meters away. If there is more behind that, the first sun has a second map with larger dots, for up to 400 meters. Edges are softened a little. The game itself only knows the time of each clip; the viewer works out where the bones are.

**Effects are separate, and off until a scene adds them,** as in Godot's `Environment`. A scene without any has colors, lights and the shadows it asks for.

| To get | Write | What it does |
|---|---|---|
| Darker corners | `corners` | Each pixel learns how much is close around it |
| Less light under roofs | `sky_shadows` in `surroundings` | Each pixel learns how much of the sky it can see, from 24 small shadow maps from places spread evenly over the sky. If too much moves to draw all 24 again, a few are drawn for each picture. |
| Real surfaces | `"surface": "full"` on a `model` or `mesh` | Color, bumps, roughness and metal light it as glTF describes them. Glass keeps its reflections. Shiny things show the colors of the sky, not the things around them. |
| Shadows of a lamp | `shadows` in its `light` | A `point` has six small maps, one for each side. They are kept until something within its reach moves. |
| Exposure and film-like tones | `tones` | Light brighter than the screen can show gets closer and closer to white and keeps its color for longer. Up to 0.8 of the brightest, colors stay as they are. |
| A sky | `sky` | Drawn where nothing else is |
| A picture as from a camera | `"curve": "camera"` in `tones` | The world is drawn with all its brightness. Then come, as far as the scene asks for them: smooth edges from the last pictures, exposure, motion blur for everything by its own way, bloom, darker edges, colors, the film's curve and grain. The interface is drawn on top as always. |
| Soft shadows of the sun | `size` in its `light`, with the `camera` curve | Four maps, for 13, 42, 130 and 420 meters. Each pixel first looks how far away what throws the shadow is, then how much of the sun it hides. |
| A real sky | `real` in `sky` | Light is followed through the air and through clouds once, into a picture of the whole sky. It is made again when the sun or the clouds change. |
| Beams of light in the air | `haze` | The space before the camera is a box of 160 by 90 by 64 cells, up to 220 meters deep. Each learns how much light of the sun gets there, and of the lamps with `in_haze` whose light gets to its block, as described below. A cell is longer than most beams are wide, so it is worked out where the way through it is inside of a beam. In front of the camera's `background`, or of a `sky` that isn't `real`, only the light of lamps can be seen, not the haze itself. |
| Light that bounces | `bounced` | `systole bake` follows light on the GPU, up to five surfaces far, from every place of a grid. The file has how much light gets there from which side, 24 bytes for each place, and small pictures of all directions about every 24 meters for reflections. |
| Thousands of plants and stones | `copies` | Their places are read from a file once and stay on the GPU, sorted into cells of 16 by 16 by 16 meters. For the picture and for each shadow map, whole cells are left out: those that can't be seen from there, and those that are too far away. |
| Glowing lamps and signs | `bloom` in the `effects` of the camera | What is bright is drawn into smaller and smaller pictures, up to 8 of them, and added again from all of them: strong nearby, faint far away |

```json
{ "id": "air",
  "sky": { "top": "#4f86bf" },
  "surroundings": { "strength": 1, "sky_shadows": true },
  "corners": { "strength": 0.8, "reach": 0.6 },
  "tones": { "exposure": 1.2, "curve": "film" } }
```

### Between two ticks

A game has 60 ticks in a second, but many screens show 120 pictures or more. A window draws what is between the last two ticks, so that things and the camera move in as many steps as the screen has. Nothing has to be turned on for that, and the world doesn't know of it: `systole shot`, commands and recordings only see ticks.

**The game says which thing is which.** With each picture it tells for every mesh, model, sprite, letter, tile block and light where that was in the list of the picture before: see `pkg/systole/follow.blood`. Only the game can know this, because it has the IDs. The viewer keeps the last two pictures and puts everything on the way from one to the other: places, turns, sizes, the camera, lights, the time of clips, the bones that `turns` turns, particles, and the `TIME` of materials. Colors, frames of a sprite, fog and the like change with the tick. So does the interface, `ui` as well as what `draw` puts on the screen, except that the latter moves along with the world: a mark that `draw` puts around a ship stays on it.

**Some things must not glide.** They are where they are at once:

- what has just come, or was hidden before
- everything after `cmd.load_scene`, `systole load` and `restore`, also what is called the same in both scenes
- what was put somewhere else: it came more than half a meter in one tick, more than 3 times as far as in the tick before, and more than twice as far as its `vel` says. With a flat camera it is 3 hundredths of the picture's height instead of half a meter.
- a camera that is another one now, that has jumped in the same way, or that has turned by more than 25 degrees and 3 times as far as in the tick before, or by more than 45 at all
- something that is turned or flipped by more than about 80 degrees in a tick: its place glides, but it is turned at once

So something that starts very fast from standing still doesn't glide in its first tick, which nobody sees. A jump of less than half a meter does glide, for one picture.

What `draw` adds has no ID. It is told apart by its look and its order: the third red cube is the third red cube again, as long as there are as many red cubes as before. If there aren't, none of them glides in that tick.

**How late that is.** To show what is between two ticks, a window has to wait for the second one. `pkg/systole/pace.blood` keeps that as short as it can be. It finds out how fast the screen is by drawing a few pictures one right after the other, and then:

| Pictures in a second | What is shown | Later than a picture for each tick, on average |
|---|---|---|
| 60 | Each tick, as it is | 0 |
| 120 | Half of the way, and then the tick as it is | 4 milliseconds |
| 180 or 240 | The same in 3 or 4 steps, the last one being the tick | 6 |
| Any other number, such as 75, 90 or 144 | The moment one tick ago | 8 |
| Fewer than 60, because the graphics card is slow | The same, so that steps are as long as the time between two pictures | 8 |

This also holds for looking around with the mouse. Nothing is ever later than the latest that it could be before, because a picture that was shown for a whole tick was a tick old at its end. On the other side, the window now waits for room on the screen before it asks what the player has done, and not after that, so a full queue can't make it later.

If a graphics card can draw one picture for each tick but not two, it draws one, because more of them would come at uneven times. While a game plays in a window, `systole status` says how many `pictures_per_second` it draws, and `pictures_per_tick`, where 0 stands for no whole number.

**`steady` and `motion_blur` need to know where a dot was in the last picture.** For the world that follows from its depth and from the camera. What has moved in the world is drawn once more, only to note for each of its dots how far it came on the screen: `pkg/view/motion.blood`. That takes joints and the shaders of a game into account. If nothing has moved, there is no such step. For the blur, the picture is cut into 40 by 22 parts, and it is looked up how long the longest trace near each of them is. Then each pixel gets light from what passed over it: from what is in front of it as far as that moves, and from what is behind it only as far as it moves itself.

What isn't built:

- `copies` that are moved by their entity glide, but leave the trace of the world, not their own. Moving them takes work for each picture, because all their places are written again.
- What is clear counts for this only where it covers at least half of what is behind it. So smoke has the trace of the world behind it.
- A shader that moves corners with the time, such as wind, leaves no trace of that.
- In the tab of `systole start --web`, each tick is one picture, as in a game that was built with an engine before this one. An exported page draws between ticks as a window does.

**Fewer pixels for the world.** With a `resolution` below 1, everything up to the finished picture of the world is drawn smaller: its depth, shadows on it, haze, and all effects. The last step makes it larger, with the curve of Catmull and Rom between the dots, and a little sharper, but never brighter or darker than the dots around. With the `camera` curve this is the step that develops the picture, and in other scenes one more. Grain, and the interface after that, have all pixels. Shadow maps stay as large as they are.

**Many lights.** A scene can have 256 lights; the first ones in it are used if there are more. What the camera sees is cut into 16 by 9 by 24 blocks, and before each picture it is worked out which lights may get to which block. Each pixel looks only at those of its own block, so a lamp costs time only where it shines. This is called clustered forward rendering, or Forward+. Few lights with a short `range` in the same place are fast; many large ones that overlap are not. The haze has blocks of its own with only the lamps that have `in_haze`, so the others cost it nothing.

There is one shader for light. What a scene doesn't use is left out of it when it is made ready for the GPU, and steps that nothing needs aren't drawn, so an effect that is off costs no time in a picture. `corners` and `sky_shadows` share a step that first draws how deep everything is. A model's pictures of bumps and roughness are loaded even if its `surface` is `simple`, because the same model can be in a scene in both ways.

`demos/courtyard` is a small scene with everything on, to start your own from. Its columns are copies of a scene, `scenes/column.json`. Its keys 1 to 7 turn each effect off and on.

### Shaders of a game

A game can write materials of its own, as in Godot: one file with `vertex()`, `fragment()` and `light()`, of which it needs at least one, and values that the scene sets. [API.md](API.md#your-own-materials) lists everything they can use.

- **There is one system for all of them.** Meshes, models, copies, sprites, tiles, particles, words, and what a game draws in code have the same `material` with the same files. One place puts it on whatever is to be drawn, one checks it, and one changes its values. A component with a field `material` that isn't on their list fails a test.
- **The engine's shader stays the only one.** It has a few places where nothing happens. For a material, the functions of the game are put there, and what they don't need is left out. So a material gets shadows, many lights, fog, baked light and all effects without doing anything for them, and one that only has `vertex()` looks as before.
- **A shadow does what its thing does.** Corners that `vertex()` moves are moved for shadows too, and `discard` leaves holes in them.
- **It is checked before anything is drawn.** Reading the file finds wrong names, types and places. Then bnaga checks all of it, as it does for the engine's own shader. Mistakes are told with the line in the file of the game. A shader that can't be used never gets to a browser, which would only say so in its console.
- **Nothing changes for others.** A scene without materials gets the same shader as before, and draws the same picture to the last bit.
- **Things with the same file and the same values are drawn together.** Each different set of values is one more draw.
- **Baked light doesn't know them.** `systole bake` uses the color and the picture that a thing has in the scene, not what its shader makes of them.

`demos/grove` shows what this is good for: trees whose trunks bend and whose leaves flutter, grass that gusts run over, a pond, and leaves that tumble away. The grass of the meadow is one entity with `copies`. The wind is in four shader files and 40 lines of the game, not in the engine.

Without `bounced`, light doesn't bounce: `inside` is one number for the whole scene. With it, light bounces off what stood still when it was baked. A door that opens doesn't let more of it in.

| System | Route | State today |
|---|---|---|
| macOS | bgpu, Metal | Built and tested |
| Linux | bgpu, Vulkan | Built and tested, and played on one PC |
| Windows | bgpu, Direct3D 12 or Vulkan | Built, and tested by programs only; Blood on Windows is experimental |
| Browser | WebGPU, through our own `web/bgpu` | Everything that games have elsewhere. Tested by programs only, in Chromium |

bgpu handles windows, keyboard and mouse. It has no text drawing, gamepads or sound. Gamepads are read by our own `pkg/pad`. Letters are drawn from TrueType files by our own `pkg/type`, once in each size that is needed. Sound files are read and mixed by our own `pkg/sound`, and go to the speakers through the sound queues of macOS, on Linux through ALSA, which PipeWire and PulseAudio answer too, and on Windows through `waveOut`. Nobody has listened to it on Windows yet.

Commands reach a session through a Unix socket. Windows 10 and newer have these too, but Blood's library doesn't use them there, so `pkg/cli/wire.blood` calls Windows itself.

The interface is drawn after the world, in a step of its own, because its colors are mixed differently.

### Planned: better pictures

Planned on 24 December 2026. Part 4 is built, most of part 1, and a first form of part 6 for things that stand still. These are smaller versions of our own of what Unreal calls Lumen and Nanite, with virtual shadows and a stack of effects. They are built in this order, because each one needs those before it.

Two rules hold for all of them:

1. **Off until a scene adds it.** A new effect is one more component, or one more field of the thing it belongs to, and never changes scenes that don't have it. So it is always clear from a scene what it pays for. What looks good without any work is the example project that a new game starts from: `demos/courtyard` has everything on. Sprites, text and interfaces always keep the exact colors they were given.
2. **Pictures stay repeatable.** Bounced light and some smoothing build up over several frames. `systole shot` starts them from nothing and draws a fixed number of frames until the picture has settled, so the same world always gives the same picture and `--compare` keeps working. None of it can change the world.

**1. A good look. Partly built** on 25 December 2026: surfaces from glTF files, light from the sky, darker corners, shadows of lamps, exposure, film-like tones and bloom; and with the `camera` curve colors brighter than white, automatic exposure, soft shadows of the sun, a real sky and haze. Shaders of a game came on 28 December. Still missing are materials for a `mesh` with their names, and a `coat`. The goal is the look of the sample scenes of Unreal and Unity's HDRP. With the effects of the example project, three cubes and a floor should already look like a photo of a model, not like a diagram:

- **Physically based materials (PBR).** A surface is described by what it is, and then looks right in any light: `color`, `metal`, `roughness`, `glow`, and a clear `coat`, as on car paint.
- **Light from the sky.** It lights everything from all sides and shows in shiny things.
- **Shadows from the sun**, sharper near the camera, and darker corners where things meet.
- **A camera like a real one:** colors brighter than white, automatic exposure, film-like tones, a little bloom and smooth edges.

```json
{ "id": "table", "transform": {}, "mesh": { "shape": "cube", "material": "walnut_dark" } }
```

```json
{ "id": "ball", "transform": {}, "mesh": { "shape": "sphere", "material": { "color": "gold", "metal": 1, "roughness": 0.2 } } }
```

A material is a name or its own values. The names come from `materials`, one of Blood's own packages. It has 20 surfaces, such as brushed brass, walnut, marble, plaster, leather and snow, and it calculates their grain and bumps, so no picture files are needed. It describes surfaces but doesn't draw them; the lighting is our own shader. It isn't part of the standard library or of the toolchain we have, so fixed copies of it and of `noise`, which it uses, would be added like bgpu. Both are under the MIT license.

Much of what makes those sample scenes impressive is their detailed models and scanned surfaces. Part 1 gives good light and materials; detailed scenes also need part 4.

**2. Effects. Begun** on 25 December 2026, with `bloom`. The effects on the camera run after the scene is drawn, in the order of the list:

```json
{ "id": "camera", "transform": {}, "camera": {}, "effects": [
  { "kind": "bloom", "strength": 0.3 },
  { "shader": "effects/heat.wgsl", "uniforms": { "amount": 0.5 } }
] }
```

- Built in: bloom, smooth edges, motion blur, vignette and grain, which exist, and depth of field, which doesn't yet. Colors are graded in `tones`. Without the `camera` curve, bloom works on the finished picture, so it doesn't know how much brighter than white something was. `corners` and `tones` stay components, because they are part of how light is calculated.
- Your own effect is one WGSL file in `effects/`. It gets the picture, the depth, the time and its `uniforms`, written as for a [material](#shaders-of-a-game). It is checked with the scene, and a mistake is reported with its line. `systole reload` reads it again.
- Interfaces are drawn after the effects, so text stays sharp.

**3. Virtual shadows.** These replace today's maps: one very large shadow map per light, in small pages, for point lights too. Only pages that can be seen are drawn, and they are kept until something in them moves.

**4. Models. Built** before the rest, on 24 December 2026, for the room of a real game: glTF files with skeletons, and ordinary shadows.

**5. Meshlets.** A model is split into clusters of about 100 triangles when it is imported, with coarser versions of groups of clusters. For each frame the GPU skips clusters that can't be seen and picks a level of detail for the rest, without visible seams. Left out: a drawing method of our own for tiny triangles, and loading models piece by piece from disk.

**6. Bounced light.** Probes around the scene collect light that bounces off things and spread it, and what is already on the screen adds fine detail. Lights and things can move. Left out: mirror-sharp reflections. **Begun** with `bounced`, for suns and things that stand still: it is followed once and kept in a file.

**What it runs on.** bgpu has compute shaders, drawing driven by the GPU, ray tracing and mesh shaders. But its authors have not tested the last two on a real Mac, and browsers don't have them. So each part has to work without them, and may use them to be faster. Part 1 and the effects are medium-sized work. Virtual shadows, meshlets and bounced light are each a big project.

## 11. Parts for editors

Systole has no editor of its own. It offers parts, and an agent puts them together into a small editor for one job: place the coins of this level, tune this jump, lay out this city, animate this character. Such an editor can be changed or thrown away when the job is done.

**The engine stops at general parts.** Animating a character and generating buildings were examples of what someone might want, so there are no animation or city features in the engine. A game that needs one builds it with these parts, or it can be a demo in `demos/`.

An editor is an ordinary Systole program with its own `tick`, scenes and components. It is started with the game it works on:

```text
systole start demos/level-editor --edit demos/coins
systole play
```

### The parts

| Group | Parts |
|---|---|
| Controls | Everything in "Interfaces" in section 5, which games use for their menus too |
| In the scene | `pick` selects by clicking. `handles` move, turn or resize their `target`, on a grid if they have a `step`. `outline` draws a box around something. `fly` moves a camera with the right mouse button, the wheel and keys. |
| Time | `timeline` and `curve`, which show and move marks from any list with a `t` |
| Files | `systole.Doc` holds an open file: `get`, `set`, `undo` and `redo`. `cmd.open(path)` and `cmd.save(doc)` ask for the file, and `doc.follow(input)` takes the answer. |
| Scenes | `w.show_scene(...)` shows the scene of any game. `doc.learn(w, input)` writes changes back where they belong, such as the second place in the `at` list of `coin`. `put_in` and `take_out` add and remove things. What `doc.scenes` has are the scenes that it uses as prefabs. |

A copy of a scene is shown with everything in it, and is selected, moved and deleted as a whole. To change what is inside, open the prefab's own scene. An editor can't write `parts` yet, but it shows them and leaves them alone.

`show_scene` needs none of the edited game's code. Something that isn't anywhere, such as a score, is in the list but not in the picture. It leaves out what only that code understands, and the file keeps it untouched.

Pictures and models can come from the `assets/` of both, the editor and the game it edits. If both have a file with the same name, the editor's is used, for drawing as well as for clicking.

### Rules

1. **Editors save data files, never code.** A level is still the scene file from section 4. Other data goes into JSON files in the game's `data/` folder, in whatever form the game wants.
2. **Every action has a name and is also a command.** Dragging a handle and `systole act handle '{"x":5}'` take the same path, so an agent can test the editor it made, and undo, `record` and `replay` cover both. A whole drag is one step for undo.
3. **An editor's code can't touch files by itself.** It asks `systole`, which only allows `.json` files in `scenes/` and `data/` of the game being edited, and doesn't follow links out of it.
4. **A scene with mistakes isn't saved.** It is checked with the edited game's own program, as `systole check` does, and the old file stays. Files in `data/` only have to be valid JSON, because only the game knows what they mean.
5. **Saving changes little.** The order of fields is kept, and each entity stays on one line where it fits, so moving one coin changes one line.
6. **Replays never touch files.** A recording holds what the editor read.

A generator, for buildings for example, works best as a function in the game's own package that the editor uses too. The file then stores only its settings and a seed, and both show the same result.

### The level editor

`demos/level-editor` is about 70 lines of code and one scene. It opens a scene of any game, lists what is in it, selects, moves, turns, resizes, adds and deletes, and has undo.

### Not decided yet

- What to do when a file changes on disk while an editor has it open. Today the last one to save wins.
- Editing one copy's rotation or size when several share an entity. Today that changes all of them, because the scene format only gives each copy its own position.

## 12. Build order

Each step ends with something an agent can check.

1. **World without graphics. Built.** Scenes, prefabs, checking, `tick`, and the commands that don't need a picture. *Done when* the coin scene in section 4 can be played to a score of 3 with commands, and replaying it gives the same fingerprint.
2. **Reload. Built.** *Done when* a code edit takes effect at the same tick, and a build error or crash leaves the game usable.
3. **Physics. Built.** Boxes, spheres, triggers and gravity, and later capsules, convex shapes, layers and rays. First with Box3D and Box2D in C, since 24 December 2026 in Blood. *Done when* the player lands on the floor and collects coins by touching them.
4. **Viewer on Mac. Built.** Shapes, sprites, text, lights, `shot` and `--window`. *Done when* the coin scene matches a saved picture.
5. **Interfaces and editor parts. Built.** Scenes with a `ui`, Tailwind classes, selecting, handles, undo and saving. *Done when* a small level editor made from them can move a coin and save the scene, once with the mouse and once with commands, and both give the same file.
6. **All data are components. Built.** As section 5 describes: optional transforms in 2D or 3D, and no separate `state`. *Done when* an entity can have either transform or neither, a score lives on an entity, is found with `w.only`, and survives a change of level, wrong combinations are reported with a hint, and all scenes, recordings and tests use the new form.
7. **A good look. Partly built**, as section 10 describes, like the other steps up to 12. *Done when* the example project, with wood, metal, plaster and glass-like coats, holds up next to a sample scene of Unreal or HDRP in the user's eyes, runs at 60 frames per second on an M2 Pro, and 2D pictures are the same as before.
8. **Effects.** *Done when* a scene turns on fog and an effect of its own, a mistake in the effect is reported with its line, and pictures still match saved ones.
9. **Virtual shadows.** *Done when* they match saved pictures, and a scene where nothing moves draws no shadow pages again.
10. **Models, clips, spots, shadows and fog. Built** ahead of its turn. *Done when* a glTF file from another program looks right next to its reference picture: section 14 compares a room with the same one in Godot.
11. **Meshlets.** *Done when* a scene with many millions of triangles runs at 60 frames per second on an M2 Pro, and looks the same as without them.
12. **Bounced light.** *Done when* a white wall next to a red one turns reddish, follows a light that moves, and `shot` gives the same picture twice.
13. **Linux and Windows. Built.** *Done when* all tests pass on both. Still missing: full screen in X11 windows, and somebody who plays on Windows.
14. **Browser. Built, but nobody has played in it.** `systole start --web` works on a game in a tab with every command, and `systole export --web` makes a page that plays it. Both have all that a game has on a computer. *Done when* `systole export --web` makes a page in which the coin game and the meteors play as in a window, and somebody has played them on a graphics card.
15. **Particles. Built.** *Done when* sparks, smoke and a trail match saved pictures, and look the same after going back in time.
16. **Characters. Built** on 29 December 2026. *Done when* every shape of collider goes up and down stairs and slopes without leaving the ground, stands still to the last bit, rides on what moves, and is never inside of anything in random scenes full of things.
17. **Several players. Built.** First in one world, then with a lag that is made up, and then in [rooms](#rooms). *Done when* a game with a lag ends with the fingerprint of one without, and guests on computers and in browsers have the world of their room, bit for bit, over a slow network that gets cut.
18. **The rest of the "later" list** in section 5, starting with whichever a real game needs first.

Animation and generated shapes used to be a step here. They were taken out on 24 December 2026, because they were only examples of what the editor parts are for. Since 28 December 2026 games can make meshes in code, which worlds of blocks need: see [section 6](#meshes-made-in-code).

## 13. Risks

| Risk | What we do |
|---|---|
| Blood is pre-alpha, and new versions break code | Use exactly 0.0.26 and upgrade on purpose |
| bgpu is new, and its API may change | Keep a fixed copy, and use it only inside the viewer part of `systole` |
| JSON is too slow for frames in big scenes | 5,000 coins run at about 52 frames per second. Switch that one link to binary if a real game needs more. |
| Bounced light is hard to get both fast and free of flicker | It comes last, stays optional, and is dropped if it can't meet its test |
| Large drawing features make the engine hard to follow | Each one is separate. A game without effects runs the same few steps as before there were any. |
| bbox3d is at version 0.2.3 and young | Keep a fixed copy, with 352 of its tests. It gave the same results bit for bit as the Box3D version it was made from: see section 14. |
| Every entity reserves room for every component | Fine for thousands. `copies`, `particles` and `tiles` are a single component each. |
| Computers in a room calculate differently | They haven't so far, on any system: see section 7. They compare fingerprints, and whoever has another world gets that of the room. |
| Strangers send something to a room that does harm | A guest can only say what a player does, for their own player, and only so much of it. A room is open for other computers only with `--lan`. Nobody has tried hard to break one yet. |
| Rebuild time grows with the engine | About 2 seconds for the coin game today, also with `--opt 1`, up from 1 before physics and interfaces. Measure again after each step. |

## 14. What has been tested

With Blood 0.0.22 on an M2 Pro:

- The player of the coin game falls, lands, walks and reaches a score of 3 at tick 113, using commands only. Replaying it, and going back to a snapshot and playing on, both give the same fingerprint. The recording is `systole/demos/coins/checks/three-coins.json`.
- 424 tests of the libraries, without those of bbox3d, cover several players, guessing and going back, rooms, meshes made in code, copies, the world from its sides, fonts, also damaged ones, sound files, mixing, sounds in the world and from which side they come, gamepads, colliders in the shape of a model, levels made of tiles, glTF files, clips, shadow maps, surfaces, shaders of a game, what can be seen from where, which lamps show in haze, scenes, transforms in 2D and 3D, data that exists once and is kept, messages about the old form, checking, saving, random numbers, the camera math, physics, characters, pictures, Tailwind classes, layout, controls, particles, undo and editing scenes.
- 38 physics scenes have to go exactly as recorded, to the last bit after every one of 600 to 900 ticks: 24 flat ones and 14 in 3D. They fall, tip, slide over tiles, roll, bounce, stand as a tower and a pyramid, pass triggers, hit thin walls with up to 3,000 meters per second, touch 70 to 80 others at once, and pile up in heaps of 150 mixed things. The flat ones gave the same numbers in the C code of Box2D before it was taken out. 16 of them have new numbers since then: things turned in 2D are now found where they really are, and balls no longer catch on the edges between tiles. For the same reason and because fast things in 3D are now stopped where they really are, 4 of those in 3D have new numbers too.
- `systole/tests/commands.sh` runs 1,487 commands through the real program, in parts that run at the same time: playing in 3D and flat, a character who climbs a course from the floor to the ball, two and three players, with and without a lag, scenes as prefabs, digging and building in a world of blocks, walking over a hill and over tiles, comparing pictures with saved ones, looking at the world from its sides, meshes made in code and mistakes in them, misspellings, broken scenes, code that doesn't compile, crashes, endless loops, changing code while the game runs, an interface, a player who chooses other keys or takes a gamepad, models with their clips and shadows, copies, each effect alone and all together, lamps that shine through haze past a pillar, particles, shaders that a game wrote, also changed or broken while it runs, and the level editor.
- `systole/tests/forest` has what is tested about `copies`: plants that an entity moves, turns and colors look the same as entities whose parent does that; so do they in a scene that is used as a prefab, and in haze with a beam of light in front of them; plants in the middle of going over from one model to another match a saved picture, and the same ones leave out the same dots every time; shaders of the game do the same to copies as to entities, with wind, holes and shadows, also between two models; every mistake in a file is told with its row; a changed file counts after `systole reload`; light bounces off copies; and the game code finds them. 14 tests of the libraries check that the world and the description of a picture are as large with 5,000 copies as with three, that every copy is in one cell, that no dot is missing or drawn twice between two models, when a shadow map is still good, and how far out of the picture copies are drawn that a material moves.
- Characters, as a box, a ball, a capsule and something convex, in 2D and in 3D: they walk exactly as fast as they should over tiles and up and down slopes and four kinds of stairs, stand still to the last bit, ride on floors that move and turn, jump as high as they should, are pushed by doors, and go the same way a million meters from the middle of the world. In 60 random scenes each for 2D and 3D, full of things that are turned any way, they are never inside of anything. While this was built, 1,400 such scenes each were tried.
- In the level editor, a coin is moved once with the mouse and once with commands. Both save the same file, with one line changed. Undoing everything gives the first file again, letter for letter. Scenes with mistakes and files outside the game's folder are refused.
- `systole/tests/busy.sh`, which `commands.sh` also runs, sends 40 commands at once, reloads twice at the same moment while more commands arrive, kills a caller in the middle of a request, starts one session twice at the same moment, stops a session while another folder has one with the same name, and kills sessions.
- Two commands may build the same game at the same moment. The new program replaces the old one in a single step, so a game that starts just then always finds one.
- `systole/tests/playing.py` makes 43 checks of playing in real time, some of them in windows of other shapes.
- `systole/tests/rooms.py` plays in rooms, in 59 checks: near and far guests, with a network that is slow, uneven and sometimes cut, many quick presses, commands, recordings, strangers who send nonsense, new code, ticks that fail, and a crash. In the tests of the library, rooms are played with made-up networks, among them computers that draw slowly, clocks that go wrong, and a world that somebody has changed.
- `systole/tests/api.py` compares every signature in `API.md`, and the game in `README.md`, with the engine's code.
- `systole/tests/installing.sh` makes a release of a copy of this repository, installs it into an empty home folder and plays a new game with it, in 42 checks. Damaged downloads, installing twice, an update while a game is running, and what the engine says before it stops a tick are among them. `installing.ps1` does the same on Windows, in 12 checks.
- `systole/tests/window.ps1` opens a window on Windows, presses keys in it, and fills the screen and goes back with F11.
- `systole/tests/exporting.py` exports a game, moves it to another folder and plays it there with an empty home folder and without Blood, in 30 checks, some of them as a room and as a guest: that it has all files and licenses, also the models that only a file with copies names, goes to another scene, remembers something for the next run, closes itself, and leaves a reason when it crashes.
- `systole/tests/pages.py` exports a game as a page, in 40 checks: that it has all files and licenses, and the code of other packages that the game uses, and that `--serve` gives a browser those files and no others.
- `systole/tests/browser.cjs` plays exported pages in Chromium, in 105 checks: two pages in a room, a graphics card that is too slow, files that get lost on their way, keys, choosing other keys, also ones that the browser has a use for, the mouse and holding it, typing, a page of another shape, sound, files that a game saves and opens, what it remembers for the next visit, full screen, models, 10,000 copies, colliders in the shape of a model, levels made of tiles, shaders of a game, a game that ends itself, and what the page says when something goes wrong.
- `systole/tests/tab.cjs` does in Chromium what a player does with the tab of `systole start --web`, in 83 checks: keys, typing, the mouse and holding it, a tab of another shape, a browser that fails to send, a game that hangs, loading the page again, and closing the tab while the game plays. It also compares pictures with models, particles, meshes made in code, baked light and shaders that are changed meanwhile with those of `systole shot`, and copies with entities, and listens to what the page plays.
- `systole/tests/in-tabs.cjs` runs another test with its games in tabs. All parts of `tests/commands.sh` pass that way, and so does `tests/busy.sh`.
- `systole/tests/blurring.py` turns a camera and compares pictures with and without motion blur, in 55 checks: the world and what the player carries get a trace, and a mesh, a model, glass, sprites, particles, words and things with shaders of a game get none if they are attached to the camera.
- `systole/tests/trails.py` moves things and does the same, in 22 checks: whom the camera follows stays sharp and gets nothing of the world, which leaves its trace behind them; a mesh, a model, a sprite, words, things with shaders of a game, something that only turns and a model that bends each leave a trace where they pass a camera that stands still, and a teleport leaves none.
- `systole/tests/moving.py` looks at what a window shows between two ticks, in 32 checks. A picture half of the way has to be that of a world in which everything is half of the way, dot by dot, for a mesh, a model, a sprite, words, the camera, a lamp with its shadows, and a clip. Teleports, cuts, other cameras, other scenes and what has just come must have nothing in between.
- `systole/tests/resolution.py` draws worlds with fewer pixels, in 23 checks: they look nearly the same, everything stays where it was, and the interface is the same to the last dot.
- 7 tests of the libraries play on screens that are made up, with 60 to 240 pictures a second and graphics cards from fast to far too slow, and check that each picture is as far from the last one as all others. 9 check what a picture says about the one before it, and 7 what is between two of them.
- `systole/tests/hearing.py` opens a window for three seconds and listens to a recording of what it plays: a loop, a different tone on each side, and a short beep. Reading Ogg Vorbis was compared with ffmpeg on 12 pieces of music, and no number was off by more than 2 of 32,768. `hum.ogg` was made with `oggenc`: ffmpeg's own Vorbis encoder lets tones falter, and its fast decoder can differ from the format's description, which `-cpuflags 0` avoids.
- The font of the tests is our own: `systole/tests/make-font.py` makes it.

**A room from a real game.** A room of a game made with Godot was rebuilt in Systole: 208 things, 4 lights, two characters with skeletons, walking and two camera places. It isn't part of this repository. The same views were drawn by both:

| View | Average difference, out of 255 |
|---|---|
| Without the spotlight | 2.6 |
| The whole room, from two places | 10 |
| A close-up of a character | 12 |

The spotlight is where they differ. Godot's simplest renderer, which the game uses, adds a light with shadows on top of the finished picture. Systole adds light to light, as in nature. So the spot had to be 3 times as strong here, and characters darker by the same measure, which was fitted by comparing pictures. On the same Mac at 2560 by 1440, each picture is smoothed at its edges 4 times:

| What | Time |
|---|---|
| Godot, everything for one picture | 2.6 milliseconds |
| Systole, drawing | 1.6 |
| Systole, describing the picture and reading that description | 1.0 |
| Systole, one tick, asked for from outside | 1.0, 60 times a second |

`systole/tests/frames.py FOLDER` measures this for any game, and counts the triangles that the GPU gets to draw. `systole/tests/beams` is a street with 8 lamps that shine through haze, 3 of them with shadows. `tests/frames.py tests/beams 2560 1440` measures it, and with `beams` at the end the same without their light in the haze. That hasn't been done on a graphics card yet.

**Intel's Sponza**, a courtyard with 3.7 million triangles and 28 surfaces that is made for comparing renderers. `systole/demos/sponza` shows it. The average difference from Intel's own pictures, out of 255, where theirs have light that really bounces:

| View | Without effects | With all of them |
|---|---|---|
| 1, the courtyard | 27.2 | 21.5 |
| 2, from the upper walk | 32.7 | 25.0 |
| 3 | not measured | 22.3 |
| 4, along the upper walk | 36.6 | 32.3 |
| 5 | not measured | 35.7 |
| 6 | not measured | 18.9 |

What each effect costs there, in milliseconds for a picture of 1920 by 1080. Corners and sky shadows share most of their work, so both together cost less than the sum:

| With only | By day | 22 lamps by night |
|---|---|---|
| no effects | 3.9 | 6.0 |
| `sky` | 3.8 | |
| `tones` | 3.9 | |
| full surfaces | 4.7 | |
| shadows of the lamps | | 8.9 |
| `sky_shadows` | 6.6 | |
| `corners` | 7.1 | |
| all of them | 9.3 | 14.8 |

With all of them, 2560 by 1440 took 13.0 by day and 22.1 by night. Before the effects were separate, the simple look took between 3.8 and 4.2 by day, measured at the same time.

Many lamps were measured in a hall of columns with full surfaces and lamps of 4.5 to 7 meters without shadows, on Linux with a Radeon RX 7700 XT or 7800 XT, also at 1920 by 1080, in milliseconds:

| Lamps | Each pixel looks at all | Only at those of its block |
|---|---|---|
| 32 | 1.0 | 0.6 |
| 240 | 4.9 | 1.4 |

`bloom` was measured with `demos/courtyard`, also at 1920 by 1080: 5.1 milliseconds without it, and 6.4 with it.

The `camera` curve with all of its effects, baked light and soft shadows was measured in a town of stone, on Linux with a Radeon RX 7700 XT or 7800 XT, also at 1920 by 1080, with 2,772 pictures of somebody who runs through it. One usually takes 10.8 milliseconds, the slowest hundredth 13.7, and the longest 15.4, waiting for the graphics card included. 60 pictures a second allow 16.7. The sky is drawn anew only when it or the sun changes, in 16 strips, because all of it at once took half a second. Without a graphics card the picture of the sky is 512 dots wide instead of 3,072: on GitHub's computers with Windows, a cloudy one of the full size took more than six minutes.

These are for a camera and things that stand still. One picture with `systole shot`, with loading, takes 11 seconds and 7.2 GB of memory at its peak.

Speed, with 5,000 coins that all turn:

| What | Time |
|---|---|
| One tick within a long `step`, with physics | about 3 milliseconds, saving the world at the end included; 60 ticks per second allow 16.7 |
| Playing in a window | about 52 ticks per second, measured before interfaces were added |
| `systole step` for a single tick | about 0.13 seconds, most of it for remembering the world |
| Loading the scene | about 1.2 seconds; 0.8 before all data became components |
| `systole frame` | about 0.02 seconds |
| `systole shot` | about 0.2 seconds |

A world of blocks, `demos/blocks`, with everything up to 104 meters away: about 250 meshes with 270,000 triangles. Measured on 28 December 2026 on a rented Linux computer with 4 cores and no graphics card, so what a graphics card needs for it isn't known yet:

| What | Time |
|---|---|
| One tick, with the land around the player worked out from its seed | less than 0.1 milliseconds |
| Describing a picture, while no mesh is new | 1.5 milliseconds |
| Reading that description, and getting ready to draw | 0.2 and 1.2 |
| Making a new piece of 16 by 16 columns and sending it, which happens every few meters of a walk | about 3 |
| Making all of them for the first picture | about half a second |

**A forest** of spruces, stones and ferns on 200 by 200 meters, in `systole/tests/forest`, with a sun, a lamp and the sky throwing shadows. Once each plant was an entity with a `model`, and once all of them were one entity with `copies`. The times are from a computer in a data center without a graphics card:

| What | 100 entities | 100 copies | 10,000 entities | 10,000 copies |
|---|---|---|---|---|
| One tick, asked for from outside | 1.1 milliseconds | 0.2 | 72 | 0.2 |
| Describing the picture | 1.2 milliseconds | 0.1 | 94 | 0.1 |
| The size of that description | 39 KB | 1.3 | 3,834 | 1.3 |

What the GPU gets to draw for one picture was counted, because nobody has measured yet how long that takes. The first picture draws all 32 shadow maps, and later ones only the 2 of the sun, as long as nothing moves. In thousands of triangles:

| For | 10,000 entities, all drawn | without those out of sight | 10,000 copies |
|---|---|---|---|
| The picture | 1,964 | 556 | 104 |
| Its depth, which corners and `sky_shadows` need | 1,432 | 392 | 75 |
| The 2 maps of the sun | 3,928 | 3,350 | 438 |
| All 32 maps | 62,843 | 23,467 | 5,758 |

If a material moves all 10,000 in the wind, 993 of them are in the picture instead of 983, because they are drawn until they are 2 meters outside of it.

With only 100 plants, copies are no better in this: whole cells are drawn, so 21,054 triangles are in the picture, and 11,138 with entities. `python3 systole/tests/frames.py systole/tests/forest 2560 1440` repeats the measurement. After `python3 systole/tests/forest/make_forest.py entities` it can do the same for `scenes/many-entities.json`, which is named at the end of that command.

**What drawing between two ticks costs, and what fewer pixels save.** `systole/tests/filmed.py FOLDER WIDTH HEIGHT` plays a game, draws each of its ticks as a window does, and says how long the pictures take. `FILMS` names `tests/film` of an older engine to compare with. This was only measured on a Linux computer with 4 processors and without a graphics card, so the numbers say which way it goes, not how fast it is on a Mac. `demos/courtyard` with the `camera` curve, `steady` and `motion_blur`, while the player walks, in milliseconds for a picture:

| | 480 by 270 | 640 by 360 |
|---|---|---|
| The engine before this | 71 and 76, measured twice | 111 |
| Now | 71 | 117 |
| With a `resolution` of 0.75 | 52 | 80 |
| With a `resolution` of 0.5 | 41 | 58 |

So things' own traces cost less than what such a measurement can tell apart. `demos/meteors`, a flat game without effects, takes 1.5 before and 1.7 now. A `resolution` below 1 makes it slower, 4.9, because making the picture larger costs more than drawing so little: it is for worlds that are heavy to draw. If 5,000 cubes move at the same time, the description of a picture is 47 bytes longer than before, and mixing two of them takes 0.9 to 1.6 milliseconds for each picture. On a screen with 120 pictures a second the graphics card draws twice as many of them as before.

Flat physics with 1,000 bodies, for one tick, by `systole/tests/speed`:

| What | Box2D in C | In Blood, `--release` | In Blood, `--dev --opt 1` | In Blood, `--dev` |
|---|---|---|---|---|
| One row on the ground | 0.8 milliseconds | 0.3 | 0.8 | 4.0 |
| A heap, 40 wide | 1.5 | 0.7 | 1.5 | 7.1 |
| A deep heap, 15 wide | 1.5 | 0.8 | 1.7 | 7.4 |

100 characters that walk over 1,000 tiles of different heights take 0.4 milliseconds flat and 1.2 in 3D, with `--dev --opt 1`. This was measured with the same program on a rented Linux computer, which needs nearly twice as long as the M2 Pro for bodies in 3D.

The C code was measured before it was taken out. `systole` builds games with `--dev --opt 1`, because physics in Blood is about 5 times slower without it.

### bbox3d against Box3D in C

This comparison came before the switch to Blood. Tried outside the engine, on this Mac, with 14 scenes: falling, sliding over tiles, rolling, bouncing, a tower and a pyramid, 80 things on one body, triggers, things of up to 3,000 meters per second at thin walls, and four heaps of 150 mixed things. Each ran for 600 ticks, bouncing for 900.

- **Against the version it was made from** (Box3D from 15 December 2026, 56 changes after our copy): the same to the last bit in all 14 scenes, for places, speeds, touches and forces.
- **Against our copy** (Box3D 0.1.0): different in all 14. Resting piles end up nearly alike, and the tower and the pyramid stand in both. Fast hits and mixed heaps go another way. The difference comes from the newer Box3D, not from the port.
- **Saved in the middle and loaded again:** the same to the last bit as going on without a break.
- Its own 155 tests pass here.
- **Version 0.2.3**, which took the place of 0.1.0 on 29 December 2026: the 38 scenes of `pkg/box` go exactly as before, to the last bit. The five scenes in 3D of `tests/speed` take 5 to 10% less time, as games are built, and building a game takes about 0.2 seconds longer.
- **In the engine**, measured after the switch, the three scenes in the table below take 6.9, 9.2 and 8.5 milliseconds as games are built, and 2.5, 3.7 and 3.4 with `--release`. Pairs of things that may touch are found in a more direct way than in this comparison, about 10% faster. One tick differs by at most 7 millionths of a meter from the way that was compared, because of rounding.

Typical time for one tick with 1,000 bodies, in milliseconds. At 60 ticks per second there are 16.7 for everything.

| What | Our Box3D in C | bbox3d, `--release` | bbox3d, `--dev --opt 1` | bbox3d, `--dev` |
|---|---|---|---|---|
| One layer on a floor | 2.5 | 2.9 | 6.9 | 40 |
| A heap, 10 by 10 | 4.6 | 4.1 | 9.2 | 59 |
| A deep heap, 6 by 6 | 4.1 | 3.8 | 8.5 | 52 |

**In a browser**, `tests/browser.cjs` plays the coin game in Chromium without a graphics card, with a clock that it holds itself. At ticks 0 and 113 the picture differs from the saved one, made on a Mac, in 488 and 1,069 of its 921,600 pixels. The courtyard, with models and followed light, looks the same as its saved picture too.

Not tested: drawing between two ticks on a real screen with 120 pictures a second or more, how long moving things and a lower `resolution` take on a graphics card, how fast copies are drawn, browsers with a graphics card, Firefox and Safari, and Windows with a graphics card or speakers. The workflow `test` on GitHub runs all tests on macOS, Linux and Windows for every pull request. On Windows, `playing.py` hung once and `hearing.py` once got no recording from its window. Neither happened again in more than 100 repetitions each, and we don't know why they did. Both tests now say more if it happens again. The saved pictures of `models` were made on a Mac. On Linux, 1 pixel in 100 may differ from them instead of 1 in 1,000, because drivers there smooth textures a little differently. Those of `forest` were made on Linux, so for them the same holds on the other systems.

To run the tests, with `blood` on the PATH and from the `systole/` folder: `tests/commands.sh`, then `blood test pkg/box pkg/bbox3d pkg/systole pkg/view pkg/type pkg/sound pkg/pad pkg/web pkg/printed`, `python3 tests/playing.py`, `python3 tests/rooms.py`, `python3 tests/hearing.py`, `python3 tests/blurring.py`, `python3 tests/trails.py`, `python3 tests/moving.py`, `python3 tests/resolution.py`, `python3 tests/exporting.py`, `python3 tests/pages.py`, `python3 tests/api.py` and `tests/installing.sh`. Together they take about two minutes, building included. `node tests/browser.cjs`, `node tests/tab.cjs` and `node tests/in-tabs.cjs tests/commands.sh coins` need Playwright with its Chromium.

**Making a release.** Set `VERSION` in `systole/pkg/cli/new.blood` and get that into `main`. Then start the workflow `release` on GitHub, under Actions. It runs `tools/release.sh` on macOS, Linux and Windows, which builds `systole` from that commit and packs it with all licenses and with the code that pages are built from. What comes out is collected in a draft under Releases, and nobody else sees it until you publish it there. `tools/release.sh` also works by hand, for the system that it runs on. The tag has to be `v` and the version, because `systole new` writes it into the `package.blood` of new games, and into the links to the documentation in their `AGENTS.md`. A new version of Blood has to be set in `workspace.blood`, `new.blood`, `install.sh` and `install.ps1`; the script refuses if they differ.

## 15. Open questions

1. **Rotation in degrees** is easy to read and edit. Physics tumbles things correctly and writes degrees back, but the three numbers can jump while something rolls, so game code shouldn't compare them from tick to tick.
