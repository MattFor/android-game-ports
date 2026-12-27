"""Menu pictures for screens wider than 16:9, made from the game's own files. assets.py APP"""

import struct
import sys
import textwrap
from pathlib import Path

from PIL import Image

DATA = Path(sys.argv[1]) / "assets/data"
HEAD, VERTEX = 0x84, "<8f"  # place, normal, texture place
LARGER = 1.2  # the letters of the flight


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
	data, picture = bytearray(path.read_bytes()), path.with_suffix(".png")
	modules, tiles = struct.unpack_from("<2H", data, 10)
	at = 22 + 8 * modules
	page = struct.unpack_from(">2I", picture.read_bytes(), 16)
	parts, x, y, row = [], 2, 2, 0
	for i in sorted(range(modules), key=lambda i: -struct.unpack_from("<4h", data, 22 + 8 * i)[3]):
		left, top, width, height = struct.unpack_from("<4h", data, 22 + 8 * i)
		if not width or not height:
			continue
		wide, high = round(width * by), round(height * by)
		if x + wide + 2 > page[0]:
			x, y, row = 2, y + row + 4, 0
		assert y + high + 2 <= page[1], "the letters do not fit"
		parts.append(((left, top, width, height), (x, y, wide, high)))
		struct.pack_into("<4h", data, 22 + 8 * i, x, y, wide, high)
		x, row = x + wide + 4, max(row, high)
	for i in range(tiles):
		m, right, down, flags = struct.unpack_from("<4h", data, at + 8 * i)
		struct.pack_into("<4h", data, at + 8 * i, m, round(right * by), round(down * by), flags)
	path.write_bytes(data)
	draw(picture.relative_to(DATA.parents[1]).as_posix(), page, parts)


def place(path, moves):
	"""Moves the markers that a page takes its places from: {(frame, tile): (x, y, number of the piece it shows)}."""
	data = bytearray(path.read_bytes())
	modules, tiles = struct.unpack_from("<2H", data, 10)
	at = 22 + 8 * modules
	for (frame, entry), spot in moves.items():
		first, size = struct.unpack_from("<2h", data, at + 8 * tiles + 4 * frame)
		assert entry < size, "another page"
		for offset, value in zip((2, 4, 0), spot, strict=True):
			if value is not None:
				struct.pack_into("<h", data, at + 8 * (first + entry) + offset, value)
	path.write_bytes(data)


def write(font, text, number, by=1):
	"""One line of text in letters of the game, for draw(): the parts of a picture of its own, and the box of the line in it.
	number: of the picture with the letters."""
	data, letters = font.read_bytes(), Image.open(font.with_suffix(".png")).convert("RGBA")
	modules, tiles = struct.unpack_from("<2H", data, 10)
	at = 22 + 8 * modules
	line, x, parts = Image.new("RGBA", (2000, 160)), 20, [((2000, 160),)]
	for letter in text:
		first, size = struct.unpack_from("<2h", data, at + 8 * tiles + 4 * (ord(letter) - 32))
		step = 0
		for entry in range(first, first + size):
			m, *offset = struct.unpack_from("<3h", data, at + 8 * entry)
			left, top, *old = struct.unpack_from("<4h", data, 22 + 8 * m)
			right, down, wide, high = (round(value * by) for value in (*offset, *old))
			step = max(step, right + wide)
			if wide and high:
				piece = letters.crop((left, top, left + old[0], top + old[1])).resize((wide, high), Image.LANCZOS)
				line.alpha_composite(piece, (x + right, 80 + down))
				parts.append(((left, top, *old), (x + right, 80 + down, wide, high), (number, 1)))
		x += step + 1
	left, top, right, bottom = line.getbbox()
	return parts, (left, top, right - left, bottom - top)


