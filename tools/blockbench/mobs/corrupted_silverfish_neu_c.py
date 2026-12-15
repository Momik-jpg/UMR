"""Verdorbener Silberfisch von null, Fassung C (siehe proc_neu.py)."""
from mobs import proc_neu as P
from mobs.generic_neu import make_spec as _old

_o = _old("corrupted_silverfish", "c", "Verdorbener Silberfisch")
SPEC = dict(_o, bones=lambda: P.bones_for("corrupted_silverfish", "c"),
            materials=[("*", __import__("surface").surface_material(lambda b, p, n: __import__("mobs._hand", fromlist=["_fix"])._fix(P.paint_for("corrupted_silverfish")("c", b, p, n))))],
            contact_shadow={"radius": 3.0} if "c" != "b" else None,
            summary="Vergleichsmodell: Verdorbener Silberfisch von null, Fassung C.")
