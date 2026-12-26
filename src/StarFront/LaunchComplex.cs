using System.Linq;
using Mirage;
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
