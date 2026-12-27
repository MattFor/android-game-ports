#!/usr/bin/env python3
"""patch.py DECODED_DIR EDITION_VERSION VERSION_CODE SAVE_KIT_DIR: apply the port to an apktool decode of ゴボボ抜き (Tornado Gobobo) 1.1.
smali_classes2 holds the Java part of the port, only to be read. Fails when a pattern is missing."""

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
VERSION, CODE, KIT = sys.argv[2:]
assert re.fullmatch(r"\d+\.\d+\.\d+", VERSION) and int(CODE) > 3, "EDITION_VERSION is X.Y.Z, VERSION_CODE is above 3"
SUPPORT = "Support MattFor's ports on Ko-fi", "https://ko-fi.com/mattfor"
HERE = Path(__file__).resolve().parent
SM = ROOT / "smali"
PACKAGE = "port.tornadogobobo"
GAME, GL, UNI = "com/b3u/gobobonuki/", "com/lib/opengl/", "com/universal/"
NAMES = dict(line.split() for line in (HERE / "stubs/names.txt").read_text().splitlines())
GL10 = "Ljavax/microedition/khronos/opengles/GL10;"


def ref(name):
	return f"L{NAMES[name]};"


class Smali:
	"""One class file: edits check their number of matches, leaving the block writes the file."""

	def __init__(self, name):
		self.path = SM / f"{name}.smali"
		self.text = self.path.read_text()

	def __enter__(self):
		return self

	def __exit__(self, kind, *_):
		if kind is None:
			self.path.write_text(self.text)

	def _span(self, sig):
		m = re.search(
			r"^\.method [^\n]*?(?<!\S)" + re.escape(sig) + r"[^\n]*\n.*?^\.end method\n",
			self.text,
			re.DOTALL | re.MULTILINE,
		)
		assert m, f"{self.path.name}: no method {sig}"
		return m.span()

	def body(self, sig, code="    return-void", locals_=0):
		"""Replace the body of a method."""
		a, b = self._span(sig)
		head = self.text[a : self.text.index("\n", a)]
		self.text = f"{self.text[:a]}{head}\n    .locals {locals_}\n{code.rstrip()}\n.end method\n{self.text[b:]}"

	def drop(self, sig):
		a, b = self._span(sig)
		self.text = self.text[:a] + self.text[b:]

	def first(self, sig, code):
		"""Put code at the start of a method."""
		self.sub(r"(^    \.locals \d+\n)", lambda m: f"{m[1]}\n{code}\n", sig=sig, regex=True)

	def last(self, sig, code):
		"""Put code before the only return of a method."""
		self.sub("    return-void\n", f"{code}\n\n    return-void\n", sig=sig)

	def sub(self, old, new, count=1, sig=None, regex=False):
		a, b = self._span(sig) if sig else (0, len(self.text))
		part = self.text[a:b]
		repl = new if regex else (lambda _m: new)
		part, n = re.subn(old if regex else re.escape(old), repl, part, flags=re.DOTALL | re.MULTILINE)
		assert n == count or (count is None and n), f"{self.path.name} {sig or ''}: {n} matches for {old[:90]!r}"
		self.text = self.text[:a] + part + self.text[b:]

	def drop_messages(self, *codes):
		"""Remove cases from the message switch of a Handler."""
		for code in codes:
			m = re.search(rf"^        0x{code:x} -> (:sswitch_\w+)\n", self.text, re.MULTILINE)
			assert m, f"{self.path.name}: no message {code}"
			self.text = self.text.replace(m[0], "")
			if f"-> {m[1]}\n" not in self.text:
				self.sub(rf"    {m[1]}\n.*?(?=^    :sswitch_|^    nop\n)", "", regex=True)


