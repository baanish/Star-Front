# Known issues and bug reports

Star Front 0.1.8 is an early version. Most testing so far was automated and few people have played it, so expect bugs and rough balance.

## Things you may run into

- **Satellites or missiles show up as plain blocks.** The mission started before Blueprinter finished unpacking the models. Wait two minutes at the main menu and start the mission again.
- **A new version still plays by the old rules.** The game is reading your old settings file. [Update](INSTALL.md#update) shows which file to delete.
- **You can't find a friend's lobby, or the game says "Incorrect version".** Your version of the game, Blueprinter, or Star Front doesn't match the host's.
- **The Mjolnir falls short.** You fired without OPTIMAL on the sight. See [when to fire](HOW-TO-PLAY.md#asm-9a-mjolnir).
- **You can't target the rocket on its pad.** Intended: someone on your side has to fly within 3 km of it first.
- **You can't target a satellite.** Intended: your side has to [find it](HOW-TO-PLAY.md#find-a-satellite) first.

## What hasn't been tested

- Multiplayer with more than two players, or on a dedicated server (a two-player game over Steam on two PCs worked).
- Finding a satellite from more than about 120 km away. The longer ranges in the guide come from the game's numbers.
- Three things in the guide that come straight from the code: a Medusa hearing Heimdall from 150 km, a Medusa not hearing Gungnir, and the size of the circle Gungnir flies.
- A strike unlocking by itself in a full match (losing half the launchers does unlock it in a small test mission).
- Frame rate on slower PCs in a long match.
- AI fighters against a strike rocket, or against a side's second and later rockets.
- Taking off from a runway in the FS-3 Ternion with a Mjolnir. The guide's 12 degrees comes from measurements.
- Star Front alongside other mods, apart from the FS-41 Eclipse 1.2.5, F-22E Strike Raptor 1.0.6, FS-3 Ternion 1.1.1, KR-67 Ifrit Family 0.1.17, and Baanish Industries 0.1.0.
- Linux and Steam Deck.
- Blueprinter versions other than 2.2.2, and game versions other than 0.35.4.

## Report a bug

Copy `BepInEx/LogOutput.log` from the game folder before restarting the game, since it gets overwritten on the next launch. If the game crashed or froze, also copy `%USERPROFILE%\AppData\LocalLow\Shockfront\NuclearOption\Player.log`.

Check the log before posting it, as it can contain your Windows user name and folder paths.

Then open an [issue](../../../issues) with:

- The versions of Nuclear Option, Star Front, BepInEx, Blueprinter, and any other mods you have installed.
- Whether you were in single player, hosting, or joining someone else's game (include the host's log if you can get it).
- The mission, your side, your aircraft, and roughly how many minutes into the match it happened.
- What happened and what you expected instead.
- The log file.

Balance feedback is welcome in the same place: rockets that feel too easy or too hard to stop, or satellites that do too much or too little.
