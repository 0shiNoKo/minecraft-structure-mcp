"""Minecraft 26.2 support, tested against a tiny fake client jar (no game needed)."""
import io
import json
import zipfile

import numpy as np
from PIL import Image

from mcstructure_mcp.assets import Assets, find_client_jar
from mcstructure_mcp.render import _element_matrix
from mcstructure_mcp.structure import DATA_VERSIONS, Structure
from mcstructure_mcp.walkable import is_open


def _jar(path, texture):
    png = io.BytesIO()
    Image.new("RGBA", (16, 16), (10, 20, 30, 128)).save(png, "PNG")
    faces = {d: {"texture": "#all"} for d in ("up", "down", "north", "south", "east", "west")}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("assets/minecraft/blockstates/glass.json",
                   json.dumps({"variants": {"": {"model": "block/glass"}}}))
        z.writestr("assets/minecraft/models/block/glass.json", json.dumps(
            {"textures": {"all": texture}, "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}]}))
        z.writestr("assets/minecraft/textures/block/glass.png", png.getvalue())
    return path


def test_data_versions():
    assert DATA_VERSIONS["1.21.11"] == 4671
    assert DATA_VERSIONS["26.2"] == 4903


def test_new_structures_default_to_26_2():
    from mcstructure_mcp import server
    server.new_structure("d", 1, 1, 1)
    assert server.STRUCTURES["d"].data_version == 4903


def test_object_texture_entries(tmp_path):
    jar = _jar(tmp_path / "c.jar", {"sprite": "block/glass", "force_translucent": True})
    (model,) = Assets(jar).models("minecraft:glass")
    assert len(model.elements[0].faces) == 6


def test_euler_element_rotation():
    # x is applied first, then y, then z (the game's rotationZYX): up -> south (x 90) -> east (y 90)
    m = _element_matrix({"x": 90, "y": 90, "z": 0})
    assert np.allclose(m @ np.array([0, 1, 0]), [1, 0, 0])


def test_single_axis_element_rotation_unchanged():
    m = _element_matrix({"axis": "y", "angle": 90})
    assert np.allclose(m @ np.array([0, 0, 1]), [1, 0, 0])


def test_finds_newest_jar_including_prism(tmp_path, monkeypatch):
    monkeypatch.delenv("MC_CLIENT_JAR", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData"))
    loom = tmp_path / ".gradle/caches/fabric-loom/1.21.11/minecraft-client.jar"
    prism = tmp_path / "Library/Application Support/PrismLauncher/libraries/com/mojang/minecraft/26.2/minecraft-26.2-client.jar"
    old = tmp_path / ".minecraft/versions/1.9/1.9.jar"
    for p in (loom, prism, old):
        p.parent.mkdir(parents=True)
        p.write_bytes(b"x")
    assert find_client_jar() == prism
    prism.unlink()
    assert find_client_jar() == loom          # 1.21.11 is newer than 1.9


def test_golden_dandelion_is_walk_through():
    assert is_open("minecraft:golden_dandelion")
