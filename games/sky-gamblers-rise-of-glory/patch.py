# The GameStick build is the full version without ads. Two build types steer it:
#   Java NOOK: accelerometer on, no ads, no statistics, no store library.
#   Native Samsung (4): touch controls, a restore button, no "more games" button.
SMALI = "smali/com/revo/game/"
LIB = "lib/armeabi-v7a/libgame.so"

edit(
	SMALI + "AppConfig.smali",
	"sget v0, Lcom/revo/game/AppConfig;->BUILD_TYPE_GAMESTICK:I\n\n    sput v0, Lcom/revo/game/AppConfig;->buildType:I",
	"sget v0, Lcom/revo/game/AppConfig;->BUILD_TYPE_NOOK:I\n\n    sput v0, Lcom/revo/game/AppConfig;->buildType:I",
)
edit(
	SMALI + "AppConfig.smali",
	"sput-boolean v1, Lcom/revo/game/AppConfig;->DISABLE_MOGA:Z",
	"sput-boolean v2, Lcom/revo/game/AppConfig;->DISABLE_MOGA:Z",
)
edit(
	SMALI + "GameActivity.smali",
	"sget v2, Lcom/revo/game/AppConfig;->buildType:I\n\n    invoke-static {v2}, Lcom/revo/game/natives/InputMgr;->SetBuildType(I)V",
	"sget v2, Lcom/revo/game/AppConfig;->BUILD_TYPE_SAMSUNG:I\n\n    invoke-static {v2}, Lcom/revo/game/natives/InputMgr;->SetBuildType(I)V",
)
# The full version: a Nook type starts the trial on every device that is not a Nook.
edit(
	SMALI + "GameRenderer.smali",
	":cond_7\n    invoke-static {v6}, Lcom/revo/game/natives/Utils;->SetFreemium(I)V",
	":cond_7\n    invoke-static {v5}, Lcom/revo/game/natives/Utils;->SetFreemium(I)V",
)
edit(
	SMALI + "GameView.smali",
	"invoke-virtual {p0, v6}, Lcom/revo/game/GameView;->setKeepScreenOn(Z)V",
	"invoke-virtual {p0, v3}, Lcom/revo/game/GameView;->setKeepScreenOn(Z)V",
)

# Store answers.
edit(
	SMALI + "GameRenderer.smali",
	"invoke-static {}, Lcom/revo/game/natives/Game;->Render()V",
	"invoke-static {}, Lcom/revo/game/natives/Game;->Render()V\n\n    invoke-static {}, Lport/Frame;->after()V",
)
edit(
	SMALI + "NDKJavaLink.smali",
	":pswitch_12\n    sget-object v1, Ljava/lang/System;->out:Ljava/io/PrintStream;",
	":pswitch_12\n    invoke-static {p4}, Lport/Frame;->restore(I)V\n\n    goto/16 :goto_0\n\n"
	"    sget-object v1, Ljava/lang/System;->out:Ljava/io/PrintStream;",
)

# Statistics.
for call in (
	"{p0, v0}, Lcom/flurry/android/FlurryAgent;->onStartSession(Landroid/content/Context;Ljava/lang/String;)V",
	"{p0}, Lcom/revo/game/FlurryUtils;->flurryReportStoreAndVersion(Landroid/app/Activity;)V",
	"{p0}, Lcom/flurry/android/FlurryAgent;->onEndSession(Landroid/content/Context;)V",
):
	edit(SMALI + "GameActivity.smali", f"    invoke-static {call}\n", "")

# The old test asks for the phone's radio type, which needs a phone permission.
for file in ("NDKJavaLink.smali", "natives/Utils.smali"):
	body(
		SMALI + file,
		"GetNetworkStatus()I",
		"    .locals 1\n\n    invoke-static {}, Lport/Frame;->network()I\n\n    move-result v0\n\n    return v0",
	)
# Rate 0 needs a permission since target 31. 100 Hz is what the phones of that time gave.
edit(
	SMALI + "GameActivity.smali",
	"invoke-virtual {v2, p0, v1, v4}, Landroid/hardware/SensorManager;->registerListener(",
	"const/16 v4, 0x2710\n\n    invoke-virtual {v2, p0, v1, v4}, Landroid/hardware/SensorManager;->registerListener(",
)
# Quit: the game called its own onDestroy from the render thread before it killed the process.
edit(SMALI + "GameActivity.smali", "    invoke-virtual {p0}, Lcom/revo/game/GameActivity;->onDestroy()V\n", "")
edit(
	SMALI + "GameActivity.smali",
	"    invoke-super {p0}, Landroid/app/Activity;->onStop()V\n\n    .line 1389\n",
	"    .line 1389\n",
)

