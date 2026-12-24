"""Forward kinematics on a toolkit rig with GeckoLib 4 semantics, for planted-foot gaits.

Used by living_boss and living_polar_bear (and as an FK audit for every clip): weight-bearing feet
are authored as targets on the ground and the joint angles are solved with the same maths GeckoLib
and the bestiary viewer use, so a planted foot neither slides, floats nor sinks.

GeckoLib: render space mirrors geo X; a bone's matrix is
    parent * T(position) * T(pivot) * Rz(z) * Ry(-y) * Rx(-x) * S * T(-pivot)
with rotation = rest + animation (degrees), position x negated in render space, keys linearly
interpolated. Everything here takes and returns geo-space points (model left = +X, y up, -Z front).
"""
from __future__ import annotations

import math

# affine matrices as ((r00, r01, r02, t0), (r10, ...), (r20, ...)) in render space


def _mul(a, b):
    return tuple(tuple(a[i][0] * b[0][j] + a[i][1] * b[1][j] + a[i][2] * b[2][j] + (a[i][3] if j == 3 else 0.0)
                       for j in range(4)) for i in range(3))


def _apply(m, p):
    return tuple(m[i][0] * p[0] + m[i][1] * p[1] + m[i][2] * p[2] + m[i][3] for i in range(3))


_ID = ((1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0))


class Rig:
    def __init__(self, bones):
        self.bones = {b.name: b for b in bones}
        self.order = []
        seen = set()

        def visit(n):
            if n in seen:
                return
            p = self.bones[n].parent
            if p:
                visit(p)
            seen.add(n)
            self.order.append(n)
        for n in self.bones:
            visit(n)

    def local(self, name: str, ch: dict | None = None):
        b = self.bones[name]
        ch = ch or {}
        r = ch.get("rotation", (0, 0, 0))
        p = ch.get("position", (0, 0, 0))
        s = ch.get("scale", (1, 1, 1))
        ax, ay, az = (-math.radians(b.rotation[0] + r[0]), -math.radians(b.rotation[1] + r[1]),
                      math.radians(b.rotation[2] + r[2]))
        cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
        # R = Rz * Ry * Rx
        rm = ((cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx),
              (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx),
              (-sy, cy * sx, cy * cx))
        rs = tuple(tuple(rm[i][j] * s[j] for j in range(3)) for i in range(3))
        piv = (-b.pivot[0], b.pivot[1], b.pivot[2])
        tr = (-p[0], p[1], p[2])
        t = tuple(tr[i] + piv[i] - (rs[i][0] * piv[0] + rs[i][1] * piv[1] + rs[i][2] * piv[2]) for i in range(3))
        return tuple(rs[i] + (t[i],) for i in range(3))

    def matrices(self, pose: dict | None = None) -> dict:
        """pose: bone -> {"rotation": [x, y, z] offset, "position": [...], "scale": [...]}."""
        pose = pose or {}
        out = {}
        for n in self.order:
            m = self.local(n, pose.get(n))
            par = self.bones[n].parent
            out[n] = _mul(out[par], m) if par else m
        return out

    def rechain(self, mats: dict, pose: dict, names) -> dict:
        """Recompute only ``names`` (and their descendants listed after them) on top of ``mats``."""
        out = dict(mats)
        for n in self.order:
            if n in names or (self.bones[n].parent in names and names.add(n) is None):
                par = self.bones[n].parent
                m = self.local(n, pose.get(n))
                out[n] = _mul(out[par], m) if par else m
        return out

    def point(self, mats, bone: str, p) -> tuple[float, float, float]:
        v = _apply(mats[bone], (-p[0], p[1], p[2]))
        return -v[0], v[1], v[2]

    def corners(self, mats, bone: str):
        for c in self.bones[bone].cubes:
            (x0, y0, z0), (sx, sy, sz) = c[0], c[1]
            for x in (x0, x0 + sx):
                for y in (y0, y0 + sy):
                    for z in (z0, z0 + sz):
                        yield self.point(mats, bone, (x, y, z))

    def lowest(self, mats, bones) -> tuple[float, float, float]:
        return min((pt for b in bones for pt in self.corners(mats, b)), key=lambda q: q[1])