class Words:
	"""The texts of one language."""

	def __init__(self, folder):
		self.path = ROOT / f"res/{folder}/strings.xml"

	def _find(self, name):
		text = self.path.read_text()
		m = re.search(rf'<string name="{name}"(?: />|>(.*?)</string>)', text, re.DOTALL)
		assert m, name
		return text, m

	def __getitem__(self, name):
		return (self._find(name)[1][1] or "").strip('"')

	def __setitem__(self, name, value):
		text, m = self._find(name)
		self.path.write_text(f'{text[: m.start()]}<string name="{name}">"{value}"</string>{text[m.end() :]}')


def call(name, method, regs):
	return f"    invoke-static {{{regs}}}, Lport/{name};->{method}"


def public():
	"""The Java part uses the classes of the game and their fields."""
	for top in (GAME, GL, UNI):
		for path in (SM / top).rglob("*.smali"):
			text = path.read_text()
			text = re.sub(r"^\.class (?!public)", ".class public ", text, flags=re.MULTILINE)
			text = re.sub(r"^\.field (?:(?:public|private|protected) )?", ".field public ", text, flags=re.MULTILINE)
			path.write_text(text)


def network():
	"""No ads, no store, no posts, no debug menu."""
	for top in ("android", "com/facebook", "com/google", "twitter4j"):
		shutil.rmtree(SM / top)
	with Smali(UNI + "customclass/BaseActivity") as s:
		s.sub(".implements Lcom/google/ads/b;\n", "")
		s.sub(".field public z:Lcom/google/ads/AdView;\n", "")
		s.body("g()V")
		s.body("h()V")
	with Smali(GAME + "scene/k") as s:
		s.drop_messages(8, 9, 10, 100, 106)
	with Smali(GAME + "scene/ai") as s:
		s.drop_messages(100, 106, 900)
	with Smali(GAME + "scene/a") as s:
		s.drop_messages(100)
	with Smali(GAME + "scene/TitleActivity") as s:
		s.drop(f"a(L{GAME}scene/TitleActivity;)V")
		s.drop(f"a(L{GAME}scene/TitleActivity;I)V")
		s.sub('"com.b3u.gobobonuki"', f'"{PACKAGE}"')
	with Smali(GAME + "scene/GameActivity") as s:
		s.drop("a(Ljava/lang/String;)Ljava/lang/String;")
	with Smali(GAME + "b/g") as s:  # the advertising bar; the game still keeps its "Back is allowed" there
		s.body("a(FF)V")
		s.body("b(FF)V")
		s.body("c(FF)I", "    const/4 v0, -0x1\n\n    return v0", 1)
		s.body(f"a({GL10})V")
		s.body(f"a({GL10}[L{GL}a/f;L{GL}a/g;FF)V")
		s.body("a(Z)V", f"    iput-boolean p1, p0, L{GAME}b/g;->g:Z\n\n    return-void")
	with Smali(GAME + "c/a/n") as s:
		s.last(f"a({GL10}[L{GL}a/f;L{GL}a/g;)V", call("Port", f"menu({ref('Menu')})V", "p0"))
	with Smali(UNI + "b/b") as s:  # dialogs 9 and 10 asked for a review: now they only tell the rank
		s.sub(
			r"(:array_3\n    \.array-data 4\n(?: +0x\w+\n){9}) +0x7f07001c\n +0x7f07001c\n",
			r"\1        0x7f07001e\n        0x7f07001e\n",
			regex=True,
		)
		s.sub(
			r"(:array_4\n    \.array-data 4\n(?: +-?0x\w+\n){9}) +0x7f07001d\n +0x7f07001d\n",
			r"\1        -0x1\n        -0x1\n",
			regex=True,
		)
	with Smali(GAME + "b/d") as s:
		s.sub(
			"    add-int/lit8 v0, v0, 0x0\n",
			f"    iget v1, p0, L{GAME}b/d;->l:I\n\n{call('Port', 'answer(II)I', 'v1, v0')}\n\n    move-result v0\n",
			sig="c(FF)I",
		)


