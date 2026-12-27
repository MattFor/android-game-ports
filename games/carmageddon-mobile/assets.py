"""The data file of the game: Google's OBB is a small head and the WAD. The game looks for the WAD among its assets first."""

import shutil
import struct
import sys
from itertools import groupby
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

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


def picture(name, image):
	"""A picture of the engine: four planes, alpha first, each packed as runs of up to 127 equal bytes."""
	path = f"DATA/CONTENT/UI/ASSETS/PPI_HIGH/{name}.IMG"
	red, green, blue, alpha = image.split()
	planes = []
	for plane in (alpha, red, green, blue):
		packed = bytearray()
		for value, run in groupby(plane.tobytes()):
			left = len(list(run))
			packed += bytes((127, value)) * (left // 127) + (bytes((left % 127, value)) if left % 127 else b"")
		planes.append(bytes(packed))
	content = struct.pack("<2H4I", *image.size, *map(len, planes)) + b"".join(planes)
	wad.write(path, wad.read(path)[:16] + struct.pack("<I", len(content) - 4) + content)


# The Ko-fi button: a red plate in the shape of the menu buttons, with the cup. It is our own picture, because the patcher app
# carries what is new in this file. It takes the place of the picture for Facebook.
plate, shade = Image.new("RGBA", (384, 384)), Image.new("L", (384, 384))
for inset, colour in ((0, (0, 0, 0)), (2, (238, 122, 112)), (3, (205, 26, 22))):
	box = [4 * (15 + inset)] * 2 + [4 * (81 - inset)] * 2
	ImageDraw.Draw(plate).rounded_rectangle(box, 4 * (18 - inset), (*colour, 255))
ImageDraw.Draw(shade).rounded_rectangle([88, 88, 296, 296], 44, 255)
depth = Image.new("L", (384, 384))
depth.paste(Image.linear_gradient("L").resize((384, 80)).point(lambda value: value * 5 // 8), (0, 216))
plate.paste((0, 0, 0, 255), (0, 0), ImageChops.multiply(shade, depth))
plate = plate.resize((96, 96), Image.LANCZOS)
# One picture, because the game draws a pressed button above all other items: 1080 x 150 units, 1.5 pixels each.
button, old, wide, high = Image.new("RGBA", (1620, 225)), (0, 32, 64, 96), (0, 48, 1572, 1620), (0, 48, 177, 225)
for x in range(3):
	for y in range(3):
		part = plate.crop((old[x], old[y], old[x + 1], old[y + 1]))
		part = part.resize((wide[x + 1] - wide[x], high[y + 1] - high[y]), Image.BICUBIC)
		button.paste(part, (wide[x], high[y]))
button.alpha_composite(Image.open(CUP).convert("RGBA").resize((144, 96), Image.LANCZOS), (123, 64))
picture("BUTTON1_FB", button)
(assets / "DATA_ANDROID.WAD").write_bytes(wad.data)
