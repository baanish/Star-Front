# How to play Star Front

Star Front adds an orbital race to Cold Front. Both sides launch satellites and try to stop the other side's rockets. Satellites help your side win, though the victory conditions are still the same as in Cold Front.

You don't need to trigger launches yourself. The server sends up each side's rockets automatically when they're due, whether players or AI control that side.

## The two rockets

Boscali launches from a pad beside Lahar Airbase, and Primeva launches from Turowicz Spaceport.

| | Radar rocket | Strike rocket |
| --- | --- | --- |
| Carries | Eyeball MkIII - Heimdall, a radar satellite | Gungnir, a strike satellite with eight rods |
| First appears | 25 minutes into the match, or earlier if the side has 40% or less of its ground radars left | 50 minutes in or later, and only after the side has lost half of its ballistic launchers |
| In orbit | Shows its side where enemy aircraft and ships are | Hits an enemy airbase five minutes after reaching orbit |

Once a rocket reaches its pad, that side has to wait 30 minutes before its next rocket can appear, even if the first one is destroyed. For example, if a radar rocket appears at minute 25, the strike rocket can't appear before minute 55.

Each side can only have one Heimdall at a time; if it loses its Heimdall, it can launch another. While a side can launch a strike, its next rocket carries Gungnir.

Everyone gets a message when a rocket reaches its pad, lifts off, reaches orbit, or is destroyed, and a countdown at the top of the screen tracks the time to liftoff, orbit, and impact.

## Stop a launch

| Stage | How long | What stops it |
| --- | --- | --- |
| On the pad | 7 minutes | Any weapon that can destroy it. Someone on your side has to fly within 3 km of the rocket before you can target it. |
| Climbing | 5 minutes | A Scimitar in the first 30 seconds, the new AAM-44 Bifrost until the last minute before orbit, and only the new ASM-9A Mjolnir after that. One hit is enough. |
| In orbit | Heimdall: until it is destroyed. Gungnir: 5 minutes | Only the ASM-9A Mjolnir. |

In tests, neither AI jets nor air defences fired at a climbing rocket, so stopping one is up to players. It pays well: $50M for a rocket on its pad, and $100M for a climbing rocket or a satellite, split if several players did the damage.

Right after liftoff, the rocket climbs steeply and reaches 65,000 ft in about a minute. From there it crosses the whole map and reaches orbit over the other side's base at about 200,000 ft. Your side can see and target it the whole way up.

**With a Scimitar:** fire right at liftoff. In test shots from 20 to 70 km away, 8 of 9 hit when fired at liftoff and 6 of 9 when fired 15 seconds later. After 30 seconds it dropped to 2 of 9 (both from 20 km), and none of the 18 fired at 40 seconds or later hit.

**With a Bifrost or Mjolnir:** wait near your own base instead of flying into the enemy base's air defences. Fire the Bifrost from within 50 km of the rocket, at least a minute before it reaches orbit (watch the countdown). In tests it hit from ahead at 28, 38, and 49 km with the rocket up to about 157,000 ft high. Go by the range on your sight rather than the map: the rocket is high enough that its map distance looks much shorter than it really is.

### AAM-44 Bifrost

The Bifrost is a very long-range air-to-air missile that climbs high and dives down onto its target. It fits the pylons that take the AShM-300. An Ifrit or a Revoker carries two in total, one under each wing, at $14M per missile.

Because it turns slowly, save it for rockets and large, slow aircraft. It can't reach a satellite.

### ASM-9A Mjolnir

The Mjolnir is an antisatellite missile that only targets satellites and climbing rockets. A jet carries one for $18M.

| Jet | Where it carries the Mjolnir | What it gives up |
| --- | --- | --- |
| KR-67 Ifrit | On its back | The inner wing pylons |
| FS-12 Revoker | Under its belly | The wing pylons |

All of these launch rules have to be met at the same time:

- You have a satellite or a climbing rocket selected.
- You are above 60,000 ft.
- Your nose is at least 20 degrees above the horizon.
- In the Ifrit or the F-22E, you are pulling 5 g or less.
- The target (satellite or rocket) is within 15 degrees of the missile's nose, which points the same way as yours.

That last rule is because the seeker works on its own from the moment it leaves the jet, so it has to see the target before launch.

Until every rule is met, the sight says HOLD instead of SHOOT. If you fire anyway, the missile stays on the jet and a message tells you what to fix, for example: `ASM-9A held: point at the target, within 15 degrees, raise the nose above 20 degrees`. With no target or the wrong kind, it says `select a satellite or a climbing rocket`.