def sweep():
	"""Remove the classes that nothing uses any more."""
	manifest = (HERE / "AndroidManifest.xml").read_text()
	files = {p: p.read_text() for d in ("smali", "smali_classes2") for p in (ROOT / d).rglob("*.smali")}
	kept = {p for p in files if "smali_classes2" in p.parts}
	todo = [
		p
		for p in files
		if "com" in p.parts and str(p.relative_to(SM)).removesuffix(".smali").replace("/", ".") in manifest
	]
	todo += kept
	kept |= set(todo)
	while todo:
		for name in set(re.findall(r"L(com/[\w/$]+);", files[todo.pop()])):
			p = SM / f"{name}.smali"
			if name == GL + "texture/TextureAtras$TextureEnv":
				continue  # only named in a type signature, missing in the original too
			assert p in files, f"missing class {name}"
			if p not in kept:
				kept.add(p)
				todo.append(p)
	for p in set(files) - kept:
		p.unlink()
	members({p: files[p] for p in kept})


def members(files):
	"""Every member of a game class that the code names is there: the stubs and the patches agree with the game."""
	own, parent = {}, {}
	for text in files.values():
		name = re.search(r"^\.class .*?(L\S+;)$", text, re.MULTILINE)[1]
		parent[name] = re.findall(r"^\.(?:super|implements) (L\S+;)$", text, re.MULTILINE)
		own[name] = set(re.findall(r"^\.method .*?([\w<>$]+\(\S*)$", text, re.MULTILINE)) | {
			f"{f}:{t}" for f, t in re.findall(r"^\.field (?:[a-z]+ )*([\w$]+):(\S+)", text, re.MULTILINE)
		}

	def has(name, member):
		return (
			name not in own
			or member in own[name]
			or any(has(up, member) for up in parent[name] if up != "Ljava/lang/Object;")
		)

	for p, text in files.items():
		for name, member in set(re.findall(r"(L(?:com|port)/[\w/$]+;)->([\w<>$]+[(:]\S*)", text)):
			assert has(name, member), f"{p.name}: no {name}->{member}"


