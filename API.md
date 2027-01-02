# Systole API

The functions that games need, by topic. Two other lists come from the engine itself: `systole schema` prints every component with its fields and defaults, and `systole help` every command. [DESIGN.md](DESIGN.md) explains the ideas behind them.

Four small games to copy from: [coins](systole/demos/coins/src/game.blood) is in 3D, in [climb](systole/demos/climb/src/climb.blood) somebody walks up stairs and rides on a lift, [meteors](systole/demos/meteors/src/game.blood) is flat, with the mouse, shots, random numbers and a menu, and [blocks](systole/demos/blocks/src/land.blood) is a world of blocks to dig and build in, whose meshes are made in code.

In the signatures, `G` is your own `Parts`. `World.pick(w: World<G>, ...)` is called as `w.pick(...)`. A function that `fails { Refusal }` is called with `try`:

```blood
match try w.spawn("shot", .Some(at)) {
    .Ok(id) => cmd.log("made $id")
    .Err(why) => cmd.log(why.message)
}
```

## The game

```blood
pub fn run<G: std.Json + Part + std.Clone + std.Storable>(tick: (mut World<G>, Input, mut Commands) -> ()) -> u8 needs { std.sys.Stdio }
pub fn run_drawn<G: std.Json + Part + std.Clone + std.Storable>(tick: (mut World<G>, Input, mut Commands) -> (), draw: (World<G>, mut Draw) -> ()) -> u8 needs { std.sys.Stdio }
pub const TICK: f64
pub const TICKS_PER_SECOND: u64
```

`main` calls one of the two. `tick` runs 60 times a second and changes the world. `draw` runs for every picture and can't change it. `TICK` is how many seconds one tick lasts.

## The world

| Field | What it is |
|---|---|
| `w.entities` | The list of everything there is, in the order of the scene |
| `w.tick` | How many ticks have passed |
| `w.random` | Random numbers, see below |

An entity `e` has `id`, `parent`, `tags`, `visible`, `keep`, and each component by its name in a scene, as an `Option`: `e.sprite`, `e.body`. Your own are under `game`: `e.game.score`.

### Finding things

```blood
pub fn World.index_of<G>(w: World<G>, id: str) -> Option<u64>
pub fn World.part<G>(w: World<G>, index: u64, name: str) -> Option<u64>
pub fn World.tagged<G>(w: World<G>, tag: str) -> Vec<u64>
pub fn World.only<G: Part>(w: World<G>, component: str) -> u64
pub fn World.find_only<G: Part>(w: World<G>, component: str) -> u64 fails { Refusal }
pub fn Entity.has<G: Part>(e: Entity<G>, component: str) -> bool
pub fn Entity.has_tag<G>(e: Entity<G>, tag: str) -> bool
```

They answer places in `w.entities`, not entities. `only` is for what exists once, such as a score. If there is none or more than one, it stops the tick with a message, and `find_only` leaves that to you.

`part` finds something in the same copy of a prefab. For `guard-1`, and for everything in it, `w.part(i, "lamp")` is `guard-1/lamp`. While the prefab's own scene is played by itself, it is `lamp`, so the same code works in both.

A component that leads to another entity holds its ID in a `systole.Id`:

```blood
pub struct Id { id: str = "" }
```

```blood
if w.entities[i].game.bell is .Some(b) && w.index_of(b.lifts.id) is .Some(lamp) { w.entities[lamp].visible = true }
```

In a scene it is written like any text. In a copy of a prefab, it leads to what is in the same copy, which a plain `str` doesn't: [DESIGN.md](DESIGN.md#prefabs) says more.

### Changing things

```blood
pub fn change<T: std.Clone>(mut part: Option<T>, by: (mut T) -> ())
```

```blood
systole.change(mut w.entities[i].game.score) { s => s.points += 1 }
w.entities[i].game.score = .Some(Score { points: 0 })
w.entities[i].sprite = .None
```

`change` does nothing if the component isn't there.

### Adding and removing

```blood
pub fn World.spawn<G: std.Json + Part>(mut w: World<G>, prefab: str, pos: Option<Vec3>) -> str fails { Refusal }
pub fn Commands.spawn(mut c: Commands, prefab: str, pos: Vec3)
pub fn Commands.delete(mut c: Commands, id: str)
pub fn Commands.load_scene(mut c: Commands, path: str)
```

An effect that is over soon, such as sparks, is a prefab whose `particles` have a `burst` and `once`. It goes away by itself, so `cmd.spawn("sparks", pos)` is enough. For more from an entity that stays, set its `burst` again:

```blood
systole.change(mut w.entities[i].particles) { p => p.burst = 20 }
```

There are two ways to add a copy of a prefab, with everything that is in it:

- **`w.spawn` adds it at once and answers its ID**, so you can set everything else right away, such as the speed or the target of a shot. It goes to the end of `w.entities`, so the places you already have stay right. `.None` as `pos` leaves it where the prefab says.
- **`cmd.spawn` adds it when the tick is over.** It is shorter, but takes only a place and answers nothing. A wrong name undoes the whole tick and is reported by the command that ran it.

```blood
if (try w.spawn("shot", .Some(from_))).ok() is .Some(id) && w.index_of(id) is .Some(i) {
    w.entities[i].set_vel(systole.vec3(14.0, 0.0, 0.0))
}
```

The name is the one in the scene's `prefabs`, whether that is a single entity or the path of another scene. An ID is this name and a number, such as `shot-12`. The number counts everything that was spawned, whatever its prefab, and skips IDs that are taken.

`cmd.delete` also removes children, and asking twice is fine. Like `cmd.load_scene`, it waits until the tick is over, so it can be used inside a loop over `w.entities`. Entities with `"keep": true` survive `load_scene`.

### Where things are

