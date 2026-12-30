# How to play Star Front

Star Front adds an orbital race to Cold Front. Both sides launch satellites and try to stop the other side's rockets. Satellites help your side win, though the victory conditions are still the same as in Cold Front.

You don't need to trigger launches yourself. The server sends up each side's rockets automatically when they're due, whether players or AI control that side.

## The two rockets

Boscali launches from a pad beside Lahar Airbase, and Primeva launches from Turowicz Spaceport. With Baanish Industries installed, each pad in the main mission has a Birdshot truck defending it.

| | Radar rocket | Strike rocket |
| --- | --- | --- |
| Carries | Eyeball MkIII - Heimdall, a radar satellite | Gungnir, a strike satellite with eight rods |
| First appears | 25 minutes into the match, or earlier if the side has 40% or less of its ground radars left | 50 minutes in or later, and only after the side has lost half of its ballistic launchers |
| In orbit | Shows its side where enemy aircraft and ships are | Hits an enemy airbase five minutes after reaching orbit |

Once a rocket reaches its pad, that side has to wait 30 minutes before its next rocket can appear, even if the first one is destroyed. For example, if a radar rocket appears at minute 25, the strike rocket can't appear before minute 55.

Each side can only have one Heimdall at a time; if it loses its Heimdall, it can launch another. While a side can launch a strike, its next rocket carries Gungnir.

Everyone gets a message when a rocket reaches its pad, lifts off, reaches orbit, or is destroyed, and a countdown at the top of the screen tracks the time to liftoff, orbit, and impact. During the climb it tells you which satellite the rocket carries: Heimdall or Gungnir.

## Stop a launch

| Stage | How long | What stops it |
| --- | --- | --- |
| On the pad | 7 minutes | Any weapon that can destroy it. Someone on your side has to fly within 3 km of the rocket before you can target it. |
| Climbing | 5 minutes | A Scimitar in the first 30 seconds, the new AAM-44 Bifrost (allow at least a minute and a half before orbit), or the new ASM-9A Mjolnir. One hit is enough. |
| In orbit | Heimdall: until it is destroyed. Gungnir: about 4 minutes 50 seconds before it drops its rods | Only the ASM-9A Mjolnir. |

In the main mission, your side's AI tries to send one fighter after each climbing enemy rocket and one after each enemy satellite. It leaves rockets on the pad to you. In tests, air defences never fired at a climbing rocket. Stopping one yourself pays well: $50M for a rocket on its pad, and $100M for a climbing rocket or a satellite, split if several players did the damage.

Right after liftoff, the rocket climbs steeply and reaches 65,000 ft in about a minute. From there it crosses the whole map and reaches orbit over the other side's base at about 200,000 ft. Your side can see and target it the whole way up.

**With a Scimitar:** fire right at liftoff. In test shots from 20 to 70 km away, 8 of 9 hit when fired at liftoff and 6 of 9 when fired 15 seconds later. After 30 seconds it dropped to 2 of 9 (both from 20 km), and none of the 18 fired at 40 seconds or later hit.

**With a Bifrost or Mjolnir:** wait near your own base instead of flying into the enemy base's air defences. Fire the Bifrost from within 50 km of the rocket, at least 90 seconds before it reaches orbit (watch the countdown). In tests it hit from ahead at 28, 38, and 49 km. From 49 km, a shot 80 seconds before orbit hit and one at 60 seconds was too late. Go by the range on your sight rather than the map: the rocket is high enough that its map distance looks much shorter than it really is.

### AAM-44 Bifrost

The Bifrost is a very long-range air-to-air missile that climbs high and dives down onto its target. After a short boost it gains speed slowly as the air thins, so it's easiest to shoot down in its first 25 seconds. An Ifrit, a Revoker, or a Vortex carries two in total, one under each wing, at $14M per missile.

Because it turns slowly, save it for rockets and large, slow aircraft. It can't reach a satellite.

### ASM-9A Mjolnir

The Mjolnir is an antisatellite missile that only targets satellites and climbing rockets. A jet carries one for $18M.

| Jet | Where it carries the Mjolnir | What it gives up |
| --- | --- | --- |
| KR-67 Ifrit | On its back | The inner wing pylons |
| FS-12 Revoker | Under its belly | The wing pylons |

Select a climbing rocket or a satellite and fire when the sight says **OPTIMAL**. You can fire without it, but the motor burns for two seconds and the missile falls short.

| | Climbing rocket | Satellite |
| --- | --- | --- |
| Your height | Any | At least 60,000 ft |
| Your nose | Within 35 degrees of the rocket | At least 20 degrees above the horizon and within 15 degrees of the satellite |
| Range | 5 to 60 km | 5 to 120 km |

Until then, the sight says what's missing: CLIMB, NOSE UP, TARGET OUT OF SEEKER CONE, CLOSE IN, TOO CLOSE, or NO TRACK when your side has lost sight of the target. TOO LATE means the sight estimates there's too little time before the rocket reaches orbit or Gungnir drops its rods. NO LOCK means the target isn't a climbing rocket or a satellite.