# The community page and the online server are gone and their domain is for sale: hide the button, cut the name.
poke(LIB, 0xE5326, "04f055f8", "aff30080")  # MainMenuFrame: bl AddAbsoluteItem -> nop.w
poke(LIB, 0x21D664, b"rogserver.revosolutionsgames.com".hex(), b"rogserver.invalid".ljust(32, b"\0").hex())

# Buttons that lead nowhere: quick match and online play need the dead server, the privacy page is gone. WLAN play stays.
# movs r2, #0: made without a page to stand on. movs r1, #0; nop: no place for it in the list for pad and keys.
poke(LIB, 0xE5272, "2246", "0022")  # MainMenuFrame: quick match
poke(LIB, 0xE4D7C, "d4f86c11", "002100bf")
poke(LIB, 0xE4DC4, "d4f86411", "002100bf")  # the community button from above
poke(LIB, 0xF5230, "2246", "0022")  # MultiPlayerMenuFrame: online
poke(LIB, 0xF509C, "d4f84811", "002100bf")

# The Ko-fi button (assets.py draws it as frame 2 of sprite 5): in the place of the lost privacy page's picture on the
# help page, 48 from the edges instead of 10, and on the options page. kofi.s adds it there: it lies in GetNewsInfo,
# which never runs, and is called instead of an empty function (UpdateLanguageSelectionButton).
poke(LIB, 0xE43A6, "07213e22", "05210222")
poke(LIB, 0xE444C, "00002041", "00004042")
poke(
	LIB,
	0x11FF10,
	"1b680df5",
	"70b582b0044640f23c30f4f71aeb05460026cde90066052102220423cef782f90f4b7b44c5f8fc32c5f80063c5f8f042dff830307b44d3e9"
	"00120909a966eb6ed31aa2f5f06222eae272a3ebe2036b662046294602b0bde87040c9f733ba00bfc743fcff60731300",
)
poke(LIB, 0xF9420, "fff7e8fa", "26f076fd")
# The only button that still opens an address.
cut(
	SMALI + "NDKJavaLink.smali",
	"    sget-object v0, Lcom/revo/game/GameActivity;->selfreference:Lcom/revo/game/GameActivity;\n",
	"->startActivity(Landroid/content/Intent;)V\n",
	13,
	"    invoke-static {}, Lport/Start;->support()V\n",
)
support_link()
# Credits: the game holds a second list for another store with four more lines. It is shown now (build type 4 in place
# of 5), and its lines 3 to 9 become this edition, how to support it, its page, an empty line, and the old lines 3 to 5.
for place, old in ((0xE1BD2, "052b"), (0xE1DBA, "0529")):
	poke(LIB, place, old, "04" + old[2:])
poke(LIB, 0xE1CC0, "052b", "052300bf")  # movs r3, #5; nop: always this list, and the 5 also centres each line
PAGE, LINES = 0x21A924, 0x2572C8  # the address of the privacy page, the list
lines = [EDITION, SUPPORT.removesuffix(" " + SUPPORT_PAGE), SUPPORT_PAGE]
poke(LIB, PAGE, b"http://privacy-policy.truste.com/".hex(), "\0".join(lines).encode().ljust(101, b"\0").hex())
places = [PAGE + sum(len(line) + 1 for line in lines[:i]) for i in range(3)] + [0x21A058, 0x21A260, 0x21A268, 0x21A284]
poke(LIB, LINES + 3 * 4, "60a22100", b"".join(place.to_bytes(4, "little") for place in places).hex())

