from __future__ import annotations

import io
import json
import math
import os
import stat
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from pathlib import PurePosixPath, PureWindowsPath
from types import MappingProxyType
from typing import Mapping

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "item_art"))
import crown_art  # noqa: E402


MODEL_DIRECTORY = "src/main/resources/assets/usless_mobs/models/item"
TEXTURE_DIRECTORY = "src/main/resources/assets/usless_mobs/textures/item"
CONTACT_PATH = "Modelle/Exports/armor_crowns/review/crown_forms_contact.png"

CROWNS = {
    "void_reaper_king": ("void", "combat"),
    "god_king": ("celestial", "combat"),
    "living_king": ("living", "combat"),
    "true_crown": ("balance", "combat"),
    "royal_void_crown": ("void", "royal"),
    "royal_celestial_crown": ("celestial", "royal"),
    "royal_living_crown": ("living", "royal"),
    "royal_balance_crown": ("balance", "royal"),
}

FORMS = {
    "combat": {
        "peaks": (3.0, 4.0, 3.0),
        "peak_x": (3.1, 8.0, 12.9),
        "ring_height": 2.0,
        "minimum_elements": 7,
    },
    "royal": {
        "peaks": (3.5, 5.0, 6.5, 5.0, 3.5),
        "peak_x": (2.2, 5.1, 8.0, 10.9, 13.8),
        "ring_height": 2.5,
        "minimum_elements": 11,
    },
}

def _palette(theme: str) -> dict:
    """The tones of the worn crown (crown_art.THEMES), so icon and crown are the same piece."""
    spec = crown_art.THEMES[theme]
    metal, stone = spec["fine"], crown_art.GEMS[spec["gem"]]
    accent = spec.get("inlay") or metal
    roles = {"seam": metal[0], "shadow": metal[1], "base": metal[3], "mid": metal[4], "edge": metal[6],
             "gem": stone[2], "core": stone[4], "accent": accent[4], "rim": (spec.get("rim") or metal)[5],
             "dark": crown_art.THEMES["balance_dark"]["fine"][4]}
    return {role: (*colour, 255) for role, colour in roles.items()}


FAMILY_SPECS = {family: {"palette": _palette(family)} for family in ("void", "celestial", "living", "balance")}