```blood
pub fn vec3(x: f64, y: f64, z: f64) -> Vec3
pub fn Entity.pos<G>(e: Entity<G>) -> Vec3
pub fn Entity.rot<G>(e: Entity<G>) -> Vec3
pub fn Entity.scale<G>(e: Entity<G>) -> Vec3
pub fn Entity.set_pos<G>(mut e: Entity<G>, v: Vec3)
pub fn Entity.set_rot<G>(mut e: Entity<G>, v: Vec3)
pub fn Entity.set_scale<G>(mut e: Entity<G>, v: Vec3)
pub fn Entity.is_somewhere<G>(e: Entity<G>) -> bool
pub fn Entity.is_flat<G>(e: Entity<G>) -> bool
pub fn World.distance<G>(w: World<G>, a: u64, b: u64) -> f64
pub fn World.is_shown<G>(w: World<G>, index: u64) -> bool
pub fn World.place<G>(w: World<G>, index: u64) -> Place
```

`pos`, `rot` and `scale` work for both kinds of transform and are relative to the parent. In a flat game, `pos().z` is the layer, `set_pos` leaves the layer alone, and only `z` of a turning counts. Angles are in degrees, and a positive one turns to the left.

`distance`, `is_shown` and `place` take places in `w.entities` and count parents in. A `Place` has `at`, where something is, and `x`, `y` and `z`, its own directions, as long as its size:

```blood
pub fn turned(rot: Vec3) -> Place
pub fn Place.point(p: Place, v: Vec3) -> Vec3
pub fn Place.direction(p: Place, v: Vec3) -> Vec3
```

`turned(rot).direction(vec3(0.0, 0.0, -1.0))` is where something with that turning looks. `w.place(i).point(v)` is where `v`, given in its own coordinates, is in the world.

### Copies

```blood
pub fn World.copies<G>(w: World<G>, index: u64, near: Vec3 = Vec3 {}, within: f64 = std.f64.INFINITY) -> Vec<CopyFound>
```

