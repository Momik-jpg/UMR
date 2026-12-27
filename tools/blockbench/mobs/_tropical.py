"""Motion shared by all UMR tropical fish (living_tropical_fish{,_large} and the reef_<species>)."""
from __future__ import annotations

from mobs import _fish


def clips(period_idle: float, period_swim: float, yaw: float, *, dorsal: str = "fin_dorsal") -> dict:
    from umr_mob import clip, kf
    from mobs._marine_motion import loop_track

    fins = ("fin_pectoral_left", "fin_pectoral_right")

    def flutter(period, amount):
        # the fins sway about their base line on the back and the belly, so they never leave the body
        sway = {"rotation": loop_track(period, lambda t: [0, 0, amount * _fish._w(t / period, -0.15)])}
        back = {"rotation": loop_track(period, lambda t: [0, 0, -amount * _fish._w(t / period, -0.15)])}
        return {dorsal: sway, dorsal + "_back": sway, "fin_anal": back, "fin_anal_front": back}

    idle = _fish.swim(period_idle, yaw * 0.55, fin_beat=28, fins=fins, extra=flutter(period_idle, 6), bob=0.2)
    walk = _fish.swim(period_swim, yaw, fin_beat=10, fin_fold=40, fins=fins, extra=flutter(period_swim, 7), bob=0.1)
    for name in fins:  # the pectorals stand along the flank: they row out and back, folded when swimming fast
        s = 1 if "_left" in name else -1
        idle[name] = {"rotation": loop_track(period_idle, lambda t, s=s: [0, s * (6 + 20 * _fish._w(t / period_idle)), s * 5 * _fish._w(t / period_idle, 0.25)])}
        walk[name] = {"rotation": loop_track(period_swim, lambda t, s=s: [0, s * (-16 + 6 * _fish._w(t / period_swim)), 0])}
    # guide: the Riff-Lotse waggles head-down and turns once, "follow me"
    guide = clip(1.0, {
        "body": {"rotation": kf({0: [0, 0, 0], 0.15: [14, -20, 0], 0.35: [-6, 25, 0], 0.55: [10, -18, 0], 0.75: [0, 12, 0], 1.0: [0, 0, 0]})},
        "tail": {"rotation": kf({0: [0, 0, 0], 0.1: [0, 40, 0], 0.25: [0, -40, 0], 0.4: [0, 40, 0], 0.55: [0, -35, 0], 0.7: [0, 25, 0], 1.0: [0, 0, 0]})},
        dorsal: {"rotation": kf({0: [0, 0, 0], 0.2: [0, 0, 9], 0.5: [0, 0, -9], 1.0: [0, 0, 0]})},
        dorsal + "_back": {"rotation": kf({0: [0, 0, 0], 0.2: [0, 0, 9], 0.5: [0, 0, -9], 1.0: [0, 0, 0]})},
    })
    # nibble: the cleaner pecks three times (the Putzerfisch at work)
    nibble = clip(0.8, {
        "body": {"rotation": kf({0: [0, 0, 0], 0.1: [12, 0, 0], 0.2: [0, 0, 0], 0.35: [12, 0, 0], 0.45: [0, 0, 0],
                                 0.6: [12, 0, 0], 0.7: [0, 0, 0], 0.8: [0, 0, 0]}),
                 "position": kf({0: [0, 0, 0], 0.1: [0, 0, -0.8], 0.2: [0, 0, 0], 0.35: [0, 0, -0.8], 0.45: [0, 0, 0],
                                 0.6: [0, 0, -0.8], 0.7: [0, 0, 0], 0.8: [0, 0, 0]})},
    })
    return {"idle": clip(period_idle, idle, loop=True), "walk": clip(period_swim, walk, loop=True),
            "flop": _fish.flop(drop=1.5, height=2.5), "attack": _fish.dart(), "hurt": _fish.hurt(),
            "death": _fish.death(lift=1.5), "guide": guide, "nibble": nibble}
