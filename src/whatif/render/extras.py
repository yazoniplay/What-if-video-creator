"""Background people: students at desks, cheering crowds, passersby, family.

They are smaller, a little muted and stand on a higher ground line so they read
as being further back. Everything is derived from the scene's seed, so frames
stay reproducible.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, replace

from whatif.render import anim
from whatif.render.characters import _ARM_POSES, CharAnim
from whatif.render.props import draw_prop
from whatif.render.spec import CharacterSpec, SceneSpec

SKINS = ("#f2c9a0", "#d9a06b", "#a8744a", "#7a4e32", "#4a2f20")
HAIRS = ("#1f1a17", "#4a3020", "#8a5a2b", "#c9a14a", "#2c2c34")
OUTFITS = ("#4f7cac", "#c05a5a", "#6aa56f", "#d6a441", "#8a6fb0", "#e08a4c", "#5aa5a5", "#9a9a9a")
PANTS = ("#243c43", "#3a3f58", "#5a4a3a", "#2e2e2e")
HAIR_STYLES = ("short", "long", "bun", "cap", "short")

SEATED = ("students", "coworkers")
DEFAULT_COUNT = {"students": 5, "coworkers": 3, "crowd": 7, "passersby": 4, "family": 3}
MAX_COUNT = 10
CLEARANCE = 0.1
BACK_SCALE = 0.62
BACK_GROUND = 0.945      # fraction of the main ground line (higher on screen = further back)
CROWD_POSES = ("cheer", "clap", "jump", "cheer", "clap")


@dataclass(frozen=True)
class Extra:
    spec: CharacterSpec
    phase: float
    kind: str

    def desk(self, ground: float, width: int, t: float) -> str:
        return draw_prop("desk", self.spec.x * width, ground, self.spec.scale * 1.45, t) if self.kind in SEATED else ""

    def chair(self, ground: float, width: int, t: float) -> str:
        return draw_prop("chair", self.spec.x * width, ground, self.spec.scale * 1.6, t) if self.spec.seated else ""

    def state(self, t: float, width: int) -> CharAnim:
        """Pose and motion at `t` seconds into the beat."""
        s, p, seed = self.spec, self.phase, int(self.phase * 100)
        if self.kind in SEATED:
            # Mostly write; students sometimes raise a hand, staggered across the room.
            cycle = (t * 0.22 + p) % 1.0
            pose = "raise_hand" if cycle < 0.14 and self.kind == "students" else "write"
            return anim.character_anim(pose=pose, scale=s.scale, x_fraction=s.x, width=width, t=t,
                                       entrance=None, talking=False, seed=seed, seated=True)
        if self.kind == "crowd":
            pose = CROWD_POSES[int((t * 0.5 + p * 5) // 1) % len(CROWD_POSES)]
            return anim.character_anim(pose=pose, scale=s.scale, x_fraction=s.x, width=width, t=t + p,
                                       entrance=None, talking=False, seed=seed)
        if self.kind == "passersby":
            base = anim.character_anim(pose="stand", scale=s.scale, x_fraction=s.x, width=width, t=t,
                                       entrance=None, talking=False, seed=seed)
            span = width + 400
            dx = (s.travel * t + p * span) % span - (s.x * width + 200)
            if s.travel < 0:
                dx = -((-s.travel * t + p * span) % span) + (width - s.x * width + 200)
            walk = t * anim.STRIDES_PER_SECOND + p * 3
            swing = 0.05 * math.sin(walk * anim.TAU)
            stand_r, stand_l = _ARM_POSES["stand"]
            return replace(
                base, dx=dx, walk=walk, stride=1.0,
                bob=base.bob - 6.0 * s.scale * abs(math.sin(walk * math.pi)),
                arm_r=anim._add(stand_r, ex=swing * 0.5, hx=swing), arm_l=anim._add(stand_l, ex=-swing * 0.5, hx=-swing))
        # family: relaxed, with a small wave or clap now and then
        cycle = (t * 0.18 + p) % 1.0
        pose = "wave" if cycle < 0.2 else ("clap" if cycle < 0.35 else "stand")
        return anim.character_anim(pose=pose, scale=s.scale, x_fraction=s.x, width=width, t=t,
                                   entrance=None, talking=False, seed=seed)


def make_extras(scene: SceneSpec, seed: int) -> list[Extra]:
    kind = scene.extras
    if kind is None:
        return []
    rng = random.Random(f"{seed}:{kind}:{scene.setting}")
    count = max(1, min(MAX_COUNT, scene.extras_count or DEFAULT_COUNT[kind]))
    # Keep clear of the cast and of props so nobody stands inside a cake table.
    blocked = [c.x for c in scene.characters] + [p.x for p in scene.props if p.layer == "back"]
    slots = [0.06 + 0.88 * (i + 0.5) / (count + 3) for i in range(count + 3)]
    free = [x for x in slots if all(abs(x - b) > CLEARANCE for b in blocked)]
    xs = [x + (0.0 if kind in SEATED else rng.uniform(-0.02, 0.02)) for x in free[:count]] or [slots[0]]
    people = []
    for i, x in enumerate(xs):
        scale = BACK_SCALE * rng.uniform(0.9, 1.08)
        travel = 0.0
        if kind == "passersby":
            travel = rng.choice((-1, 1)) * rng.uniform(170, 260)
        spec = CharacterSpec(
            x=x, scale=scale, facing="left" if travel < 0 else ("right" if x < 0.5 else "left"),
            expression="happy" if kind in ("crowd", "family") else "neutral",
            outfit=rng.choice(OUTFITS), pants=rng.choice(PANTS), skin=rng.choice(SKINS),
            hair=rng.choice(HAIR_STYLES), hair_color=rng.choice(HAIRS),
            seated=kind in SEATED, depth=0.6, travel=travel, extra=True)
        people.append(Extra(spec, rng.random(), kind))
    return people