def _deep_freeze(value):
    if isinstance(value, dict):
        return MappingProxyType({key: _deep_freeze(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_deep_freeze(item) for item in value)
    if isinstance(value, tuple):
        return tuple(_deep_freeze(item) for item in value)
    return value


FORMS = _deep_freeze(FORMS)
FAMILY_SPECS = _deep_freeze(FAMILY_SPECS)

EXPECTED_TARGETS = frozenset(
    path
    for item_id in CROWNS
    for path in (
        f"{MODEL_DIRECTORY}/{item_id}.json",
        f"{TEXTURE_DIRECTORY}/{item_id}.png",
    )
)
EXPECTED_DIRECTORIES = (MODEL_DIRECTORY, TEXTURE_DIRECTORY)
PUBLICATION_LOCK = ".crown-assets-publication.lock"


class InjectedFailure(RuntimeError):
    pass


class PublicationError(RuntimeError):
    def __init__(self, message: str, errors: list[BaseException]):
        self.errors = errors
        details = "; ".join(str(error) for error in errors)
        super().__init__(f"{message}: {details}")


class PublicationBusyError(RuntimeError):
    pass


def png_bytes(image: Image.Image) -> bytes:
    stream = io.BytesIO()
    image.save(stream, format="PNG", optimize=False, compress_level=9)
    return stream.getvalue()


def _round(number: float) -> float:
    return round(number, 4)


def _faces(uv: tuple[float, float, float, float]) -> dict:
    return {
        direction: {"uv": list(uv), "texture": "#main"}
        for direction in ("down", "up", "north", "south", "west", "east")
    }


def _cube(
    name: str,
    lower: tuple[float, float, float],
    upper: tuple[float, float, float],
    uv: tuple[float, float, float, float],
    *,
    rotation: tuple[str, float] | None = None,
) -> dict:
    element = {
        "name": name,
        "from": [_round(value) for value in lower],
        "to": [_round(value) for value in upper],
        "faces": _faces(uv),
    }
    if rotation is not None:
        axis, angle = rotation
        element["rotation"] = {
            "origin": [_round((lower[i] + upper[i]) / 2.0) for i in range(3)],
            "axis": axis,
            "angle": angle,
            "rescale": False,
        }
    return element


# one finished 14 x 14 piece per material, each in its own 16 px cell of the 64 x 64 texture
SWATCHES = ("band", "peak", "gem", "tip", "trim", "inlay", "peak_dark", "peak_split",
            "foot", "foot_dark", "foot_split", "top", "top_dark", "top_split", "velvet")


def _uv(swatch: str) -> tuple[float, float, float, float]:
    row, column = divmod(SWATCHES.index(swatch), 4)
    return column * 4 + 0.25, row * 4 + 0.25, column * 4 + 3.75, row * 4 + 3.75


def build_model(item_id: str, family: str, form: str) -> dict:
    """The worn crown seen from the front: band between two edges, upright rectangles with a crystal, one
    stone, inlaid lozenges. Combat crowns carry three points, royal ones five."""
    form_spec = FORMS[form]
    ring_top = 8.0 + form_spec["ring_height"]
    band, trim = _uv("band"), _uv("trim")
    elements = [
        _cube("ring_front", (2.9, 8.0, 1.0), (13.1, ring_top, 3.0), band),
        _cube("ring_back", (2.9, 8.0, 13.0), (13.1, ring_top, 15.0), band),
        _cube("ring_left", (1.0, 8.0, 2.9), (3.0, ring_top, 13.1), band),
        _cube("ring_right", (13.0, 8.0, 2.9), (15.0, ring_top, 13.1), band),
    ]
    for depth, z in (("front", 1.0), ("back", 13.0)):
        for side, x in (("left", 1.0), ("right", 13.0)):
            swatch = "band" if family != "balance" else "peak" if side == "right" else "peak_dark"
            elements.append(_cube(f"ring_corner_{depth}_{side}", (x + 0.02, 8.02, z + 0.02), (x + 1.98, ring_top - 0.02, z + 1.98), _uv(swatch)))
    elements += [
        _cube("trim_front_lower", (0.7, 7.75, 0.6), (15.3, 8.35, 1.25), trim),
        _cube("trim_front_upper", (0.7, ring_top - 0.35, 0.6), (15.3, ring_top + 0.25, 1.28), trim),
    ]

    count = len(form_spec["peaks"])
    half = 1.5 if form == "combat" else 1.05
    for index, (x, height) in enumerate(zip(form_spec["peak_x"], form_spec["peaks"]), start=1):
        top, middle = ring_top + height, index == (count + 1) // 2
        swatch = "peak"
        if family == "balance":                         # ivory on the wearer's right, onyx on the left
            swatch = "peak_split" if middle else "peak" if x > 8 else "peak_dark"
        # an upright rectangle like on the worn crown, in three tones from foot to top, with a square crystal on it
        crystal = top - 1.3
        third = (crystal - ring_top) / 3
        for part, (name, tone) in enumerate((("shoulder", "foot"), ("waist", "peak"), ("neck", "top"))):
            inset = 0.02 * part                         # each piece stands a little inside the one below: no seam, no flicker
            elements.append(_cube(f"{name}_{index:02d}", (x - half + inset, ring_top + third * part - (0.1 if part else 0.25), 1.1 + inset),
                                  (x + half - inset, ring_top + third * (part + 1), 2.9 - inset), _uv(swatch.replace("peak", tone))))
        elements.append(_cube(f"peak_{index:02d}", (x - half + 0.06, crystal - 0.1, 1.16), (x + half - 0.06, top, 2.84), _uv("tip")))

    velvet = _uv("velvet")                              # the red cushion inside the band
    elements.append(_cube("cushion_low", (2.95, 8.5, 2.95), (13.05, ring_top + 0.7, 13.05), velvet))
    elements.append(_cube("cushion_high", (4.2, ring_top + 0.6, 4.2), (11.8, ring_top + 1.5, 11.8), velvet))

    middle, half = 8.0 + form_spec["ring_height"] / 2, 1.3
    elements.append(_cube("gem_mount", (8 - half - 0.45, middle - half - 0.3, 0.45), (8 + half + 0.45, middle + half + 0.3, 1.2), trim))
    elements.append(_cube("gem_central", (8 - half, middle - half, 0.2), (8 + half, middle + half, 1.1), _uv("gem")))
    for side, x in (("left", 11.7), ("right", 4.3)):
        elements.append(_cube(f"ornament_{family}_{side}", (x - 0.5, middle - 0.5, 0.75), (x + 0.5, middle + 0.5, 1.3),
                              _uv("inlay"), rotation=("z", 45)))

    return {
        "credit": "Deterministically generated by build_curio_crowns.py",
        "gui_light": "front",
        "textures": {
            "main": f"usless_mobs:item/{item_id}",
            "particle": f"usless_mobs:item/{item_id}",
        },
        "elements": elements,
        "display": {
            # straight front view, stretched upwards: the peaks stand clear above the ring and fill the slot
            "gui": ({"rotation": [6, 180, 0], "translation": [0, -6.2, 0], "scale": [1.02, 1.35, 1.02]} if form == "royal"
                    else {"rotation": [6, 180, 0], "translation": [0, -5.2, 0], "scale": [1.02, 1.6, 1.02]}),
            "ground": {"translation": [0, 2, 0], "scale": [0.38, 0.38, 0.38]},
            "fixed": {"rotation": [0, 180, 0], "scale": [0.72, 0.72, 0.72]},
            "head": {"translation": [0, 13, 0], "scale": [0.78, 0.78, 0.78]},
            "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.48, 0.48, 0.48]},
            "thirdperson_lefthand": {"rotation": [75, -45, 0], "translation": [0, 2.5, 0], "scale": [0.48, 0.48, 0.48]},
            "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 1.5, 0], "scale": [0.58, 0.58, 0.58]},
            "firstperson_lefthand": {"rotation": [0, -45, 0], "translation": [0, 1.5, 0], "scale": [0.58, 0.58, 0.58]},
        },
    }


def build_texture(family: str, form: str) -> Image.Image:
    """The materials of the worn crown as broad clean steps. The icon is about 18 px wide in the inventory, so a swatch
    is sampled only every few texels: hairlines and glints would flicker as single stray pixels."""
    theme = crown_art.THEMES[family]
    metal, dark = theme["fine"], crown_art.THEMES["balance_dark"]["fine"]
    trim, inlay = theme.get("rim") or metal, theme.get("inlay") or metal
    stone = crown_art.GEMS[theme["gem"]]
    runs = {id(metal): crown_art.RUNS[family]["fine"], id(dark): crown_art.RUNS["balance_dark"]["fine"]}
    split = family == "balance"
    size = 14

    def band(i, j):                                     # shadow under the upper edge, light caught above the lower one
        r = dark if split and i >= size // 2 else metal
        return r[1 if j < 2 else 3 if j < 11 else 4]

    def point(r, right=None, step=1):                   # a flat front: lit edge on the left, shaded edge on the right
        def texel(i, j):
            ramp = right if right and i >= size // 2 else r
            if i == size - 1:
                return ramp[0]
            deep, _, bright = runs[id(ramp)]            # the colour run of the worn blade in three clear steps
            return (deep if step == 0 else bright if step == 2 else ramp)[7 if form == "royal" and i == 0 else 6 if i < 3 else 4 if i < 11 else 2]
        return texel

    def cut(i, j):                                      # slim bevels round a clear table, light coming back at the foot
        near = min(i, j, size - 1 - i, size - 1 - j)
        if near < 2:
            return stone[4 if j < 2 else 3 if i < 2 else 0 if j >= size - 2 else 1]
        return stone[5 if i + j < 8 else 3 if i + j < 11 else 2 if i + j < 19 else 3]

    painters = {
        "band": band, "gem": cut, "peak": point(metal), "peak_dark": point(dark), "peak_split": point(metal, dark),
        "tip": lambda i, j: stone[5 if i < 3 or j < 3 else 3 if i < 11 else 1],
        "trim": lambda i, j: trim[6 if j < 5 else 4 if j < 10 else 2],
        "velvet": lambda i, j: crown_art.VELVET[5 if j < 4 else 4 if j < 10 else 3],
        "inlay": lambda i, j: inlay[6 if i + j < 11 else 4 if i + j < 17 else 3],
    }
    for step, part in ((0, "foot"), (2, "top")):
        painters |= {f"{part}": point(metal, step=step), f"{part}_dark": point(dark, step=step), f"{part}_split": point(metal, dark, step)}
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    for swatch, painter in painters.items():
        u, v = (round(value * 4) for value in _uv(swatch)[:2])
        for j in range(size):
            for i in range(size):
                image.putpixel((u + i, v + j), (*painter(i, j), 255))
    return image


def _json_bytes(document: dict) -> bytes:
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def build_payloads() -> dict[str, bytes]:
    payloads: dict[str, bytes] = {}
    for item_id, (family, form) in CROWNS.items():
        payloads[f"{MODEL_DIRECTORY}/{item_id}.json"] = _json_bytes(
            build_model(item_id, family, form)
        )
        payloads[f"{TEXTURE_DIRECTORY}/{item_id}.png"] = png_bytes(
            build_texture(family, form)
        )
    return payloads


def _stage_payload(target: Path, payload: bytes, suffix: str) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(
        prefix=f".{target.name}.{os.getpid()}.", suffix=suffix, dir=target.parent
    )
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        try:
            temporary.unlink(missing_ok=True)
        finally:
            raise
    return temporary


def _failure_indexes(failure: str | None, phase: str) -> set[int]:
    indexes = set()
    for token in (failure or "").split(","):
        token = token.strip()
        if token.startswith(f"{phase}:"):
            indexes.add(int(token.split(":", 1)[1]))
    return indexes


def _is_reparse_point(path: Path) -> bool:
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        return False
    attributes = getattr(metadata, "st_file_attributes", 0)
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return path.is_symlink() or bool(attributes & reparse_flag)


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _validated_targets(repo_root: Path, payloads: Mapping[str, bytes]) -> tuple[Path, list[tuple[str, bytes]]]:
    if not repo_root.exists() or not repo_root.is_dir():
        raise ValueError("repository root must be an existing directory")
    if _is_reparse_point(repo_root):
        raise ValueError("repository root cannot be a symlink or reparse point")
    root = repo_root.resolve(strict=True)

    keys: list[str] = []
    folded: set[str] = set()
    for relative in payloads:
        if type(relative) is not str or not relative:
            raise ValueError("crown target keys must be non-empty strings")
        posix = PurePosixPath(relative)
        windows = PureWindowsPath(relative)
        if (
            "\\" in relative
            or posix.is_absolute()
            or windows.is_absolute()
            or windows.drive
            or any(part in {"", ".", ".."} for part in posix.parts)
            or posix.as_posix() != relative
        ):
            raise ValueError(f"unsafe crown target: {relative!r}")
        case_key = relative.casefold()
        if case_key in folded:
            raise ValueError(f"duplicate or case-colliding crown target: {relative!r}")
        folded.add(case_key)
        keys.append(relative)

    if len(keys) != 16 or frozenset(keys) != EXPECTED_TARGETS:
        raise ValueError("crown publication requires the canonical sixteen targets")

    allowed_roots = {
        directory: (root / PurePosixPath(directory)).resolve(strict=False)
        for directory in EXPECTED_DIRECTORIES
    }
    for relative in keys:
        relative_path = PurePosixPath(relative)
        target = root.joinpath(*relative_path.parts)
        expected_directory = next(
            directory
            for directory in EXPECTED_DIRECTORIES
            if relative == directory or relative.startswith(directory + "/")
        )
        allowed_root = allowed_roots[expected_directory]
        resolved_target = target.resolve(strict=False)
        if not _is_within(resolved_target, root) or not _is_within(resolved_target, allowed_root):
            raise ValueError(f"crown target escapes its asset directory: {relative!r}")
        cursor = root
        for part in relative_path.parts:
            cursor = cursor / part
            if _is_reparse_point(cursor):
                raise ValueError(f"crown target crosses a symlink or reparse point: {relative!r}")
    return root, sorted(payloads.items())


@contextmanager
def _publication_lock(repo_root: Path):
    lock_path = repo_root / PUBLICATION_LOCK
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    try:
        descriptor = os.open(lock_path, flags, 0o600)
    except FileExistsError as error:
        raise PublicationBusyError(
            f"another crown publication is active ({PUBLICATION_LOCK})"
        ) from error
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(f"pid={os.getpid()}\n".encode("ascii"))
            stream.flush()
            os.fsync(stream.fileno())
        yield
    finally:
        lock_path.unlink(missing_ok=True)


def publish_payloads(
    repo_root: Path, payloads: Mapping[str, bytes], *, failure: str | None = None
) -> None:
    if not repo_root.exists() or not repo_root.is_dir() or _is_reparse_point(repo_root):
        raise ValueError("repository root must be an existing non-reparse directory")
    root = repo_root.resolve(strict=True)
    with _publication_lock(root):
        _publish_payloads_locked(root, payloads, failure=failure)


def _publish_payloads_locked(
    repo_root: Path, payloads: Mapping[str, bytes], *, failure: str | None = None
) -> None:
    repo_root, ordered = _validated_targets(repo_root, payloads)
    candidates: dict[str, Path] = {}
    backups: dict[str, Path | None] = {}
    published: list[str] = []
    cleanup_errors: list[BaseException] = []
    primary_error: BaseException | None = None
    rollback_errors: list[BaseException] = []
    protected_backups: set[Path] = set()

    try:
        for index, (relative, payload) in enumerate(ordered, start=1):
            if index in _failure_indexes(failure, "candidate"):
                raise InjectedFailure(f"candidate:{index}")
            candidates[relative] = _stage_payload(
                repo_root / relative, payload, ".candidate"
            )

        for index, (relative, _payload) in enumerate(ordered, start=1):
            target = repo_root / relative
            backup = None
            if target.exists():
                backup = _stage_payload(target, target.read_bytes(), ".backup")
            backups[relative] = backup
            os.replace(candidates[relative], target)
            published.append(relative)
            if index in _failure_indexes(failure, "publish"):
                raise InjectedFailure(f"publish:{index}")
        for index, (relative, expected) in enumerate(ordered, start=1):
            if index in _failure_indexes(failure, "verify"):
                raise InjectedFailure(f"verify:{index}")
            actual = (repo_root / relative).read_bytes()
            if actual != expected:
                raise OSError(f"published payload verification failed: {relative}")
    except BaseException as error:
        primary_error = error
        for relative in reversed(published):
            target = repo_root / relative
            backup = backups.get(relative)
            try:
                if backup is None:
                    target.unlink(missing_ok=True)
                elif backup.exists():
                    os.replace(backup, target)
            except BaseException as rollback_error:
                rollback_errors.append(rollback_error)
                if backup is not None:
                    protected_backups.add(backup)
    finally:
        for path in candidates.values():
            if path.exists():
                try:
                    path.unlink()
                except BaseException as error:
                    cleanup_errors.append(error)
        for path in backups.values():
            if path is not None and path.exists() and path not in protected_backups:
                try:
                    path.unlink()
                except BaseException as error:
                    cleanup_errors.append(error)

    if primary_error is None:
        for index, (_relative, _payload) in enumerate(ordered, start=1):
            if index in _failure_indexes(failure, "cleanup"):
                cleanup_errors.append(InjectedFailure(f"cleanup:{index}"))
    if primary_error is not None:
        if rollback_errors or cleanup_errors:
            raise PublicationError(
                "publication, rollback, or cleanup failed",
                [primary_error, *rollback_errors, *cleanup_errors],
            )
        raise primary_error
    if cleanup_errors:
        raise PublicationError("publication cleanup failed", cleanup_errors)


def _rotate(point: tuple[float, float, float], rotation: dict | None):
    if rotation is None:
        return point
    origin = rotation["origin"]
    axis = rotation["axis"]
    radians = math.radians(rotation["angle"])
    values = [point[i] - origin[i] for i in range(3)]
    first, second = {"x": (1, 2), "y": (0, 2), "z": (0, 1)}[axis]
    a, b = values[first], values[second]
    values[first] = a * math.cos(radians) - b * math.sin(radians)
    values[second] = a * math.sin(radians) + b * math.cos(radians)
    return tuple(values[i] + origin[i] for i in range(3))


def _project(point: tuple[float, float, float]):
    x, y, z = point[0] - 8.0, point[1] - 8.0, point[2] - 8.0
    yaw = math.radians(24)
    pitch = math.radians(18)
    horizontal = x * math.cos(yaw) - z * math.sin(yaw)
    depth0 = x * math.sin(yaw) + z * math.cos(yaw)
    vertical = y * math.cos(pitch) - depth0 * math.sin(pitch)
    depth = y * math.sin(pitch) + depth0 * math.cos(pitch)
    return horizontal, -vertical, depth


def render_model(model: dict, family: str, form: str, size: int = 330) -> Image.Image:
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    surfaces = []
    face_indices = (
        (0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
        (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3),
    )
    palette = FAMILY_SPECS[family]["palette"]
    for element in model["elements"]:
        x0, y0, z0 = element["from"]
        x1, y1, z1 = element["to"]
        corners = [
            (x, y, z)
            for z in (z0, z1)
            for y in (y0, y1)
            for x in (x0, x1)
        ]
        corners = [_rotate(corner, element.get("rotation")) for corner in corners]
        projected = [_project(corner) for corner in corners]
        if element["name"] == "gem_central":
            base = palette["gem"]
        elif element["name"].startswith("peak"):
            base = palette["core"]
        elif element["name"].startswith("cushion"):
            base = crown_art.VELVET[4]
        elif element["name"].startswith("ornament"):
            base = palette["accent"]
        elif element["name"].startswith("trim") or element["name"] == "gem_mount":
            base = palette["rim"]
        elif element["name"].startswith(("shoulder", "waist", "neck")):
            left = family == "balance" and element["from"][0] < 7    # the wearer's left half is onyx
            base = palette["dark" if left else "mid"]
        else:
            base = palette["base"]
        for face_number, indices in enumerate(face_indices):
            polygon = [projected[index] for index in indices]
            area = sum(
                polygon[index][0] * polygon[(index + 1) % 4][1]
                - polygon[(index + 1) % 4][0] * polygon[index][1]
                for index in range(4)
            )
            if area >= 0:
                continue
            shade = (0.7, 1.0, 0.84, 0.64, 0.76, 0.92)[face_number]
            colour = tuple(min(255, round(channel * shade)) for channel in base[:3]) + (255,)
            surfaces.append((sum(point[2] for point in polygon) / 4, polygon, colour))

    scale = 14.0 if form == "combat" else 12.5
    offset_x = size / 2
    offset_y = size * (0.63 if form == "combat" else 0.66)
    for _depth, polygon, colour in sorted(
        surfaces, key=lambda value: value[0], reverse=True
    ):
        points = [(offset_x + point[0] * scale, offset_y + point[1] * scale) for point in polygon]
        draw.polygon(points, fill=colour, outline=palette["seam"])
    return image


def build_contact_sheet() -> Image.Image:
    sheet = Image.new("RGBA", (1600, 800), (12, 11, 17, 255))
    draw = ImageDraw.Draw(sheet)
    for index, (item_id, (family, form)) in enumerate(CROWNS.items()):
        column, row = index % 4, index // 4
        left, top = column * 400, row * 400
        draw.rounded_rectangle(
            (left + 12, top + 12, left + 388, top + 388),
            radius=12,
            fill=(22, 20, 30, 255),
            outline=(72, 64, 86, 255),
            width=2,
        )
        preview = render_model(build_model(item_id, family, form), family, form)
        sheet.alpha_composite(preview, (left + 35, top + 38))
        draw.text((left + 24, top + 22), f"{family.upper()} / {form.upper()}", fill=(239, 232, 246, 255))
        draw.text((left + 24, top + 366), item_id, fill=(163, 151, 178, 255))
    return sheet


def write_assets(repo_root: Path) -> None:
    payloads = build_payloads()
    publish_payloads(repo_root, payloads)
    contact = repo_root / CONTACT_PATH
    candidate = _stage_payload(contact, png_bytes(build_contact_sheet()), ".candidate")
    try:
        os.replace(candidate, contact)
    finally:
        candidate.unlink(missing_ok=True)


if __name__ == "__main__":
    write_assets(Path(__file__).resolve().parents[2])
