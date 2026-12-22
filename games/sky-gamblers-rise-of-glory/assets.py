"""Menu pictures for screens wider than 16:9, made from the game's own files. assets.py APP"""

import struct
import sys
from pathlib import Path

from PIL import Image

DATA = Path(sys.argv[1]) / "assets/data"
HEAD, VERTEX = 0x84, "<8f"  # place, normal, texture place


def read_model(data):
	"""(start of the file, [(head, vertices, indices, their format, name)])"""
	count = struct.unpack_from("<I", data, 4)[0]
	at = 0x30
	for _ in range(count):
		at = data.index(b"\0", at) + 1
	at = (at + 3) & ~3
	start, meshes = data[:at], []
	heads = [data[at + HEAD * i : at + HEAD * (i + 1)] for i in range(count)]
	at += HEAD * count
	for head in heads:
		wide, layout, indices, vertices = struct.unpack_from("<BBHH", head, 0x72)
		assert layout == 3, "another vertex format"
		kind = "H" if wide else "B"
		at = (at + 3) & ~3
		points = [struct.unpack_from(VERTEX, data, at + 32 * i) for i in range(vertices)]
		at += 32 * vertices
		order = struct.unpack_from(f"<{indices}{kind}", data, at)
		at += struct.calcsize(f"<{indices}{kind}")
		end = data.index(b"\0", at) + 1
		meshes.append((head, points, list(order), kind, data[at:end]))
		at = end
	assert at == len(data), "bytes left over"
	return start, meshes


def write_model(start, meshes):
	out = bytearray(start)
	for head, points, order, _, _ in meshes:
		out += head[:0x74] + struct.pack("<HH", len(order), len(points)) + head[0x78:]
	for _, points, order, kind, name in meshes:
		out += bytes(-len(out) % 4)
		for point in points:
			out += struct.pack(VERTEX, *point)
		out += struct.pack(f"<{len(order)}{kind}", *order) + name
	return bytes(out)


def moved(point, z, u):
	return (*point[:2], z, *point[3:6], u, *point[7:])


def join(order, corners):
	"""Adds two triangles to a strip: repeated corners lead to them, and they start at an even place to face the camera."""
	order += [order[-1], corners[0]]
	if len(order) % 2:
		order.append(corners[0])
	order += corners


def widen_scene(path):
	"""The sky wall, the ground and the haze ended inside the picture: they go on to the left, the first two mirrored."""
	data = path.read_bytes()
	start, meshes = read_model(data)
	assert read_model(write_model(start, meshes)) == (start, meshes), "the model does not survive a round trip"

	points, order = meshes[0][1:3]
	# The picture has a soft border, which showed as a line in the mirror: mirror it behind that, at pixel 10.5 of 1024.
	low, high = points[52:54] = [moved(corner, corner[2], 10.5 / 1024) for corner in points[52:54]]
	far = points[50]
	slope = (far[6] - low[6]) / (far[2] - low[2])
	for corner in (low, high):
		points.append(moved(corner, low[2] - 30, low[6] + 30 * slope))
	join(order, [52, 53, len(points) - 2, len(points) - 1])

	# The haze: two copies of each layer slide to the right, and the end of a copy came into the picture. Three times as
	# wide, and patch.py puts the copies three times as far apart.
	for _, points, order, _, _ in meshes[1:3]:
		tile, strip = list(points), list(order)
		width = max(p[2] for p in tile) - min(p[2] for p in tile)
		for number, shift in ((1, -width), (2, width)):
			points += [moved(p, p[2] + shift, p[6]) for p in tile]
			join(order, [4 * number + corner for corner in strip])

	points, order = meshes[3][1:3]
	near, right, across = points[1], points[2], points[4]
	slope = (across[6] - right[6]) / (across[2] - right[2])
	points[0] = right  # the small triangle that filled the corner before
	points += [moved(corner, right[2] - 31, right[6] + 31 * slope) for corner in (near, right)]
	join(order, [10, 9, 2, 1])
	path.write_bytes(write_model(start, meshes))


