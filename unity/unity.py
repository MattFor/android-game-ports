"""Edits that every old Unity game needs. ../translator/port.py has the general ones."""

import re
import shutil
import struct
import sys

from port import CONFIG_CHANGES, CUP, MANIFEST, ROOT, edit

LIBS = ROOT / "lib/armeabi-v7a"
PLAYER = "smali/com/unity3d/player/"


def keep_text_whole(library):
	"""Old NDK start code has one or two addresses inside the program text, and Android 6's linker refuses such a library.
	One serves the unloading of the library, which never happens: it stays unset. The other is in the library's own atexit,
	for work at the end of the process, which Android kills anyway: this atexit now only says that all is well."""
	data = bytearray(library.read_bytes())
	phoff, phnum = struct.unpack_from("<I", data, 28)[0], struct.unpack_from("<H", data, 44)[0]
	heads = [struct.unpack_from("<8I", data, phoff + 32 * i) for i in range(phnum)]
	text = next(h for h in heads if h[0] == 1 and h[6] & 1)
	at, size = next((h[1], h[4]) for h in heads if h[0] == 2)
	if text[1] != 0 or text[2] != 0:
		sys.exit(f"{library.name}: the text does not start at 0")
	tags = {}
	for place in range(at, at + size, 8):
		tag, value = struct.unpack_from("<II", data, place)
		tags.setdefault(tag, (value, place))
		if tag == 0:
			break
	if 22 not in tags:
		return
	done = 0
	for place in range(tags[17][0], tags[17][0] + tags[18][0], 8):
		offset, info = struct.unpack_from("<II", data, place)
		if offset < text[4] and info & 255:
			unload = info & 255 == 23 and data[offset - 12 : offset - 4] == bytes.fromhex("04008fe2000090e5")
			at_exit = info & 255 == 2 and data[offset - 20 : offset - 4] == bytes.fromhex(
				"10b5034b00217b441a68024b984710bd"
			)
			if not (unload or at_exit):
				sys.exit(f"{library.name}: another address in the text at {offset:#x}")
			struct.pack_into("<I", data, place + 4, 0)  # R_ARM_NONE
			if at_exit:
				data[offset - 20 : offset - 16] = bytes.fromhex(
					"00207047"
				)  # movs r0,#0; bx lr: nothing to do at the end
			done += 1
	struct.pack_into("<I", data, tags[22][1], 0x6FFFFFFA)  # DT_TEXTREL -> DT_RELCOUNT 0
	if not 1 <= done <= 2:
		sys.exit(f"{library.name}: {done} addresses in the text")
	library.write_bytes(data)


def whole_engine():
	"""Unity 3.5 to 4.1: lib/ holds two loaders with a linker of their own for the engine in assets/libs. The engine goes
	where the loaders were, and the system's linker loads it, as with every other Unity."""
	source = ROOT / "assets/libs/armeabi-v7a"
	for name in ("libmono.so", "libunity.so"):
		shutil.move(source / name, LIBS / name)
		keep_text_whole(LIBS / name)
	shutil.rmtree(ROOT / "assets/libs")


def one_activity(name, orientation, theme="@android:style/Theme.NoTitleBar.Fullscreen", rest=""):
	"""The manifest keeps one activity: the game. Advertising, statistics, shops, their services and permissions are gone."""
	text = MANIFEST.read_text(encoding="utf-8")
	old = re.search(r"<application\b[^>]*>", text)[0]
	icon, label = (re.search(rf'android:{key}="([^"]+)"', old)[1] for key in ("icon", "label"))
	film = ROOT / PLAYER / "VideoPlayer.smali"  # Unity 3.5 to 4.1 show films in an activity of its own
	if film.is_file() and "\n.super Landroid/app/Activity;" in film.read_text(encoding="utf-8"):
		rest = (
			f'''<activity android:name="com.unity3d.player.VideoPlayer" android:exported="false" android:screenOrientation="{orientation}"
 android:configChanges="{CONFIG_CHANGES}" android:theme="{theme}"/>
'''
			+ rest
		)
	text, n = re.subn(
		r"<application\b.*</application>",
		f'''<application android:allowBackup="true" android:icon="{icon}" android:label="{label}">
<activity android:name="{name}" android:exported="true" android:launchMode="singleTask" android:screenOrientation="{orientation}"
 android:configChanges="{CONFIG_CHANGES}" android:theme="{theme}">
<intent-filter>
<action android:name="android.intent.action.MAIN"/>
<category android:name="android.intent.category.LAUNCHER"/>
</intent-filter>
</activity>
{rest}</application>''',
		text,
		flags=re.DOTALL,
	)
	text = re.sub(
		r"\s*<(uses-permission|permission|uses-feature|supports-screens|supports-gl-texture)\b[^>]*/>", "", text
	)
	if n != 1:
		sys.exit("manifest: no single application")
	MANIFEST.write_text(text, encoding="utf-8")


def package(name):
	"""Another package name, for a build that stands beside the original."""
	text, n = re.subn(r'\bpackage="[^"]+"', f'package="{name}"', MANIFEST.read_text(encoding="utf-8"))
	if n != 1:
		sys.exit("manifest: no package")
	MANIFEST.write_text(text, encoding="utf-8")


