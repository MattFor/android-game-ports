import shutil

engine_only()
one_activity("com.unity3d.player.UnityPlayerActivity", "sensorLandscape")
edit("AndroidManifest.xml", ' android:installLocation="preferExternal"', "")
package("port.icytowerretro")
edit("res/values/strings.xml", '"app_name">Icy Tower<', '"app_name">Icy Tower Retro<')  # Icy Tower 2 stands beside it
version_code(1)
fill_screen(refresh=120)
target(35)
save_kit()
support_link()
shutil.rmtree(ROOT / "lib/x86")  # the translator runs the ARM engine