def widen_board(path):
	"""The wooden board of the shop: one more column of its tiles, which take turns in being mirrored."""
	data = path.read_bytes()
	counts = struct.unpack_from("<6H", data, 10)
	modules, tiles, frames = counts[:3]
	at = 22 + 8 * modules
	tile = [struct.unpack_from("<4h", data, at + 8 * i) for i in range(tiles)]
	frame = [struct.unpack_from("<2h", data, at + 8 * tiles + 4 * i) for i in range(frames)]
	first, size = frame[0]
	board = tile[first : first + size]
	columns = sorted({x for _, x, _, _ in board})
	width = struct.unpack_from("<4h", data, 22 + 8)[2]
	last, before = columns[-1], columns[-2]
	mirrored = next(f for _, x, _, f in board if x == before)
	more = [(m, last + width, y, mirrored) for m, x, y, _ in board if x == last]
	assert len(more) * len(columns) == size, "another board"
	tile[first + size : first + size] = more
	frame = [(s + len(more) if s >= first + size else s, c) for s, c in frame]
	frame[0] = (first, size + len(more))
	out = data[:12] + struct.pack("<H", tiles + len(more)) + data[14:at]
	out += b"".join(struct.pack("<4h", *t) for t in tile) + b"".join(struct.pack("<2h", *f) for f in frame)
	path.write_bytes(out + data[at + 8 * tiles + 4 * frames :])


def inset_hud(path, wide):
	"""The controls of the flight: away from the edges, and what a finger may hit goes on to the edge. The places are
	parts of the screen, thought for a width of 1920, the sizes are pixels. wide: the width this file is made for."""
	data = path.read_bytes()
	counts = struct.unpack_from("<6H", data, 10)
	modules, tiles, frames = counts[:3]
	at = 22 + 8 * modules
	module = [struct.unpack_from("<4h", data, 22 + 8 * i) for i in range(modules)]
	tile = [struct.unpack_from("<4h", data, at + 8 * i) for i in range(tiles)]
	frame = [struct.unpack_from("<2h", data, at + 8 * tiles + 4 * i) for i in range(frames)]
	touch, picture = frame[0x19][0], frame[0x1A][0]
	assert frame[0x19][1] == 14 and frame[0x1A][1] == 28, "another HUD"

	def part(number):
		return round(number * wide / 1920)

	def move(entry, right=0, down=0):
		m, x, y, flags = tile[entry]
		tile[entry] = (m, x + part(right), y + part(down), flags)

	def area(entry, width, height, x=None):
		"""A touch area of its own size: the old ones share their modules with other frames."""
		m, old, y, flags = tile[entry]
		module.append((*module[m][:2], part(width), part(height)))
		tile[entry] = (len(module) - 1, old if x is None else x, y, flags)

	move(picture + 0, 62, 17)  # the two dials
	move(picture + 1, 0, 17)
	for entry in (2, 3, 4, 5, 26):  # pause, chat, the life bar, what fills it, the warning below
		move(picture + entry, 0, 40)
	move(picture + 18, 42)  # the rudder bar
	area(touch + 11, 680, 136)
	for entry, right in ((20, 42), (21, 46)):  # faster and slower next to the rudder bar
		move(picture + entry, right)
	for entry in (22, 23, 24, 25):  # the four buttons of the other layout
		move(picture + entry, 90)
	for entry in (7, 9, 10):
		move(touch + entry, 90)
	for entry in (8, 12, 13):
		area(touch + entry, 340, 240, 0)
	area(touch + 3, 640, 320)  # camera, special weapon, fire
	area(touch + 6, 640, 320)
	area(touch + 4, 640, 600)
	out = data[:10] + struct.pack("<H", len(module)) + data[12:22]
	out += b"".join(struct.pack("<4h", *m) for m in module) + b"".join(struct.pack("<4h", *t) for t in tile)
	path.write_bytes(out + data[at + 8 * tiles :])


