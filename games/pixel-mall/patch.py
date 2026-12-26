#!/usr/bin/env python3
"""patch.py DECODED_DIR EDITION_VERSION VERSION_CODE SAVE_KIT_DIR: apply the port to an apktool decode of Pixel Mall 2.2.
Fails when a pattern is missing."""

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
VERSION, CODE, KIT = sys.argv[2:]
assert re.fullmatch(r"\d+\.\d+\.\d+", VERSION) and int(CODE) > 11, "EDITION_VERSION is X.Y.Z, VERSION_CODE is above 11"
EDITION, LINK = f"MattFor Edition v{VERSION}", "https://ko-fi.com/mattfor"
HERE = Path(__file__).resolve().parent
SM = ROOT / "smali"
GAME = "com/animoca/pixelmall/"
DC = "com/dreamcortex/"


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

	def body(self, sig, code, locals_=1):
		"""Replace the body of a method."""
		a, b = self._span(sig)
		head = self.text[a : self.text.index("\n", a)]
		self.text = f"{self.text[:a]}{head}\n    .locals {locals_}\n{code.rstrip()}\n.end method\n{self.text[b:]}"

	def add(self, code):
		self.text += "\n" + code.strip("\n") + "\n"

	def drop(self, sig):
		a, b = self._span(sig)
		self.text = self.text[:a] + self.text[b:]

	def sub(self, old, new, count=1, sig=None, regex=False):
		a, b = self._span(sig) if sig else (0, len(self.text))
		part = self.text[a:b]
		pat = old if regex else re.escape(old)
		repl = new if regex else (lambda _m: new)
		part, n = re.subn(pat, repl, part, flags=re.DOTALL | re.MULTILINE)
		assert n == count or (count is None and n), f"{self.path.name} {sig or ''}: {n} matches for {old[:70]!r}"
		self.text = self.text[:a] + part + self.text[b:]


def sdk():
	"""No ad, tracking, billing or login SDK."""
	for d in (
		"bolts",
		"muneris",
		"android",
		"com/amplitude",
		"com/android",
		"com/chartboost",
		"com/facebook",
		"com/flurry",
		"com/google",
		"com/jirbo",
		"com/mobileapptracker",
		"com/supersonicads",
		"com/tapjoy",
		"com/threatmetrix",
	):
		shutil.rmtree(SM / d)
	shutil.rmtree(ROOT / "unknown")
	(ROOT / "assets/nd_res.zip").unlink()
	for c in ["MunerisConfig"] + [f"RootActivity${n}" for n in (2, 26, 27, 28, 29, 31, 35)]:
		(SM / DC / "dcgt" / f"{c}.smali").unlink()
	for n in (1, 2):
		(SM / GAME / f"PixelMallActivity${n}.smali").unlink()

	for c in ("muneris", "sample_muneris"):
		(ROOT / f"res/raw/{c}.json").write_text("{}\n")
	with Smali(DC + "dcgt/dailyRewards/NetworkTime") as s:  # server time; the game has no daily rewards
		s.body("getServerTimeNow()V", "    return-void", 0)

	with Smali(DC + "dcgt/MunerisWrapper") as s:
		s.body("hasTakeover(Ljava/lang/String;)Z", "    const/4 v0, 0x0\n\n    return v0")
		s.body("purchaseProductPackage(Ljava/lang/String;)V", "    return-void", 0)
		s.body("reportAppEvent(Ljava/lang/String;Ljava/util/Map;)V", "    return-void", 0)

	with Smali(GAME + "PixelMallActivity") as s:
		s.drop("initIAPCallback()V")

	with Smali(DC + "dcgt/RootActivity") as s:
		s.sub(r"^\.field private (fBUiHelper|mBannerSize):[^\n]*\n", "", 2, regex=True)
		for m in (
			"access$302(",
			"onFBSessionStateChange(",
			"initBannerAdCallback(",
			"initIAPCallback(",
			"initMessageCallback(",
			"initTakeoverCallback(",
		):
			s.drop(m)
		for m in ("fbLogin()V", "fbLogout()V", "layoutBannerAdView()V", "actionComplete(Ljava/lang/String;)V"):
			s.body(m, "    return-void", 0)
		s.sub(
			r"    :try_start_0\n    invoke-static \{p0\}, [^\n]*MunerisConfig;->setContext.*?:catch_0\n",
			"",
			sig="onCreate(",
			regex=True,
		)
		s.sub(r"    :catch_0\n.*?goto/16 :goto_0\n", "", sig="onCreate(", regex=True)
		s.sub(r"^    invoke-static \{[^}]*\}, Lmuneris/android/Muneris;->\w+\([^)]*\)V\n", "", 8, regex=True)
		for m in (
			"onActivityResult(",
			"onCreate(",
			"onDestroy()V",
			"onPause()V",
			"onResume()V",
			"onSaveInstanceState(",
		):
			s.sub(
				r"    sget-object (v\d+), \S+USING_FACEBOOK_PLUGIN:\S+\n(?:(?!if-eqz).)*?    if-eqz \1, (:cond_\w+)\n.*?\n(    \2\n)",
				r"\3",
				sig=m,
				regex=True,
			)


