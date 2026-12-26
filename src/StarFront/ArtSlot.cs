using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace StarFront;

/// <summary>
/// Shows a unit's model. The final art comes from a content pack by name (see docs/ART.md); until a pack holds that
/// name, the unit keeps its placeholder shape. A pack can finish loading after a mission has started, so only a model
/// that was found is remembered.
/// </summary>
public sealed class ArtSlot : MonoBehaviour
{
    public string Model = "";
    public GameObject Placeholder = null!;

    static readonly Dictionary<string, GameObject> Models = new();

    void Awake()
    {
        if (Find(Model) is { } model)
        {
            Placeholder.SetActive(false);
            Instantiate(model, Placeholder.transform.parent, false);
        }
    }

    static GameObject? Find(string name)
    {
        if (!Models.TryGetValue(name, out GameObject? model))
        {
            model = AssetBundle.GetAllLoadedAssetBundles().Select(bundle => bundle.LoadAsset<GameObject>(name)).FirstOrDefault(found => found != null);
            if (model != null)
            {
                Models[name] = model;
            }
        }

        return model;
    }
}
