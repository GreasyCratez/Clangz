"""Clangz: parameters -> native -> skin -> logo check -> tile -> native + arm32 + arm64 -> host_sim -> preset report -> previews.
    python tools/build_all.py
Needs SDK 1.2, Pillow, NumPy, Zig. The SDK keeps skins/ as written (there is no ui.json). Levels: tools/level.py. Engine tests: tests/test.py.
A change to panel/Clangz/layout.py needs `python tools/make_skin.py --render` first (Blender)."""
import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sdk = Path(os.environ.get("MPC_SDK", root.parents[1])).resolve()
os.chdir(root)
tmp = root / "build/tmp"
tmp.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, PYTHONUTF8="1", TMP=str(tmp), TEMP=str(tmp), ZIG_LOCAL_CACHE_DIR=str(tmp / "zc"), ZIG_GLOBAL_CACHE_DIR="F:/zigcache")
ext = ".exe" if os.name == "nt" else ""
dll = "build/native/clangz." + ("dll" if ext else "so")


def run(*args):
    print(">", *args, flush=True)
    subprocess.run(args, check=True, env=env)


build = str(sdk / "tools/build.py")
run(sys.executable, "tools/spec.py")
run(sys.executable, build, str(root), "--target", "native")
run(sys.executable, "tools/make_skin.py")
run(sys.executable, str(sdk / "plugins/GreasyCratez-Handbook/tools/logo_check.py"), str(root))
run(sys.executable, str(sdk / "tools/make_tile.py"), str(root), "--background", "build/tile_art.png", "--dim", "0.12", "--blur", "0",
    "--accent", "#e87022", "--font", "tools/panel/kit/fonts/TitilliumWeb-Black.ttf", "--preview", "build/grid.png")
run(sys.executable, build, str(root))
run(str(sdk / ".sdk-tools" / ("host_sim" + ext)), dll, "test", "--seconds", "3", "--wav", "build/test.wav")
run(str(sdk / ".sdk-tools" / ("preset_report_check" + ext)), dll)
run(sys.executable, str(sdk / "tools/preview_ui.py"), str(root))