def store():
	"""A purchase is granted at once by the game's own code, which also saves it."""
	mgr = f"L{DC}dcgt/inapp/InAppPurchaseManager;"
	pack = f"L{DC}dcgt/inapp/InAppPurchasePackage;"
	with Smali(GAME + "FruitCCInAppPurchase") as s:
		s.body(
			"payByMuneris(I)V",
			f"""
    invoke-static {{}}, {mgr}->sharedManager(){mgr}

    move-result-object v0

    invoke-virtual {{v0, p1}}, {mgr}->getInAppPurchasePackage(I){pack}

    move-result-object v1

    if-eqz v1, :unlock

    iget v1, v1, {pack}->points:I

    invoke-virtual {{v0, v1}}, {mgr}->gamePointsDidBuy(I)V

    :unlock
    const/4 v1, 0x0

    invoke-virtual {{v0, v1}}, {mgr}->lockInAppButtons(Z)V

    return-void""",
			2,
		)


def name():
	"""First profile: "Player", not the mail name of a Google account."""
	loc = f"L{DC}dcgt/Localization;"
	with Smali(DC + "dcgt/menu/CCMenuView") as s:
		s.body(
			"public getUsername()Ljava/lang/String;",
			f"""
    const-string v0, "Player"

    invoke-static {{v0}}, {loc}->localizingLabel(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    return-object v0""",
		)


def system():
	"""Window, start, exit."""
	for f in (SM / DC / "dcgt").glob("RootActivity*.smali"):
		t = f.read_text()
		t = re.sub(
			r"^    invoke-static \{v\d+\}, Ljava/lang/System;->runFinalizersOnExit\(Z\)V\n", "", t, flags=re.MULTILINE
		)
		t = re.sub(
			r"invoke-virtual (\{v\d+, v\d+\}), Landroid/widget/RelativeLayout;->setSystemUiVisibility\(I\)V",
			r"invoke-static \1, Lport/Port;->immersive(Landroid/view/View;I)V",
			t,
		)
		f.write_text(t)
	size = r"invoke-virtual (\{v\d+\}), Landroid/view/Display;->get(Width|Height)\(\)I"

	def port(m):
		return f"invoke-static {m[1]}, Lport/Port;->{m[2].lower()}(Landroid/view/Display;)I"

	for c, n in ((DC + "dcgt/RootActivity", 2), ("org/cocos2d/nodes/CCDirector", 4)):
		with Smali(c) as s:
			s.text, k = re.subn(size, port, s.text)
			assert k == n, c
	attach = "invoke-static {p0}, Lport/Port;->attach(Landroid/app/Activity;)V\n"
	fit = """
.method protected attachBaseContext(Landroid/content/Context;)V
    .locals 0

    invoke-super {p0, p1}, Landroid/app/Activity;->attachBaseContext(Landroid/content/Context;)V

    invoke-static {p0, p1}, Lport/Port;->fitWidth(Landroid/app/Activity;Landroid/content/Context;)V

    return-void
.end method"""
	with Smali(DC + "dcgt/RootActivity") as s:
		s.add(fit)
		call = "    invoke-super {p0, p1}, Landroid/app/Activity;->onCreate(Landroid/os/Bundle;)V\n"
		s.sub(call, f"{call}\n    {attach}", sig="onCreate(")
		s.sub("0x1f40", "0x64", None)  # hide the bars again after 0.1 s, not 8 s
		# Back on the title screen works as Home. The game ended its process 1 s later, also when it was open again.
		s.sub(
			r"(    \.line 653\n    :pswitch_1\n).*?(?=    \.line 654\n)",
			rf"""\1    const/4 v5, 0x1

    invoke-virtual {{p0, v5}}, L{DC}dcgt/RootActivity;->moveTaskToBack(Z)Z

    move-result v5

    if-nez v5, :goto_1

""",
			sig="onKeyDown(",
			regex=True,
		)
	with Smali(DC + "dcgraphicengine/DCGraphicEngine") as s:  # the logic has its own 1/60 s timer and counts real time
		s.sub("const/high16 v0, 0x42700000    # 60.0f", "const/high16 v0, 0x42f00000    # 120.0f")
	with Smali(DC + "dcgt/PrettySplashScreen") as s:
		s.add(fit)
		s.sub("    return-void", f"    {attach}\n    return-void", sig="duringSplashScreen(")
	with Smali(DC + "dcgt/PrettySplashScreen$1") as s:
		s.sub("0x1388", "0x5dc")  # splash 1.5 s, not 5 s
	with Smali(DC + "dcgt/profile/ProfileViewActivity") as s:
		s.add(fit)
		s.sub("    return-void", f"    {attach}\n    return-void", sig="onCreate(")