def screen():
	"""Full window, any shape: the design in the middle, the wide pictures around it."""
	view = ref("View")
	with Smali(UNI + "customclass/BaseActivity") as s:
		s.last("onCreate(Landroid/os/Bundle;)V", call("Port", "open(Landroid/app/Activity;)V", "p0"))
		s.last("onWindowFocusChanged(Z)V", call("Port", "focus(Landroid/app/Activity;)V", "p0"))
	with Smali(GL + "GLActivity") as s:
		s.first("onWindowFocusChanged(Z)V", call("Port", "focus(Landroid/app/Activity;)V", "p0"))
		s.body(
			"onTouchEvent(Landroid/view/MotionEvent;)Z",
			f"    iget-object v0, p0, {ref('Page')}->i:{view}\n\n{call('Port', f'touch({view}Landroid/view/MotionEvent;)V', 'v0, p1')}\n\n    const/4 v0, 0x1\n\n    return v0",
			1,
		)
		# the GL thread stops first: both threads must not take the scene apart at the same time
		s.sub(
			f"    invoke-virtual {{v0}}, {view}->j()V\n",
			f"    invoke-virtual {{v0}}, {view}->onPause()V\n\n    invoke-virtual {{v0}}, {view}->j()V\n",
			sig="onDestroy()V",
		)
	with Smali(GL + "EAGLView") as s:
		s.body("a()V", f"{call('Port', f'resume({view})V', 'p0')}\n\n    return-void")
		s.body("b()V", f"{call('Port', f'pause({view})V', 'p0')}\n\n    return-void")
		for m in (
			"a(Landroid/view/MotionEvent;)V",
			"b(Landroid/view/MotionEvent;)V",
			"c(Landroid/view/MotionEvent;)V",
			"f()V",
			"a(FF)Z",
		):
			s.drop(m)
	d = ref("Renderer")
	with Smali(GL + "d") as s:
		s.body(
			f"onDrawFrame({GL10})V",
			f"    iput-object p1, p0, {d}->c:{GL10}\n\n    iget-object v0, p0, {d}->d:{view}\n\n{call('Port', f'draw({GL10}{view})V', 'p1, v0')}\n\n    return-void",
			1,
		)
		s.first(
			"onSurfaceCreated(", f"    iget-object v0, p0, {d}->d:{view}\n\n{call('Port', f'surface({view})V', 'v0')}\n"
		)
	with Smali(UNI + "b") as s:
		s.body(
			"a(Landroid/content/Context;Landroid/view/ViewGroup;F)V",
			f"{call('Port', 'fit(Landroid/content/Context;Landroid/view/ViewGroup;)V', 'p1, p2')}\n\n    return-void",
		)
		s.drop("a(Landroid/content/Context;Landroid/view/ViewGroup;FFFZ)V")
	with Smali(GL + "a/g") as s:
		s.last("b(Landroid/app/Activity;I)V", call("Wide", f"add({ref('Atlas')}Landroid/app/Activity;)V", "p0, p1"))
	sprite = ref("Sprite")
	with Smali(GL + "a/c") as s:
		s.body("f()F", f"{call('Port', f'middle({sprite})F', 'p0')}\n\n    move-result v0\n\n    return v0", 1)
		s.body(
			"e(FF)Z",
			f"{call('Port', f'hit({sprite}FF)Z', 'p0, p1, p2')}\n\n    move-result v0\n\n    return v0",
			1,
		)
	with Smali(GL + "e") as s:  # the shade behind a dialog
		for a, b in (
			("-0x3bcc0000", "-1440.0f"),
			("0x44340000", "1440.0f"),
			("-0x3c100000", "-960.0f"),
			("0x43f00000", "960.0f"),
		):
			s.sub(rf"^        {a}  ", f"        {b}  ", 2, sig="<clinit>()V", regex=True)
	with Smali(GL + "a/b") as s:  # the white flash
		m = f"a({GL10})V"
		s.sub("const/high16 v0, 0x44340000    # 720.0f", "const/high16 v0, 0x44b40000    # 1440.0f", sig=m)
		s.sub("const/high16 v0, 0x43f00000    # 480.0f", "const/high16 v0, 0x44700000    # 960.0f", sig=m)
		for axis, mid in (("a", "0x43b40000    # 360.0f"), ("b", "0x43700000    # 240.0f")):
			s.sub(
				f"    add-float/2addr v2, v1\n\n    iput v2, v0, L{GL}a;->{axis}:F\n",
				f"    const/high16 v2, {mid}\n\n    iput v2, v0, L{GL}a;->{axis}:F\n",
				sig=m,
			)
	with Smali(GL + "f") as s:  # a page slides in from beyond the edge, in the same 15 frames
		s.sub("0x2d0\n", "0x4b0\n", 3)
		s.sub("0x42400000    # 48.0f", "0x42a00000    # 80.0f")


