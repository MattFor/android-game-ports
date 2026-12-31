# Android Game Ports

[![CI](https://github.com/MattFor/android-game-ports/actions/workflows/ci.yml/badge.svg)](https://github.com/MattFor/android-game-ports/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![|](https://img.shields.io/badge/-6e7681?style=flat)
[![Discord](https://img.shields.io/badge/Discord-5865F2?logo=discord&logoColor=white)](https://discord.gg/T2yNra8A9x)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-FF5E5B?logo=kofi&logoColor=white)](https://ko-fi.com/mattfor)

Rebuild old Android games from the player's own copy, so that they run on phones that take only 64-bit apps.

![Four game views: a biplane in Sky Gamblers: Rise of Glory, a farm in Zombie Farm 2, and the title page and the shops of Pixel Mall](docs/images/showcase.png)

| Game                          | Original by                                                                | How it runs now         |
|-------------------------------|----------------------------------------------------------------------------|-------------------------|
| Carmageddon (2013)            | [Stainless Games](https://www.stainlessgames.com)                          | 32-bit code, translated |
| Fragger, world 1              | Harold Brenes and [Miniclip](https://www.miniclip.com)                     | 32-bit code, translated |
| Icy Tower 1.3 and Icy Tower 2 | Free Lunch Design                                                          | 32-bit code, translated |
| Pixel Mall                    | [Animoca](https://www.animocabrands.com) and Dream Cortex                  | Java code, patched      |
| Sky Gamblers: Rise of Glory   | Revo Solutions and [Namco Bandai](https://www.bandainamcoent.com)          | 32-bit code, translated |
| Tornado Gobobo                | [B3 United](https://www.b3united.com) and [23neko](https://www.23neko.com) | Java code, patched      |
| Zombie Farm 2                 | The Playforge                                                              | the Reforged remake     |

The translator is [arm32on64](https://github.com/kanggu12/arm32on64) by kanggu12. The remake is [Zombie Farm 2 Reforged](https://github.com/actualdoctornerd-ai/Zombie-Farm-2-Reforged) by DoctorNerd and contributors.

## Features

- A patcher app makes each game, except Zombie Farm 2, on the phone from the player's own copy.
- On a computer, one command for every game checks the copy, patches it and signs the APK.
- The games fill the screen and work offline.
- Advertising and statistics are gone.
- Hold the icon of a game for **Back up save** and **Restore save**.
- `game-saves` backs up, restores and resets the saves of all these games over `adb`.

## Requirements

- The player's own copy of the game. [docs/details.md](docs/details.md) names the exact edition for each one.
- For a patcher app: a 64-bit phone with Android 13 or newer

To build on a computer:

- Linux with `git`, `python3`, `zip` and JDK 17
- Android SDK: platforms 34 and 36, build-tools 36.0.0
- [Apktool](https://apktool.org) 3, Pillow, ImageMagick, Docker, Go, make, gcc and the .NET SDK, for some of the games

## Install

For all games but Zombie Farm 2, download the patcher app from the [newest release](https://github.com/MattFor/android-game-ports/releases/latest) and open it on the phone. It holds no file of the game: it asks for the original files, builds the game and hands it to Android's installer. Keep the app, because it has the signing key for updates. **Clear storage** also deletes the key.

To build on a computer:

```sh
git clone https://github.com/MattFor/android-game-ports
cd android-game-ports
./install
```

`./install` links `game-saves` into `~/.local/bin`. Keep the clone: the link points into it.

## Usage

```sh
export ANDROID_HOME=~/Android/Sdk APKTOOL=~/apktool.jar
./build                                                   # list the games
./build pixel-mall pixelmall-2.2.apk pixel-mall.apk
./build translator                                        # once, for the games in the translator
./build sky-gamblers-rise-of-glory rise-of-glory.apk
./build carmageddon-mobile carmageddon.apk                # with its OBB in the same folder
adb install -r pixel-mall.apk
game-saves backup
```

> [!IMPORTANT]
> A built APK holds the game, so keep it private. The art and sound of Zombie Farm 2 belong to The Playforge, and the licence of Reforged does not cover them. Its APK is for private use only.

[docs/details.md](docs/details.md) has the options, the changes to each game and the licences.

## Removal

```sh
./install --remove
```

The signing key stays in `~/.local/share/android-game-ports`.

## License

MIT, see [LICENSE](LICENSE). By [MattFor](https://github.com/MattFor).