def saves():
	"""Leaving the app saves the running day, as Quit in the pause window does."""
	stage = f"L{DC}prettytemplate/PrettyStage;"
	state = f"L{DC}dcgt/STAGE_STATE;"
	with Smali(DC + "prettytemplate/PrettyStage") as s:
		s.add(f"""
.method public saveRunningDay()V
    .locals 2

    iget-object v0, p0, {stage}->stageState:{state}

    invoke-virtual {{v0}}, {state}->ordinal()I

    move-result v0

    sget-object v1, {state}->STAGE_STARTED:{state}

    invoke-virtual {{v1}}, {state}->ordinal()I

    move-result v1

    if-lt v0, v1, :end

    invoke-virtual {{p0}}, {stage}->saveStageAllDataToProfile()V

    :end
    return-void
.end method""")
	view = f"L{DC}dcgt/stage/StageViewController;"
	with Smali(DC + "dcgt/RootActivity") as s:
		s.sub(
			f"    invoke-virtual {{v0}}, {view}->pause()V\n",
			f"""    invoke-virtual {{v0}}, {view}->pause()V

    iget-object v0, v0, {view}->mStage:{stage}

    if-eqz v0, :cond_0

    invoke-virtual {{v0}}, {stage}->saveRunningDay()V
""",
			sig="onPause()V",
		)


def sound():
	"""Audio focus, and no sound effect that is silent the first time."""
	with Smali(DC + "sound/SoundEngine") as s:
		for m, n in (("start", 5), ("pause", 3), ("stop", 2)):
			s.sub(
				rf"invoke-virtual (\{{v\d+\}}), Landroid/media/MediaPlayer;->{m}\(\)V",
				rf"invoke-static \1, Lport/Port;->{m}(Landroid/media/MediaPlayer;)V",
				n,
				regex=True,
			)
		s.sub(
			"    .prologue\n",
			"    .prologue\n    invoke-static {p1}, Lport/Port;->music(Z)V\n\n",
			sig="enableMusicTrack(Z)V",
		)
		s.sub(
			r"(;->load\(Ljava/io/FileDescriptor;JJI\)I(?:(?!\.catch).)*?)invoke-virtual/range (\{v0 \.\. v6\}), Landroid/media/SoundPool;->play\(IFFIIF\)I",
			r"\1invoke-static/range \2, Lport/Port;->play(Landroid/media/SoundPool;IFFIIF)I",
			sig="playSoundEffect(",
			regex=True,
		)


