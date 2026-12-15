"""Riesenkalmar von null, Fassung A (siehe proc_neu.py)."""
from mobs import proc_neu as P
from mobs.generic_neu import make_spec as _old

_o = _old("giant_squid", "a", "Riesenkalmar")
SPEC = dict(_o, bones=lambda: P.bones_for("giant_squid", "a"),
            materials=[("*", __import__("surface").surface_material(lambda b, p, n: __import__("mobs._hand", fromlist=["_fix"])._fix(P.paint_for("giant_squid")("a", b, p, n))))],
            contact_shadow={"radius": 3.0} if "a" != "b" else None,
            summary="Vergleichsmodell: Riesenkalmar von null, Fassung A.")
