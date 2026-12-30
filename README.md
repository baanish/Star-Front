# Star Front

Star Front adds an orbital race to Nuclear Option's Cold Front mission. Both sides launch satellites from pads on Inverno Highlands: an Eyeball MkIII - Heimdall radar satellite that spots enemy aircraft and ships on the map, and late in the war a Gungnir strike satellite that can knock out an airbase. You can blow up the enemy rocket on its pad, shoot it down as it climbs, or intercept the satellite in orbit.

Version 0.1.8 is an early build and needs testing by real players.

[Install](docs/INSTALL.md) | [How to play](docs/HOW-TO-PLAY.md) | [Known issues and bug reports](docs/KNOWN-ISSUES.md) | [Credits](docs/CREDITS.md)

## How a launch works

The server handles launches automatically for every side with a launch pad, whether players or AI hold it. Boscali's pad sits between the lines of Lahar Airbase's two runways, linked to Lahar by a road in the map's own materials, and Primeva launches from Turowicz Spaceport. Both sites reuse the game's own orbital rocket and launch complex, pulled from your installed game when the mod runs. Each pad has a laser, an Anvil, and two infrared missile vehicles beside it, with the base's own air defences covering the rest. With Baanish Industries installed, each pad in the main mission also gets a Birdshot truck.

| | Recon | Strike |
| --- | --- | --- |
| Launches when | 25 minutes in, or once 40% or less of the side's ground radars are left | 50 minutes in or later, and only after the side has lost half of its ballistic launchers |
| Carries | Eyeball MkIII - Heimdall radar satellite | Gungnir strike satellite with eight conventional Gungnir Rods |
| Effect | Every 15 seconds, finds every enemy aircraft and ship inside a circle 75 km wide below it and gives them to its side as normal radar contacts | Five minutes after reaching orbit, hits the enemy airbase nearest the enemy's pad that still has a building standing |

A rocket stands on its pad for seven minutes, then climbs for five minutes across the map into orbit over the other side's base. You can stop it at any stage, though what reaches it changes as it climbs:

- **On the pad:** destroy it before liftoff.
- **Climbing:** a Scimitar can hit it right after liftoff. The new AAM-44 Bifrost, a lofting air-to-air missile, reaches a climbing rocket from up to 50 km away. Give it at least a minute and a half before orbit. You can also use the ASM-9A Mjolnir.
- **In orbit:** only the ASM-9A Mjolnir antisatellite missile can hurt a satellite.

The AI goes after rockets too. When a rocket rolls out, the other side tries to send a fighter with two Bifrosts to shoot it down as it climbs, and the launching side tries to send one of its own to [stop that fighter](docs/HOW-TO-PLAY.md#defend-your-launch) once it's spotted. In the main mission, the AI also sends a Revoker with a Mjolnir after each enemy satellite if it can afford one. Look out for a fighter defending it.

Each jet carries one Mjolnir. On the Ifrit it rides on the back in place of the inner pylons, and on the Revoker it hangs under the belly in place of the wing pylons. Three modded jets can carry it too: the [FS-41 Eclipse, F-22E Strike Raptor, and FS-3 Ternion](docs/HOW-TO-PLAY.md#modded-jets). So can the eight extra jets in the [KR-67 Ifrit Family](docs/HOW-TO-PLAY.md#modded-jets) mod.

Fire when the sight says OPTIMAL; any other time, the missile falls short. For a climbing rocket, that means being 5 to 60 km away with it roughly ahead of you, at any height. For a satellite, you have to climb to at least 60,000 ft (past where the Ifrit's and Revoker's engines go out) and point at it from within 120 km with your nose at least 20 degrees up.

You can't lock a satellite until your side has found it. Any radar picks one up at twice its usual range, and a Medusa also hears Heimdall's own radar from 150 km away. Every aircraft Heimdall finds gets a red ping on its radar warning receiver. Heimdall crosses the map in about four and a half to six minutes, leaves it for five, and comes back on another line. While it's away, a Mjolnir from the edge of the map can still reach it.

## Practice missions

Seven **Star Front Practice** missions follow **Star Front** in the mission list. The first is free flight with every aircraft in stock and nobody attacking. The other six each drop you two and a half minutes before the next step of a launch: the radar rocket reaching its pad, lifting off, and reaching orbit, then the strike rocket reaching its pad, lifting off, and its rods landing. Primeva always launches. Join Primeva to launch or Boscali to stop it; either way you start airborne in an armed jet, and the rest of the launch runs on the normal mission's times.

## Settings

The launch times and conditions live in `BepInEx/config/com.baanish.nuclearoption.starfront.cfg`. In multiplayer, the server's values count. `FastTimings` shortens the launch times for testing.

## Requirements

- Nuclear Option 0.35.4
- BepInEx 5, version 5.4.23 or later (not BepInEx 6)
- Blueprinter 2.2.2

Multiplayer requires the same version of Blueprinter on the server and every client.

## Build

Needs the .NET 10 SDK, PowerShell 7, and an installed copy of the game with BepInEx.

```
pwsh build/Build.ps1
```

The script finds the game through Steam; pass `-GameDir '<game folder>'` if it can't. The plugin lands in `artifacts/StarFront/`.

The Star Front mission is built from the game's own Cold Front mission when the plugin loads, so no game data is stored here.

### Art

The models are generated by the scripts in `art/blender`. Packing them needs Blender 5.3 and a Unity 6000.3.28f1 project that has already been through Blueprinter's Project Setup.

```
blender -b --factory-startup -P art/blender/export_models.py -- --out artifacts/models
pwsh build/Build-Art.ps1 -BlueprinterProject '<project>' -UnityExe '<Unity.exe>' -Models artifacts/models
```

The first export settles the foil and takes longer. The texture maps come to 108 MB so they aren't stored here; the export generates them again.

## License

[MIT](LICENSE)

This project is an unofficial community modification and is not affiliated with, sponsored by, or endorsed by Shockfront Studios Pty Ltd. Original Nuclear Option assets, vehicle designs, audio, and code are Copyright Shockfront Studios Pty Ltd 2026. All rights reserved. Nuclear Option, the Nuclear Option logo, Shockfront Studios, the Shockfront Studios logo, and all associated logos, illustrations, images, names, vehicles, aircraft, locations, weapons, characters, and the distinctive likeness thereof, are either ® or ™, and/or © Shockfront Studios Pty Ltd, variably registered around the world. Developed and published by Shockfront Studios Pty Ltd. All other trademarks, logos, and copyrights are property of their respective owners.