def picture():
	"""One uniform scale; menus in the middle, HUD at the edges, the mall on the bottom edge."""
	unit = f"L{DC}dcgt/gamesystem/GameUnit;"
	size, point = "Lorg/cocos2d/types/CGSize;", "Lorg/cocos2d/types/CGPoint;"

	def units(r):
		return f"\n    invoke-static {{{r}}}, Lport/Port;->px(F)F\n\n    move-result {r}\n"

	def pos(fn):
		return f"""
    invoke-static {{}}, {unit}->getDeviceScreenSize(){size}

    move-result-object v0

    iget v0, v0, {size}->height:F

    invoke-static {{}}, {unit}->getImageScale(){size}

    move-result-object v1

    iget v1, v1, {size}->width:F

    invoke-static {{p1, v0, v1}}, Lport/Port;->{fn}(FFF)F

    move-result p1

    mul-float/2addr p0, v1

    invoke-static {{p0, p1}}, {point}->ccp(FF){point}

    move-result-object v0

    return-object v0"""

	def forward(fn):
		return f"""
    invoke-static {{p1, p2}}, {unit}->{fn}(FF){point}

    move-result-object v0

    return-object v0"""

	with Smali(DC + "dcgt/gamesystem/GameUnit") as s:
		h, w = f"iget v7, v7, {size}->height:F\n\n", f"iget v7, v7, {size}->width:F\n\n"
		a, _ = s._span("setDeviceScreenSize(FF)V")
		for old, new in (
			(h + "    div-float/2addr v7, v12\n", w + "    div-float/2addr v7, v11\n"),
			(
				h + "    const/high16 v8, 0x43f00000    # 480.0f\n\n    div-float/2addr v7, v8\n",
				w + "    div-float/2addr v7, v10\n",
			),
		):
			i = s.text.index(old, a)  # the first match is the portrait branch
			s.text = s.text[:i] + new + s.text[i + len(old) :]
		s.body("posFromXIB(FF)", pos("centreY"), 2)
		s.add(f".method public static hudFromXIB(FF){point}\n    .locals 2\n{pos('hudY')}\n.end method")
	for c in (
		DC + "dcgt/menu/CCMenuView",
		DC + "dcgt/help/CCHelpPage",
		DC + "dcgt/stage/CCStageDialogueView",
		GAME + "FruitCCLoadingView",
		GAME + "FruitCCStageReportView",
	):
		with Smali(c) as s:
			s.body("posFromXIB(FF)", forward("posFromXIB"))
	with Smali(GAME + "FruitCCStageMenuBar") as s:
		s.body("posFromXIB(FF)", forward("hudFromXIB"))
		# item buttons: 11 design units above the bottom edge, not 11 pixels
		s.sub(
			"    const/high16 v4, 0x41300000    # 11.0f\n",
			"    const/high16 v4, 0x41300000    # 11.0f\n" + units("v4"),
			sig="addConsumableItemButtons(",
		)
	with Smali(GAME + "FruitPrettyStage") as s:  # VIP card
		s.sub(
			"    const/high16 v12, 0x429b0000    # 77.5f\n",
			"    const/high16 v12, 0x429b0000    # 77.5f\n" + units("v12"),
		)
	# A customer outside the full queue has no facility yet. The game failed there and left the bubble at full scale.
	user = GAME + "FruitPrettyFacilityUser"
	get = f"    iget-object v5, p0, L{user};->mFacility:L{DC}prettytemplate/PrettyFacility;\n"
	with Smali(user) as s:
		s.sub(f"    :goto_3\n{get}", f"    :goto_3\n{get}\n    if-eqz v5, :cond_5\n", sig="displayBubble(")

	with Smali(GAME + "FruitCCMenuView") as s:  # room for the player name, in pixels
		s.sub(
			"    const/high16 v1, 0x42e00000    # 112.0f\n",
			"    const/high16 v1, 0x42e00000    # 112.0f\n" + units("v1"),
		)
	with Smali(GAME + "FruitCCHelpPage") as s:  # close button on the corner of the page, not of the screen
		s.sub(
			r"    sget-object v1, \S+->STAGESIZE:.*?->setPosition\(FF\)V\n",
			f"""    const/high16 v1, 0x43a00000    # 320.0f

    const/4 v2, 0x0

    invoke-virtual {{p0, v1, v2}}, L{GAME}FruitCCHelpPage;->posFromXIB(FF){point}

    move-result-object v1

    invoke-virtual {{v0, v1}}, L{DC}dcgt/button/CCButton;->setPosition({point})V
""",
			sig="setupPositions()V",
			regex=True,
		)

	# helpers that centred the design by themselves
	def const(w, h):
		return f"    const/high16 v0, {w}\n\n    const/high16 v1, {h}\n"

	with Smali(DC + "dcgt/stage/CCStageView") as s:
		s.body(
			"screenSize()",
			f"""{const("0x43a00000", "0x43f00000")}
    invoke-static {{v0, v1}}, {size}->make(FF){size}

    move-result-object v0

    return-object v0""",
			2,
		)
	with Smali(GAME + "FruitCCLoadingView") as s:
		s.body(
			"screenCenter()",
			f"""{const("0x43200000", "0x43700000")}
    invoke-static {{v0, v1}}, {point}->ccp(FF){point}

    move-result-object v0

    return-object v0""",
			2,
		)
		s.sub(
			"    const/4 v1, 0x1\n\n    invoke-virtual {p0, v0, v1}",
			"    const/4 v1, 0x0\n\n    invoke-virtual {p0, v0, v1}",
			sig="setPosition()V",
		)
	with Smali(GAME + "FruitCCLanguageSettingView") as s:  # 7/8 of the design height, not of the screen
		s.sub(
			f"    sget-object v4, L{GAME}FruitCCLanguageSettingView;->STAGESIZE:{size}\n\n    iget v4, v4, {size}->height:F\n\n    const/high16 v5, 0x40e00000    # 7.0f\n",
			f"    sget v4, L{GAME}FruitCCLanguageSettingView;->PIXELSCALE:F\n\n    const/high16 v5, 0x45520000    # 3360 = 480 * 7\n",
			sig="setPosition()V",
		)
	with Smali(GAME + "FruitCCStageReportView") as s:  # the level picture belongs to the panel, not to the screen edge
		s.sub(
			r"    sget-object v(\d+), \S+->STAGESIZE:\S+\n\n    iget v\1, v\1, \S+->height:F\n",
			f"""    const/4 v\\1, 0x0

    invoke-static {{v\\1, v\\1}}, {unit}->posFromXIB(FF){point}

    move-result-object v\\1

    iget v\\1, v\\1, {point}->y:F
""",
			2,
			sig="setupPositions()V",
			regex=True,
		)
		s.sub("0x41a00000    # 20.0f", "0x0", sig="setupBackgroundSprite()V")  # and its white covers the top edge too
	# the mall stands on the bottom edge, so its sky does too
	sprite = f"L{DC}dcgraphicengine/DCSprite;"
	for c, x, y in ((DC + "prettytemplate/PrettyStage", "v2", "v3"), (GAME + "FruitPrettyStage", "v1", "v2")):
		with Smali(c) as s:
			s.sub(
				rf"(    iget {y}, {y}, \S+->height:F\n\n    div-float/2addr {y}, v\d\n)(.*?    invoke-virtual \{{v0, {x}\}}, \S+->setPosition\(\S+\)V\n)",
				rf"""    const/4 {y}, 0x0\n\2
    const/high16 {x}, 0x3f000000    # 0.5f

    const/4 {y}, 0x0

    invoke-virtual {{v0, {x}, {y}}}, {sprite}->setAnchorPoint(FF)V
""",
				sig="displayBG()V",
				regex=True,
			)


