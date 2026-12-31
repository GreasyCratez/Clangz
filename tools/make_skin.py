"""Clangz skin: the Q-Link panel (vertical columns of four, one cell for every knob, switches as toggles with lamps).
    python tools/make_skin.py             the live skin over the finished plates (seconds)
    python tools/make_skin.py --render    print and 3D plates first (Blender 5.1, minutes); needed after a change to layout.py
panel/Clangz/layout.py = pages, columns, colours; panel/Clangz/art.py = the printed signal path, filter curve; panel/kit = shared print, bake and skin.
Writes skins/, docs/skin-preview/, docs/screenshots/clangz.png and build/tile_art.png. The Greasy.wtf mark is printed with panel/kit/gc_mark.py."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

here = Path(__file__).resolve().parent
root, panel = here.parent, here / "panel"
mine = panel / "Clangz"
sys.path.insert(0, str(here))
import spec  # noqa: E402

data = json.loads((root / "build/params.json").read_text(encoding="utf8"))
(mine / "params.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf8", newline="\n")
(mine / "ids.json").write_text(json.dumps(spec.IDS), encoding="utf8")
env = dict(os.environ, STUDY="Clangz", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", MPC_SDK=os.environ.get("MPC_SDK", str(root.parents[1])))
if "--render" in sys.argv:
    blender = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe")
    subprocess.run([sys.executable, "kit/paint.py"], cwd=panel, env=env, check=True)
    subprocess.run([blender, "-b", "--python-exit-code", "1", "-P", "kit/bake.py", "--", "--all"], cwd=panel, env=env, check=True)
subprocess.run([sys.executable, "kit/skin.py"], cwd=panel, env=env, check=True)
page = Image.open(mine / "preview/1-PLAY.png").convert("RGB")
tile = page.crop((800, 170, 830, 200)).resize((540, 220))                   # tile: the white panel, empty jacks above, lamps below
tile.paste(page.crop((374, 0, 554, 54)).resize((540, 162), Image.LANCZOS), (0, 0))
tile.save(root / "build/tile_art.png")
page.save(root / "docs/screenshots/clangz.png")
for made, to in (("skins", root / "skins"), ("preview", root / "docs/skin-preview")):
    shutil.rmtree(to, ignore_errors=True)
    shutil.copytree(mine / made, to)
    shutil.rmtree(mine / made)
