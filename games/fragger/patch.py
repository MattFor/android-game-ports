import re
import shutil
import sys

# The old Java is advertising, statistics, payment and social networks around a small bridge. java/ has the bridge written again.
for folder in ("smali", "unknown"):
	shutil.rmtree(ROOT / folder)
# files of an offer wall, and a damaged Mac program
for file in ("config.ini", "errorMessage.html", "jquery-1.7.1.min.js", "unpack/Fragger"):
	(ROOT / "assets" / file).unlink()

LIB = "lib/armeabi/libfragger.so"
# One address inside the library's code has to be corrected when it loads, and Android refuses such libraries since version 6.
# Only the function for unloading reads it, and a game's library is never unloaded: leave the address alone and take the mark away.
poke(LIB, 0xC77F8, "1c541e0017000000", "1c541e0000000000")
poke(LIB, 0x5797E8, "16000000", "faffff6f")

text = MANIFEST.read_text(encoding="utf-8")
text, n = re.subn(r"(<application\b[^>]*>).*(</application>)", r"\1\n\2", text, flags=re.DOTALL)
text, m = re.subn(r"\s*<permission\b[^>]*/>", "", text)
if (n, m) != (1, 1):
	sys.exit("manifest: not as expected")
MANIFEST.write_text(text, encoding="utf-8")
drop_permissions()
add_to_application(
	'<activity android:name="port.Game" android:exported="true" android:screenOrientation="sensorLandscape"'
	f' android:launchMode="singleTask" android:configChanges="{CONFIG_CHANGES}"'
	' android:theme="@android:style/Theme.NoTitleBar.Fullscreen">\n<intent-filter>\n'
	'<action android:name="android.intent.action.MAIN"/>\n<category android:name="android.intent.category.LAUNCHER"/>\n'
	"</intent-filter>\n</activity>\n"
	f'<meta-data android:name="port.edition" android:value="{EDITION}"/>\n'
	f'<meta-data android:name="port.support.text" android:value="{BUTTON_TEXT}"/>'
)
support_link()
fill_screen(refresh=120)
save_kit("data/unpack")
target(35)
shutil.copy(CUP, ROOT / "assets/port-cup.png")
version_code(18)