def sprites():
	"""Two old faults of the VIP and sale days."""
	# the banners were placed by the height of "the first frame" of a HashMap, whose order changed in Android 7:
	# 2.67 * 112 = 4.742 * 63 = 299, the top of the mall
	with Smali("com/animoca/pixelmall/FruitPrettyStage") as s:
		for c in (r"0x402ae148    # 2\.67f", "0x4097bef5"):
			s.sub(rf"const v4, {c}\n\n    mul-float/2addr v3, v4", "const v3, 0x43958000    # 299.0f", 2, regex=True)
	# a sprite whose picture arrived while it was faded out stayed black (the confetti)
	with Smali("org/cocos2d/nodes/CCSprite") as s:
		s.sub(
			"iget-object v0, p0, Lorg/cocos2d/nodes/CCSprite;->color_:Lorg/cocos2d/types/ccColor3B;",
			"invoke-virtual {p0}, Lorg/cocos2d/nodes/CCSprite;->getColor()Lorg/cocos2d/types/ccColor3B;\n\n    move-result-object v0",
			sig="setOpacityModifyRGB(Z)V",
		)


def labels():
	"""Balances that do not grow over their crown, and the edition line in the options."""
	label, ccp = f"L{DC}cocos2DiPhoneToAndroid/CCLabel_iPhone;", "Lorg/cocos2d/types/CGPoint;"
	with Smali(DC + "cocos2DiPhoneToAndroid/CCLabel_iPhone") as s:
		s.sub("# instance fields\n", "# instance fields\n.field private leftX:F\n\n")
		s.sub(
			"    return-void\n",
			f"    invoke-direct {{p0}}, {label}->applyLeft()V\n\n    return-void\n",
			None,
			"setString(Ljava/lang/String;)V",
		)
		s.add(f"""
.method public alignLeft(F)V
    .locals 0

    iput p1, p0, {label}->leftX:F

    invoke-direct {{p0}}, {label}->applyLeft()V

    return-void
.end method

.method private applyLeft()V
    .locals 2

    iget v0, p0, {label}->leftX:F

    const/4 v1, 0x0

    cmpl-float v0, v0, v1

    if-lez v0, :end

    const/4 v0, 0x0

    const/high16 v1, 0x3f000000    # 0.5f

    invoke-virtual {{p0, v0, v1}}, {label}->setAnchorPoint(FF)V

    invoke-virtual {{p0}}, {label}->getPosition(){ccp}

    move-result-object v1

    iget v0, p0, {label}->leftX:F

    iget v1, v1, {ccp}->y:F

    invoke-virtual {{p0, v0, v1}}, {label}->setPosition(FF)V

    :end
    return-void
.end method""")
	# about the left edge that a number of three digits had
	with Smali(GAME + "FruitCCInAppPurchase") as s:
		s.sub(
			rf"(->_ppLabel:\S+\n\n)    const/high16 v4, 0x3f000000    # 0\.5f\n\n    invoke-virtual \{{v3, v9, v4\}}, {label}->setAnchorPoint\(FF\)V",
			rf"\1    const/high16 v4, 0x42600000    # 56.0f\n\n    invoke-virtual {{v3, v4}}, {label}->alignLeft(F)V\n\n    const/high16 v4, 0x3f000000    # 0.5f",
			regex=True,
		)
	with Smali(GAME + "FruitCCMenuView") as s:
		s.sub(
			f"    const v1, 0x3e99999a    # 0.3f\n\n    invoke-virtual {{v0, v1, v6}}, {label}->setAnchorPoint(FF)V",
			f"    const/high16 v1, 0x42000000    # 32.0f\n\n    invoke-virtual {{v0, v1}}, {label}->alignLeft(F)V",
		)

	# a label that starts as "0" ignores the text "0" later and keeps the place for its old width
	with Smali(DC + "dcgt/stage/CCStageReportView") as s:
		s.sub('const-string v0, "0"', 'const-string v0, " "', 6, "setupInfoLabels()V")
	unit, size = f"L{DC}dcgt/gamesystem/GameUnit;", "Lorg/cocos2d/types/CGSize;"
	with Smali(GAME + "FruitCCStageMenuBar") as s:  # six digits of points beside their crown
		sig = "setGamePtDisplay(Ljava/lang/String;)V"
		s.sub("    .locals 1\n", "    .locals 2\n", sig=sig)
		s.sub(
			f"    invoke-virtual {{v0, p1}}, {label}->setString(Ljava/lang/String;)V\n",
			f"""    invoke-virtual {{v0, p1}}, {label}->setString(Ljava/lang/String;)V

    invoke-static {{}}, {unit}->getImageScale(){size}

    move-result-object v1

    iget v1, v1, {size}->width:F

    invoke-static {{p1, v1}}, Lport/Port;->fit(Ljava/lang/String;F)F

    move-result v1

    invoke-virtual {{v0, v1}}, {label}->setScale(F)V
""",
			sig=sig,
		)

	view, sprite = f"L{GAME}FruitCCSettingView;", f"L{DC}dcgraphicengine/DCSprite;"
	with Smali(GAME + "FruitCCSettingView") as s:
		s.sub(
			'    const-string v0, "Sound"\n',
			f"""    const-string v0, "{EDITION}"

    const/16 v1, 0x10

    const/high16 v2, 0x43200000    # 160.0f

    const v3, 0x43ce8000    # 413.0f

    invoke-virtual {{p0, v0, v1, v2, v3}}, {view}->addLine(Ljava/lang/String;IFF){label}

    new-instance v0, {sprite}

    const-string v1, "port_support.png"

    invoke-direct {{v0, v1}}, {sprite}-><init>(Ljava/lang/String;)V

    iput-object v0, p0, {view}->supportButton:{sprite}

    const/high16 v1, 0x3f000000    # 0.5f

    invoke-virtual {{v0, v1, v1}}, {sprite}->setAnchorPoint(FF)V

    const/high16 v3, 0x43db0000    # 438.0f

    invoke-virtual {{p0, v2, v3}}, {view}->posFromXIB(FF){ccp}

    move-result-object v1

    invoke-virtual {{v0, v1}}, {sprite}->setPosition({ccp})V

    sget v1, {view}->PIXELSCALE:F

    invoke-virtual {{v0, v1}}, {sprite}->setScale(F)V

    const/4 v1, 0x5

    invoke-virtual {{p0, v0, v1}}, {view}->addChild(Lorg/cocos2d/nodes/CCNode;I)Lorg/cocos2d/nodes/CCNode;

    const-string v0, "Support MattFor\\'s ports on Ko-fi"

    const/16 v1, 0xe

    const/high16 v2, 0x43310000    # 177.0f

    invoke-virtual {{p0, v0, v1, v2, v3}}, {view}->addLine(Ljava/lang/String;IFF){label}

    const-string v0, "Sound"
""",
			sig="setupInfoLabels()V",
		)
		s.sub("# instance fields\n", f"# instance fields\n.field private supportButton:{sprite}\n\n")
		s.sub(
			"    .prologue\n",
			f"""    .prologue
    iget-object v0, p0, {view}->supportButton:{sprite}

    if-eqz v0, :no_link

    invoke-virtual {{v0, p1}}, {sprite}->convertTouchToNodeSpaceAR(Landroid/view/MotionEvent;){ccp}

    move-result-object v1

    iget v0, v1, {ccp}->x:F

    iget v1, v1, {ccp}->y:F

    invoke-static {{v0, v1}}, Lport/Port;->onLink(FF)Z

    move-result v0

    if-eqz v0, :no_link

    const-string v0, "{LINK}"

    sget-object v1, L{DC}iPhoneToAndroid/NSObject;->sharedActivity:Landroid/app/Activity;

    invoke-static {{v1, v0}}, Lport/Port;->open(Landroid/app/Activity;Ljava/lang/String;)V

    const/4 v0, 0x1

    return v0

    :no_link
""",
			sig="ccTouchesBegan(Landroid/view/MotionEvent;)Z",
		)
		s.add(f"""
.method protected addLine(Ljava/lang/String;IFF){label}
    .locals 5

    move-object v0, p1

    invoke-static {{}}, Lorg/cocos2d/types/CGSize;->zero()Lorg/cocos2d/types/CGSize;

    move-result-object v1

    sget-object v2, Lorg/cocos2d/nodes/CCLabel$TextAlignment;->CENTER:Lorg/cocos2d/nodes/CCLabel$TextAlignment;

    const-string v3, "Futura Medium.ttf"

    move v4, p2

    invoke-static {{v0, v1, v2, v3, v4}}, {label}->makeLabel(Ljava/lang/String;Lorg/cocos2d/types/CGSize;Lorg/cocos2d/nodes/CCLabel$TextAlignment;Ljava/lang/String;I){label}

    move-result-object v0

    invoke-virtual {{p0, p3, p4}}, {view}->posFromXIB(FF){ccp}

    move-result-object v1

    invoke-virtual {{v0, v1}}, {label}->setPosition({ccp})V

    sget v1, {view}->PIXELSCALE:F

    invoke-virtual {{v0, v1}}, {label}->setScale(F)V

    sget-object v1, Lorg/cocos2d/types/ccColor3B;->ccBLACK:Lorg/cocos2d/types/ccColor3B;

    invoke-virtual {{v0, v1}}, {label}->setColor(Lorg/cocos2d/types/ccColor3B;)V

    const/4 v1, 0x6

    invoke-virtual {{p0, v0, v1}}, {view}->addChild(Lorg/cocos2d/nodes/CCNode;I)Lorg/cocos2d/nodes/CCNode;

    return-object v0
.end method""")