def engine_only(*keep):
	"""Of the Java part only Unity's own classes stay, of the assets only Unity's folder: the rest belongs to advertising, statistics and shops."""
	for folder in ROOT.glob("smali*"):
		for path in sorted(folder.rglob("*"), reverse=True):
			name = path.relative_to(folder).as_posix()
			if path.is_file() and not name.startswith(("com/unity3d/", "org/fmod/", *keep)):
				path.unlink()
			elif path.is_dir() and not any(path.iterdir()):
				path.rmdir()
	for path in (ROOT / "assets").iterdir():
		if path.name not in ("bin", *(k.removeprefix("assets/") for k in keep)):
			shutil.rmtree(path) if path.is_dir() else path.unlink()
	shutil.rmtree(ROOT / "unknown", ignore_errors=True)


def check_activities():
	"""Android stops an activity that the manifest does not name: whatever the code that is left can start must be there."""
	named = set(re.findall(r'<activity\b[^>]*android:name="([^"]+)"', MANIFEST.read_text(encoding="utf-8")))
	code = {
		p.relative_to(folder).as_posix()[:-6]: p.read_text(encoding="utf-8")
		for folder in ROOT.glob("smali*")
		for p in folder.rglob("*.smali")
	}
	above = {name: re.search(r"^\.super L(\S+);", text, re.MULTILINE)[1] for name, text in code.items()}

	def screen(name):
		while name in above:
			name = above[name]
		return name.startswith("android/") and name.endswith("Activity")

	hidden = {name for name in code if screen(name) and name.replace("/", ".") not in named}
	for name in sorted(hidden):
		users = sorted(
			user
			for user, text in code.items()
			if user not in hidden and re.search(rf"const-class \S+ L{re.escape(name)};", text)
		)
		if users:
			sys.exit(f"manifest: {', '.join(users)} can start {name}, which is not there")


def plain_reads():
	"""Unity 3.5 to 4.5: a second thread reads packed files ahead. The engine waits for it only once, without a loop, and takes
	any other wake-up for "nothing was read". Then it starts again at an old place: "Inflate Error", for ever. With a
	translator that thread is slow enough. Now nothing is read ahead. All files over one piece are also stored, not packed."""
	library = LIBS / "libunity.so"
	data = library.read_bytes()
	calls = {  # min(length, 8192), then the call that asks the thread for the next piece
		"020a5ae30a20a0b1022aa0a30fe0a0e120f093e5": "020a5ae30a20a0b1022aa0a30fe0a0e100f020e3",
		"207097e5020a52e3022aa0c337ff2fe1": "207097e5020a52e3022aa0c300f020e3",
	}
	found = [(bytes.fromhex(old), bytes.fromhex(new)) for old, new in calls.items() if bytes.fromhex(old) in data]
	if len(found) != 1 or data.count(found[0][0]) != 1:
		sys.exit("libunity.so: the call that reads ahead was not found once")
	library.write_bytes(data.replace(*found[0]))
	names = sorted(f.name for f in (ROOT / "assets/bin/Data").iterdir() if f.is_file() and f.stat().st_size > 8192)
	edit(
		"apktool.yml",
		"doNotCompress:\n",
		"doNotCompress:\n- assets\n" + "".join(f"- assets/bin/Data/{n}\n" for n in names),
	)


def button_picture(look):
	"""The picture of the support button as PNG bytes. look: "WIDTH HEIGHT RADIUS TOP BOTTOM BORDER THICKNESS CUP", in pixels and
	colours; TOP "none" leaves only the cup, with the border around it. The cup stands at the left end, the text comes from the game."""
	import io

	from PIL import Image, ImageDraw, ImageFilter

	wide, high, radius, top, bottom, border, thick, colour = look.split()
	wide, high, radius, thick = (int(v) for v in (wide, high, radius, thick))
	cup = Image.open(CUP).getchannel("A")
	size = (round(high * 0.54 * cup.width / cup.height), round(high * 0.54))
	picture = Image.new("RGBA", (wide, high))
	if top != "none":
		shade = Image.linear_gradient("L").resize((wide, high))
		plate = Image.composite(Image.new("RGB", (wide, high), bottom), Image.new("RGB", (wide, high), top), shade)
		for box, paint in ((0, Image.new("RGB", (wide, high), border)), (thick, plate)):
			mask = Image.new("L", (4 * wide, 4 * high))
			ImageDraw.Draw(mask).rounded_rectangle(
				(4 * box, 4 * box, 4 * (wide - box) - 1, 4 * (high - box) - 1), 4 * max(radius - box, 0), 255
			)
			picture.paste(paint, (0, 0), mask.resize((wide, high), Image.LANCZOS))
	shape = Image.new("L", (wide, high))
	shape.paste(
		cup.resize(size, Image.LANCZOS),
		((wide - size[0]) // 2 if top == "none" else round(high * 0.35), (high - size[1]) // 2),
	)
	if top == "none":
		picture.paste(
			Image.new("RGB", (wide, high), border),
			(0, 0),
			shape.filter(ImageFilter.MaxFilter(2 * thick + 1)).filter(ImageFilter.GaussianBlur(1)),
		)
	picture.paste(Image.new("RGB", (wide, high), colour), (0, 0), shape)
	data = io.BytesIO()
	picture.save(data, "PNG", optimize=True)
	return data.getvalue()
