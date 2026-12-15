"""Krake von null, Fassung A (siehe proc_neu.py)."""
from mobs import proc_neu as P
from mobs.generic_neu import make_spec as _old

_o = _old("octopus", "a", "Krake")
SPEC = dict(_o, bones=lambda: P.bones_for("octopus", "a"),
            materials=[("*", __import__("surface").surface_material(lambda b, p, n: __import__("mobs._hand", fromlist=["_fix"])._fix(P.paint_for("octopus")("a", b, p, n))))],
            contact_shadow={"radius": 3.0} if "a" != "b" else None,
            summary="Vergleichsmodell: Krake von null, Fassung A.")
