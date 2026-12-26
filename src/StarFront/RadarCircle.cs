using System.Collections;
using UnityEngine;
using UnityEngine.UI;

namespace StarFront;

internal static class RadarCircle
{
    static Sprite? ring;

    public static IEnumerator Run(LaunchPad pad)
    {
        var wait = new WaitForSeconds(0.25f);
        Image? circle = null;
        while (pad.State.ReconUp)
        {
            if (GameManager.GetLocalHQ(out FactionHQ local) && local == pad.Side && pad.Radar is { } radar)
            {
                DynamicMap map = SceneSingleton<DynamicMap>.i;
                if (circle == null)
                {
                    circle = new GameObject("StarFrontCircle", typeof(RectTransform)).AddComponent<Image>();
                    circle.transform.SetParent(map.iconLayer.transform, false);
                    circle.transform.SetAsFirstSibling();
                    circle.sprite = ring ??= Ring();
                    circle.color = new Color(0.45f, 0.85f, 1f, 0.8f);
                    circle.raycastTarget = false;
                }

                GlobalPosition over = radar.GlobalPosition();
                circle.rectTransform.localPosition = new Vector3(over.x, over.z, 0) * map.mapDisplayFactor;
                circle.rectTransform.sizeDelta = 2 * pad.State.ReconRadius * map.mapDisplayFactor * Vector2.one;
            }
            else if (circle != null)
            {
                Object.Destroy(circle.gameObject);
                circle = null;
            }

            yield return wait;
        }

        if (circle != null)
        {
            Object.Destroy(circle.gameObject);
        }
    }

    static Sprite Ring()
    {
        const int size = 512;
        var texture = new Texture2D(size, size, TextureFormat.RGBA32, false) { hideFlags = HideFlags.DontUnloadUnusedAsset };
        for (int x = 0; x < size; x++)
        {
            for (int y = 0; y < size; y++)
            {
                float edge = new Vector2(x + 0.5f - size / 2f, y + 0.5f - size / 2f).magnitude / (size / 2f);
                float alpha = edge < 0.975f ? 0.06f : Mathf.Clamp01(80 * (1 - edge));
                texture.SetPixel(x, y, new Color(1, 1, 1, alpha));
            }
        }

        texture.Apply();
        Sprite sprite = Sprite.Create(texture, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f));
        sprite.hideFlags = HideFlags.DontUnloadUnusedAsset;
        return sprite;
    }
}
