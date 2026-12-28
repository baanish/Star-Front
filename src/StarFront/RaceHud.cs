using System.Collections;
using System.Text;
using TMPro;
using UnityEngine;

namespace StarFront;

/// <summary>
/// The launch countdowns at the top of the screen and the liftoff banner. It redraws twice a second while a rocket is
/// on its pad or climbing, and does nothing otherwise.
/// </summary>
public sealed class RaceHud : MonoBehaviour
{
    const float BannerSeconds = 7f;

    static RaceHud? shown;

    TextMeshProUGUI status = null!, banner = null!;
    Coroutine? countdown;
    float bannerEnds;

    internal static void PadsChanged()
    {
        if (!GameManager.IsHeadless && Ready())
        {
            shown!.countdown ??= shown.StartCoroutine(shown.Countdown());
        }
    }

    internal static void ShowBanner(string title, string line)
    {
        if (Ready())
        {
            shown!.banner.text = $"{title}\n<size=50%>{line}</size>";
            shown.bannerEnds = Time.unscaledTime + BannerSeconds;
            PadsChanged();
        }
    }

    static bool Ready()
    {
        if (shown == null && LaunchPad.All.Count > 0 && SceneSingleton<GameplayUI>.i != null)
        {
            shown = Create(SceneSingleton<GameplayUI>.i);
        }

        return shown != null;
    }

    static RaceHud Create(GameplayUI ui)
    {
        var root = new GameObject("StarFrontHud", typeof(RectTransform));
        root.transform.SetParent(ui.chatCanvas.transform, false);
        var area = (RectTransform)root.transform;
        area.anchorMin = Vector2.zero;
        area.anchorMax = Vector2.one;
        area.offsetMin = area.offsetMax = Vector2.zero;
        var hud = root.AddComponent<RaceHud>();
        TextMeshProUGUI style = ui.MessageUI.messageText;
        hud.status = hud.AddText("StarFrontStatus", style, 18, -45, 60);
        hud.banner = hud.AddText("StarFrontBanner", style, 26, -92, 80);
        hud.banner.color = new Color(1f, 0.55f, 0.15f);
        return hud;
    }

    TextMeshProUGUI AddText(string label, TextMeshProUGUI style, float size, float top, float height)
    {
        var holder = new GameObject(label, typeof(RectTransform));
        holder.transform.SetParent(transform, false);
        var area = (RectTransform)holder.transform;
        area.anchorMin = area.anchorMax = area.pivot = new Vector2(0.5f, 1);
        area.sizeDelta = new Vector2(1200, height);
        area.anchoredPosition = new Vector2(0, top);
        var text = holder.AddComponent<TextMeshProUGUI>();
        text.font = style.font;
        text.fontSharedMaterial = style.fontSharedMaterial;
        text.fontSize = size;
        text.alignment = TextAlignmentOptions.Top;
        text.raycastTarget = false;
        text.enabled = false;
        return text;
    }

    IEnumerator Countdown()
    {
        var wait = new WaitForSecondsRealtime(0.5f);
        while (Redraw())
        {
            yield return wait;
        }

        countdown = null;
    }

    bool Redraw()
    {
        var lines = new StringBuilder();
        foreach (LaunchPad pad in LaunchPad.All)
        {
            if (pad.State.Stage == LaunchStage.Waiting)
            {
                continue;
            }

            string what = pad.State.Stage switch
            {
                LaunchStage.OnPad => "rocket on the pad, launch in",
                LaunchStage.Climbing => $"rocket carrying {LaunchAnnouncer.Satellite(pad.State)}, orbit in",
                LaunchStage.Falling => "strike falling, impact in",
                _ => $"{LaunchAnnouncer.Strike} in orbit, impact in",
            };
            lines.AppendLine($"{pad.SideName} {what} {LaunchAnnouncer.Clock(pad.State.StageEnds)}");
        }

        status.text = lines.ToString();
        status.enabled = lines.Length > 0;
        banner.enabled = Time.unscaledTime < bannerEnds;
        return status.enabled || banner.enabled;
    }
}
