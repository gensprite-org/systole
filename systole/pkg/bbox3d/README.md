# bbox3d

[bbox3d](https://github.com/Joseluk/bbox3d) 0.2.3 by José García: Box3D by Erin Catto, rewritten in Blood. It is under the MIT
licence in `LICENSE`, and `THIRD-PARTY-NOTICES.md` names what it includes. `blood test pkg/bbox3d` runs its own tests. Systole uses it through `pkg/box`.

What differs from the original:

- `kept.blood` was added. Systole makes a new world in every tick, so the forces that things pressed on each other with are taken out of one
  world and put into the next. It also lends the world a mesh, instead of copying one in every tick. For that,
  `World.create_shape` isn't `priv`.
- `update_convex_contact` in `dynamics/contact_update.blood` asks whether a contact has points and not whether it touched, because one in a new
  world can have some from the tick before. Without this, towers fall over.
- `StepHooks.pre_stop` was added, which `dynamics/continuous.blood` asks instead of `pre_solve`.
- The step with several threads is left out, and with it the permission for threads, which every game would need too. `threads/types.blood` has
  the types of it that a world has room for.
