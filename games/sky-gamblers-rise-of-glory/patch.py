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

# Help: the picture of the lost privacy page becomes a third menu button with text 1260 (assets.py): movw r1, #1260;
# mov r2, r4; mov r6, r0; nop; nop; bl SpriteButton(int, MenuContainer*). The code that placed the picture is jumped over.
poke(LIB, 0xE43A6, "07213e22", "40f2ec412246064600bf00bf0af02df8")
poke(LIB, 0xE43D6, "d4f8", "2be0")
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
for place, old in ((0xE1BD2, "052b"), (0xE1CC0, "052b"), (0xE1DBA, "0529")):
	poke(LIB, place, old, "04" + old[2:])
PAGE, LINES = 0x21A924, 0x2572C8  # the address of the privacy page, the list
lines = [EDITION, SUPPORT.removesuffix(" " + SUPPORT_PAGE), SUPPORT_PAGE]
poke(LIB, PAGE, b"http://privacy-policy.truste.com/".hex(), "\0".join(lines).encode().ljust(101, b"\0").hex())
places = [PAGE + sum(len(line) + 1 for line in lines[:i]) for i in range(3)] + [0x21A058, 0x21A260, 0x21A268, 0x21A284]
poke(LIB, LINES + 3 * 4, "60a22100", b"".join(place.to_bytes(4, "little") for place in places).hex())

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
version_code(4)
