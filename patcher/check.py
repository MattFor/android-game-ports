"""check.py APK RECIPE_DIR PARTS_DIR: a patcher app holds our own code and the recipe, and nothing of the game.
Every file in it must be known. No file may be one of the original, and a delta may hold only a small part of its file."""

import hashlib
import re
import struct
import sys
import zipfile
import zlib
from pathlib import Path

OWN = re.compile(
	r"AndroidManifest\.xml|resources\.arsc|classes\.dex|res/[^/]+\.xml|res/(drawable|mipmap)[^/]*/[^/]+\.xml"
)
LICENCES = "assets/licenses/android-game-ports.txt", "assets/licenses/apksig.txt"  # a game can have the same text
PLACE = {"delta": 6, "movie": 6, "picture": 8, "own": 4, "part": 4}  # the word of a step that names a file of the app
SMALL = 1024  # bytes that a recipe may hold of its own in one file


def new_bytes(delta):
	"""How many bytes of its file a delta holds itself, and how many the file has."""
	data = zlib.decompress(delta)
	size, steps = struct.unpack_from(">2i", data)
	return sum(struct.unpack_from(f">{3 * steps}i", data, 8)[1::3]), size


def named(recipe):
	"""The files that the steps of a recipe name."""
	yield "recipe.txt"
	for line in recipe.read_text(encoding="utf-8").splitlines():
		words = line.split("\t")
		if words[0] == "file" and words[3] in PLACE:
			yield ("parts/" if words[3] == "part" else "") + words[PLACE[words[3]]]
			if words[3] == "picture":
				yield from (
					f"parts/{name}" for kind, name in zip(words[9::2], words[10::2], strict=True) if kind == "part"
				)


def faults(apk, recipe, parts):
	known = set(named(recipe / "recipe.txt"))
	original = set((recipe / "original.txt").read_text().split())
	with zipfile.ZipFile(apk) as app:
		names = app.namelist()
		if len(names) != len(set(names)):
			yield "a name is there twice"
		for name in names:
			if name in LICENCES:
				continue
			data = app.read(name)
			if hashlib.sha256(data).hexdigest()[:16] in original:
				yield f"{name}: a file of the game"
			if OWN.fullmatch(name):
				continue
			folder, _, rest = name.partition("/")
			source = parts / rest.removeprefix("parts/") if rest.startswith("parts/") else recipe / rest
			if folder != "assets" or rest not in known or not source.is_file() or source.read_bytes() != data:
				yield f"{name}: not a known file"
			elif name.startswith("assets/picture-") and not re.fullmatch(rb"[-\d\s]*", data):
				yield f"{name}: more than numbers"
			elif name.endswith(".delta"):
				new, size = new_bytes(data)
				if new > SMALL and new > size / 3:
					yield f"{name}: holds {new} of {size} bytes itself"
			elif name.endswith(".own") and len(data) > SMALL:
				yield f"{name}: {len(data)} bytes"


if __name__ == "__main__":
	found = list(faults(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])))
	if found:
		sys.exit("\n".join(["check.py: this app must not be published", *found]))
	print("no file of the game is inside")
