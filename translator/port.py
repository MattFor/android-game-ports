"""Edits of a decoded app (apktool folder). Every edit fails when the text it expects is not there exactly as often."""

import os
import re
import sys
from pathlib import Path

VERSION = os.environ["EDITION_VERSION"]  # the release of the port's own repo, X.Y.Z
if not re.fullmatch(r"\d+\.\d+\.\d+", VERSION):
	sys.exit(f"EDITION_VERSION: not X.Y.Z: {VERSION}")
EDITION = f"MattFor Edition v{VERSION}"
SUPPORT_PAGE = "ko-fi.com/mattfor"
SUPPORT = f"Support MattFor's ports: {SUPPORT_PAGE}"
BUTTON_TEXT = "Support MattFor's ports on Ko-fi"
CUP = Path(__file__).with_name("cup.png")  # white, for the button with that text
ROOT = Path(sys.argv[1])
MANIFEST = ROOT / "AndroidManifest.xml"


def edit(path, old, new, count=1):
	"""Replaces text in one file; count is how often it must be there."""
	file = ROOT / path
	text = file.read_text(encoding="utf-8")
	if text.count(old) != count:
		sys.exit(f"{path}: found {text.count(old)} times, expected {count}: {old.strip()[:90]!r}")
	file.write_text(text.replace(old, new), encoding="utf-8")


def cut(path, first, last, lines, new=""):
	"""Replaces a block of that many lines, named by the text it starts with and the text it ends with."""
	file = ROOT / path
	text = file.read_text(encoding="utf-8")
	found = []
	for m in re.finditer(re.escape(first), text):
		end = text.find(last, m.end())
		if end >= 0 and text.count("\n", m.start(), end + len(last)) == lines:
			found.append((m.start(), end + len(last)))
	if len(found) != 1:
		sys.exit(f"{path}: found {len(found)} blocks of {lines} lines, expected 1: {first.strip()[:90]!r}")
	a, b = found[0]
	file.write_text(text[:a] + new + text[b:], encoding="utf-8")


def poke(path, offset, old, new):
	"""Replaces bytes (hex) at a file offset of a library. The first bytes are enough as old: the game's hash is checked."""
	file, old, new = ROOT / path, bytes.fromhex(old), bytes.fromhex(new)
	data = bytearray(file.read_bytes())
	if not old or len(old) > len(new) or offset + len(new) > len(data) or data[offset : offset + len(old)] != old:
		sys.exit(f"{path}: other bytes at {offset:#x}")
	data[offset : offset + len(new)] = new
	file.write_bytes(data)


def body(path, method, code):
	"""Replaces the whole body of one smali method, named as in its .method line (`foo(I)V`)."""
	file = ROOT / path
	text = file.read_text(encoding="utf-8")
	pattern = re.compile(
		r"(^\.method [^\n]*?\b" + re.escape(method) + r"\n).*?(^\.end method)", re.DOTALL | re.MULTILINE
	)
	if len(pattern.findall(text)) != 1:
		sys.exit(f"{path}: no single method {method}")
	file.write_text(pattern.sub(lambda m: m[1] + code.strip("\n") + "\n" + m[2], text), encoding="utf-8")


def draw(path, size, parts, to=None, more=()):
	"""Puts a picture together again from parts of itself, or a new picture "to" from parts of it. parts: (left, top, width,
	height) and where and how large each one is in the new picture; a size below zero mirrors it. The result is a PNG file,
	also under the name of a JPEG.
	more: other pictures to take from, or CUP. A part from picture N has (N, 0) as its third word, and (N, 1) lays it over
	what is there; path is number 0. A size alone among the parts starts a new picture: the one so far gets the next number.
	The parts are written down, so that the patcher app draws the same on the phone."""
	from PIL import Image

	to, log = to or path, ROOT.parent / "pictures.tsv"
	drawn = log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
	if {to, path, *more} & {line.split("\t")[0] for line in drawn}:
		sys.exit(f"{to}: drawn twice, or from a drawn picture")
	pictures = [Image.open(ROOT / name).convert("RGBA") for name in (path, *more)]
	new, lines = Image.new("RGBA", size), []
	for area, *words in parts:
		if not words:
			pictures.append(new)
			new = Image.new("RGBA", area)
			lines.append(area)
			continue
		(left, top, width, height), (x, y, wide, high) = area, words[0]
		number, over = words[1] if len(words) > 1 else (0, 0)
		part = (
			pictures[number].crop((left, top, left + width, top + height)).resize((abs(wide), abs(high)), Image.LANCZOS)
		)
		if wide < 0:
			part = part.transpose(Image.FLIP_LEFT_RIGHT)
		if high < 0:
			part = part.transpose(Image.FLIP_TOP_BOTTOM)
		if over:
			new.alpha_composite(part, (x, y))
		else:
			new.paste(part, (x, y))
		lines.append((*area, *words[0], *(words[1] if len(words) > 1 else ())))
	new.save(ROOT / to, "PNG")
	names = "|".join("parts/cup.png" if name == CUP else name for name in (path, *more))
	with log.open("a", encoding="utf-8") as out:
		out.write("\t".join((to, names, *map(str, size), *(" ".join(map(str, line)) for line in lines))) + "\n")


