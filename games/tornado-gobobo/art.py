"""The full-screen pictures of 720 units made 1200 wide, from their own pixels, and drawn earth in the place of the advertisement. art.py APP
assets/wide.txt gets one line "sprite,file,width,height" for each of them. port.Wide reads it."""

import sys

from PIL import Image

IMAGES = "assets/image/"
SIDE, OLD = 240, 720
NEW = OLD + 2 * SIDE
MIX = 16  # a line between two pictures is made of so many copies of their lines, then scaled down to one


def sprite(name):
	"""The sheet of a sprite, and its place there."""
	for table in sorted((ROOT / "res/raw").glob("tex_*.txt")):
		v = table.read_text().strip(",\n").split(",")
		if name in v:
			i = v.index(name)
			return f"{IMAGES}{table.stem}.png", *map(int, v[i + 1 : i + 5])
	sys.exit(f"no sprite {name}")


class Drawing:
	"""The steps for draw(): one page after the other, with parts of the sheet (number 0) or of a page before."""

	def __init__(self):
		self.steps, self.pages = [], 0

	def page(self, width, height):
		self.steps.append(((width, height),))
		self.pages += 1
		return self.pages

	def put(self, area, place, page=0, over=0):
		self.steps.append((area, place, (page, over)))

	def save(self, sheet, to):
		((size,), *parts) = self.steps
		draw(sheet, size, parts, to)


def share(i, count):
	"""How many of the copies are of the second picture, in line i of a change from one to the other."""
	return 1 + (MIX - 2) * i // (count - 1)


def fade(d, y, h, columns):
	"""A page that changes from one picture to the other: columns has the places of both, for each column."""
	page = d.page(MIX * len(columns), h)
	for i, (old, new) in enumerate(columns):
		n = share(i, len(columns))
		d.put((new, y, 1, h), (MIX * i, 0, n, h))
		d.put((old, y, 1, h), (MIX * i + n, 0, MIX - n, h))
	return page


def put_fade(d, page, x, h, count):
	for i in range(count):
		d.put((MIX * i, 0, MIX, h), (x + i, 0, 1, h), page)


def soil(d, x, y, h):
	"""A page with the sprite. Its lowest strip was one flat colour behind the advertisement: the drawn earth goes on there,
	moved sideways each time, so that no pattern shows, and darker to the bottom."""
	flat, rows, lap, wide, move, shades = 76, 34, 12, 719, 310, 20
	top = h - 1 - flat
	mixed = d.page(wide, MIX * lap)
	for i in range(lap):
		n = share(i, lap)
		d.put((x, y + top - rows - lap + i, wide, 1), (0, MIX * i, wide, n))
		d.put((x + move, y + top - lap + i, wide - move, 1), (0, MIX * i + n, wide - move, MIX - n))
		d.put((x, y + top - lap + i, move, 1), (wide - move, MIX * i + n, move, MIX - n))
	earth = d.page(wide, rows)
	for i in range(lap):
		d.put((0, MIX * i, wide, MIX), (0, i, wide, 1), mixed)
	d.put((x, y + top - rows, wide, rows - lap), (0, lap, wide, rows - lap))
	stairs = d.page(2 * MIX, flat)
	for i in range(1, shades):
		start = flat * i // shades
		d.put((x + 99, y + h - 9, 1, 1), (i, start, 1, flat - start))
	dark = d.page(1, flat)
	d.put((0, 0, 2 * MIX, flat), (0, 0, 1, flat), stairs)
	page = d.page(OLD, h)
	d.put((x, y, OLD, h), (0, 0, OLD, h))
	for n, row in enumerate(range(top - lap, h - 1, rows)):
		high, start = min(rows, h - 1 - row), move * (n + 1) % wide
		for left in (start - wide, start, start + wide):
			a, b = max(left, 0), min(left + wide, OLD)
			if a < b:
				d.put((a - left, 0, b - a, high), (a, row, b - a, high), earth)
	d.put((0, 0, 1, flat), (0, top, OLD, flat), dark, 1)
	return page


def middle(d, x, y, h, page=0):
	d.put((x, y, OLD, h), (SIDE, 0, OLD, h), page)


def mirror(d, x, y, h, page=0, sides=(0, 1), rim=3):
	"""The picture between its mirror images. The outermost columns are left out: some pictures have a light rim."""
	middle(d, x, y, h, page)
	for right in sides:
		start = OLD - SIDE - 2 * rim if right else rim
		d.put((x + start, y, SIDE + rim, h), (SIDE + OLD - rim if right else 0, 0, -SIDE - rim, h), page)


def earth(d, x, y, h):
	page = soil(d, x, y, h)
	canvas(d, h)
	mirror(d, 0, 0, h, page)


def repeat(d, x, y, h, lap=60):
	"""The picture itself again on both sides: for strokes with one direction."""
	page = fade(d, y, h, [(x + OLD - lap + i, x + i) for i in range(lap)])
	canvas(d, h)
	d.put((x + OLD - lap - SIDE, y, SIDE, h), (0, 0, SIDE, h))
	d.put((x + lap, y, OLD - 2 * lap, h), (SIDE + lap, 0, OLD - 2 * lap, h))
	d.put((x + lap, y, SIDE, h), (SIDE + OLD, 0, SIDE, h))
	for start in (SIDE, SIDE + OLD - lap):
		put_fade(d, page, start, h, lap)