# Text. The fonts of the shop have no file for a large screen, and the one for half its size was drawn 4/1.5 times as large
# instead of 4/2 (CSprMgr::GetFont). In a font drawn at another size, the way to the next letter took the offset of the
# letter unscaled: (offset + width) * scale now (CFont::GetFontAdvance).
poke(LIB, 0x14752E, "5b4b", "5e4b")
poke(LIB, 0x141FE6, "019bd3ed", "019837ee288ad0ed0e8a00bf00bffff768fe07ee900a68ee277a68eea77a")
# The space between two lines: 2 pixels on every screen, so the lines touched on a large one. 5, as in the game's long texts.
poke(LIB, 0x141D52, "4ff00202", "4ff00502")
# Controls: the names of the three switches in one line with them, also vertically centred (5, not 1).
for place, start, tile in ((0xE17E0, "0a222946", "0a"), (0xE18DA, "0c222946", "0c"), (0xE19D4, "29460e22", "0e")):
	poke(LIB, place, start, f"0522c3f8b422c3f81080{tile}22294600bf")

# Sound: the game was silent on a phone in silent, vibrate or do not disturb mode. The media volume decides now.
edit(
	SMALI + "GameActivity.smali",
	"AudioManager;->getRingerMode()I\n\n    move-result v1\n",
	"AudioManager;->getRingerMode()I\n\n    const/4 v1, 0x2\n",
	2,
)

# The live updater asked an old server for new data files at each start and loaded what came back.
poke(LIB, 0x11F3FC, "30b5", "7047")  # GameUpdate::GetUpdateInfo: return
poke(LIB, 0x11FF00, "30b5", "7047")  # GameUpdate::GetNewsInfo: return

# The loading pictures were pulled to the size of the screen. cover.s fills it without a stretch and cuts what is over;
# it lies in GetUpdateInfo, which never runs now. The three calls of PaintFrame for the picture go through it.
poke(
	LIB,
	0x11F400,
	"e85d8fb0",
	"90ed0f0ad0ed100adff858c0fc449ced001adced011ab8eec11af8eee11ab6ee002ab4eee00af1ee10fa0dddc0ee202a80ed100a01ee621a"
	"21ee021abdeec11a11ee103a26f08eb9c0ee802ac0ed0f0a41eee21a61ee821afdeee11a11ee902a26f080b9987e1300",
)
for place, old, new in (
	(0x1078EA, "3df03bff", "17f089fd"),
	(0x107292, "3ef067fa", "18f0b5f8"),
	(0x1073D0, "3ef0c8f9", "18f016f8"),
):
	poke(LIB, place, old, new)

# Nothing to hit or read at the edge of the screen: the distances are thought for 960x640 and grow with the screen.
poke(LIB, 0xE5438, "00002041", "00004042")  # MainMenuFrame, the options button: 10 -> 48
for place in (0xE8D18, 0xE8924, 0xE8AD0, 0xDE868):  # the menu buttons and Back, and Back in the shop: 40 -> 47
	poke(LIB, place, "00002042", "00003c42")
for place in (0xE8D20, 0xE8928, 0xE8AD4):  # Back above the lower edge: 16 -> 20
	poke(LIB, place, "00008041", "0000a041")
# ControlsDpad::IsPointInside: the pad starts at half of its height, not a quarter: it took the lower pause button.
poke(LIB, 0x9FDBA, "9b10", "5b10")
# The logo of the title page: logo.s moves it in, and also lies in GetUpdateInfo.
poke(
	LIB,
	0x11F480,
	"1c031846",
	"012966f06f811fb582b06a4601ab26f0f7fb0b4c7c44009a63689a1a52101a3a22eae2722b214b439b129a42c8bf1a4602b002990a440292"
	"bde81f4026f052b9107e1300",
)
poke(LIB, 0xE896A, "5cf0fbfe", "36f089fd")  # MenuFrame::Draw: bl PaintFrame -> bl logo