An entity with [`copies`](DESIGN.md#optional-components) stands for many plants or stones, whose places are in a file. `w.copies(i)` answers all of them, and `w.copies(i, at, 3.0)` only those that are at most 3 meters away from `at`. A `CopyFound` has the `number` of its row in the file and its `kind`, both counted from 0, and its `place` in the world, with the entity's own transform applied.

```blood
/// How many ferns somebody stands in, if those are the second kind in the file.
fn ferns(w: systole.World<Parts>, i: u64) -> u64 {
    let n: u64 = 0
    for c in w.copies(w.only("copies"), w.place(i).at, 1.0) { if c.kind == 1 { n += 1 } }
    n
}
```

- They have no colliders, so neither `physics` nor `raycast` notices them. What has to be solid is an entity.
- They can't be changed one by one. A [material](#your-own-materials) can move all of them, such as plants in the wind, but `w.copies` doesn't know of that. If the game has to remember something about one of them, such as that its berries are gone, keep its `number` in a component of your own.
- Each call looks at every place once. Among 10,000 of them that takes about 0.1 milliseconds, so ask once in a tick and not once for every enemy.
- The places aren't in the world, but in a file, like the lengths of clips. If the file changes, a recording can end differently.

### What glides

A window can show more pictures than there are ticks, and draws everything on its way from one tick to the next. A game does nothing for that. If something goes farther in a tick than it could have come by itself, it was put there, and is there at once: more than half a meter, more than 3 times as far as in the tick before, and more than twice as far as its `vel` says. So teleports and cuts need no special call either. A shorter jump glides, which takes one tick. [Between two ticks](DESIGN.md#between-two-ticks) in the design has all rules.

What `draw` adds is told apart by its look and its order. So draw things in the same order each time, and what doesn't have to move with the world last.

### Vectors

```blood
pub fn Vec3.add(a: Vec3, b: Vec3) -> Vec3
pub fn Vec3.sub(a: Vec3, b: Vec3) -> Vec3
pub fn Vec3.times(a: Vec3, by: f64) -> Vec3
pub fn Vec3.dot(a: Vec3, b: Vec3) -> f64
pub fn Vec3.cross(a: Vec3, b: Vec3) -> Vec3
pub fn Vec3.length(a: Vec3) -> f64
pub fn Vec3.unit(a: Vec3) -> Vec3
```

`unit` keeps the direction and makes the length 1. A zero vector stays zero, so it is safe for movement keys. There is also a `Vec2 { x, y }`, without functions.

### Random numbers

```blood
pub fn Random.unit(mut r: Random) -> f64
pub fn Random.between(mut r: Random, low: f64, high: f64) -> f64
pub fn Random.below(mut r: Random, n: u32) -> u32
```

`w.random.between(1.5, 3.5)`, for example. `unit` is from 0 up to 1, and `below(6)` is a whole number from 0 to 5. They start from the scene's `seed`, so the same input always gives the same game.

## Input

```blood
pub struct Input { held: Vec<str>, pressed: Vec<str>, released: Vec<str> = [], pointer: Pointer = Pointer {}, typed: Vec<str> = [], acts: Vec<Act> = [], on_ui: bool = false, partly: Vec<Lean> = [], joined: Vec<u64> = [], gone: Vec<u64> = [], others: Vec<Input> = [] }
pub fn Input.is_held(i: Input, action: str) -> bool
pub fn Input.was_pressed(i: Input, action: str) -> bool
pub fn Input.was_released(i: Input, action: str) -> bool
pub fn Input.axis(i: Input, negative: str, positive: str) -> f64
pub fn Input.strength(i: Input, action: str) -> f64
pub fn Input.vector(i: Input, left: str, right: str, down: str, up: str) -> Vec2
pub fn Input.did(i: Input, id: str) -> bool
pub fn Input.act(i: Input, id: str) -> Option<std.json.Value>
pub fn Input.of(i: Input, player: u64) -> Input
```

These take the names of actions from `project.json`. They are for those who know Godot:

| Here | In Godot | What it is |
|---|---|---|
| `is_held("jump")` | `is_action_pressed` | Whether the action is down |
| `was_pressed("jump")` | `is_action_just_pressed` | Whether it went down for this very tick. Each key of an action that goes down is a new press. |
| `was_released("jump")` | `is_action_just_released` | Whether it was down in the last tick and no longer is |
| `axis("left", "right")` | `get_axis` | -1, 0 or 1. It is 0 if both are down. |
| `strength("gas")` | `get_action_strength` | How far the action is down, from 0 to 1. A key is down or not, but a stick or a trigger can be in between. |
| `vector("left", "right", "down", "up")` | `get_vector` | A direction that is never longer than 1, so going diagonally isn't faster. With a stick it is as long as that is pushed. `y` points up here, so `down` comes before `up`. |

`did` tells whether a button or another control of the interface was used in this tick, and `act` the value it was given. A button's is `null`. `value.as_f64()`, `as_i64()`, `as_u64()`, `as_bool()` and `as_str()` read such a value, and answer `.None` if it is of another kind.

`typed` has the letters typed since the last tick, and `enter`, `backspace`, `tab`, `escape`, `left`, `right`, `up` and `down` for those keys.

### Gamepads

The buttons of a gamepad are keys like any others, and so is each way that a stick can be pushed. So a game with these actions works with both, without a change to its code:

```json
"actions": { "left": ["a", "pad_left_stick_left"], "right": ["d", "pad_left_stick_right"], "up": ["w", "pad_left_stick_up"], "down": ["s", "pad_left_stick_down"], "jump": ["space", "pad_a"], "gas": ["e", "pad_right_trigger"] }
```

`input.vector("left", "right", "down", "up")` then says how far the stick is pushed, and `input.strength("gas")` how far the trigger is pulled. `is_held` and `was_pressed` count from half of the way on. [DESIGN.md](DESIGN.md#gamepads) lists the names and says what works where.

### Several players

```blood
pub struct Seat { number: u64 = 1 }
pub fn World.player_of<G>(w: World<G>, index: u64) -> Option<u64>
pub fn World.is_here<G>(w: World<G>, player: u64) -> bool
pub const MOST_PLAYERS: u64
```

`input.of(2)` is the input of player 2, and has everything that `input` has. `input` itself is that of player 1, so a game for one needs none of this. For somebody who isn't there it is empty. `input.joined` has the numbers of those who are new in this tick, which is everybody in the first one, and `input.gone` those who have just left a [room](DESIGN.md#rooms). `w.players.len()` is how many seats there are, and `w.is_here(2)` says whether somebody has the second one.

The component `seat` says whom an entity belongs to. So a game gives everybody who joins a hero, and steers each hero with the input of its player:

```blood
for player in input.joined {
    if (try w.spawn("hero", .Some(start))) is .Ok(id) { if w.index_of(id) is .Some(i) { w.entities[i].seat = .Some(systole.Seat { number: player }) } }
}
for e in w.entities { if e.seat is .Some(s) && input.gone.contains(s.number) { cmd.delete(e.id) } }
for i in 0..w.entities.len() {
    let .Some(seat) = w.entities[i].seat else { continue }
    let way = input.of(seat.number).vector("left", "right", "down", "up")
}
```

A camera or an interface with a `seat`, or with a parent that has one, is only for that player. `player_of` finds whom something belongs to, by its own seat or that of its nearest parent with one. In `draw`, `d.player` is the player who gets to see the picture. `tick` can't ask who sits at this computer, because it has to do the same on all of them.

What concerns the keys or the mouse of a player takes their number at the end, and is about player 1 without it: `cmd.hold_mouse(true, 2)`, `w.sight(1280, 720, 2)`. With `systole host` and `systole join`, the same game is played at several computers. The game in `systole/tests/players` is a small example, and [Several players](DESIGN.md#several-players) in the design says how it works.

### Keys that the player chooses

`project.json` has the keys that a game starts with. A player can choose others while it runs:

```blood
pub fn Commands.listen(mut c: Commands, action: str, player: u64 = 1)
pub fn Commands.bind(mut c: Commands, action: str, keys: Vec<str>, player: u64 = 1)
pub fn Commands.reset_keys(mut c: Commands, action: str = "", player: u64 = 1)
pub fn Commands.save_keys(mut c: Commands, player: u64 = 1)
pub fn Commands.load_keys(mut c: Commands, player: u64 = 1)
pub fn World.keys_of<G>(w: World<G>, action: str, player: u64 = 1) -> Vec<str>
pub fn World.actions_on<G>(w: World<G>, key: str, player: u64 = 1) -> Vec<str>
pub fn key_label(key: str) -> str
```

`cmd.listen("jump")` waits for the player: the next key, mouse button or turn of the wheel is the only one for `jump` from then on, and does nothing else. The buttons of a gamepad that `jump` has stay, unless the player presses one of those: then that takes their place, and the keys stay. Escape changes nothing. The same tick hears the act `bound`, whose value is `{ "action": "jump", "key": "w" }`, with `null` after Escape.

A menu needs no code for that. An element of the kind `key` shows the keys of an `action`, and listens after a click:

```json
{ "kind": "key", "id": "jump-key", "text": "Jump", "action": "jump" }
```

`cmd.bind("jump", ["w", "mouse_right"])` sets the keys without asking anybody. `cmd.reset_keys("jump")` goes back to those in `project.json`, and `cmd.reset_keys()` does so for all actions.

The keys that were chosen stay when another scene is loaded, but not when the game ends. `cmd.save_keys()` keeps them for the next time, and `cmd.load_keys()` brings them back:

```blood
if w.tick == 0 { cmd.load_keys() }
if input.act("bound") is .Some(_) { cmd.save_keys() }
```

Several actions may have the same key, as in Godot. `w.actions_on("w")` names them, so a menu can warn. `key_label("page_up")` is `Page up`, for texts such as "Press Space to jump". The game in `systole/tests/keys` has a whole menu.

### The mouse

```blood
pub struct Pointer { x: f64 = 0.0, y: f64 = 0.0, down: bool = false, pressed: bool = false, released: bool = false, right: bool = false, scroll: f64 = 0.0, @std.Json(omit_empty) held: Option<Vec2> = .None }
```

| Field of `input.pointer` | What it is |
|---|---|
| `x`, `y` | Where it is, in pixels of the project's `width` and `height`, from the top left. It is at 0, 0 until it moves, and can be outside the picture. |
| `down` | Whether the left button is down |
| `pressed`, `released` | Whether the left button went down, or up, in this very tick |
| `right` | Whether the right button is down |
| `scroll` | How far the wheel turned in this tick |
| `held` | While the game holds the mouse: how far it moved in this tick, in the same pixels, to the right and down |

While the mouse is over the interface, `input.on_ui` is true, and `pressed` and `scroll` stay empty, so a click on a button isn't also a click in the world. Actions with a mouse button or the wheel don't begin there either. `down`, `released` and `right` aren't changed, so check `on_ui` when you use them.

```blood
pub fn Commands.hold_mouse(mut c: Commands, on: bool, player: u64 = 1)
```

`cmd.hold_mouse(true)` is for games in the first person. The window hides the mouse and keeps it, so it can be moved without an end, and from the next tick on `held` says how far. `x` and `y` stand still, and the interface doesn't notice the mouse. While the game is paused or another window is in front, the person has their mouse back.

```blood
if input.pointer.held is .Some(by) { yaw -= by.x * 0.12; pitch = std.f64.clamp(pitch - by.y * 0.12, -89.0, 89.0) }
else if input.pointer.pressed { cmd.hold_mouse(true) }
```

Let go of it with `cmd.hold_mouse(false)`, at the latest when somebody presses Escape. With commands, `systole point 0,0 --by 30,-5` moves it.

### From the mouse to the world

```blood
pub fn World.sight<G>(w: World<G>, width: u64, height: u64, player: u64 = 1) -> Sight fails { Refusal }
pub fn Sight.ray(s: Sight, x: f64, y: f64) -> Ray
pub fn Sight.point(s: Sight, p: Vec3) -> Option<Vec3>
pub fn World.pick<G>(w: World<G>, sight: Sight, x: f64, y: f64, tag: str) -> Option<u64>
```

`sight` is the view through the camera of a player. Give it the `width` and `height` of `project.json`, because the mouse is measured in those. If [`stretch`](DESIGN.md#windows-of-other-shapes) has made the picture larger, it takes that size by itself, and `width` and `height` of the answer say which. It fails only if there is no camera and no interface.

A `Ray` starts at `from_` and goes along `along`. In a flat game, `from_` already has the right `x` and `y`:

```blood
fn aim(w: systole.World<Parts>, input: systole.Input) -> systole.Vec3 {
    match try w.sight(1280, 720) { .Ok(s) => s.ray(input.pointer.x, input.pointer.y).from_, .Err(_) => systole.vec3(0.0, 0.0, 0.0) }
}
```

In 3D, follow the ray to the height that you want. This is where it meets the floor at `y` 0, as long as the camera looks down:

```blood
let r = s.ray(input.pointer.x, input.pointer.y)
let at = r.from_.add(r.along.times(0.0 - r.from_.y / r.along.y))
```

`pick` answers the nearest thing under a pixel. With a `tag` other than `""`, only things that have it count. It goes by boxes around what is drawn, not by exact outlines.

`point` goes the other way, from the world to a pixel. It is `.None` behind the camera.

## Physics

```blood
pub fn physics<G: Part>(mut w: World<G>) -> Vec<Hit>
pub fn physics_2d<G: Part>(mut w: World<G>) -> Vec<Hit>
pub fn Entity.vel<G>(e: Entity<G>) -> Vec3
pub fn Entity.set_vel<G>(mut e: Entity<G>, vel: Vec3)
pub fn Hit.is_between(h: Hit, a: str, b: str) -> bool
pub fn Hit.is_ground(h: Hit) -> bool
```

Call `physics` or `physics_2d` once in a tick. It moves everything with a `body` or a `character` and answers what touched. Without the call, nothing moves by itself. Speeds are in meters per second.

A `Hit` has `id` and `other`, their tags in `id_tags` and `other_tags`, a `normal` that points from `other` to `id`, and `trigger`, which is true if they don't block each other. **Every touch is reported twice, once from each side, and again in every tick that it lasts.** `hit.is_between("player", "coin")` is true for one of the two sides, and takes IDs or tags. `is_ground` tells whether `id` stands on `other`.

For a game seen from above, give each body `"gravity": 0`. A collider is a box, a ball, a capsule or [something convex](DESIGN.md#what-colliders-can-be), and [layers](DESIGN.md#layers) say which of them touch each other.

### Characters

```blood
pub fn Entity.is_on_floor<G>(e: Entity<G>) -> bool
pub fn Entity.is_on_wall<G>(e: Entity<G>) -> bool
pub fn Entity.is_on_ceiling<G>(e: Entity<G>) -> bool
```

Give whoever walks a [`character`](DESIGN.md#optional-components) instead of a `body`, and a `collider`, best a capsule. Say with `set_vel` where it wants to go, and `physics` does the rest: gravity, walls, slopes, steps, moving floors, and pushing crates.

```blood
let vel = w.entities[i].vel()
vel.x = input.axis("left", "right") * 5.0
if input.was_pressed("jump") && w.entities[i].is_on_floor() { vel.y = 5.5 }
w.entities[i].set_vel(vel)
for hit in systole.physics(mut w) { if hit.is_between("player", "coin") { cmd.delete(hit.other) } }
```

Start from the `vel` that it has, as here. Its `y` is how fast it falls, and nobody would ever land if that were 0 in every tick.

For those who know Godot:

| Here | In Godot |
|---|---|
| `systole.physics(mut w)`, once for all | `move_and_slide()`, for each |
| `vel()`, `set_vel(...)` | `velocity` |
| `is_on_floor()`, `is_on_wall()`, `is_on_ceiling()` | the same |
| The hits that `physics` answers | `get_slide_collision()` |
| `character.slope`, in degrees | `floor_max_angle` |
| `character.step` | There is none. It is also how far it stays on the floor on the way down, as with `floor_snap_length`. |
| `character.floor_normal` | `get_floor_normal()` |
| `"gravity": 0` | `MOTION_MODE_FLOATING` |

Gravity is built in, so don't take it from `vel.y` yourself. These functions tell what the last call of `physics` found, so before it they are about the tick before. A character is in the hits like anything else, also those with what it stands on.

To move a lift, set its place before `physics`, as in [`demos/climb`](systole/demos/climb/src/climb.blood).

### Rays

```blood
pub fn World.raycast<G>(w: World<G>, ray: Ray, far: f64, mask: Vec<str> = [], triggers: bool = false) -> Option<RayHit>
pub fn World.raycast_2d<G>(w: World<G>, ray: Ray, far: f64, mask: Vec<str> = [], triggers: bool = false) -> Option<RayHit>
```

These find the first collider that a ray gets to within `far` meters. `raycast` is for 3D, and `raycast_2d` for flat games. They see the world as it is at that moment, also what the same tick has moved already.

A `RayHit` has the `index` of what was hit in `w.entities`, its `id`, the `point`, the `normal` of the surface there, and the `distance` from where the ray begins.

```blood
/// How far the ground is below something, up to 10 meters.
fn height(w: systole.World<Parts>, i: u64) -> f64 {
    let down = systole.Ray { from_: w.place(i).at, along: systole.vec3(0.0, -1.0, 0.0) }
    match w.raycast(down, 10.0, ["ground"]) { .Some(hit) => hit.distance, .None => 10.0 }
}
```

- With a `mask`, only colliders on one of these layers count. The `mask` of the collider itself doesn't matter to a ray.
- Triggers only count if `triggers` is true.
- A `mesh` collider only stops a ray that comes from the front of its triangles.
- A collider that the ray begins in doesn't count, so a character can look out of itself.
- `along` can have any length. For a line from `a` to `b`, take `b.sub(a)` as `along` and its length as `far`.
- For what is under the mouse, use `s.ray(input.pointer.x, input.pointer.y)`. `pick` is something else: it goes by what is drawn, and needs no collider.

Each ray looks at every collider once. Among 1,000 of them that takes about 0.1 milliseconds.

## Tiles

A level made of tiles is one entity with [`tiles`](DESIGN.md#optional-components). `i` is where it is in `w.entities`, as from `w.index_of("level")`. A tile is the letter that it has in the file.

```blood
pub fn World.cell_at<G>(w: World<G>, i: u64, pos: Vec3) -> Cell
pub fn World.cell_middle<G>(w: World<G>, i: u64, cell: Cell) -> Vec3
pub fn World.tile<G>(w: World<G>, i: u64, cell: Cell) -> str
pub fn World.set_tile<G>(mut w: World<G>, i: u64, cell: Cell, to: str) fails { Refusal }
pub fn World.cells_with<G>(w: World<G>, i: u64, letter: str) -> Vec<Cell>
pub fn World.map_size<G>(w: World<G>, i: u64) -> Cell
```

A `Cell` has an `x` and a `y`: the column from the left and the row from the bottom, both counted from 0. `tile` answers an empty text where there is none, also beyond the edge of the map.

```blood
/// Collects the coin tile where the player's feet are.
fn collect(mut w: systole.World<Parts>, player: u64, level: u64) -> bool {
    let cell = w.cell_at(level, w.entities[player].pos().sub(systole.vec3(0.0, 0.7, 0.0)))
    if w.tile(level, cell) != "o" { return false }
    let _taken = try w.set_tile(level, cell, "")
    true
}
```

- `set_tile` puts a tile into a cell, and an empty text takes it away. It is solid, or not any more, from the next `physics_2d` on. It refuses cells beyond the edge of the map and letters that the file doesn't have.
- `cells_with(level, "P")` finds the places that a letter marks, and `cell_middle` says where they are in the world.
- `map_size` has the number of columns and rows, for example to keep the camera inside of the level.
- A hit with the level says that something touched solid tiles, but not which. Look at the cells around it for that.
- The file is read before the first tick, and before the tick after one that spawns a level or gives it another `file`. Until then there are no tiles.

## Interface

Interfaces are part of the scene and need almost no code: texts show values of the world with `{match.score.points}`, controls change the value at their `value` path, and `input.did(id)` tells of buttons. [Section 5 of the design](DESIGN.md#interfaces) lists the elements.

```blood
pub fn World.write<G: std.Json + Part>(mut w: World<G>, path: str, value: std.json.Value) fails { Refusal }
pub fn World.look<G: std.Json + Part>(w: World<G>, path: str) -> Found fails { Refusal }
pub fn to_value<T: std.Json>(x: T) -> std.json.Value
```

These two change and read a value by its path, such as `match.settings.volume`, as `systole patch` and `systole get` do. `systole.to_value(0.5f64)` makes such a value. When you know the component, `w.entities[i]` is faster and checked by the compiler. `look` answers `.Here { value }`, or `.Absent { why, hint }`.

## Drawing extras

Components are drawn by themselves. These are for a `draw` function, and what it adds is only in the window and in `systole shot`. `systole frame` doesn't list it.

On the screen, in pixels from the top left:

```blood
pub fn Draw.label(mut d: Draw, text: str, x: f64, y: f64)
pub fn Draw.text(mut d: Draw, text: str, x: f64, y: f64, size: f64, color: str)
pub fn Draw.write(mut d: Draw, text: str, x: f64, y: f64, t: Lettering, color: str)
pub fn Draw.width_of(d: Draw, text: str, t: Lettering) -> f64
pub fn Draw.box(mut d: Draw, x: f64, y: f64, width: f64, height: f64, color: str)
pub fn Draw.rounded(mut d: Draw, x: f64, y: f64, width: f64, height: f64, radius: f64, border: f64, color: str)
pub fn Draw.frame(mut d: Draw, x: f64, y: f64, width: f64, height: f64, thick: f64, color: str)
pub fn Draw.line(mut d: Draw, from_x: f64, from_y: f64, to_x: f64, to_y: f64, thick: f64, color: str)
pub fn Draw.picture(mut d: Draw, file: str, x: f64, y: f64, width: f64, height: f64)
```

In the world:

```blood
pub fn Draw.shape(mut d: Draw, shape: MeshShape, at: Place, size: Vec3, color: str, unlit: bool = false, material: Option<Material> = .None)
pub fn Draw.words(mut d: Draw, text: str, at: Place, size: f64, color: str, font: str = "sans", weight: u64 = 400, material: Option<Material> = .None)
pub fn Draw.world_line(mut d: Draw, from_: Vec3, to: Vec3, thick: f64, color: str)
pub fn Draw.on_screen(d: Draw, p: Vec3) -> Option<Vec3>
```

`label` is white and `text` has a size and a color. `write` also takes a font: `Lettering { size: 24.0, weight: 700 }`, with `font`, `italic`, `edge` and `edge_color` too. `rounded` draws only the edge if its `border` is more than 0. `shape` takes `.Cube`, `.Sphere`, `.Plane` or `.Cylinder`. Light doesn't fall on it if it is `unlit`. `words` can use any font and weight of the project, like the `text` component.

`on_screen` tells where a place in the world is on the picture, for a health bar, for example:

```blood
pub fn draw(w: systole.World<Parts>, mut d: systole.Draw) {
    for i in w.tagged("foe") {
        if d.on_screen(w.place(i).at) is .Some(p) { d.box(p.x - 18.0, p.y - 36.0, 36.0, 5.0, "lime") }
    }
}
```

A color is `#rrggbb`, `#rrggbbaa`, or one of white, black, gray, silver, red, green, blue, yellow, orange, purple, pink, brown, gold, cyan, magenta, lime and navy.

## Your own materials

A material is one file in `assets/`, written in [WGSL](https://www.w3.org/TR/WGSL/), with up to three functions, as in Godot: `vertex()` moves corners, `fragment()` says what the surface is like, and `light()` says how a light falls on it. What is left out stays as it is without a material. Light, shadows, fog and all effects go on working.

```wgsl
// assets/materials/flag.wgsl
uniform strength: f32 = 1.0;
uniform tint: vec3<f32> : source_color = vec3<f32>(0.9, 0.2, 0.1);
uniform gusts: texture_2d<f32>;
varying high: f32;

fn vertex() {
    let gust = textureSampleLevel(gusts, SAMPLER, NODE_POSITION_WORLD.xz / 40.0 - TIME * 0.1, 0.0).r;
    high = sin(VERTEX.x * 4.0 - TIME * 5.0) * gust * strength;
    VERTEX.z += high * 0.2;
}

fn fragment() {
    ALBEDO = tint * (1.0 + high * 0.2);
    ROUGHNESS = 0.8;
}

fn light() {
    // Three steps of light, as in a drawing.
    let bright = max(dot(NORMAL, LIGHT), 0.0) * ATTENUATION;
    DIFFUSE_LIGHT += ceil(bright * 3.0) / 3.0 * LIGHT_COLOR / PI;
}
```

**There is one kind of material for everything that is drawn in the world.** In a scene, a `mesh`, `model`, `copies`, `sprite`, `tiles`, `particles` and `text` all get it with `material`, and one file can be used for all of them.

```json
{ "id": "flag", "transform": {}, "mesh": { "shape": "cube", "material": { "shader": "materials/flag.wgsl", "uniforms": { "strength": 2, "tint": "gold", "gusts": "gusts.png" } } } }
```

For one of the materials that a model came with, a `model` has `"materials": [{ "of": "Leaves", "shader": "materials/tree.wgsl" }]`. The file still gets the colors and pictures of the model. `copies` have the same, for all of their models with a material of that name.

What a game draws in code gets the same one. `systole.material` makes it, and `with` sets its values:

```blood
pub fn material(shader: str) -> Material
pub fn Material.with<T: std.Json>(m: Material, name: str, value: T) -> Material
```

```blood
d.made("pond", at, material: .Some(systole.material("materials/water.wgsl").with("strength", p.wind))) { s => fill(mut s) }
d.shape(.Sphere, at, size, "gold", false, .Some(systole.material("materials/toon.wgsl")))
d.words("Danger", at, 0.5, "red", "sans", 400, .Some(systole.material("materials/flame.wgsl")))
```

Game code can change the values that a scene has set:

```blood
pub fn World.set_uniform<G: Part, T: std.Json>(mut w: World<G>, i: u64, name: str, value: T)
```

`w.set_uniform(i, "strength", 2.5f64)` takes a number, `true` or `false`, a `Vec2` or `Vec3`, a color such as `"gold"`, or the name of a picture. The values are part of the world, so they are saved, and seen by `systole get`.

| In the file | What it is |
|---|---|
| `uniform name: type = default;` | A value that a scene can set: `f32`, `i32`, `u32`, `bool`, `vec2<f32>`, `vec3<f32>`, `vec4<f32>` or `texture_2d<f32>`. Without a default it is 0, and a texture is white. |
| `: source_color` after the type | It is a color. A scene can then write `"gold"` or `"#rrggbb"`. A texture with colors needs it too; one with heights or directions must not have it. |
| `varying name: type;` | Set in `vertex()`, and known between the corners in `fragment()` and `light()` |
| `SAMPLER`, `SAMPLER_NEAREST` | For reading textures: `textureSample(gusts, SAMPLER, UV)`, and `textureSampleLevel(gusts, SAMPLER, UV, 0.0)` in `vertex()`. Both repeat the texture; the second one keeps its pixels sharp. |

You can add functions, structs and constants of your own. The names in capitals are those of Godot:

| Name | Type | Where | Meaning |
|---|---|---|---|
| `VERTEX`, `NORMAL` | `vec3<f32>` | `vertex` | A corner and its direction, in meters along the axes of the thing. After its bones, if it has any. Change them to move it. |
| `VERTEX`, `NORMAL` | `vec3<f32>` | `fragment`, `light` | Where the surface is in the world, and where it faces. `fragment` can change `NORMAL`. |
| `UV`, `COLOR` | `vec2<f32>`, `vec4<f32>` | all | The place in a picture, and the color of the thing times that of the corner |
| `TIME` | `f32` | all | Seconds that the game has played. It stands still while the game is paused, and starts over after an hour. |
| `MODEL_MATRIX`, `NODE_POSITION_WORLD` | `mat4x4<f32>`, `vec3<f32>` | `vertex` | Where the thing is, or this one particle or copy |
| `INSTANCE_CUSTOM` | `vec4<f32>` | `vertex` | For particles. `x` is a number by chance from 0 to 1 that stays the same for each, `y` the part of its life that is over, from 0 to 1, `z` how many seconds it has been there, and `w` how many it lives. A `varying` brings them to `fragment()`. For everything else all are 0. |
| `CAMERA_POSITION_WORLD` | `vec3<f32>` | all | Where the camera is, also while a shadow is drawn |
| `VIEW` | `vec3<f32>` | `fragment`, `light` | The direction to the camera |
| `FRAGCOORD`, `SCREEN_UV`, `FRONT_FACING` | `vec4<f32>`, `vec2<f32>`, `bool` | `fragment`, `light` | The pixel, where that is in the picture from 0 to 1, and whether it is the front |
| `ALBEDO`, `ALPHA` | `vec3<f32>`, `f32` | `fragment` | The color, which starts with that of the thing and its picture. Setting `ALPHA` makes it clear. |
| `ALPHA_SCISSOR_THRESHOLD` | `f32` | `fragment` | What has less `ALPHA` than this is cut out, also from the shadow. `discard` does the same. |
| `METALLIC`, `ROUGHNESS`, `SPECULAR` | `f32` | `fragment` | From 0 to 1. A file that sets one of them has a `full` surface. |
| `EMISSION`, `BACKLIGHT` | `vec3<f32>` | `fragment` | Its own light, and how much light gets through it from behind, as through a leaf |
| `NORMAL_MAP`, `NORMAL_MAP_DEPTH` | `vec3<f32>`, `f32` | `fragment` | A bump from a texture, and how strong it is |
| `LIGHT`, `LIGHT_COLOR`, `ATTENUATION` | `vec3<f32>`, `vec3<f32>`, `f32` | `light` | The direction to the light, its color, and how much of it arrives here. Shadows are already part of `ATTENUATION`. |
| `LIGHT_IS_DIRECTIONAL` | `bool` | `light` | Whether it is a sun |
| `DIFFUSE_LIGHT`, `SPECULAR_LIGHT` | `vec3<f32>` | `light` | Add to these. The first one is multiplied with `ALBEDO` afterwards. `light()` runs once for each light. |
| `PI`, `TAU`, `E` | `f32` | all | |

What differs from Godot:

- The language is WGSL: `let` can't be changed later, `var` can, and types come after names. `VERTEX.xz += ...` doesn't exist, only `VERTEX.x += ...` or a whole new `VERTEX`.
- `fragment` and `light` work in the space of the world, not in that of the camera.
- There is no `render_mode`. `unlit`, `glow`, `shadows` and `surface` are fields in the scene. On something `unlit` or with `glow`, `light()` isn't used.
- Light doesn't fall on sprites, tiles, particles and words, unless their material has a `light()`. Then they also get shadows, but throw none.
- There is no `extra_cull_margin`. Whatever a `vertex()` moves is always drawn, except for [`copies`](#copies), of which there can be thousands: those are left out when they are 2 meters outside of the picture. What moves farther than that needs entities with a `model`.

A file can have 3 textures, 61 other uniforms and 8 `varying`. `systole check` reports a mistake with its file and line, and `systole reload` reads the files again while the game goes on. If one of them has a mistake, everything keeps running as before. `systole shot` reads the files each time, and draws in pink what has a shader that can't be used.

`demos/grove` has four of them: trees, grass, a pond, and leaves that the wind takes along, which are particles. Most of the grass is one entity with `copies`. `tests/materials` and `tests/forest` have them on everything that can have one.

## Meshes made in code

For everything whose shape isn't known before the game runs: the ground of a world of blocks, mountains, roads, a rock that looks different each time.

```blood
pub fn Draw.made(mut d: Draw, name: str, at: Place, look: Finish = Finish {}, make: (mut Shape) -> ())
pub fn place_at(pos: Vec3) -> Place
pub struct Finish { texture: str = "", color: str = "white", clear: bool = false, unlit: bool = false, glow: bool = false, fogless: bool = false, shadows: Shadows = .Full, surface: Surface = .Simple, material: Option<Material> = .None }
```

`d.made` belongs in a `draw` function. It draws the mesh called `name`, and `make` fills it with corners and triangles:

```blood
pub fn draw(w: systole.World<Parts>, mut d: systole.Draw) {
    d.made("stairs", systole.place_at(systole.vec3(0.0, 0.0, -4.0)), color: "silver") { s =>
        for i in 0..8u64 {
            let n = i.to_f64()
            s.box(systole.vec3(0.0, 0.0, 0.0 - n), systole.vec3(2.0, (n + 1.0) * 0.25, 1.0 - n))
        }
    }
}
```

**`make` only runs if the window doesn't have a mesh of this name yet.** That is what makes large worlds fast. It also means that **a mesh that has changed needs another name**, so put everything into the name that the mesh depends on, such as `"rock ${r.seed}"` or `"land $x $z, change ${c.changes}"`. A mesh that wasn't in a picture for half a second is forgotten, so old names cost nothing.

- The same name can be drawn in many places, and all of them together are one draw.
- `at` is where the mesh is and how it is turned: `place_at(pos)`, or `w.place(i)` for the place of an entity. The corners are measured from there.
- What the mesh is made from belongs in a component, like all data. The mesh itself isn't part of the world, so it isn't saved, and after `restore` or `reload` it is made again.
- It is only a picture. Physics, `pick` and `systole frame` don't know it. Give an entity a `collider`, or work out in `tick` what is solid, as [blocks](systole/demos/blocks/src/game.blood) does.

### Filling a mesh

```blood
pub fn Shape.box(mut s: Shape, low: Vec3, high: Vec3)
pub fn Shape.side(mut s: Shape, side: Side, low: Vec3, high: Vec3, shade: [f64; 4] = BRIGHT)
pub fn Shape.quad(mut s: Shape, corners: [Vec3; 4], shade: [f64; 4] = BRIGHT)
pub fn Shape.corner(mut s: Shape, at: Vec3, u: f64 = 0.0, v: f64 = 0.0, normal: Vec3 = Vec3 {}) -> u64
pub fn Shape.triangle(mut s: Shape, a: u64, b: u64, c: u64)
```

`box` and `side` are for blocks. `quad` is a flat piece with four corners: bottom left, bottom right, top right and top left, as seen from its front. `shade` has a number for each of them, usually 1. Less makes it darker, for places that little light gets to.

`corner` answers a number, and `triangle` connects three of them. Without a `normal`, the direction that it faces, a corner gets one from its triangles. So a surface whose triangles share corners looks smooth, and one with corners of its own for each triangle has edges. Both sides of everything can be seen.

These say how whatever comes after them looks:

```blood
pub fn Shape.paint(mut s: Shape, color: str)
pub fn Shape.tile(mut s: Shape, n: u64, columns: u64, rows: u64)
pub fn Shape.repeat(mut s: Shape, across: f64, up: f64)
```

`tile` takes one tile of a `texture` that is a sheet of them, counted from 0 at the top left, like the frames of a sprite. A tile never shows anything of those next to it. `repeat` repeats it across each quad, so that one large quad can take the place of many blocks. `u` and `v` of a `corner` go from 0 to 1 across the tile, from its top left, and beyond that it starts over.

### Worlds of blocks

```blood
pub enum Side { Left, Right, Bottom, Top, Back, Front }
pub const SIDES: [Side; 6]
pub fn Side.way(side: Side) -> Vec3
pub fn Side.corners(side: Side, low: Vec3, high: Vec3) -> [Vec3; 4]
```

One mesh for 16 by 16 columns of blocks is a good size. Leave out the sides that nobody can see: `side.way()` leads to the neighbor.

```blood
for side in systole.SIDES {
    let way = side.way()
    if is_solid(x + way.x.to_i64(), y + way.y.to_i64(), z + way.z.to_i64()) { continue }
    s.tile(tile_of(block, side), 4, 4)
    s.side(side, low, low.add(systole.vec3(1.0, 1.0, 1.0)))
}
```

### How it looks

The fields of `Finish` go right into the call, as `color` does above, and mean the same as those of the `mesh` component. Where a `texture` is less than half solid it has a hole, for leaves and grass, and light gets through that. With `clear: true`, or a `color` that isn't quite solid such as `#3e82f7a0`, the whole mesh is mixed with what is behind it instead, like water or glass. It throws no shadow then, and such meshes are drawn from far to near by where their `at` is.

A mistake, such as a triangle that uses a corner that isn't there, refuses the picture with the code `bad_mesh` and the mesh's name.

## Sound and animation

```blood
pub fn Commands.play_sound(mut c: Commands, file: str, volume: f64 = 1.0, pitch: f64 = 1.0)
pub fn Commands.play_sound_at(mut c: Commands, file: str, pos: Vec3, range: f64, volume: f64 = 1.0, pitch: f64 = 1.0)
pub fn World.sound_seconds<G>(w: World<G>, file: str) -> Option<f64>
pub fn Entity.play<G>(mut e: Entity<G>, clip: str, fade: f64 = 0.2)
pub fn Entity.play_once<G>(mut e: Entity<G>, clip: str, fade: f64 = 0.2)
pub fn World.clip_ended<G>(w: World<G>, i: u64) -> bool
pub fn World.clip_seconds<G>(w: World<G>, i: u64) -> f64
```

`cmd.play_sound("hit.wav")` plays a file from `assets/` once, as loud everywhere. `cmd.play_sound_at("hit.wav", w.entities[i].pos(), 25.0)` plays it at a place in the world: it is softer the farther that is from the camera, comes from the side on which it is, and can't be heard from 25 meters on. For music, and for sounds that move along with something, use the `sound` component. With a `range` it comes from where its entity is.

`w.entities[i].play("Walk")` goes over to a clip of the entity's model, and calling it in every tick is fine. `play_once` stays at the end of the clip, and starts over if it is called again.

## Saving

```blood
pub fn Commands.remember(mut c: Commands, name: str, value: std.json.Value, player: u64 = 1)
pub fn Commands.recall(mut c: Commands, name: str, player: u64 = 1)
pub fn field(v: std.json.Value, name: str) -> Option<std.json.Value>
```

`cmd.remember("best", systole.to_value(points))` keeps a value under a name, even after the game has ended. `cmd.recall("best")` asks for it, and the next tick gets the answer as the act `recalled`, with its `name` and its `value`. The value is `null` if nothing was kept:

```blood
if input.act("recalled") is .Some(a) && systole.field(a, "value") is .Some(v) && v.as_i64() is .Some(best) {
    systole.change(mut w.entities[at].game.score) { s => s.best = best }
}
```

`input.act` answers only the last of several acts with the same ID. To recall more than one value, keep them together under one name, ask in different ticks, or go through `input.acts`, where each has an `id` and a `value`.

Names have letters, digits, `-` and `_`, 64 at most. Any other name undoes the whole tick. Each session keeps its own values, in `.systole/saves/SESSION/` in the game's folder. An exported game keeps them in the player's own folder, see section 9 of the [design](DESIGN.md). Replaying a recording changes none of them.

## The window

```blood
pub fn Commands.close_window(mut c: Commands, player: u64 = 1)
pub fn Commands.toggle_full_screen(mut c: Commands, player: u64 = 1)
```

`cmd.hold_mouse` is described [above](#the-mouse). `cmd.close_window()` closes it and pauses the game, for a Quit button, for example. In an exported game, closing the window ends the game. `cmd.toggle_full_screen()` fills the screen or goes back, everywhere but in X11 windows on Linux. Without a window, both only leave a message in the log.

### A lower resolution

In a large window, a graphics card may be too slow for the world, though not for the interface. The `camera` has a `resolution` for that, as a part of all pixels each way. It can change from one tick to the next, so a menu can offer it: a slider with `"value": "menu.settings.detail"`, and then

```blood
for i in 0..w.entities.len() { systole.change(mut w.entities[i].camera) { c => c.resolution = .Some(detail) } }
```

0.7 takes about half of the work for all pixels of the world, and the interface stays as sharp as it is. What doesn't depend on pixels, such as shadow maps and thousands of things, takes as long as before.

## Messages

```blood
pub fn Commands.log(mut c: Commands, text: str)
```

`systole log` shows them, with their tick. A command that runs into a crash keeps the messages from before it.

## Easy mistakes in Blood

- A decimal number has no type of its own, so `let x = 0.0` is often refused. Write `let x: f64 = 0.0`.
- A text that is a parameter can't be stored as it is. Store `name.clone()`.
- `floor`, `sin`, `atan2` and the like are in `std.f64`: `std.f64.floor(x)`. `min` and `max` for whole numbers are in `std.num`.

`blood show systole.World.spawn` prints the definition of anything named here.

Editors have more parts, such as `systole.Doc` for open files and `show_scene`. [Section 11 of the design](DESIGN.md#11-parts-for-editors) describes them.