def field():
	"""The round itself on the wide screen, and the length of a pull."""
	h, ground = f"L{GAME}c/a/h;", ref("Ground")
	with Smali(GAME + "c/a/h") as s:
		m = f"a({GL10})V"
		s.sub(
			rf"    iget-object v2, p0, {h}->d:{ground}\n\n    invoke-interface \{{p1, v5, v5, v5, v5\}}.*?(?=    iget-object v0, p0, {h}->h:)",
			f"    iget-object v0, p0, {h}->d:{ground}\n\n{call('Field', f'ground({GL10}{ground})V', 'p1, v0')}\n\n",
			sig=m,
			regex=True,
		)
		s.sub(r"    :cond_2\n    iget-object v3, v2.*?(?=    :cond_8\n)", "", sig=m, regex=True)
		m = "b()V"
		s.sub(
			rf"(    :cond_e\n    iget-object v0, p0, {h}->d:{ground}\n\n).*?(?=    :goto_9\n)",
			lambda x: f"{x[1]}{call('Field', f'wrap({ground})I', 'v0')}\n\n    move-result v1\n\n",
			sig=m,
			regex=True,
		)
		s.sub(r"    :cond_20\n.*?(?=    :cond_22\n)", "", sig=m, regex=True)
		for m in ("a(FF)V", "b(FF)V"):
			s.first(m, pull("pull"))
			s.sub(
				f"    iget-object v0, p0, {h}->k:L{GL}a/a;\n",
				f"{pull('real')}\n    iget-object v0, p0, {h}->k:L{GL}a/a;\n",
				sig=m,
			)
	with Smali(GAME + "c/a/l") as s:  # the tornado leaves over the real edge
		s.sub("0x44340000    # 720.0f", "0x44700000    # 960.0f", sig="f()Z")
	with Smali(GAME + "b/b") as s:  # clouds too, and those of the title page come in from there
		s.sub(
			"    cmpg-float v2, v2, v7\n",
			"    const/high16 v4, -0x3c900000    # -240.0f\n\n    cmpg-float v2, v2, v4\n",
			2,
			sig="b()V",
		)
		s.sub("0x2d0\n", "0x3c0\n", sig="b()V")
	with Smali(GAME + "c/a/m") as s:  # the figure with the hint waits beyond the edge
		s.sub("-0x3d280000    # -108.0f", "-0x3c7a0000    # -268.0f")
		s.sub("-0x3da80000    # -54.0f", "-0x3c7a0000    # -268.0f")
	with Smali(GAME + "c/m") as s:
		s.sub("const v1, 0x44442000    # 784.5f", "const/high16 v1, 0x44700000    # 960.0f")
		s.sub(
			f"    iget-object v0, p0, L{GAME}c/m;->g:L{GL}a/c;\n",
			f"{call('Field', f'frame({GL10})V', 'p1')}\n\n    iget-object v0, p0, L{GAME}c/m;->g:L{GL}a/c;\n",
			sig=f"a({GL10})V",
		)
		s.sub('"10"', '"12"')  # Cancel, lower: clear of the edge
	with Smali(GAME + "c/i") as s:  # Back of the collection too
		s.sub('"6"', '"12"')
	for name, reg in (("c/l", "v3"), ("c/a/n", "v2")):  # number of roots and rank
		with Smali(GAME + name) as s:
			s.sub(f"{reg}, 0x41200000    # 10.0f", f"{reg}, 0x41900000    # 18.0f")
			s.sub("0x41700000    # 15.0f", "0x41900000    # 18.0f")


def pull(kind):
	return "\n".join(
		f"{call('Port', f'{kind}{a}(F)F', p)}\n\n    move-result {p}\n" for a, p in (("X", "p1"), ("Y", "p2"))
	)


def pictures():
	"""Smooth pictures, text at the size of the screen."""
	for name in (GL + "a/b", GL + "a/d", GL + "a/e", GAME + "c/a"):
		with Smali(name) as s:
			s.sub(r"const/high16 (v\d+), 0x46180000    # 9728.0f", r"const \1, 0x46180400    # 9729.0f", regex=True)
	for name in (GL + "a/f", GAME + "c/a"):
		with Smali(name) as s:
			s.sub("Config;->RGB_565:", "Config;->ARGB_8888:")
	with Smali(GL + "a/d") as s:
		s.sub("Landroid/graphics/Bitmap;->createBitmap(II", "Lport/Port;->sheet(II", 2)
		s.sub(
			r"    new-instance (v\d+), Landroid/graphics/Canvas;\n(.*?)    invoke-direct \{\1, (v\d+)\}, Landroid/graphics/Canvas;-><init>\(Landroid/graphics/Bitmap;\)V\n",
			lambda m: (
				f"{m[2]}{call('Port', 'canvas(Landroid/graphics/Bitmap;)Landroid/graphics/Canvas;', m[3])}\n\n    move-result-object {m[1]}\n"
			),
			2,
			regex=True,
		)
	with Smali(GAME + "b/d") as s:
		s.sub(
			r"invoke-virtual \{(v\d+)\}, Landroid/graphics/Bitmap;->getHeight\(\)I",
			r"invoke-static {\1}, Lport/Port;->units(Landroid/graphics/Bitmap;)I",
			regex=True,
		)
	with Smali(UNI + "a") as s:
		s.body("a()Z", f"{call('Port', 'japanese()Z', '')}\n\n    move-result v0\n\n    return v0", 1)