def drop_permissions(keep=()):
	text = MANIFEST.read_text(encoding="utf-8")
	text = re.sub(
		r'\s*<uses-permission[^>]*android:name="([^"]+)"[^>]*/>', lambda m: m[0] if m[1] in keep else "", text
	)
	MANIFEST.write_text(text, encoding="utf-8")


def drop_components(*names):
	"""Takes activities, services, receivers and providers out of the manifest."""
	text = MANIFEST.read_text(encoding="utf-8")
	for name in names:
		tag = r'\s*<(activity|service|receiver|provider)\b[^>]*android:name="' + re.escape(name) + '"[^>]*?'
		text, n = re.subn(tag + r"(?:/>|(?<!/)>.*?</\1>)", "", text, flags=re.DOTALL)
		if n != 1:
			sys.exit(f"manifest: {name} found {n} times")
	MANIFEST.write_text(text, encoding="utf-8")


def target(sdk):
	"""Target SDK; Android 9 and later leave org.apache.http out unless an app asks for it."""
	file = ROOT / "apktool.yml"
	text, n = re.subn(r"targetSdkVersion: \d+", f"targetSdkVersion: {sdk}", file.read_text(encoding="utf-8"))
	if n != 1:
		sys.exit("apktool.yml: no target SDK")
	file.write_text(text, encoding="utf-8")


def version_code(number):
	"""Sets the version. Android installs an update only with the same or a higher number."""
	file = ROOT / "apktool.yml"
	text = file.read_text(encoding="utf-8")
	for key, value in (("versionCode", number), ("versionName", VERSION)):
		text, n = re.subn(rf"^(  {key}): .*$", rf"\g<1>: {value}", text, flags=re.MULTILINE)
		if n != 1:
			sys.exit(f"apktool.yml: no {key}")
	file.write_text(text, encoding="utf-8")


CONFIG_CHANGES = (
	"mcc|mnc|locale|touchscreen|keyboard|keyboardHidden|navigation|orientation|screenLayout|uiMode|screenSize"
	"|smallestScreenSize|density|layoutDirection|colorMode|fontScale|fontWeightAdjustment"
)


def add_to_application(xml):
	edit("AndroidManifest.xml", "</application>", xml + "\n</application>")


def fill_screen(refresh=60):
	"""The shared start class, and no letterbox on tall screens; refresh: the display rate to ask for."""
	package = re.search(r'\bpackage="([^"]+)"', MANIFEST.read_text(encoding="utf-8"))[1]
	add_to_application(
		f'<provider android:name="port.Start" android:authorities="{package}.port.start"'
		' android:exported="false" android:initOrder="100"/>\n'
		'<meta-data android:name="android.max_aspect" android:value="5.0"/>\n'
		f'<meta-data android:name="port.refresh" android:value="{refresh}"/>'
	)


def save_kit(*skip):
	"""Back up save and Restore save. skip: paths such as data/files/pictures that are no save."""
	package = re.search(r'\bpackage="([^"]+)"', MANIFEST.read_text(encoding="utf-8"))[1]
	parts = (Path(__file__).parents[1] / "save-kit/manifest.xml").read_text(encoding="utf-8")
	skip = ("data/files/arm32on64", "external/files/arm32on64", *skip)  # settings and reports of the translator
	add_to_application(
		re.sub(r"<!--.*?-->\s*", "", parts, flags=re.DOTALL).replace("PACKAGE", package).strip()
		+ f'\n<meta-data android:name="port.saves.skip" android:value="{",".join(skip)}"/>'
	)
	file = ROOT / "apktool.yml"
	text, n = re.subn(r"minSdkVersion: \d+", "minSdkVersion: 26", file.read_text(encoding="utf-8"))  # java.nio.file
	if n != 1:
		sys.exit("apktool.yml: no minimum SDK")
	file.write_text(text, encoding="utf-8")


def support_link():
	"""Gives port.Start.support() its address. Only for games whose upstream allows donations, and only in an info page."""
	add_to_application(f'<meta-data android:name="port.support" android:value="https://{SUPPORT_PAGE}"/>')


def check_manifest():
	"""A target of 31 or higher needs android:exported wherever there is an intent filter. Every game has the save kit,
	and no Application class, which would also run in the kit's own process."""
	text = MANIFEST.read_text(encoding="utf-8")
	for m in re.finditer(r"<(activity|activity-alias|service|receiver)\b([^>]*[^/])>(.*?)</\1>", text, re.DOTALL):
		if "<intent-filter" in m[3] and "android:exported" not in m[2]:
			sys.exit(f"manifest: no android:exported: {m[2].strip()[:120]}")
	if text.count('"port.saves.') not in (3, 4):  # three components, and the list of what to skip
		sys.exit("manifest: the save kit is not there once")
	if "android:name" in re.search(r"<application\b[^>]*>", text)[0]:
		sys.exit("manifest: an Application class would run in the process :saves")
