# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 15:40 CET 22-12-2026

### Added

- Carmageddon (2013), the mobile version by Stainless Games: `./build carmageddon-mobile` makes it from your APK and its OBB. It runs at up to 120 frames per second, with larger touch controls. The paid packs are not in it.

## [1.0.1] - 08:18 CET 22-12-2026

### Fixed

- `game-saves` names each game that gives no answer, also when no game answers at all.

## [1.0.0] - 08:01 CET 22-12-2026

### Added

- `./build GAME INPUT` rebuilds a game from your own copy for 64-bit Android phones: Pixel Mall, Sky Gamblers: Rise of Glory and Zombie Farm 2.
- The games fill the screen, work offline and show `MattFor Edition` with its version.
- The stores of Pixel Mall and Sky Gamblers cost nothing, because the publishers closed them.
- Hold the icon of a game for **Back up save** and **Restore save**.
- `game-saves` backs up, restores and resets the saves of all these games over `adb`.
- POSIX `install` script.

[1.1.0]: https://github.com/MattFor/android-game-ports/releases/tag/v1.1.0
[1.0.1]: https://github.com/MattFor/android-game-ports/releases/tag/v1.0.1
[1.0.0]: https://github.com/MattFor/android-game-ports/releases/tag/v1.0.0