def edge(d, x, y, h):
	canvas(d, h)
	middle(d, x, y, h)
	d.put((x + 1, y, 1, h), (0, 0, SIDE, h))
	d.put((x + OLD - 2, y, 1, h), (SIDE + OLD, 0, SIDE, h))


def title(d, x, y, h, lap=26):
	"""Mirrored on the left. On the right it starts again: a mirror image would show a part of the figure."""
	page = fade(d, y, h, [(x + min(OLD - lap + i, OLD + 19 - i), x + i) for i in range(lap)])
	canvas(d, h)
	mirror(d, x, y, h, sides=(0,))
	d.put((x + lap, y, SIDE, h), (SIDE + OLD, 0, SIDE, h))
	put_fade(d, page, SIDE + OLD - lap, h, lap)


def table(d, x, y, h, top=406, soft=27):
	"""The book lies on a table. Its surface is only drawn below the book: it goes on around it, with a shadow of the book."""
	rows = h - top
	surface = d.page(NEW, rows)
	mirror(d, x, y + top, rows)
	stairs = d.page(soft, 4 * MIX)
	pixels = Image.open(ROOT / IMAGES / "tex_collection_0.png").convert("RGBA").tobytes()
	black = next(i // 4 for i in range(0, len(pixels), 4) if pixels[i : i + 4] == b"\0\0\0\xff")
	for i in range(soft):
		d.put((black % 1024, black // 1024, 1, 1), (i, 0, 1, 1 + round(24 * (1 - i / soft) ** 2)))
	shadow = d.page(soft, 1)
	d.put((0, 0, soft, 4 * MIX), (0, 0, soft, 1), stairs)
	canvas(d, h)
	for n in range(top // rows + 2):  # every second one upside down
		row = top - n * rows
		cut = max(0, -row)
		d.put((0, cut, NEW, rows - cut), (0, row + cut, NEW, (rows - cut) * (-1) ** n), surface)
	d.put((0, 0, soft, 1), (SIDE - soft, 0, -soft, top), shadow, 1)
	d.put((0, 0, soft, 1), (SIDE + OLD, 0, soft, top), shadow, 1)
	d.put((x, y, OLD, top), (SIDE, 0, OLD, top))


def pencils(d, x, y, h):
	"""Both pencils leave the picture on the right: go on with their last clean column, moved down by their slope."""
	last, copies, tiles = 718, 12, []
	for row, high, down, right in ((41, 68, 1, 6), (161, 70, 3, 4)):
		moved = d.page(copies * right, high + down + 1)
		for i in range(right):
			whole, rest = divmod(down * (i + 1) * copies // right, copies)
			d.put((x + last, y + row, 1, high), (copies * i, whole, copies - rest, high))
			if rest:
				d.put((x + last, y + row, 1, high), (copies * i + copies - rest, whole + 1, rest, high))
		tile = d.page(right, high + down + 1)
		for i in range(right):
			d.put((copies * i, 0, copies, high + down + 1), (i, 0, 1, high + down + 1), moved)
		tiles.append((tile, row, high + down + 1, down, right))
	page = d.page(NEW, 512)
	d.put((x, y, last + 1, h), (SIDE, 0, last + 1, h))
	for tile, row, high, down, right in tiles:
		for n, start in enumerate(range(SIDE + last + 1, NEW, right)):
			width = min(right, NEW - start)
			d.put((0, 0, width, high), (start, row + n * down, width, high), tile)
	canvas(d, h)
	d.put((0, 0, NEW, h), (0, 0, NEW, h), page)


def shade(d, x, y, h):
	"""The dark area around the guide, to the bottom of the screen."""
	canvas(d, h)
	d.put((x + 3, y + 3, 1, 1), (0, 0, NEW, h))
	d.put((x + 2, y + 2, OLD - 4, 398), (SIDE + 2, 2, OLD - 4, 398))


def heading(d, x, y, h):
	"""Only the heading: Field.frame draws the frame at the edges of the screen."""
	canvas(d, h)
	d.put((x + 16, y + 16, 294, 46), (SIDE + 16, 16, 294, 46))


def canvas(d, h):
	d.page(2048, 512 if h > 256 else 256)


WIDE = {
	"game_bg": repeat,
	"game_para": repeat,
	"top_bg": earth,
	"ranking_bg": earth,
	"default": edge,
	"title": title,
	"collection_bg": table,
	"credits_table": pencils,
	"howto_guide_area": shade,
	"howto_frame": heading,
}
lines = []
for name, make in WIDE.items():
	sheet, x, y, _, h = sprite(f"{name}.png")
	drawing = Drawing()
	if make is not earth:
		h -= h % 2
	make(drawing, x, y, h)
	drawing.save(sheet, f"{IMAGES}wide_{name}.png")
	lines.append(f"{name}.png,wide_{name}.png,{NEW},{h - h % 2}")
(ROOT / "assets/wide.txt").write_text("\n".join(lines) + "\n")

# the ground of a round stays in its sheet
grounds, drawing = [sprite(f"game_ground_0{n}.png") for n in (1, 2)], Drawing()
pages = [soil(drawing, x, y, h) for _, x, y, _, h in grounds]
sheet = grounds[0][0]
drawing.page(1024, 1024)
drawing.put((0, 0, 1024, 1024), (0, 0, 1024, 1024))
for page, (_, x, y, _, h) in zip(pages, grounds, strict=True):
	drawing.put((0, 0, OLD, h), (x, y, OLD, h), page)
drawing.save(sheet, sheet)