For a satellite, build speed down low before pulling up, and start climbing while it's still well ahead of you (from underneath, you won't be able to get your nose onto it). The Ifrit's and Revoker's engines cut out before 60,000 ft, so you only get a few seconds up there. Fire near the top and fall back down; the engines start again on their own as you descend.

The Mjolnir needs no help from your jet after launch.

### Modded jets

Three modded jets can carry one Mjolnir and two Bifrosts at the same time. Star Front adds the weapons to them if you have the jets installed, and doesn't need them otherwise.

| Jet | Tested with | Where it carries the Mjolnir | What it gives up | Bifrosts |
| --- | --- | --- | --- | --- |
| [FS-41 Eclipse](https://github.com/Aryx3D/Aryx-s-FS-41-Eclipse) | 1.2.5 | Under its belly | The main weapon bays | On the wing glove pylons |
| [F-22E Strike Raptor](https://github.com/Aryx3D/Aryx_F22E_StrikeRaptor) | 1.0.6 | On its back | The outer wing pylons | On the inner wing pylons |
| [FS-3 Ternion](https://github.com/Primeva2082/ternion) | 1.1.1 | Under its belly | Both weapon bays | On the inner wing pylons |

The eight extra jets in the [KR-67 Ifrit Family](https://github.com/jptecr2314/KR-67-Ifrit-Family) mod (tested with 0.1.17) can each carry one Mjolnir too. As on the Ifrit, it rides on the back in place of the inner wing pylons.

Land the Eclipse gently with a Mjolnir on: a landing hard enough to bottom out the gear can scrape the missile on the runway. In the Ternion, keep the nose below about 12 degrees while the wheels are on the runway for the same reason.

## Defend your launch

When your rocket reaches its pad, the enemy AI tries to send one fighter with two Bifrosts to shoot it down during the climb. Nothing announces it, so look for it 60 km from your pad: almost due south of Lahar (bearing 172), or just west of north from Turowicz (350). The bearing is from the pad, not from your jet.

The fighter waits there at about 4,000 ft above the ground, then closes to 46 km and fires about 45 to 55 seconds after liftoff. That gives you about 7 minutes 45 seconds from the moment the rocket reaches its pad, so take off right away. If you shoot it down before it fires, the enemy AI doesn't send another. If it has already fired, you can still try to shoot down the Bifrost before it climbs out of reach.

Once your side spots the fighter, your AI tries to send one of its own after it. In tests with no players, about half of the rockets were shot down.

Boscali sends a Vortex and Primeva an Ifrit, from stock if there's one to spare or bought if there isn't. If a side can't afford that, it tries a Revoker, and if it can't afford that either, nobody comes.

In the main mission, the enemy takes a Revoker from stock or buys one and arms it with one Mjolnir. It gets one try per satellite. Your side sends a Vortex or an Ifrit to stop it, with a Revoker as a fallback. For Heimdall, both jets leave when it reaches orbit. For Gungnir, they leave about two and a half minutes before orbit, but the Revoker waits until Gungnir is in orbit to fire. If the rocket is shot down first, both jets turn back.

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

Before striking, Gungnir flies a circle with a 12 km radius starting over the other side's launch area. It starts releasing its rods about ten seconds before the first impact, so destroy it before then.

## Practise first

Practice 1 is free flight with every aircraft and nobody attacking. Practice 2 through 7 each put you two and a half minutes away from the next step of a Primeva launch. Join Primeva to launch or Boscali to stop it; you spawn airborne in an armed jet.

| Mission | If you join Boscali |
| --- | --- |
| 2 - Radar rocket rolls out | Hit the rocket on its pad, or shoot it down with Bifrost during its climb |
| 3 - Radar rocket lifts off | Shoot down the rocket or the satellite with one Mjolnir |
| 4 - Heimdall reaches orbit | Shoot down the satellite with one Mjolnir. Fly level at full throttle on heading 135, turn left to 045 at 1:20, and climb towards Heimdall at 3:05. OPTIMAL comes up around 4:00, when Heimdall has already left the map. |
| 5 - Strike rocket rolls out | Same as 2 |
| 6 - Strike rocket lifts off | Shoot the rocket down with Bifrost |
| 7 - Gungnir strikes | Shoot down the satellite with one Mjolnir before it drops its rods. Fly straight in at full throttle, start a steep climb at 0:30, and fire as soon as you see OPTIMAL. |

In Practice 2 and 5, joining Primeva with nobody on Boscali brings an enemy AI fighter after your rocket, and no AI helps you [stop it](#defend-your-launch).

## Change the rules

Close the game before editing `BepInEx/config/com.baanish.nuclearoption.starfront.cfg`. The launch times and conditions are listed there, with the line above each setting explaining what it does. Set `AIIntercepts` to `false` to stop the AI from sending fighters to attack and defend rockets and satellites. In multiplayer, only the host's file counts.
