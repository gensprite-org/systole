# Physics

One tick of physics in 2D and in 3D, all in Blood.

| File | What it does |
|---|---|
| `box.blood` | What both have in common: things, touches and `step` |
| `ray.blood` | Where a ray gets to a thing, in 2D and 3D |
| `walk.blood` | Characters: how far they get, what they slide along, and what they stand on, in 2D and 3D |
| `edge.blood` | Lets balls and capsules go over tiles without catching on their edges |
| `solid.blood` | 3D: makes a world of bbox3d (`pkg/bbox3d`), lets it take one step and reads the answer |
| `flat/` | 2D: the parts of [Box2D](https://box2d.org) v3.2.0 by Erin Catto that Systole uses, rewritten from C. Its MIT licence is in `LICENSE-Box2D` |

What is in `flat/`:

| File | What it does | From |
|---|---|---|
| `math.blood` | Points, turns and places | `math_functions.h` |
| `shape.blood` | Circles, capsules and shapes with 3 to 8 corners: weight, size, and where two of them touch | `geometry.c`, `hull.c`, `shape.c`, `manifold.c` |
| `distance.blood` | How far apart two shapes are, and when they first touch on their way | `distance.c` |
| `tree.blood` | Finding the walls near something fast | `dynamic_tree.c` |
| `contact.blood` | Pushing, friction, bouncing and rolling, four contacts at a time | `contact_solver_wide.inl` |
| `leftover.blood` | The same, one at a time, for bodies that touch very many others | `contact_solver.c` |
| `step.blood` | One whole tick, with triggers and the forces kept from the last tick | `body.c`, `broad_phase.c`, `contact.c`, `constraint_graph.c`, `solver.c` |

Systole makes the world anew in every tick. So nothing sleeps, and there are no joints.

## Changing it

Keep the order of the sums. `(a + b) + c` and `a + (b + c)` round differently, and then saved worlds and recordings go another
way than before. Two tests notice:

- `scene_tests.blood` knows how 24 flat scenes and 14 in 3D have to go, to the last bit. All the flat ones went the same way in
  Box2D's C code once. 16 of them have new numbers since then: a mistake of ours let things fall through turned boxes, and
  balls caught on the edges between tiles.
- `shape_tests.blood` knows what Box2D's C code says about 9,000 shapes, 48,000 touches and 24,000 ways.

If a change is meant to move things differently, put in the new numbers that the test prints.
