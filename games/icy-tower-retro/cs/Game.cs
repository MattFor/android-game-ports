using System;
using System.Collections.Generic;
using System.Runtime.Serialization;
using FLD;
using Palringo.Localisation;
using UnityEngine;

[assembly: Silent(typeof(GoogleIAB))]
[assembly: Silent(typeof(Prime31.ChartboostAndroid))]
[assembly: Silent(typeof(ServerConnectionRuntime))]

/// Servers, store, pace: everything that is no matter of the screen.
public static class Game
{
    // ---- Services that are gone: Google's store, Chartboost, Palringo (friends, scores, rewards), its statistics and its text server. ----

    [Replace(typeof(SystemConfiguration), "RegisterServices")]
    public static void NoServices(SystemConfiguration services) { }

    static PalringoManager palringo;

    /// The constructor starts the sign-in, two statistics services and the token check: this object never ran it.
    [Replace(typeof(PalringoManager), "get_Instance")]
    public static PalringoManager Palringo()
    {
        return palringo ?? (palringo = (PalringoManager)FormatterServices.GetUninitializedObject(typeof(PalringoManager)));
    }

    [Replace(typeof(PalringoManager), "get_IsAuthorized")]
    public static bool SignedOut(PalringoManager it) { return false; }

    [Replace(typeof(PalringoManager), "Initialize")]
    public static void NoStart(PalringoManager it) { }

    [Replace(typeof(PalringoManager), "SubmitScore")]
    public static Palringo.Async<Palringo.SubmitScoreResult> NoScore(PalringoManager it, HighscoreCategory category, int score) { return null; }

    [Replace(typeof(ItcMetrics), "LogEvent")]
    public static void NoStatistics(string name, Dictionary<string, object> values) { }

    [Replace(typeof(DeviceInfo), "get_AndroidId")]
    public static string NoId() { return ""; }

    [Replace(typeof(LocalisationManager), "CheckServerRefreshInterval")]
    public static void NoTextServer(LocalisationManager texts) { }

    [Replace(typeof(LocalisationManager), "CheckForNewServerLanguages")]
    public static void NoNewTexts(LocalisationManager texts) { }

    // ---- Store: everything is free. ----

    [Replace(typeof(MenuShop), "OnEnable")]
    public static void OpenShop(MenuShop shop)
    {
        shop._cachedPurchaseAvailability = true;
        shop.UpdateTokenButtons();
        if (!shop.TokenPackPalringo.activeSelf) return;
        shop.TokenPackPalringo.SetActive(false);
        foreach (var pack in new[] { shop.TokenPackSmall, shop.TokenPackMedium, shop.TokenPackLarge, shop.TokenPackMassive })
            pack.transform.localPosition += Vector3.down * 0.18f;  // to the middle of the free paper
    }

    [Replace(typeof(IcyTowerClassicProduct), "get_Price")]
    public static string Price(IcyTowerClassicProduct product) { return "FREE"; }

    [Replace(typeof(MenuShop), "InitiatePurchase")]
    public static void Take(MenuShop shop, IcyTowerClassicProduct product)
    {
        HardCurrencyManager.Instance.Earn(product.tokens);
        shop.DisableLoaderAndReturnToMenu(null);
    }

    // ---- Pace ----

    /// The rules run in fixed steps of 1/50 s; Smooth draws what lies between two steps.
    [Instead(typeof(Application), "set_targetFrameRate")]
    public static void Pace(int wanted) { Application.targetFrameRate = 120; }

    static readonly Dictionary<TouchControlButton, float> pressed = new Dictionary<TouchControlButton, float>();

    /// The rules look at the jump button once a step: a short tap lasts until that look.
    [Replace(typeof(TouchControlButton), "Update")]
    public static void HoldTap(TouchControlButton button)
    {
        button.Update();
        float at;
        if (button._isDown) pressed[button] = Time.fixedTime;
        else if (pressed.TryGetValue(button, out at)) button._isDown = at == Time.fixedTime;
    }

    static readonly Dictionary<string, float> stick = new Dictionary<string, float>();

    /// A held stick repeats four times a second; the game counted frames.
    [Replace(typeof(InputUtility), "CheckJoystickAxisDown")]
    public static bool Stick(string axis, int direction)
    {
        var now = Time.unscaledTime;
        var at = InputUtility.GetJoystickAxis(axis);
        float last;
        if (!stick.TryGetValue(axis, out last)) last = -1f;
        if (at == 0) stick[axis] = -1f;
        if (at != direction || (last != now && now - last < 0.25f)) return false;
        stick[axis] = now;
        return true;
    }
}
