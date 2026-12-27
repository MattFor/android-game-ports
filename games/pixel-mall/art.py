"""The support button, and the full-screen pictures of 320x480 made 800 high (up to 22:9), from their own pixels. art.py APP"""

import re

from PIL import Image

IMAGES, W, H = "assets/sd/images/", 320, 480
CUP = """
######################........
######################........
######################........
##########################....
############################..
######....##...##############.
######..........######....###.
#####...........######.....###
#####...........######.....###
######..........######.....###
######.........#######.....###
#######........#######.....###
########......########....###.
#########...##########..#####.
############################..
###########################...
#####################.........
.####################.........
..##################..........
...###############............
"""


def whole(y):
	return (0, 0, W, H), (0, y, W, H)


# support button, 270 x 32: the plate of the language button, wider and lower, with the cup in the dark grey of its frame
parts = []
for top, y in ((0, 0), (24, 16)):
	parts += [
		((0, top, 96, 16), (0, y, 96, 16)),
		((96, top, 1, 16), (96, y, 78, 16)),
		((96, top, 96, 16), (174, y, 96, 16)),
	]
for y, line in enumerate(CUP.split(), 7):
	parts += [((0, 0, 1, 1), (12 + run.start(), y, len(run[0]), 1)) for run in re.finditer("#+", line)]
draw(IMAGES + "Btn_Language.png", (270, 32), parts, IMAGES + "port_support.png")

# menu and loading: flat sky above, mirrored grass below (the pig on the loading picture is not repeated)
for name in ("ui_titlescreen_bg", "ui_loadingscreen_bg"):
	parts = [((0, 0, W, 1), (0, 0, W, 160)), whole(160)]
	for i, high in enumerate((-40, 40, -40, 40)):
		parts.append(((0, 440, 200, 40), (0, 640 + 40 * i, 200, high)))
		parts.append(((80, 440, 120, 40), (200, 640 + 40 * i, -120, high)))
	draw(f"{IMAGES}{name}.png", (W, 800), parts)

# mall sky: 320 rows above
# both old pictures have a faint line at the right edge
line = (304, 336, 16, 8)
draw(IMAGES + "BG_Morning.jpg", (W, 800), [((0, 0, W, 1), (0, 0, W, 320)), whole(320), ((0, 0, 1, 1), line)])

# at night in one colour, with the stars of the old picture, without its crane
night = Image.open(ROOT / IMAGES / "BG_Night.jpg").convert("RGB")
row = [night.getpixel((x, 2)) for x in range(W)]
middle = [sum(channel) / W for channel in zip(*row, strict=True)]
sky = min(range(W), key=lambda x: sum(abs(a - b) for a, b in zip(row[x], middle, strict=True)))
stars = [(x, y) for y in range(320) for x in range(W) if min(night.getpixel((x, y))) > 140]
parts = [((sky, 2, 1, 1), (0, 0, W, 320)), *(((x, y, 1, 1), (W - 1 - x, y, 1, 1)) for x, y in stars), whole(320)]
draw(IMAGES + "BG_Night.jpg", (W, 800), [*parts, ((sky, 2, 1, 1), line)])

# hatched dim layer
hatch = Image.open(ROOT / IMAGES / "pixel_graybg.png")
w, h = hatch.size
parts = []
for y in range(0, 800, h):
	for x in range(0, W, w):
		size = (min(w, W - x), min(h, 800 - y))
		parts.append(((0, 0, *size), (x, y, *size)))
draw(IMAGES + "pixel_graybg.png", (W, 800), parts)

# splash: its lower shops again above, its upper shops again below
draw(
	"res/drawable-mdpi-v4/splash_screen.png",
	(W, 800),
	[((0, 320, W, 160), (0, 0, W, 160)), whole(160), ((0, 0, W, 160), (0, 640, W, 160))],
)