def support_button():
	"""The Ko-fi button below the line of this edition: frame 2 of sprite 5, after its two pictures for the help text."""
	half = 732 + 174 - 155, 224, 155, 68  # the right half of a menu button, without its middle
	wood, cup = (900, 900 * 68 // 310), (132, 88)
	lines = [write(DATA / "fonts/buttonFont_4x.bspr", row.upper(), 1) for row in textwrap.wrap(BUTTON_TEXT, 23)]
	rows = [box for _, box in lines]
	lines.append(write(DATA / "fonts/hudMsgFont_4x.bspr", EDITION, 2, LARGER))
	edition = lines[-1][1]
	parts = [(half, (0, 0, -155, 68)), (half, (155, 0, 155, 68))]
	for letters, _ in lines:
		parts += letters
	# The picture itself, from the menu, two fonts and the cup (0 to 3), the wood (4) and the lines (5 and more).
	top, pitch = 2 + edition[3] + 10, 64
	middle = top + wood[1] // 2 - 4  # the lower edge has a shadow
	left = 2 + (wood[0] - cup[0] - 24 - max(row[2] for row in rows)) // 2
	parts += [
		((1024, 1024),),
		(edition, (2 + (wood[0] - edition[2]) // 2, 2, *edition[2:]), (5 + len(rows), 0)),
		((0, 0, 310, 68), (2, top, *wood), (4, 0)),
		((0, 0, *Image.open(CUP).size), (left, middle - cup[1] // 2, *cup), (3, 1)),
	]
	for number, row in enumerate(rows):
		down = middle + round((number - (len(rows) - 1) / 2) * pitch) - row[3] // 2
		parts.append((row, (left + cup[0] + 24, down, *row[2:]), (5 + number, 1)))
	sprites, name = DATA / "sprites", b"support.png\0"
	spots = [(left, 512) for left in (0, 224, 512, 848)]  # the pieces of the two old pictures
	pieces = struct.iter_unpack("<4h", (sprites / "helpme_2x.bspr").read_bytes()[22 : 22 + 4 * 8])
	parts += [(piece, (*spot, 2 * piece[2], 2 * piece[3])) for spot, piece in zip(spots, pieces, strict=True)]
	fonts = [f"assets/data/fonts/{font}_4x.png" for font in ("buttonFont", "hudMsgFont")]
	draw("assets/data/sprites/menuAssets_2x.png", (310, 68), parts, "assets/data/sprites/support.png", [*fonts, CUP])
	for size, part in (("", 4), ("_15x", 8 / 3), ("_2x", 2), ("_4x", 1)):
		file = sprites / f"helpme{size}.bspr"
		data = file.read_bytes()
		assert struct.unpack_from("<3H", data, 10) == (4, 7, 2), file
		boxes = [
			struct.pack("<2h", *(round(value / part) for value in spot)) + data[26 + 8 * number : 30 + 8 * number]
			for number, spot in enumerate(spots)
		]
		boxes.append(struct.pack("<4h", *(round(value / part) for value in (2, 2, wood[0], top - 2 + wood[1]))))
		head = struct.pack("<8H", round(1024 / part), round(1024 / part), 5, 8, 3, 0, 0, len(name))
		tiles, frames = data[54:110] + struct.pack("<4h", 4, 0, 0, 0), data[110:118] + struct.pack("<2h", 7, 1)
		file.write_bytes(data[:6] + head + b"".join(boxes) + tiles + frames + name)


widen_scene(DATA / "ModelsGLM/menuscene.glm")
for size in ("", "_15x", "_2x", "_4x"):
	widen_board(DATA / f"sprites/newMarket{size}.bspr")
for size, width in (("", 480), ("_15x", 720), ("_2x", 960), ("_4x", 1920)):
	inset_hud(DATA / f"sprites/hud{size}.bspr", width)
	lower_logo(DATA / f"sprites/screens{size}.bspr", width)
support_button()  # before the letters change: it takes them from the original too
larger_letters(DATA / "fonts/hudMsgFont_4x.bspr", LARGER)
# The text of the pages for large screens stood beside the middle of its panel, or not in one line with its switch.
POPUP = 682, 256, None  # its middle
place(
	DATA / "sprites/menuAssets_4x.bspr",
	{
		**dict.fromkeys(((0x55, 2), (0x56, 0), (0x66, 3)), POPUP),
		**dict.fromkeys(((0x58, 0), (0x58, 1)), (682, None, None)),
		(0x44, 4): (716, None, None),  # titles: games on the WLAN, profile, promotion
		(0x5C, 1): (696, None, None),
		(0x63, 1): (696, None, None),
		(0x33, 10): (224, 214, None),  # controls: the three switches (patch.py), and two lines below them
		(0x33, 12): (612, 214, None),
		(0x33, 14): (1004, 214, None),
		(0x33, 4): (None, 352, None),
		(0x33, 6): (None, 352, None),
		(0x38, 4): (300, None, None),  # sound: below each other
		(0x38, 6): (300, None, None),
	},
)
# The score tables (table.s draws a row): numbers and "frags/deaths" end or stand at their place, a rank lies between number and
# name, and each heading stands above its column. 0x42 is a row of all against all with its page 0x3c, 0x40 one of a team with 0x3e.
for size, part in (("", 4), ("_15x", 8 / 3), ("_2x", 2), ("_4x", 1)):
	file = DATA / f"sprites/menuAssets{size}.bspr"
	for row, page, columns, headings in (
		(0x42, 0x3C, {4: 88, 0: 212, 2: 660, 1: 744, 3: 896}, {1: 12 + 212, 2: 12 + 660, 3: 12 + 896}),
		(
			0x40,
			0x3E,
			{5: 54, 0: 128, 1: 412, 2: 466, 3: 466, 4: 604},
			{7: 16 + 128, 8: 16 + 412, 9: 16 + 604, 10: 708 + 128, 11: 708 + 412, 12: 708 + 604},
		),
	):
		for frame, spots in ((row, columns), (page, headings)):
			place(file, {(frame, entry): (round(x / part), None, None) for entry, x in spots.items()})
# The words on the leather in the shop: as wide as piece 0, not as the leather itself.
place(DATA / "sprites/newMarket_4x.bspr", {(frame, 4): (None, None, 0) for frame in (2, 4, 6)})
PLAYERS = 'name = "text" type = "0" font = "2" strid = "STR_PLAYERS" anchoralign = '
edit("assets/data/menu_xml/menuFrames.xml", PLAYERS + '"1"', PLAYERS + '"5"', 3)
