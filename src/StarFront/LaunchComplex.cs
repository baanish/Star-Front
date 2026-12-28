using System.Linq;
using Mirage;
using NuclearOption.SavedMission;
using UnityEngine;

namespace StarFront;

/// <summary>
/// The game's own launch complex under a pad. Inverno Highlands has one, at Turowicz Spaceport. A pad anywhere else gets
/// a copy of it, which every peer makes from its own loaded map.
/// </summary>
internal static class LaunchComplex
{
    const string SceneName = "launchComplex";

    /// <summary>Where the map's scenery rocket stands in the complex, in metres, and its turn in degrees.</summary>
    static readonly Vector3 RocketSpot = new(-0.35f, 89.3f, -226.99f);
    static readonly Quaternion RocketTurn = Quaternion.Euler(0, 120, 0);

    internal static void PlaceBirdshot(Transform pad, FactionHQ side)
    {
        if (MissionManager.CurrentMission.LoadKey is not { } key || key.Group != MissionGroup.BuiltIn || key.Name != StarFrontMission.Name
            || !Encyclopedia.Lookup.TryGetValue("baanish_hlt_flak155", out var unit) || unit is not VehicleDefinition truck)
        {
            return;
        }

        bool boscali = side.faction.factionName == "Boscali";
        Vector3 verge = pad.TransformPoint(new Vector3(52, 0, 190));
        if (Physics.Raycast(verge, Vector3.down, out var ground, 200, PhysicsLayers.StaticsMask))
        {
            GlobalPosition origin = pad.GlobalPosition();
            Vector3 approach = MissionManager.CurrentMission.airbases
                .Where(airbase => !airbase.Disabled && airbase.faction == (boscali ? "Primeva" : "Boscali"))
                .Select(airbase => airbase.Center - origin)
                .OrderBy(offset => offset.sqrMagnitude).Take(3)
                .Aggregate(Vector3.zero, (sum, offset) => sum + offset.normalized);
            Quaternion broadside = Quaternion.LookRotation(Vector3.Cross(boscali ? Vector3.down : Vector3.up, approach));
            Vector3 position = ground.point + Vector3.up * (truck.spawnOffset.y + 0.25f);
            Spawner.i.SpawnVehicle(truck.unitPrefab, position.ToGlobalPosition(), broadside, Vector3.zero,
                side, "SF_Birdshot_" + side.faction.factionName, 0.7f, true, null);
        }
    }

    internal static void Place(Transform pad)
    {
        MapBuildingSet? stock = Object.FindObjectsByType<MapBuildingSet>(FindObjectsInactive.Include, FindObjectsSortMode.None).FirstOrDefault(set => set.name == SceneName);
        if (stock == null)
        {
            StarFrontPlugin.Log.LogWarning("This map has no launch complex, so rockets launch from bare ground.");
            return;
        }

        if (Vector3.Distance(stock.transform.TransformPoint(RocketSpot), pad.position) < 1)
        {
            return;
        }

        SiteRoads.Lay(pad);
        GameObject copy = Object.Instantiate(stock.gameObject, RaceUnits.shelf, false);
        foreach (NetworkIdentity part in copy.GetComponentsInChildren<NetworkIdentity>(true))
        {
            part.gameObject.SetActive(true);
        }

        foreach (MonoBehaviour script in copy.GetComponentsInChildren<MonoBehaviour>(true).OrderBy(script => script is NetworkIdentity))
        {
            Object.DestroyImmediate(script);
        }

        copy.transform.SetParent(pad, false);
        copy.transform.localRotation = Quaternion.Inverse(RocketTurn);
        copy.transform.localPosition = -(copy.transform.localRotation * RocketSpot);
    }
}
