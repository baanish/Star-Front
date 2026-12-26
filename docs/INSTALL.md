# Install Star Front

Expect about ten minutes if you haven't modded the game before. You need Nuclear Option on Steam for Windows and about 600 MB of free disk space.

| You need | Version |
| --- | --- |
| Nuclear Option | 0.35.4 |
| BepInEx | 5.4.23 or later, but not 6 |
| Blueprinter | 2.2.2 |

BepInEx loads mods, and Blueprinter loads the models Star Front adds. Neither comes with Star Front.

## 1. Open the game folder

In Steam, right-click Nuclear Option and choose **Manage**, then **Browse local files**. The folder that opens holds `NuclearOption.exe`.

## 2. Install BepInEx

1. Download `BepInEx_win_x64_5.4.23.6.zip` from the [BepInEx 5.4.23.6 release](https://github.com/BepInEx/BepInEx/releases/tag/v5.4.23.6).
2. Extract everything in the zip straight into the game folder so `BepInEx` and `winhttp.dll` sit beside `NuclearOption.exe`.
3. Start the game, wait for the main menu, then quit.

Check for `BepInEx/LogOutput.log` in the game folder. If it isn't there, the zip was extracted into the wrong folder.

## 3. Install Blueprinter

1. Download `Blueprinter_2.2.2.dll` from the [Blueprinter 2.2.2 release](https://github.com/nikkorap/NOBlueprinter-Releases/releases/tag/2.2.2).
2. Drop it into `BepInEx/plugins` (create the `plugins` folder if it doesn't exist yet).

Keep only one version of Blueprinter in that folder.

## 4. Install Star Front

1. Download `StarFront-0.1.5.zip` from the [releases page](../../../releases).
2. Open the zip and copy the `StarFront` folder into `BepInEx/plugins`.

Check that these files are in the game folder:

```
BepInEx/plugins/Blueprinter_2.2.2.dll
BepInEx/plugins/StarFront/StarFront.dll
BepInEx/plugins/StarFront/starfront-art_0.1.0.nobp
BepInEx/plugins/StarFront/LICENSE.txt
```

## 5. Check that it loaded

1. Start the game and wait two minutes at the main menu. On the first launch, Blueprinter unpacks the models in the background.
2. Open the mission list. Look for **Star Front** in the Missions group, followed by seven missions named **Star Front Practice**.

If they're missing, open `BepInEx/LogOutput.log` in a text editor and search for `Star Front loaded`. If that line isn't there, compare your files against the list above. If the line is there and the missions still don't show up, please [report it](KNOWN-ISSUES.md#report-a-bug).

## 6. Play

A good first test is **Star Front Practice 6 - Strike rocket lifts off** on Boscali. You start airborne in a Revoker with two AAM-44 Bifrost missiles, and Primeva's rocket lifts off two and a half minutes later. Get within 50 km of it and shoot it down while it climbs. [How to play](HOW-TO-PLAY.md) covers the rest.

For a full match, pick **Star Front**. The first rockets normally appear 25 minutes in.

## Play with other people

Everyone needs the same version of Star Front: 0.1.5 doesn't work with 0.1.4.

Everyone needs the same version of Blueprinter too, because it changes the version number the game checks when you join a lobby. With a different version, the lobby may not show up or the game will say "Incorrect version".

The host's settings file controls the match; other players' files are ignored. You can join a match already underway, even while a rocket is climbing.

## Update

1. Delete `BepInEx/plugins/StarFront`.
2. Write down any settings you changed yourself, then delete `BepInEx/config/com.baanish.nuclearoption.starfront.cfg`. That file saves the old defaults even for settings you never touched, so keeping it makes the new version run on the old rules.
3. Copy the `StarFront` folder from the new zip into `BepInEx/plugins`.

The game writes a fresh settings file the next time it starts.

## Remove

1. Delete `BepInEx/plugins/StarFront`.
2. Delete `BepInEx/config/com.baanish.nuclearoption.starfront.cfg`.

To get back the disk space Blueprinter used for unpacked models, delete `BepInEx/Blueprinter_Cache`. Blueprinter recreates it for any other mods that need it.

To remove all mods completely, delete the `BepInEx` folder along with `winhttp.dll`, `doorstop_config.ini`, `.doorstop_version`, and `changelog.txt` from the game folder.