# ---------------------------------------------------------------- clip sampling
class Sampler:
    """Pose of a toolkit clip ({"bones": {bone: {channel: {time: [x, y, z]}}}}) at any time."""

    def __init__(self, clip: dict) -> None:
        import bisect
        self._bisect = bisect.bisect_right
        self.tracks = []
        for bone, chans in clip.get("bones", {}).items():
            for name, keys in chans.items():
                if isinstance(keys, dict) and keys:
                    ks = sorted((float(k), v) for k, v in keys.items())
                    self.tracks.append((bone, name, [k[0] for k in ks], [k[1] for k in ks]))

    def __call__(self, t: float) -> dict:
        pose = {}
        for bone, name, ts, vs in self.tracks:
            i = self._bisect(ts, t)
            if i == 0:
                v = vs[0]
            elif i >= len(ts):
                v = vs[-1]
            else:
                t0, t1 = ts[i - 1], ts[i]
                f = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
                v = [x + (y - x) * f for x, y in zip(vs[i - 1], vs[i])]
            pose.setdefault(bone, {})[name] = list(v)
        return pose


def sample(clip: dict, t: float) -> dict:
    return Sampler(clip)(t)


def solve(f, target: float, lo: float, hi: float, iters: int = 40) -> float:
    """x in [lo, hi] with f(x) = target, f monotonic (either direction)."""
    flo = f(lo) - target
    for _ in range(iters):
        mid = (lo + hi) / 2
        fm = f(mid) - target
        if (fm < 0) == (flo < 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def smooth(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def foot_report(rig: Rig, clip: dict, feet: dict, steps: int = 48, contact: float = 0.25):
    """Per foot over the clip: lowest/highest point (y, absolute: ground is 0), fraction of the
    cycle on the ground (lowest corner within ``contact`` of 0), mean z speed of the contact point
    while planted (px/s, + = backwards, the body moving forward over it) and the worst deviation of
    a planted step from that speed (px). ``feet``: name -> (bone list, contact point in the first
    bone's frame or None for the lowest corner)."""
    length = float(clip["animation_length"])
    track = {f: [] for f in feet}
    smp = Sampler(clip)
    for i in range(steps + 1):
        mats = rig.matrices(smp(length * i / steps))
        for f, (bs, pt) in feet.items():
            low = rig.lowest(mats, bs)
            track[f].append((low[1], (rig.point(mats, bs[0], pt) if pt else low)[2]))
    dt = length / steps
    rep = {}
    for f, tr in track.items():
        v = [(b[1] - a[1]) / dt for a, b in zip(tr, tr[1:]) if a[0] < contact and b[0] < contact]
        mean = sum(v) / len(v) if v else 0.0
        rep[f] = {"min": round(min(p[0] for p in tr), 2), "max": round(max(p[0] for p in tr), 2),
                  "stance": round(len(v) / steps, 2), "v": round(mean, 1),
                  "slip": round(max((abs(x - mean) * dt for x in v), default=0.0), 3)}
    return rep


def lift_clear(rig: Rig, bones: dict, legs, length: float, step: float = 1 / 30, floor: float = 0.0) -> None:
    """Dense position keys that slide a leg along its socket wherever its lowest corner would dip
    below ``floor`` (between solved keys, or in authored swings), in place."""
    n = max(2, round(length / step))
    smp = Sampler({"bones": bones})
    fixes = {leg: {} for leg in legs}
    changed = set()
    for i in range(n + 1):
        t = length * i / n
        pose = smp(t)
        mats = rig.matrices(pose)
        for leg in legs:
            pos = pose.get(leg, {}).get("position", [0, 0, 0])
            low = rig.lowest(mats, [leg])[1]
            fixes[leg][t] = [pos[0], pos[1] + max(0.0, floor - low) * 1.02, pos[2]]
            if low < floor - 1e-3:
                changed.add(leg)
    for leg in changed:
        bones.setdefault(leg, {})["position"] = _fmt(fixes[leg])


# ---------------------------------------------------------------- authoring helpers
def eased(points: dict[float, list[float]], sub: int = 2) -> dict[str, list[float]]:
    """Keyframes with ease-in-out between every pair of keys (GeckoLib interpolates linearly, so
    ``sub`` smoothstep in-betweens are inserted per segment)."""
    ks = sorted(points.items())
    out = {}
    for (t0, a), (t1, b) in zip(ks, ks[1:]):
        for j in range(sub + 1):
            u = j / (sub + 1)
            f = smooth(u)
            out[t0 + (t1 - t0) * u] = [x + (y - x) * f for x, y in zip(a, b)]
    out[ks[-1][0]] = ks[-1][1]
    return {f"{t:.4g}": [round(v, 3) for v in val] for t, val in sorted(out.items())}


def key_times(bones: dict) -> list[float]:
    ts = set()
    for chans in bones.values():
        for keys in chans.values():
            if isinstance(keys, dict):
                ts.update(round(float(t), 4) for t in keys)
    return sorted(ts)


def _fmt(d: dict) -> dict:
    return {f"{t:.4g}": [round(v, 3) for v in val] for t, val in sorted(d.items())}


def solve_x(rig: Rig, par, leg: str, p, h: float, tz: float) -> float:
    """X rotation (degrees, nearest to 0) that puts point p of ``leg`` at world z = tz. With only
    the X angle free, z(a) = A + B cos a + C sin a exactly, so three samples fit it."""
    def z(a):
        return rig.point({leg: _mul(par, rig.local(leg, {"rotation": [a, 0, 0], "position": [0, h, 0]}))}, leg, p)[2]
    z0, zp, zm = z(0.0), z(90.0), z(-90.0)
    a_, c_ = (zp + zm) / 2, (zp - zm) / 2
    b_ = z0 - a_
    r = math.hypot(b_, c_)
    phi = math.atan2(c_, b_)
    k = max(-1.0, min(1.0, (tz - a_) / r)) if r > 1e-9 else 1.0
    cands = [math.degrees(phi + math.acos(k)), math.degrees(phi - math.acos(k))]
    cands = [((c + 180) % 360) - 180 for c in cands]
    return min(cands, key=abs)


def plant_rigid(rig: Rig, bones: dict, legs: dict[str, tuple[float, float, float]], times=None,
                targets=None) -> None:
    """Keep rigid (one-cube) legs planted while the body moves, in place.

    ``legs`` maps a leg bone to the geo point under the hoof (bottom centre, leg frame). For every
    key time the authored pose is sampled; the leg's X rotation is solved so the hoof centre stays
    at its target z and the leg slides along its socket so the lowest hoof corner sits at the target
    height (the top of the leg hides inside the body). ``targets``: optional fn(leg, t) -> (dz, dy)
    offset from the rest spot (swing phases). Leg keys at the solved times replace authored ones.
    """
    home = {leg: rig.point(rig.matrices({}), leg, p) for leg, p in legs.items()}
    times = sorted(times if times is not None else key_times(bones))
    res = {leg: ({}, {}) for leg in legs}
    smp = Sampler({"bones": bones})
    for t in times:
        pose = smp(t)
        mats = rig.matrices(pose)
        for leg, p in legs.items():
            par = mats[rig.bones[leg].parent]
            dz, dy = targets(leg, t) if targets else (0.0, 0.0)
            tz, ty = home[leg][2] + dz, dy
            h, th = 0.0, 0.0
            for _ in range(3):
                th = solve_x(rig, par, leg, p, h, tz)
                m = _mul(par, rig.local(leg, {"rotation": [th, 0, 0], "position": [0, h, 0]}))
                h += ty - rig.lowest({leg: m}, [leg])[1]
            res[leg][0][t] = [th, 0, 0]
            res[leg][1][t] = [0, h, 0]
    for leg, (rot, pos) in res.items():
        ch = bones.setdefault(leg, {})
        for name, solved in (("rotation", rot), ("position", pos)):
            merged = {float(k): v for k, v in ch.get(name, {}).items()}   # authored keys elsewhere stay
            merged.update(solved)
            ch[name] = _fmt(merged)


MISSES: list = []


def plant_chain(rig: Rig, bones: dict, legs: dict, times, targets, bend: dict | None = None) -> dict:
    """Three-part legs (upper, lower, paw; X rotations only) solved so the paw follows a target, in place.

    ``legs``: upper bone -> (lower bone, paw bone, toe point, heel point), points on the sole in the
    paw's frame. ``targets(leg, t)`` -> (dz, dy, pitch): offset of the sole centre from its rest spot
    and the paw's world pitch in degrees (+ = toes down / heel lifted, - = toes up). With the toes
    down the paw rolls about the toe, with the toes up about the heel, so a planted sole never slides
    while it rolls. ``bend``: upper bone -> +1 (joint folds the foot back, a wrist) or -1 (a hock).
    Returns the worst residual (px) for checking reach.
    """
    bend = bend or {}
    rest = rig.matrices({})
    home = {}
    for up, (lo, paw, toe, heel) in legs.items():
        a, b = rig.point(rest, paw, toe), rig.point(rest, paw, heel)
        home[up] = (a, b)
    smp = Sampler({"bones": bones})
    out = {up: {n: {} for n in (up, lo, paw)} for up, (lo, paw, _, _) in legs.items()}
    worst = 0.0
    for t in times:
        pose = smp(t)
        mats = rig.matrices(pose)
        for up, (lo, paw, toe, heel) in legs.items():
            par = mats[rig.bones[up].parent]
            dz, dy, pitch = targets(up, t)
            (tz0, ty0), (hz0, hy0) = (home[up][0][2], home[up][0][1]), (home[up][1][2], home[up][1][1])
            ln = hz0 - tz0                                  # sole length (toe at -Z)
            a = math.radians(pitch)
            cz = (tz0 + hz0) / 2 + dz
            if pitch >= 0:   # roll about the toe: toe stays put, heel rises
                pz, py, which = cz - ln / 2, ty0 + dy, toe
            else:            # roll about the heel: heel stays put, toes rise
                pz, py, which = cz + ln / 2, hy0 + dy, heel

            def chain(u, l, p):
                m1 = _mul(par, rig.local(up, {"rotation": [u, 0, 0]}))
                m2 = _mul(m1, rig.local(lo, {"rotation": [l, 0, 0]}))
                m3 = _mul(m2, rig.local(paw, {"rotation": [p, 0, 0]}))
                return {paw: m3}

            def paw_for(u, l):
                p = 0.0
                for _ in range(3):   # world pitch is linear in the paw angle for a planar chain
                    m = chain(u, l, p)
                    ta, he = rig.point(m, paw, toe), rig.point(m, paw, heel)
                    cur = math.degrees(math.atan2(he[1] - ta[1], he[2] - ta[2]))
                    p += pitch - cur
                return p

            def err(u, l):
                p = paw_for(u, l)
                q = rig.point(chain(u, l, p), paw, which)
                return q[2] - pz, q[1] - py, p

            u, l = 0.0, 12.0 * bend.get(up, 1)
            for _ in range(12):
                ez, ey, _ = err(u, l)
                if abs(ez) + abs(ey) < 1e-3:
                    break
                e = 0.5
                a1, b1, _ = err(u + e, l)
                a2, b2, _ = err(u, l + e)
                j = ((a1 - ez) / e, (a2 - ez) / e, (b1 - ey) / e, (b2 - ey) / e)
                det = j[0] * j[3] - j[1] * j[2]
                if abs(det) < 1e-9:
                    l += 3 * bend.get(up, 1)
                    continue
                du = (-ez * j[3] + ey * j[1]) / det
                dl = (ez * j[2] - ey * j[0]) / det
                step = max(1.0, (du * du + dl * dl) ** 0.5 / 15)
                u, l = u + du / step, l + dl / step
                if bend.get(up, 1) * l < 0:      # never bend the joint the wrong way
                    l = 0.0
            ez, ey, p = err(u, l)
            worst = max(worst, abs(ez) + abs(ey))
            if abs(ez) + abs(ey) > 0.3:
                MISSES.append((up, round(t, 3), round(ez, 2), round(ey, 2)))
            out[up][up][t] = [u, 0, 0]
            out[up][lo][t] = [l, 0, 0]
            out[up][paw][t] = [p, 0, 0]
    for up, chans in out.items():
        for name, keys in chans.items():
            ch = bones.setdefault(name, {})
            merged = {float(k): v for k, v in ch.get("rotation", {}).items()}
            merged.update(keys)
            ch["rotation"] = _fmt(merged)
    return worst


def newton(f, target, guess, iters: int = 16, h: float = 0.5, max_step: float = 12.0):
    """Solve f(v) = target (both length n) for v near ``guess`` with a numeric-Jacobian Newton."""
    n = len(guess)
    v = list(guess)

    def err(x):
        q = f(x)
        return [q[i] - target[i] for i in range(n)]

    e = err(v)
    for _ in range(iters):
        if sum(abs(x) for x in e) < 1e-3:
            break
        cols = []
        for k in range(n):
            w = list(v)
            w[k] += h
            ek = err(w)
            cols.append([(ek[i] - e[i]) / h for i in range(n)])
        a = [[cols[k][i] for k in range(n)] + [-e[i]] for i in range(n)]   # J d = -e
        for c in range(n):                                                 # Gauss-Jordan
            piv = max(range(c, n), key=lambda r: abs(a[r][c]))
            if abs(a[piv][c]) < 1e-9:
                return v, sum(abs(x) for x in e)
            a[c], a[piv] = a[piv], a[c]
            for r in range(n):
                if r != c:
                    fct = a[r][c] / a[c][c]
                    a[r] = [x - fct * y for x, y in zip(a[r], a[c])]
        d = [a[i][n] / a[i][i] for i in range(n)]
        s = max(1.0, max(abs(x) for x in d) / max_step)
        v = [v[i] + d[i] / s for i in range(n)]
        e = err(v)
    return v, sum(abs(x) for x in e)


def lift_root(rig: Rig, bones: dict, length: float, root: str = "root", step: float = 0.025, skip=()) -> None:
    """Dense root position keys raised wherever any cube would dip below the ground (y = 0), so a
    falling / rolling body rests on the ground instead of passing through it, in place."""
    smp = Sampler({"bones": bones})
    cubes = [b for b, bone in rig.bones.items() if bone.cubes and not any(k in b for k in skip)]
    n = max(2, round(length / step))
    keys = {}
    for i in range(n + 1):
        t = length * i / n
        pose = smp(t)
        pos = pose.get(root, {}).get("position", [0, 0, 0])
        low = rig.lowest(rig.matrices(pose), cubes)[1]
        keys[t] = [pos[0], pos[1] + max(0.0, -low), pos[2]]
    bones.setdefault(root, {})["position"] = _fmt(keys)


def close_ends(clips: dict, tol: float = 0.1) -> dict:
    """Make the last key of every channel exactly equal to the first one (loops and non-death
    one-shots) where the solvers left a rounding-size difference; returns ``clips``."""
    for name, c in clips.items():
        if name.endswith("death"):
            continue
        for chans in c.get("bones", {}).values():
            for keys in chans.values():
                if not isinstance(keys, dict) or len(keys) < 2:
                    continue
                ts = sorted(keys, key=float)
                a, b = keys[ts[0]], keys[ts[-1]]
                if a != b and all(abs(x - y) <= tol for x, y in zip(a, b)):
                    keys[ts[-1]] = list(a)
    return clips


# ---------------------------------------------------------------- walk cycles for whole mobs
def ground_speed(stride: float, duty: float, period: float, scale: float = 1.0) -> float:
    """Blocks per second the planted feet sweep back at playback rate 1.0 (``umrClipGroundSpeed``)."""
    return stride / (duty * period) * scale / 16.0


def plant_walk(rig: Rig, bones: dict, legs: dict, period: float, duty: float, stride: float, phases: dict,
               bend: dict, fold, stance_knee: float = 5.0, shift=0.0, trunk: str = "root", steps: int = 24,
               clear: float = 0.5, hop: float = 0.0, push: float = 14.0) -> float:
    """Rewrites the leg tracks of a walk so planted feet neither slide nor sink, in place.

    ``legs``: upper bone -> lower bone (the foot is fused to it) or (lower bone, foot bone); a separate foot stays
    flat on the ground, lifts its heel by ``push`` degrees at the end of the step and carries the toes up again in the
    swing. The knee follows a smooth curve (nearly straight on the ground, folded by
    ``fold`` degrees in the swing; a number or upper bone -> degrees), the hip is solved so the middle of the sole
    sweeps back at constant speed, and the trunk rides at the height its planted legs give it. What is left between two
    planted legs is taken up in the hip socket. ``bend``: +1 folds the foot back (a knee), -1 forward (an elbow in
    front of the paw); ``shift`` moves the middle of the step along z (number or per leg); ``hop``: px the trunk rises
    while no foot is down (gallop). Returns the largest socket travel (px)."""
    def per_leg(value, leg):
        return value[leg] if isinstance(value, dict) else value

    rest = rig.matrices({})
    legs = {up: (chain,) if isinstance(chain, str) else tuple(chain) for up, chain in legs.items()}
    soles, home = {}, {}
    for up, chain in legs.items():
        lo = chain[-1]
        pts = [(x, y, z) for (o, s, *_r) in rig.bones[lo].cubes for x in (o[0], o[0] + s[0])
               for y in (o[1], o[1] + s[1]) for z in (o[2], o[2] + s[2])]
        low = min(rig.point(rest, lo, p)[1] for p in pts)
        soles[up] = [p for p in pts if rig.point(rest, lo, p)[1] < low + 0.8]
        home[up] = sum(rig.point(rest, lo, p)[2] for p in soles[up]) / len(soles[up])

    def path(up, t):
        """(sole offset along z, knee angle, pitch of a separate foot, planted) of a leg at time t."""
        ph = (t / period - phases[up]) % 1.0
        ph = 0.0 if ph > 1.0 - 1e-6 else ph
        mid, straight = per_leg(shift, up), stance_knee - bend[up] * rig.bones[legs[up][0]].rotation[0]
        if ph <= duty + 1e-6:
            return stride * (ph / duty - 0.5) + mid, bend[up] * straight, push * smooth((ph / duty - 0.75) / 0.25), True
        u = (ph - duty) / (1.0 - duty)
        arc = math.sin(math.pi * u ** 0.85) ** 1.3 * per_leg(fold, up)
        pitch = push * math.cos(math.pi * u) * (1.0 - smooth((u - 0.75) / 0.25))
        return stride * (0.5 - smooth(u)) + mid, bend[up] * (straight + arc), pitch, False

    smp = Sampler({"bones": bones})
    times = [period * i / steps for i in range(steps + 1)]
    tracks = {b: {} for up, chain in legs.items() for b in (up, *chain)}
    sockets, heights, worst = {up: {} for up in legs}, {}, 0.0
    for t in times[:-1]:
        pose = smp(t)
        base = pose.get(trunk, {}).get("position", [0, 0, 0])
        pose[trunk] = {**pose.get(trunk, {}), "position": [base[0], 0.0, base[2]]}
        mats = rig.matrices(pose)
        lows = {}
        for up, chain in legs.items():
            dz, knee, pitch, planted = path(up, t)
            sole = chain[-1]
            yz = {b: pose.get(b, {}).get("rotation", [0, 0, 0])[1:] for b in (up, *chain)}
            tilt, above = sum(rig.bones[b].rotation[0] for b in (up, *chain)), rig.bones[up].parent
            while above:
                tilt += rig.bones[above].rotation[0] + pose.get(above, {}).get("rotation", [0, 0, 0])[0]
                above = rig.bones[above].parent

            def foot(hip, k):
                m = _mul(mats[rig.bones[up].parent], rig.local(up, {"rotation": [hip, *yz[up]]}))
                m = _mul(m, rig.local(chain[0], {"rotation": [k, *yz[chain[0]]]}))
                if len(chain) > 1:
                    m = _mul(m, rig.local(sole, {"rotation": [pitch - tilt - hip - k, *yz[sole]]}))
                pts = [rig.point({sole: m}, sole, p) for p in soles[up]]
                return sum(p[2] for p in pts) / len(pts), min(p[1] for p in pts)
            z0, zp, zm = foot(0.0, knee)[0], foot(90.0, knee)[0], foot(-90.0, knee)[0]
            mean, side = (zp + zm) / 2, (zp - zm) / 2          # z(hip) = mean + front cos + side sin, exactly
            front = z0 - mean
            reach = max(-1.0, min(1.0, (home[up] + dz - mean) / math.hypot(front, side)))
            hips = [math.degrees(math.atan2(side, front) + sign * math.acos(reach)) for sign in (1, -1)]
            hip = min(((h + 180) % 360 - 180 for h in hips), key=abs)
            tracks[up][t], tracks[chain[0]][t] = [hip, *yz[up]], [knee, *yz[chain[0]]]
            if len(chain) > 1:
                tracks[sole][t] = [pitch - tilt - hip - knee, *yz[sole]]
            lows[up] = (foot(hip, knee)[1], planted)
            sockets[up][t] = lows[up]
        down = [low for low, planted in lows.values() if planted]
        heights[t] = (base, -sum(down) / len(down) if down else None)
    grounded = [h for _, h in heights.values() if h is not None]
    ride = {t: max(grounded) + hop if h is None else h for t, (_, h) in heights.items()}
    ts = times[:-1]
    ride = {t: (ride[ts[i - 1]] + 2 * ride[t] + ride[ts[(i + 1) % len(ts)]]) / 4 for i, t in enumerate(ts)}
    for up in legs:
        slide = {}
        for t in ts:
            low, planted = sockets[up][t]
            gap = low + ride[t]
            ph = (t / period - phases[up]) % 1.0
            over = 0.0 if planted else clear * math.sin(math.pi * (ph - duty) / (1.0 - duty))
            slide[t] = [0, -gap if planted else max(0.0, over - gap), 0]
            worst = max(worst, abs(slide[t][1]))
        slide[times[-1]] = list(slide[0.0])
        bones.setdefault(up, {})["position"] = _fmt(slide)
    for bone, keys in tracks.items():
        keys[times[-1]] = list(keys[0.0])
        bones.setdefault(bone, {})["rotation"] = _fmt(keys)
    lift = {t: [heights[t][0][0], ride[t], heights[t][0][2]] for t in ts}
    lift[times[-1]] = list(lift[0.0])
    bones.setdefault(trunk, {})["position"] = _fmt(lift)
    return worst
