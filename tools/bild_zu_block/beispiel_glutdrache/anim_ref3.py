#!/usr/bin/env python3
"""Animationen für den Teile-Drachen (GeckoLib .animation.json, Bedrock-Konvention wie blockforge --pose).
Werte unten in --pose-Konvention (beim Schreiben werden x/y für Animationen umgedreht): +x hebt nach vorn liegende Teile (Hals, Kopf) und schwingt
nach unten hängende Beine nach vorn; +z hebt den rechten Flügel, -z den linken; +y dreht den Schwanz
zur rechten Drachenseite.
Aufruf: anim_teile.py <ausgabe.animation.json>
Clips: idle (Atmen, Hals/Schwanz pendeln), walk (Kreuzgang), fly (Flügelschlag, Beine angelegt), roar (Brüllen)."""
import json, math, sys

OUT = sys.argv[1]
FPS = 12


def clip(length, loop, fn):
    """fn(t) -> {bone: {"rotation": [x,y,z], "position": [x,y,z]}}; abgetastet mit FPS (linear, dicht genug)."""
    bones = {}
    n = int(round(length * FPS))
    for k in range(n + 1):
        t = k / FPS
        for bn, ch in fn(t).items():
            for cn, v in ch.items():
                if cn == "rotation":   # Animations-Konvention: x und y umgekehrt zur --pose-Konvention (geprüft)
                    v = [-v[0], -v[1], v[2]]
                bones.setdefault(bn, {}).setdefault(cn, {})[f"{t:.4f}"] = [round(float(x), 3) for x in v]
    return {"loop": loop, "animation_length": length, "bones": bones}


S = lambda t, per, ph=0.0: math.sin(2 * math.pi * (t / per + ph))
TAIL = [f"schwanz{i}" for i in range(1, 10)]


def idle(t):
    P = 3.0; b = S(t, P)
    d = {"body": {"position": [0, 0.25 * b, 0]},
         "hals1": {"rotation": [1.5 * b, 0, 0]}, "hals2": {"rotation": [1.0 * S(t, P, 0.1), 0, 0]},
         "kopf": {"rotation": [-2 * S(t, P, 0.2), 3 * S(t, 2 * P), 0]},
         "kiefer": {"rotation": [-1.5 * max(0, S(t, P, 0.3)), 0, 0]},
         "fluegel_r": {"rotation": [0, 0, 3 * b]}, "fluegel_l": {"rotation": [0, 0, -3 * b]},
         "zange": {"rotation": [0, 6 * S(t, P / 2), 0]}}
    for i, bn in enumerate(TAIL):
        d[bn] = {"rotation": [0, 4 * S(t, P, -0.08 * i), 0]}
    return d


def walk(t):
    P = 1.2; a = S(t, P); c = S(t, P, 0.5)
    d = {"body": {"position": [0, 0.4 * abs(S(t, P / 2)), 0], "rotation": [0, 2 * a, 0]},
         "hals1": {"rotation": [2 * S(t, P / 2), -2 * a, 0]}, "kopf": {"rotation": [-2 * S(t, P / 2, 0.1), 2 * a, 0]},
         # Kreuzgang: vorne rechts mit hinten links
         "vbein_r": {"rotation": [22 * a, 0, 0]}, "vbein_l": {"rotation": [22 * c, 0, 0]},
         "vbein_r_u": {"rotation": [-14 * max(0, -a), 0, 0]}, "vbein_l_u": {"rotation": [-14 * max(0, -c), 0, 0]},
         "hbein_l": {"rotation": [22 * a, 0, 0]}, "hbein_r": {"rotation": [22 * c, 0, 0]},
         "hbein_l_u": {"rotation": [-18 * max(0, -a), 0, 0]}, "hbein_r_u": {"rotation": [-18 * max(0, -c), 0, 0]},
         "fluegel_r": {"rotation": [0, 0, 4 * S(t, P / 2)]}, "fluegel_l": {"rotation": [0, 0, -4 * S(t, P / 2)]}}
    for i, bn in enumerate(TAIL):
        d[bn] = {"rotation": [0, 7 * S(t, P, -0.1 * i), 0]}
    return d


def fly(t):
    P = 1.0; f = S(t, P)
    d = {"root": {"position": [0, 10 + 1.5 * S(t, P, 0.25), 0], "rotation": [-6, 0, 0]},
         # im Flug weit ausgebreitet (Ruhehaltung ist hoch angelegt), Schlag um diese Mitte
         # Ruhehaltung steht steil (wie im Bild); im Flug Haut waagrecht: x -115, y +37 hebt Ruhe-Kippung/-Drehung auf -> Haut waagrecht
         "fluegel_r": {"rotation": [-55.5, -11.3 + 4 * S(t, P, 0.25), -61.8 + 30 * f]},
         "fluegel_l": {"rotation": [-55.5, 11.3 - 4 * S(t, P, 0.25), 61.8 - 30 * f]},
         "hals1": {"rotation": [-28, 0, 0]}, "hals2": {"rotation": [-16, 0, 0]}, "kopf": {"rotation": [36 + 2 * f, 0, 0]},
         "vbein_r": {"rotation": [-40, 0, 0]}, "vbein_l": {"rotation": [-40, 0, 0]},
         "vbein_r_u": {"rotation": [50, 0, 0]}, "vbein_l_u": {"rotation": [50, 0, 0]},
         "hbein_r": {"rotation": [-55, 0, 0]}, "hbein_l": {"rotation": [-55, 0, 0]},
         "hbein_r_u": {"rotation": [-10, 0, 0]}, "hbein_l_u": {"rotation": [-10, 0, 0]}}
    for i, bn in enumerate(TAIL):
        d[bn] = {"rotation": [3 * S(t, P, -0.12 * i), 3 * S(t, 2 * P, -0.1 * i), 0]}
    return d


def roar(t):
    L = 2.4
    u = min(1, t / 0.5) if t < 1.7 else max(0, 1 - (t - 1.7) / 0.7)     # ausholen, halten, zurück
    u = u * u * (3 - 2 * u)
    sh = 1.5 * S(t, 0.12) * (1 if 0.5 < t < 1.7 else 0)                    # Zittern beim Brüllen
    d = {"body": {"rotation": [6 * u, 0, 0], "position": [0, 1.0 * u, 0]},
         "hals1": {"rotation": [-6 * u, 0, 0]}, "hals2": {"rotation": [2 * u, 0, 0]},
         "kopf": {"rotation": [6 * u + sh, sh, 0]}, "kiefer": {"rotation": [-34 * u, 0, 0]},
         "fluegel_r": {"rotation": [-20 * u, -8 * u, -25 * u]}, "fluegel_l": {"rotation": [-20 * u, 8 * u, 25 * u]},
         "vbein_r": {"rotation": [-8 * u, 0, 0]}, "vbein_l": {"rotation": [-8 * u, 0, 0]},
         "zange": {"rotation": [0, 0, 0], "scale": [1 + 0.15 * u, 1 + 0.15 * u, 1 + 0.15 * u]}}
    for i, bn in enumerate(TAIL):
        d[bn] = {"rotation": [-4 * u * (1 if i < 3 else -1), 5 * S(t, 0.6, -0.1 * i) * u, 0]}
    return d


anims = {"animation.glutdrache.idle": clip(3.0, True, idle),
         "animation.glutdrache.walk": clip(1.2, True, walk),
         "animation.glutdrache.fly": clip(1.0, True, fly),
         "animation.glutdrache.roar": clip(2.4, False, roar)}
json.dump({"format_version": "1.8.0", "animations": anims}, open(OUT, "w"), indent=1)
print("Clips", list(anims))
