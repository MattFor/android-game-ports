import re
import shutil
import sys

SMALI = "smali/com/stainlessgames/carmageddon/"
LOADER = SMALI + "ParsonsLoader.smali"
NOTHING = "    .locals 0\n\n    return-void"

# Advertising, statistics, social networks and other stores: the kits go, and what called them does nothing.
for folder in (
	"com/facebook",
	"com/chartboost",
	"com/flurry",
	"com/amazon",
	"com/samsungapps",
	"com/google/ads",
	"com/google/android/gms",
	"android/support",
	"org/apache",
):
	shutil.rmtree(ROOT / "smali" / folder)
shutil.rmtree(ROOT / "unknown")
edit(
	LOADER,
	"    new-instance v0, Lcom/stainlessgames/carmageddon/ParsonsLoader$13;\n\n    invoke-direct {v0, p0},"
	" Lcom/stainlessgames/carmageddon/ParsonsLoader$13;-><init>(Lcom/stainlessgames/carmageddon/ParsonsLoader;)V\n",
	"    const/4 v0, 0x0\n",
)
body(LOADER, "initAdsSDK()Z", "    .locals 1\n\n    const/4 v0, 0x0\n\n    return v0")
edit(LOADER, "    invoke-static {v3}, Lcom/flurry/android/FlurryAgent;->setUseHttps(Z)V\n", "")
edit(LOADER, "    invoke-static {v6, v7}, Lcom/flurry/android/FlurryAgent;->setContinueSessionMillis(J)V\n", "")
body(LOADER, "initFacebook()V", NOTHING)
for name in (
	"native_facebookLikePage",
	"native_facebookInviteFriends",
	"native_facebookLogIn",
	"native_facebookLogOut",
):
	body(LOADER, name + "()V", NOTHING)
body(LOADER, "native_isFacebookLoggedIn()Z", "    .locals 1\n\n    const/4 v0, 0x0\n\n    return v0")
edit(
	LOADER,
	"""    iget-object v0, p0, Lcom/stainlessgames/carmageddon/ParsonsLoader;->mFacebookConnector:Lcom/stainlessgames/carmageddon/facebook/FacebookConnector;

    invoke-virtual {v0}, Lcom/stainlessgames/carmageddon/facebook/FacebookConnector;->getFacebook()Lcom/facebook/android/Facebook;

    move-result-object v0

    invoke-virtual {v0, p1, p2, p3}, Lcom/facebook/android/Facebook;->authorizeCallback(IILandroid/content/Intent;)V
""",
	"",
)
for file in (LOADER, SMALI + "MoviePlayer.smali"):
	edit(
		file,
		"    invoke-static {v0, v1}, Lcom/facebook/Settings;->publishInstallAsync(Landroid/content/Context;Ljava/lang/String;)V\n",
		"",
	)
SOUND = (
	"    iget-object v0, p0, Lcom/stainlessgames/carmageddon/ParsonsLoader;->mFMODAudioDevice:Lorg/fmod/FMODAudioDevice;\n\n"
	"    invoke-virtual {v0}, Lorg/fmod/FMODAudioDevice;->%s()V\n\n"
)
body(
	LOADER,
	"onStart()V",
	"    .locals 1\n\n    invoke-super {p0}, Landroid/app/NativeActivity;->onStart()V\n\n"
	+ SOUND % "start"
	+ "    return-void",
)
body(
	LOADER,
	"onStop()V",
	"    .locals 1\n\n"
	+ SOUND % "stop"
	+ "    invoke-super {p0}, Landroid/app/NativeActivity;->onStop()V\n\n    return-void",
)

