# Art contract

The plugin builds every unit and weapon in code with a plain placeholder shape, then swaps in final art by prefab name. It searches the loaded Blueprinter packs for each name below and attaches it to the matching unit. Any name not found keeps its placeholder, so models can land one at a time.

Prefabs are visual only: meshes, materials, LODs, particle systems, and lights. Leave out colliders, rigidbodies, network components, and game scripts. The plugin owns the hit boxes, using the sizes below.

| Prefab | What it is | Size (m) | Origin and axes |
| --- | --- | --- | --- |
| `SF_EyeballMk3` | Eyeball MkIII - Heimdall, the radar satellite | 24.5 across the panels, body 4 x 10 | Its centre, sensor along -Y |
| `SF_StrikeSatellite` | Gungnir, the strike satellite, with eight rods | 9 long, 1.9 across the rods, 8 across the solar wings | Middle of its length, wings along X, rods leave along -Y |
| `SF_Impactor` | One Gungnir Rod | 8 long, 0.38 thick, 0.58 across the fins | Middle of its length, nose along +Z |
| `SF_AsatMissile` | ASM-9A Mjolnir, the antisatellite missile | 6.5 long, body 0.64, 1.19 across the fins | Middle of its length, nose along +Z |
| `SF_AsatCarrier_Multirole1`, `SF_AsatCarrier_Aryx_KingRaptor`, `SF_AsatCarrier_Fighter1` | Dorsal carriers for the Ifrit and Strike Raptor, and a belly carrier shared by the Revoker and Eclipse. They stay on the jet after launch. | To fit the jet | Middle of the missile it holds, nose along +Z |
| `SF_LoftMissile` | AAM-44 Bifrost, the lofting long range air-to-air missile | 4.40 long, body 0.36, 0.80 across the fins | Middle of its length, nose along +Z |

The orbital rocket and its launch complex aren't here because the plugin takes them from the installed game at runtime.

For anything with a motor, add an empty child named `Exhaust` at the nozzle. The models, textures, and icons are AI-made. Star Front adds no sounds of its own.
