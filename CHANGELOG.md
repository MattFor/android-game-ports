# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.3.0] - 08:16 CET 27-12-2026

### Added

- Icy Tower 2 and Icy Tower 1.3, each with a patcher app. They run in the translator, fill a tall screen and draw up to 120 frames per second.
- Fragger, by Harold Brenes and Miniclip: `./build fragger` and a patcher app make it from the APK of version 1.1.3. It fills the screen, runs at up to 120 frames per second and asks for no permission. That package holds world 1 only.
- Tornado Gobobo: `./build tornado-gobobo` and a patcher app make it from the APK of version 1.1. It fills a wide screen, keeps an even 60 frames per second, works offline and shows no advertising.

## [1.2.0] - 03:38 CET 27-12-2026

### Added

- Patcher apps for Carmageddon (2013), Pixel Mall and Sky Gamblers: Rise of Glory. Each one makes the game on the phone from the player's own files, signs it with a key that stays on the phone, and starts Android's installer. The apps hold no file of a game.
- When a copy with a different signature is on the phone, a patcher app warns first and shows how to back up the save.

### Changed

- Carmageddon, Pixel Mall and Sky Gamblers have a button with a cup for the Ko-fi page. In Sky Gamblers it is on the help page and on the options page.
- Carmageddon no longer asks for an invitation or a rating after a race.
- The Pixel Mall build uses Pillow in place of ImageMagick. The Carmageddon build needs Pillow too.
- `./build translator` builds the 32-bit system files of Android 6.0 from the source of the Android Open Source Project. It no longer copies them from Google's emulator image. It also needs make and gcc.

### Fixed

- Sky Gamblers: the texts of the menus, the shop and the credits stand in their places on a large screen, and their lines do not touch.
- Sky Gamblers: the score tables have straight columns, without an empty box for each plane in the air.
- `game-saves restore` takes only a backup of the same app, also when a test copy has the same save name.
- Sky Gamblers has sound when the phone is in silent, vibrate or do not disturb mode. The media volume sets how loud it is.

## [1.1.0] - 15:40 CET 22-12-2026

### Added

- Carmageddon (2013), the mobile version by Stainless Games: `./build carmageddon-mobile` makes it from the original APK and its OBB. It runs at up to 120 frames per second, with larger touch controls. The paid packs are not in it.

## [1.0.1] - 08:18 CET 22-12-2026

### Fixed

- `game-saves` names each game that gives no answer, also when no game answers at all.

## [1.0.0] - 08:01 CET 22-12-2026

### Added

- `./build GAME INPUT` rebuilds a game from the player's own copy for 64-bit Android phones: Pixel Mall, Sky Gamblers: Rise of Glory and Zombie Farm 2.
- The games fill the screen, work offline and show `MattFor Edition` with its version.
- The stores of Pixel Mall and Sky Gamblers cost nothing, because the publishers closed them.
- Hold the icon of a game for **Back up save** and **Restore save**.
- `game-saves` backs up, restores and resets the saves of all these games over `adb`.
- POSIX `install` script.

[1.3.0]: https://github.com/MattFor/android-game-ports/releases/tag/v1.3.0
[1.2.0]: https://github.com/MattFor/android-game-ports/releases/tag/v1.2.0
[1.1.0]: https://github.com/MattFor/android-game-ports/releases/tag/v1.1.0
[1.0.1]: https://github.com/MattFor/android-game-ports/releases/tag/v1.0.1
[1.0.0]: https://github.com/MattFor/android-game-ports/releases/tag/v1.0.0