# The data file is in the package. The game knows such packages ("fat APK") and starts at once; this build only never asked.
# The store, the downloader and its licence check stay as they are.
edit(
	LOADER,
	"""    const-string v5, "ParsonsLoader.isFatApk"

    invoke-static {v2, v5}, Landroid/util/Log;->d(Ljava/lang/String;Ljava/lang/String;)I
""",
	"""    const-string v5, "ParsonsLoader.isFatApk"

    invoke-static {v2, v5}, Landroid/util/Log;->d(Ljava/lang/String;Ljava/lang/String;)I

    invoke-virtual {p0}, Lcom/stainlessgames/carmageddon/ParsonsLoader;->getResources()Landroid/content/res/Resources;

    move-result-object v2

    invoke-static {v2}, Lcom/stainlessgames/carmageddon/VersionSpecific;->isFatApk(Landroid/content/res/Resources;)Z

    move-result v2

    iput-boolean v2, p0, Lcom/stainlessgames/carmageddon/ParsonsLoader;->mIsFatConfiguration:Z
""",
)

edit(
	SMALI + "inappbilling/googleplay/InappBillingWrapperGoogle$1.smali",
	"invoke-virtual {v2, v3, v0}, Landroid/app/Activity;->registerReceiver(",
	"invoke-static {v2, v3, v0}, Lport/Receivers;->register(Landroid/app/Activity;",
)

# Our library after the game's.
edit(
	LOADER,
	"""    const-string v0, "Parsons"

    invoke-static {v0}, Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V
""",
	"""    const-string v0, "Parsons"

    invoke-static {v0}, Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V

    const-string v0, "port"

    invoke-static {v0}, Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V
""",
)

# The classes keep their names, the package has a new one.
edit(
	LOADER,
	"""    const-string v10, ".MoviePlayer"
""",
	"""    const-string v10, "com.stainlessgames.carmageddon.MoviePlayer"

    new-instance v9, Ljava/lang/StringBuilder;

    invoke-direct {v9}, Ljava/lang/StringBuilder;-><init>()V
""",
)
# Gone from Java since Android 15.
edit(LOADER, "    invoke-static {v0}, Ljava/lang/System;->runFinalizersOnExit(Z)V\n", "")
# The bars of the system are the shared start class's business.
body(LOADER, "setLowProfileUI(Z)V", NOTHING)

drop_permissions()
drop_components(
	"com.facebook.LoginActivity",
	"com.chartboost.sdk.CBImpressionActivity",
	"com.amazon.inapp.purchasing.ResponseReceiver",
)
text = MANIFEST.read_text(encoding="utf-8")
text, n = re.subn(r'\bpackage="com\.stainlessgames\.carmageddon"', 'package="port.carmageddon.mobile"', text)
text, m = re.subn(r'\s*<meta-data android:name="com\.google\.android\.gms\.version"[^>]*/>', "", text)
text, k = re.subn(r'android:configChanges="[^"]*"', f'android:configChanges="{CONFIG_CHANGES}"', text)
text, s = re.subn(r'android:screenOrientation="landscape"', 'android:screenOrientation="sensorLandscape"', text)
if (n, m, k, s) != (1, 1, 2, 2):
	sys.exit(f"manifest: not as expected: {n} {m} {k} {s}")
MANIFEST.write_text(text, encoding="utf-8")
edit(
	"AndroidManifest.xml",
	'android:name="com.stainlessgames.carmageddon.ParsonsLoader"',
	'android:name="com.stainlessgames.carmageddon.ParsonsLoader" android:exported="true" android:launchMode="singleTask"',
)
edit(
	"AndroidManifest.xml",
	'android:name="com.stainlessgames.carmageddon.inappbilling.googleplay.BillingReceiver"',
	'android:name="com.stainlessgames.carmageddon.inappbilling.googleplay.BillingReceiver" android:exported="false"',
)
edit("AndroidManifest.xml", 'android:debuggable="false" ', "")
edit("res/values/strings.xml", ">Carmageddon<", ">Carmageddon Mobile<")
fill_screen(refresh=120)
save_kit()
target(35)
# After a race, "invite friends" and "rate the game" opened in turn. The summary goes on to its next step without them.
PARSONS = "lib/armeabi-v7a/libParsons.so"
poke(PARSONS, 0x542CD8, "489dffeb", "0000a0e1")  # HUD_UpdateGameSummary: bl ShowFacebookQuestionDialog
poke(PARSONS, 0x542CEC, "b4fcfeeb", "0000a0e1")  # HUD_UpdateGameSummary: bl PDShowRateUsDialog
version_code(10)