The Ifrit's and Revoker's engines cut out around that height, so neither can stay up there. In test flights, the launch rules held for about 19 seconds in the Ifrit and 9 seconds in the Revoker.

Build speed down low before pulling up, and start climbing while the satellite is still well ahead of you (from underneath, you won't be able to get your nose onto it). Lock it on the way up, launch near the top, and fall back down. Your engines start again on their own as you descend.

The Mjolnir reaches 200 km and needs no help from your jet after launch.

### Modded jets

Two of Aryx's jets can carry one Mjolnir and two Bifrosts at the same time. Star Front adds the weapons to them if you have the jets installed, and doesn't need them otherwise.

| Jet | Tested with | Where it carries the Mjolnir | What it gives up | Bifrosts |
| --- | --- | --- | --- | --- |
| [FS-41 Eclipse](https://github.com/Aryx3D/Aryx-s-FS-41-Eclipse) | 1.2.5 | Under its belly | The main weapon bays | On the wing glove pylons |
| [F-22E Strike Raptor](https://github.com/Aryx3D/Aryx_F22E_StrikeRaptor) | 1.0.6 | On its back | The outer wing pylons | On the inner wing pylons |

Land the Eclipse gently with a Mjolnir on: a landing hard enough to bottom out the gear can scrape the missile on the runway.

## Find a satellite

You can't target a satellite until your side has found it. The game announces when a satellite reaches orbit, not where it goes next.

- Every radar on your side detects satellites at twice its usual range: 300 km for a C-75 Mercator with its AESA radar, 200 km for an EW-25 Medusa with its dish, 100 km for an Ifrit, a radar station, or a radar truck, and 80 km for a Revoker.
- Even without its dish, a Medusa hears Heimdall's radar from 150 km away and reports Heimdall's position. Gungnir has no radar, so a Medusa can't hear it.
- If a red ping from Heimdall shows up on your radar warning receiver, you're inside its circle and the enemy just saw where you are.

Your side drops the track a few seconds after losing radar or signal contact, so keep a radar on it until you launch. Regular radars lose Heimdall for part of its time off the map, making a Mercator or Medusa the dependable way to keep track of it.

While Heimdall is off the map, its icon is too. Drag the map past the edge and click the icon to target it.

## What the Heimdall does

Heimdall watches a circle 75 km wide on the ground below it, shown on your side's map. Every 15 seconds, it finds every enemy aircraft and ship inside and shares them with your side as normal radar contacts, which you can select and lock like any other. Each one is live for about four seconds, then stays at its last known position until the next sweep. Heimdall doesn't find ground vehicles.

Every aircraft it finds also gets a red ping on its radar warning receiver each time.

Heimdall starts over the enemy's base and leaves the map after about 40 seconds. It spends five minutes off the map, takes about four and a half to six minutes to cross it, and follows a different path each time it returns. A Mjolnir launched from the edge of the map can reach it while it's away.

## What Gungnir does

Gungnir hits the enemy airbase nearest the enemy's launch pad that still has a building standing. At the start of the match, that means Primeva targets Lahar and Boscali targets Turowicz. The rods fall one after another on up to eight buildings, hangars first, and any warheads stored in those buildings are lost.

Before striking, Gungnir flies a circle with a 12 km radius starting over the base it will hit. It releases its rods about ten seconds before impact, so destroy it before then.

## Practise first

Practice 1 is free flight with every aircraft and nobody attacking. Practice 2 through 7 each put you two and a half minutes away from the next step of a Primeva launch. Join Primeva to launch or Boscali to stop it; you spawn airborne in an armed jet.

| Mission | If you join Boscali |
| --- | --- |
| 2 - Radar rocket rolls out | Hit the rocket on its pad, or shoot it down with Bifrost during its climb |
| 3 - Radar rocket lifts off | Shoot down the rocket or the satellite with one Mjolnir |
| 4 - Heimdall reaches orbit | Shoot down the satellite with one Mjolnir. Flying straight in puts you nearly underneath it, so fly away from Lahar at full throttle, turn back around 2:20 after the start, build speed in level flight, and climb from 3:50. Heimdall has left the map by the time you can fire, just before 5:00, but it's still in range. |
| 5 - Strike rocket rolls out | Same as 2 |
| 6 - Strike rocket lifts off | Shoot the rocket down with Bifrost |
| 7 - Gungnir strikes | Shoot down the satellite with one Mjolnir before it drops its rods. Fly straight in and climb around 0:50 after the start; turning away first is too slow. |

## Change the rules

Close the game before editing `BepInEx/config/com.baanish.nuclearoption.starfront.cfg`. The launch times and conditions are listed there, with the line above each setting explaining what it does. In multiplayer, only the host's file counts.