def layers():
	"""Full-screen layers without the 20dp that an iPhone status bar needed."""
	n = 0
	for f in sorted((ROOT / "res/layout").glob("fruit*.xml")):
		t, k = re.subn(
			r'(layout_width="match_parent" android:layout_height="match_parent"[^>]*layout_marginTop=)"20\.0dp"',
			r'\1"0.0dp"',
			f.read_text(),
		)
		f.write_text(t)
		n += k
	assert n == 8, f"layers: {n}"


def windows():
	"""Android windows (profiles, alerts) and buttons that lead nowhere now."""
	lay = ROOT / "res/layout/fruitprofileviewcontroller.xml"
	t = lay.read_text()
	for old, new in (
		('<android:RelativeLayout android:fitsSystemWindows="true"', "<android:RelativeLayout"),
		(
			'<RelativeLayout android:layout_width="match_parent" android:layout_height="match_parent"\n',
			'<RelativeLayout android:background="#ffffffff" android:layout_width="match_parent" android:layout_height="match_parent"\n',
		),
	):
		assert t.count(old) == 1, old
		t = t.replace(old, new)
	lay.write_text(t)
	with Smali(GAME + "FruitProfileViewController") as s:
		s.sub("const/16 v0, 0x8", "const/16 v0, 0xe", sig="protected profileNameLengthLimit()I")

	hide = "\n    const/4 v1, 0x0\n\n    invoke-virtual {v0, v1}, Lorg/cocos2d/nodes/CCNode;->setVisible(Z)V\n"
	with Smali(GAME + "FruitCCMenuView") as s:  # "more apps"; help takes its place
		s.sub(
			r"(    iget-object v0, p0, \S+->mPrivacyBtn:\S+\n)\n    const/high16 v1, 0x437d0000    # 253.0f\n.*?setPosition\(\S+\)V\n",
			r"\1" + hide,
			regex=True,
		)
		s.sub(
			"    const v1, 0x43958000    # 299.0f\n\n    invoke-virtual {p0, v1, v3}",
			"    const/high16 v1, 0x437d0000    # 253.0f\n\n    invoke-virtual {p0, v1, v3}",
		)
	with Smali(GAME + "FruitCCSettingView") as s:  # customer service
		s.sub(
			r"(    iget-object v0, p0, \S+->CSButton:\S+\n)(\n    const/high16 v1, 0x3f800000    # 1.0f\n)",
			r"\1" + hide + r"\2",
			regex=True,
		)


