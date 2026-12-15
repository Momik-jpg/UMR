"""Silberfisch-Königin von null, Fassung C (siehe proc_neu.py)."""
from mobs import proc_neu as P
from mobs.generic_neu import make_spec as _old

_o = _old("silverfish_queen", "c", "Silberfisch-Königin")
SPEC = dict(_o, bones=lambda: P.bones_for("silverfish_queen", "c"),
            materials=[("*", __import__("surface").surface_material(lambda b, p, n: __import__("mobs._hand", fromlist=["_fix"])._fix(P.paint_for("silverfish_queen")("c", b, p, n))))],
            contact_shadow={"radius": 3.0} if "c" != "b" else None,
            summary="Vergleichsmodell: Silberfisch-Königin von null, Fassung C.")
