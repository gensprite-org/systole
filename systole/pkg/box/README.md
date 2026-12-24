# Physics

One tick of physics in 2D and in 3D, all in Blood.

| File | What it does |
|---|---|
| `box.blood` | What both have in common: things, touches and `step` |
| `solid.blood` | 3D: makes a world of bbox3d (`pkg/bbox3d`), lets it take one step and reads the answer |
| `flat/` | 2D: the parts of [Box2D](https://box2d.org) v3.2.0 by Erin Catto that Systole uses, rewritten from C. Its MIT licence is in `LICENSE-Box2D` |

What is in `flat/`:

| File | What it does | From |
|---|---|---|
| `math.blood` | Points, turns and places | `math_functions.h` |
| `shape.blood` | Rectangles and circles: weight, size, and where two of them touch | `geometry.c`, `shape.c`, `manifold.c` |
| `distance.blood` | How far apart two shapes are, and when they first touch on their way | `distance.c` |
| `tree.blood` | Finding the walls near something fast | `dynamic_tree.c` |
| `contact.blood` | Pushing, friction, bouncing and rolling, four contacts at a time | `contact_solver_wide.inl` |
| `leftover.blood` | The same, one at a time, for bodies that touch very many others | `contact_solver.c` |
| `step.blood` | One whole tick, with triggers and the forces kept from the last tick | `body.c`, `broad_phase.c`, `contact.c`, `constraint_graph.c`, `solver.c` |

Systole makes the world anew in every tick, and only has boxes and balls. So nothing sleeps, and there are no joints or other shapes.

## Changing it

Keep the order of the sums. `(a + b) + c` and `a + (b + c)` round differently, and then saved worlds and recordings go another
way than before. `scene_tests.blood` notices: it knows how 24 flat scenes and 14 in 3D have to go, to the last bit. The flat
ones went the same way in Box2D's C code. If a change is meant to move things differently, put in the new numbers that the test
prints.