def sound():
	player = "Landroid/media/MediaPlayer;"
	with Smali(UNI + "customclass/b") as s:
		for old, new, n in (("start()V", "start", 1), ("pause()V", "stop", 2), ("isPlaying()Z", "isPlaying", 2)):
			s.sub(
				rf"invoke-virtual \{{(v\d+)\}}, {player}->{re.escape(old)}",
				rf"invoke-static {{\1}}, Lport/Sound;->{new}({player}){old[-1]}",
				n,
				regex=True,
			)
	base = ref("Base")
	with Smali(UNI + "customclass/BaseActivity") as s:
		s.first("onPause()V", call("Sound", f"pause({base})V", "p0"))
		# the game waited for the unlocked keyguard by hand; Android resumes an activity only then
		s.sub(
			r'    const-string v0, "keyguard"\n.*?(?=    iput-boolean v0, p0, \S+->D:Z)',
			"    const/4 v0, 0x0\n\n",
			sig="onResume()V",
			regex=True,
		)
		s.sub(r"    if-eqz v0, :cond_1\n.*?    :goto_0\n", "", sig="onResume()V", regex=True)
		s.sub(r"    :cond_1\n    const-string.*?    goto :goto_0\n", "", sig="onResume()V", regex=True)
		s.first("onResume()V", call("Sound", f"resume({base})V", "p0"))


def wallpaper():
	page = ref("WallPage")
	with Smali(GAME + "scene/GetWallPaperActivity") as s:
		s.body(
			"onClick(Landroid/view/View;)V",
			f"    const v0, 0x7f02009e\n\n{call('Wall', f'click({page}Landroid/view/View;I)V', 'p0, p1, v0')}\n\n    return-void",
			1,
		)
		s.sub(
			r"const/4 (v\d+), 0x1\n\n    const/high16 (v\d+), 0x41a00000    # 20.0f",
			r"const/4 \1, 0x0\n\n    const/high16 \2, 0x41e00000    # 28.0f",
			sig="onCreate(Landroid/os/Bundle;)V",
			regex=True,
		)
	path = ROOT / "res/layout/getwallpaper.xml"
	text = path.read_text()
	picture = re.search(r" *<ImageView android:id=\"@id/imageView1\"[^>]*/>\n", text)[0]
	text = text.replace(picture, "")
	small = '    <ImageView android:layout_width="match_parent" android:layout_height="match_parent" android:scaleType="%s" android:src="@drawable/wallpaper_view"%s />\n'
	mark = '    <FrameLayout android:layout_gravity="left|top" android:background="#ff000000"'
	assert mark in text
	path.write_text(
		text.replace(
			mark,
			small % ("centerCrop", ' android:alpha="0.35"')
			+ small % ("fitCenter", "")
			+ mark.replace(' android:background="#ff000000"', ""),
		)
	)


def credits():
	page = f"L{GAME}c/j;"
	with Smali(GAME + "c/j") as s:
		s.last(f"a({GL10})V", f"    iget v0, p0, {page}->i_:I\n\n{call('Credits', f'draw({GL10}I)V', 'p1, v0')}")
		s.first("a(FF)V", call("Credits", "down(FF)V", "p1, p2"))
		s.first("b(FF)V", call("Credits", "move(FF)V", "p1, p2"))
		s.first("c()I", call("Credits", "up()V", ""))
	with Smali(GAME + "scene/az") as s:
		s.sub(
			rf"(    iget-object v0, p0, \S+->c:{page}\n\n    iget-object v1, p0, \S+->x:{ref('View')}\n\n    invoke-virtual \{{v1\}}, {ref('View')}->d\(\){GL10}\n\n    move-result-object v1\n)",
			lambda m: (
				f"{m[1]}\n    iget-object v2, p0, L{GAME}scene/az;->m:L{GAME}scene/TitleActivity;\n\n{call('Credits', f'load({GL10}Landroid/app/Activity;)V', 'v1, v2')}\n"
			),
			sig="c()V",
			regex=True,
		)
	(ROOT / "assets/support.txt").write_text("\n".join(SUPPORT) + "\n")
	shutil.copy(HERE.parents[1] / "translator/cup.png", ROOT / "assets")