def lower_logo(path, wide):
	"""The logo of the title page: 27 of 1280 lower (logo.s moves it to the right, patch.py)."""
	data = bytearray(path.read_bytes())
	modules, tiles = struct.unpack_from("<2H", data, 10)
	at = 22 + 8 * modules
	first, size = struct.unpack_from("<2h", data, at + 8 * tiles + 4)
	used = [struct.unpack_from("<h", data, at + 8 * i)[0] for i in range(tiles)]
	for entry in range(first, first + size):
		m, x, y, flags = struct.unpack_from("<4h", data, at + 8 * entry)
		assert used.count(m) == 1, "another page uses the logo"
		# The first row goes: between two rows of the screen it took a line from the picture above it in the file.
		left, top, width, height = struct.unpack_from("<4h", data, 22 + 8 * m)
		struct.pack_into("<4h", data, 22 + 8 * m, left, top + 1, width, height - 1)
		struct.pack_into("<4h", data, at + 8 * entry, m, x, y + round(27 * wide / 1920) + 1, flags)
	path.write_bytes(data)


def larger_letters(path, by):
	"""The white letters of the flight and of the loading page: larger, laid out again in a picture of the same size."""
	data, picture = bytearray(path.read_bytes()), Image.open(path.with_suffix(".png")).convert("RGBA")
	modules, tiles = struct.unpack_from("<2H", data, 10)
	at = 22 + 8 * modules
	new, x, y, row = Image.new("RGBA", picture.size), 2, 2, 0
	for i in sorted(range(modules), key=lambda i: -struct.unpack_from("<4h", data, 22 + 8 * i)[3]):
		left, top, width, height = struct.unpack_from("<4h", data, 22 + 8 * i)
		if not width or not height:
			continue
		letter = picture.crop((left, top, left + width, top + height))
		letter = letter.resize((round(width * by), round(height * by)), Image.LANCZOS)
		if x + letter.width + 2 > new.width:
			x, y, row = 2, y + row + 4, 0
		assert y + letter.height + 2 <= new.height, "the letters do not fit"
		new.paste(letter, (x, y))
		struct.pack_into("<4h", data, 22 + 8 * i, x, y, *letter.size)
		x, row = x + letter.width + 4, max(row, letter.height)
	for i in range(tiles):
		m, right, down, flags = struct.unpack_from("<4h", data, at + 8 * i)
		struct.pack_into("<4h", data, at + 8 * i, m, round(right * by), round(down * by), flags)
	path.write_bytes(data)
	new.save(path.with_suffix(".png"))


def rename(path, number, text):
	"""Changes one text of a language."""
	data = path.read_bytes()
	count = struct.unpack_from("<H", data, 6)[0]
	places = struct.unpack_from(f"<{count}I", data, 8)
	start = 12 + 4 * count
	code = bytes(~(c - 0x37) & 255 ^ 0x55 for c in range(256))
	texts = [data[start + a : start + b] for a, b in zip(places, (*places[1:], len(data) - start), strict=True)]
	texts[number] = (text.encode("ascii") + b"\0").translate(code)
	out, at = data[:8], 0
	for one in texts:
		out += struct.pack("<I", at)
		at += len(one)
	path.write_bytes(out + struct.pack("<I", at) + b"".join(texts))


for language in ("DE", "EN", "FR", "IT", "SP"):
	rename(DATA / f"localization/strings_{language}.str", 1260, SUPPORT.partition(":")[0])
widen_scene(DATA / "ModelsGLM/menuscene.glm")
for size in ("", "_15x", "_2x", "_4x"):
	widen_board(DATA / f"sprites/newMarket{size}.bspr")
for size, width in (("", 480), ("_15x", 720), ("_2x", 960), ("_4x", 1920)):
	inset_hud(DATA / f"sprites/hud{size}.bspr", width)
	lower_logo(DATA / f"sprites/screens{size}.bspr", width)
larger_letters(DATA / "fonts/hudMsgFont_4x.bspr", 1.2)
