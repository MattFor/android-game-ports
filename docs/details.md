# Details

## What each game needs

`./build GAME INPUT` stops when `INPUT` is a different file or lacks the right commit.

| Game                         | `INPUT`                                                                                                                                | Also needs                            | Android |
|------------------------------|----------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------|---------|
| `carmageddon-mobile`         | APK of version 1.8.507, `com.stainlessgames.carmageddon`, and its OBB `main.507.com.stainlessgames.carmageddon.obb` in the same folder | Apktool, NDK, Pillow, translator      | 8       |
| `fragger`                    | APK of version 1.1.3, `com.miniclip.fraggerfree`. It holds world 1 only                                                                | Apktool, NDK, translator              | 8       |
| `icy-tower-2`                | APK of version 1.4.18, `com.freelunchdesign.android.icytower2`                                                                         | Apktool, .NET SDK, Pillow, translator | 8       |
| `icy-tower-retro`            | APK of version 1.3.65, `com.freelunchdesign.icytowerclassic`                                                                           | Apktool, .NET SDK, Pillow, translator | 8       |
| `pixel-mall`                 | APK of version 2.2, `com.animoca.pixelmall`                                                                                            | Apktool, Pillow                       | 8       |
| `sky-gamblers-rise-of-glory` | APK of version 1.0.0, GameStick edition, `com.namcobandaigames.gamestick.riseofglory`                                                  | Apktool, Pillow, translator           | 8       |
| `tornado-gobobo`             | APK of version 1.1, `com.b3u.gobobonuki`                                                                                               | Apktool, Pillow                       | 8       |
| `zombie-farm-2`              | a clone of [Zombie Farm 2 Reforged](https://github.com/actualdoctornerd-ai/Zombie-Farm-2-Reforged)                                     | Node.js 20, ImageMagick               | 13      |

The SHA-256 of each file is in `games/GAME/game.sh`.

`./build translator` makes the translator once, in `work/translator`. It needs Docker, Go, make and gcc. It downloads the Android NDK r25c and its own sources, some hundred megabytes in all. `translator/guest-libs.sh` builds the seven 32-bit system files of Android 6.0 from the source of the Android Open Source Project, at pinned commits and with checksums.

## Patcher apps

A release has `GAME-patcher.apk` for each game of the table but Zombie Farm 2, which needs a computer. The app needs Android 13 and works without a network.

1. Copy the original APK to the phone and choose it in the app. For Carmageddon, choose its OBB file too. The app checks the SHA-256 of each file.
2. Tap **Build and install**. The app needs free storage of about three times the size of the original files, and 100 MB more.
3. Answer the questions of Android, see below.

Android asks in this order:

1. **Install unknown apps**: the permission for the patcher app to install other apps. Android asks for it once.
2. **Install this app?**: the question for the finished game. It comes with each installation.
3. **App scan recommended**: a page of Google Play Protect. At first it shows only **Scan app** and **Don't install app**. **More details** opens the choice to install without a scan.

A scan sends the finished game to Google. Each phone signs with its own key, so each new build is unknown to Play Protect, and the page can come again with an update. To scan or to install without a scan is the player's choice.

On Samsung phones, Auto Blocker (**Settings > Security and privacy**) prevents these installations while it is on.

The app has a recipe in place of the game: a list of what to copy from the original, the differences of the changed files, and the parts that come from this repository. The result has the same files as `./build` makes. Only the packing of pictures can differ.

The app makes its signing key on the phone, and the key never leaves it. This has two effects:

- Keep the app. Without its key, a later version of the game does not install over the present one. **Clear storage** in Android's settings also deletes the key.
- A copy from `./build` or from the publisher has a different signature, so Android refuses the new one. The app says so before it builds, and shows how to back up the save first. Android deletes the save together with the game.

From 2027, Android plans to ask for more steps before it installs apps of developers that are not registered with Google. `adb install` stays free of them.

## Options

| Variable           | Default                | Use                                               |
|--------------------|------------------------|---------------------------------------------------|
| `ANDROID_HOME`     | none                   | the Android SDK                                   |
| `ANDROID_NDK_HOME` | none                   | an Android NDK, for Carmageddon                   |
| `APKTOOL`          | none                   | the Apktool jar                                   |
| `DOTNET_ROOT`      | none                   | the .NET SDK 10, for the two Icy Tower games      |
| `DNLIB`            | none                   | `dnlib.dll` 4.5.0 from NuGet, for the same games  |
| `WORK`             | `work/` in this folder | the build folder; the translator takes about 3 GB |
| `KEYSTORE`         | made on first use      | the signing key; `none` leaves the APK unsigned   |
| `KEY_ALIAS`        | `port`                 | the name of the key in the keystore               |
| `KEY_PASS_FILE`    | none                   | a file with the password of the keystore          |
| `EDITION_VERSION`  | newest release         | the version after `MattFor Edition` in the game   |

The key is in `~/.local/share/android-game-ports/key.jks`. Keep it: Android installs an update only when it has the same signature. Without the key, an update needs the removal of the app, and that deletes its progress. An original copy has the signature of its publisher, so remove it before the first installation.

The builds run code of other projects. To run one in a sandbox, make this folder and `INPUT` visible there and set `KEYSTORE=none`. Then sign the APK outside with `apksigner`. In a throwaway sandbox without Docker, `NO_DOCKER=1 ./build translator` runs the same steps in place. It makes links in `/`, so do not use it on a system in daily use.

## What the recipes change

All games:

- The picture goes to the edges of a tall screen, also beside the camera.
- Advertising, statistics and push services are gone.
- An info page or a menu of the game shows `MattFor Edition` and its version.
- The save backup is on the icon. A backup is one ZIP file.

**Carmageddon (2013).** The app is `port.carmageddon.mobile`, beside an original copy. The data file is in the package, so there is no download at the first start. The game draws up to 120 frames per second; its physics keeps its own clock. The buttons and texts are larger, and nothing stands at the edge of the screen. After a race, no page asks for an invitation or a rating. The two paid packs, all cars and all races, are not in this build: Google Play still sells them, and only the original package can buy them. The player steals cars and opens races during play.

**Fragger.** The package holds world 1 only; the other worlds came from a server that is gone. The game draws up to 120 frames per second, and its physics keeps its own clock. The title, the levels and the pages fill a wide screen, and the buttons stand away from the edges. **Scores** shows the sum of the best scores. The app has no permission.

**Icy Tower 1.3 and Icy Tower 2.** The apps are `port.icytowerretro`, with the name Icy Tower Retro, and `port.icytower2`, beside original copies. The buttons for the closed servers, for friends and for other apps are gone. The pages fit a tall screen. Icy Tower 1.3 draws up to 120 frames per second while its rules keep their 50 steps per second, and the player can change the name in the profile. In Icy Tower 2, **Back** closes one page at a time.

**Pixel Mall.** The game is pure Java, so it needs no translator. The store gives an item at once. When the player leaves the app, the game saves the running day. The sound effects also play the first time.

**Sky Gamblers: Rise of Glory.** This edition is the full version. The store gives an item at once. The buttons for the closed server are gone, and play over Wi-Fi stays. The menu scene and the market fill a wide screen. The logo and the menu buttons stand away from the edges. The texts stand in the middle of their panels, and the media volume alone sets the sound.

**Tornado Gobobo.** The app is `port.tornadogobobo`, beside an original copy. The game is pure Java, so it needs no translator. The scenery goes to both edges of a wide screen, and drawn earth is in the place of the advertising bar. The game runs at 60 frames per second on each display. The buttons for posts and reviews are gone. The wallpaper for a full collection goes to `Pictures/Gobobo` without a permission.

**Zombie Farm 2.** The original is an iOS game. The app shows the Reforged remake with no network permission. It keeps a second copy of the farm outside the browser storage.

## Save backup

On the phone, hold the icon of the game and tap **Back up save** or **Restore save**. Over a cable or wireless debugging, `game-saves` does the same for all games:

```sh
game-saves                       # the games on the phone and their newest backup
game-saves backup                # back up every game
game-saves restore pixel-mall    # put back the newest backup
game-saves reset pixel-mall      # back up, then start as new
```

A restore first copies the present save to the folder `replaced` beside the backups. `game-saves` writes to `~/games/save-backups`. The variable `GAME_SAVES` or the first line of `~/.config/game-saves` sets a different folder.

`save-kit/` is the part inside the games. To add it to an app, compile `save-kit/java` into it and put `save-kit/manifest.xml` inside `<application>`, with the package name in place of `PACKAGE`. `save-kit/build.sh OUT_DIR` makes a finished `save-kit.dex` and a small test app.

## Add a game

Make a folder `games/NAME` with a `game.sh`:

- `INPUT` says in words what the user must have. `INPUT_SHA256` is the hash of that APK, or `INPUT_COMMIT` the commit of a source clone.
- `DATA` is the name of a second file beside the APK, and `DATA_SHA256` its hash. The recipe reads it as `WORK/data.obb`.
- With a script `steps.sh WORK`, the game has its own build. It reads `WORK/input.apk` or `WORK/input/` and writes `WORK/unsigned.apk`.
- For a Unity game with C# libraries, `steps.sh` calls `unity/pack.sh` and `own.sh` calls `unity/own.sh`. `patch.py` can also use the functions of `unity/unity.py`. The C# code in `cs/` names the methods of the game that it replaces, and `unity/cs/Patch.cs` puts it into the libraries.
- Without a `steps.sh`, `translator/pack.sh` builds a 32-bit game. It runs `patch.py`, and `assets.py` when it is there, with the functions of `translator/port.py`. Then it adds the Java code in `java/` and the C code in `jni/`.

For a patcher app:

- Change pictures only with `draw()` of `translator/port.py`. The app repeats those steps on the phone. A new picture inside another file of the game must be our own work, because the app holds the new bytes of that file.
- A game with its own `steps.sh` also needs `own.sh OUT`, which builds the files that come from source.
- `EDITION_VERSION=X.Y.Z patcher/recipe NAME INPUT` builds the game and writes `games/NAME/recipe`. It then builds the game again from the recipe and compares every file. It stops at a file that is neither old, nor ours, nor close to an old one.
- Make the recipe again after each change of the game, `translator/` or `save-kit/`, and for each release. `patcher/build.sh` refuses an old one.
- `patcher/build.sh NAME OUT.apk` builds the app without the game. `patcher/check.py` then stops when a file of the game is inside.
- Add the game to `.github/workflows/release.yml`. Another repository can call `.github/workflows/patcher.yml` with a folder that has `game.sh`, `own.sh`, `build.sh` and `recipe/`.

## Licences

| Part                                                                                   | Licence                                                   |
|----------------------------------------------------------------------------------------|-----------------------------------------------------------|
| everything not named below                                                             | MIT, [LICENSE](../LICENSE)                                |
| `games/*/Port.dll`: the C# code of `cs/` and `unity/cs/`, compiled by `patcher/recipe` | MIT, [LICENSE](../LICENSE)                                |
| `translator/patches/`: lines of arm32on64                                              | MIT, [its notice](../translator/patches/LICENSE)          |
| `games/zombie-farm-2/patches/`: lines of Reforged code                                 | MIT, [its notice](../games/zombie-farm-2/patches/LICENSE) |

A patcher app also has apksig by Google, under the Apache License 2.0. Its notice is in `assets/licenses/` of the app.

An APK with the translator also has seven system files of Android 6.0: `linker`, `libc.so`, `libm.so`, `libdl.so`, `libstdc++.so`, `liblog.so` and `libc++.so`.

- Origin: the source of the [Android Open Source Project](https://android.googlesource.com), tag `android-6.0.0_r1`. `translator/guest-libs.sh` names the commits and builds the files. The translator then changes `linker` and `libc.so`.
- Licences: Apache License 2.0, BSD, MIT, ISC and NCSA. Small parts of libgcc are under the GPL-3.0 with the GCC Runtime Library Exception.
- Notices: in `assets/arm32on64/` of the game, and in `assets/parts/translator/notices/` of the patcher app.

The repository holds no files of a game. Each game, its name, art and sound belong to its owners. The licence of Zombie Farm 2 Reforged covers its code and documents only, not the art and sound of The Playforge.