def resources():
	for d in ("values-es", "values-he", "values-iw"):  # only text of the Facebook library
		shutil.rmtree(ROOT / "res" / d)
	for p in (ROOT / "res").rglob("com_facebook*"):
		p.unlink()
	gone = {"snsview", "moreapp"}
	for name in gone:
		(ROOT / f"res/layout/{name}.xml").unlink()
	(ROOT / "res/values/attrs.xml").unlink()
	for p in (ROOT / "res").glob("values*/*.xml"):
		text = p.read_text()
		text = re.sub(r'^    <style name="com_facebook.*?</style>\n', "", text, flags=re.DOTALL | re.MULTILINE)
		text = re.sub(r'^    <(\w+)( type="\w+")? name="com_facebook[^\n]*(/>|</\1>)\n', "", text, flags=re.MULTILINE)
		text = re.sub(r'^    <string name="com_facebook.*?</string>\n', "", text, flags=re.DOTALL | re.MULTILINE)
		text = re.sub(
			r'^    <public type="(?:attr"|layout" name="(?:snsview|moreapp)")[^\n]*\n', "", text, flags=re.MULTILINE
		)
		assert "facebook_" not in text.replace("l_dialog_facebook_", ""), p
		p.write_text(text)
	# numbers and words had no space between them; the count stood after its sentence
	english = Words("values")
	for name in ("next_text", "col_next", "rank_up_1"):
		english[name] += " "
	english["next_rank_end"] = " " + english["next_rank"]
	english["next_rank"] = ""
	for words in (english, Words("values-ja")):  # a request to post comments
		words["next_text_end2"] = ""
	for name in ("title", "game"):  # the GL view fills the window
		p = ROOT / f"res/layout/{name}.xml"
		text = p.read_text()
		assert text.count('"720.0px"') == text.count('"480.0px"') == 1
		p.write_text(text.replace('"720.0px"', '"match_parent"').replace('"480.0px"', '"match_parent"'))
	# round or square: the launcher cuts the icon to its own shape
	shutil.copy(ROOT / "res/drawable-xxhdpi-v4/icon.png", ROOT / "res/drawable-xxhdpi-v4/icon_front.png")
	(ROOT / "res/drawable-anydpi-v26").mkdir()
	(ROOT / "res/drawable-anydpi-v26/icon.xml").write_text(
		'<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
		'    <background android:drawable="@android:color/white" />\n    <foreground>\n'
		'        <inset android:drawable="@drawable/icon_front" android:inset="15%" />\n    </foreground>\n</adaptive-icon>\n'
	)


def manifest():
	text = (HERE / "AndroidManifest.xml").read_text()
	kit = Path(KIT, "manifest.xml").read_text().replace("PACKAGE", PACKAGE)
	(ROOT / "AndroidManifest.xml").write_text(
		text.replace("<!-- SAVE KIT -->", re.sub(r"<!--.*?-->\n?", "", kit, flags=re.DOTALL).strip())
	)
	yml = ROOT / "apktool.yml"
	text = yml.read_text()
	for key, value in (
		("minSdkVersion", "26"),
		("targetSdkVersion", "35"),
		("versionCode", CODE),
		("versionName", VERSION),
	):
		text, n = re.subn(rf"^(  {key}: ).*$", rf"\g<1>{value}", text, flags=re.MULTILINE)
		assert n == 1, key
	yml.write_text(text)


public()
network()
screen()
field()
pictures()
sound()
wallpaper()
credits()
resources()
manifest()
sweep()