# The score tables wrote number, rank and name as one centred line, so nothing stood below anything, and showed an empty box
# for each plane in the air. table.s draws the row in columns (assets.py has the places), fit.s makes a wide text narrower.
# Both lie in functions that return at once now: fit.s in GetUpdateInfo (to 0x11F5E8), table.s in GetNewsInfo (to 0x12010C).
poke(
	LIB,
	0x11F4D0,
	"d5f90546",
	"34b582b004466a4601ab23f087f80098029988420ddd00ee101a00ee900ab8eec00af8eee00a80ee200a84ed0f0a84ed100a02b034bd00bf"
	"1fb50446c269b2f9062002eb4201a1eba2020199fff7d8ff0fbc82b04ff0010ccdf800c022f09afd02b04ff07e50e063206410bd",
)
poke(
	LIB,
	0x11FF80,
	"9763a3f1",
	"2de9f04f2ded048b93b006460f469046f069b0f9060000ee100ad6ed0e0ab8eec00a20ee200abdeec00ab0ee409a1a4600f083f881460022"
	"00f07ff88346424600f07bf819ee101aa0eb010828463946002226f067f9a16f01eb000a03a83ba1d4f8902071f7fced02234a4600f059f8"
	"d4f8a040b03427780234202f3ad9adf80c7019ee100aabeb0902a2eba002304603a9fff75dfa00f04af83046a7f12001002226f03ff900ee"
	"100ad6ed0e0a96ed101ab8eec00a20ee200a20ee010abdeec00a10ee100a029900eb610019ee101a2b22514300ebe1105746aaeb000a09eb"
	"0b025210012300f01cf8ba464ff07e50f063306403a816a1224671f7b2ed68440021c17203a83146a8eb0b02e8f72cfe00235a4600f005f8"
	"13b0bdec048bbde8f08f00935346304603a921f0dbbf304603a901aa02ab22f099ba08b52846394626f0c4f8616f084408bd00bf25642e00"
	"25730000",
)
poke(LIB, 0xFC226, "0121d4f8", "00bf384642210222042323f0a6fe00f03fb8")  # free for all
poke(LIB, 0xFD0D8, "0121d4f8", "304640210122052322f04eff4ff0010800f03bb8")  # teams
poke(LIB, 0xFD2B8, "44f0d4fe", "22f026f9")  # teams, "frags/deaths": bl DrawText -> bl kills
for place, old in ((0xFC31C, "49f022fa"), (0xFD212, "48f0a7fa"), (0xFD274, "48f076fa")):  # the empty box -> nop.w
	poke(LIB, place, old, "aff30080")
for place, old in ((0xFCCB8, "cdf80080"), (0xFDF08, "cdf80090")):  # the heading of the names: at the left
	poke(LIB, place, old, "00210091")

# The two haze layers of the menu scene: how far apart their copies are, times three (assets.py has the reason).
poke(LIB, 0x107F08, "4e62c041", "ba499042")
poke(LIB, 0x107F10, "34119041", "ce195842")

drop_permissions(keep=("android.permission.INTERNET", "android.permission.ACCESS_NETWORK_STATE"))
drop_components(
	"com.revo.game.StartupActivity",
	"com.revo.game.DRMLicensing",
	"com.revo.game.BuyScreen",
	"com.revo.game.BNLicense",
	"com.openfeint.internal.ui.IntroFlow",
	"com.openfeint.api.ui.Dashboard",
	"com.openfeint.internal.ui.Settings",
	"com.openfeint.internal.ui.NativeBrowser",
	"com.revo.mnglist.MNGListActivity",
	"com.playhaven.src.publishersdk.content.PHContentView",
	"com.sec.android.ad.AdActivity",
	"com.chartboost.sdk.CBImpressionActivity",
)
edit(
	"AndroidManifest.xml",
	'<activity android:configChanges="keyboardHidden|orientation" android:label="@string/app_name"'
	' android:name="com.revo.game.GameActivity" android:screenOrientation="landscape"'
	' android:theme="@android:style/Theme.NoTitleBar.Fullscreen"/>',
	f'<activity android:configChanges="{CONFIG_CHANGES}" android:exported="true" android:label="@string/app_name"'
	' android:launchMode="singleTask" android:name="com.revo.game.GameActivity" android:screenOrientation="landscape"'
	' android:theme="@android:style/Theme.NoTitleBar.Fullscreen">\n<intent-filter>\n'
	'<action android:name="android.intent.action.MAIN"/>\n<category android:name="android.intent.category.LAUNCHER"/>\n'
	"</intent-filter>\n</activity>",
)
edit("AndroidManifest.xml", 'android:requiresSmallestWidthDp="480" ', "")
edit("AndroidManifest.xml", 'android:icon="@drawable/icon"', 'android:icon="@drawable/iconbig"')
edit("res/values/strings.xml", ">RiseOfGlory<", ">Sky Gamblers: Rise of Glory<")
add_to_application('<uses-library android:name="org.apache.http.legacy" android:required="false"/>')
fill_screen(refresh=120)  # flight, camera and effects all move by the time of a frame
save_kit()
target(35)
version_code(7)