def platform_api():
	"""Classes that left the platform at targetSdk 28."""
	for p in SM.rglob("*.smali"):
		t = p.read_text()
		n = t.replace(
			"Ljunit/framework/Assert;->assertNotNull(Ljava/lang/Object;)V",
			"Ljava/util/Objects;->requireNonNull(Ljava/lang/Object;)Ljava/lang/Object;",
		)
		n = n.replace("Lorg/apache/http/conn/ConnectTimeoutException;", "Ljava/net/SocketTimeoutException;")
		if n != t:
			p.write_text(n)


def meta():
	m = (HERE / "AndroidManifest.xml").read_text()
	assert m.count("<!-- SAVE KIT -->") == 1
	kit = (Path(KIT) / "manifest.xml").read_text().replace("PACKAGE", "com.animoca.pixelmall")
	(ROOT / "AndroidManifest.xml").write_text(m.replace("<!-- SAVE KIT -->", kit))
	y = ROOT / "apktool.yml"
	t = y.read_text()
	for old, new in (
		("minSdkVersion: 9", "minSdkVersion: 26"),
		("targetSdkVersion: 21", "targetSdkVersion: 35"),
		("versionCode: 11", f"versionCode: {CODE}"),
		("versionName: 2.2", f"versionName: {VERSION}"),
	):
		assert old in t, old
		t = t.replace(old, new)
	y.write_text(t)


def closure():
	"""Every class named in the smali is in the tree or in the platform."""
	have = {str(p.relative_to(SM))[:-6] for p in SM.rglob("*.smali")} | {"port/Port"}
	platform = re.compile(r"(java|javax|android|dalvik|org/(xml|w3c|json))/")
	lost = {}
	for p in SM.rglob("*.smali"):
		for c in set(re.findall(r"L([\w/$-]+);", p.read_text())):
			if c not in have and not platform.match(c):
				lost.setdefault(c, []).append(p.name)
	return lost


sdk()
store()
name()
system()
saves()
sound()
picture()
sprites()
labels()
layers()
windows()
platform_api()
meta()
for c, users in sorted(closure().items()):
	print("missing class:", c, "in", ", ".join(sorted(users)[:4]))
