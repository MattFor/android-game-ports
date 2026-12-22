"""The data file of the game: Google's OBB is a small head and the WAD. The game looks for the WAD among its assets first."""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from wad import Wad  # noqa: E402

WAD = 0x28
data = Path("data.obb").read_bytes()
sizes = WAD.to_bytes(4, "little") + (len(data) - WAD).to_bytes(4, "little")
if data[:WAD] != b"\1\0\0\0\1\0\0\0\x10\0\0\0DATA_ANDROID.WAD" + sizes + b"\xff" * 4:
	sys.exit("data.obb: another head")
assets = ROOT / "assets"
for item in assets.iterdir():  # manuals, samples and tools of Facebook's kit
	if not item.name.endswith(".MP3ENC"):
		shutil.rmtree(item) if item.is_dir() else item.unlink()
(assets / "DATA_ANDROID.WAD").write_bytes(data[WAD:])
edit("apktool.yml", "- assets/TRACK02.MP3ENC\n", "- assets/TRACK02.MP3ENC\n- assets/DATA_ANDROID.WAD\n")

# The menus: our script takes the place of the display setup. The game reads scripts as text too.
wad = Wad((assets / "DATA_ANDROID.WAD").read_bytes())
menus = (HERE / "menus.lua").read_text(encoding="utf-8").replace("@VERSION@", VERSION)
wad.write("DATA/CONTENT/UI/LAYOUT/EN/H1080/DISPLAY_SETUP.LOL", menus.encode())
(assets / "DATA_ANDROID.WAD").write_bytes(wad.data)
