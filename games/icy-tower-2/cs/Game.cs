using System;
using FLD;
using UnityEngine;

[assembly: Silent(typeof(FlurryAndroid))]
[assembly: Silent(typeof(FlurryBinding))]
[assembly: Silent(typeof(W3iCore_Android))]
[assembly: Silent(typeof(W3iHandler_Android))]
[assembly: Silent(typeof(ChartBoostAndroid))]
[assembly: Silent(typeof(FacebookAndroid))]
[assembly: Silent(typeof(TwitterAndroid))]
[assembly: Silent(typeof(EtceteraAndroid))]
[assembly: Silent(typeof(IABAndroid))]
[assembly: Silent(typeof(Balance_Android))]
[assembly: Silent(typeof(InneractiveAdManager))]
[assembly: Silent(typeof(MonetizationTracking))]
[assembly: Silent(typeof(IcyTowerMetrics))]
[assembly: Silent(typeof(AbsoluteRetention))]

/// Server, store, advertisements, messages, Back: everything that is no matter of the screen.
public static class Game
{
    // ---- Services that are gone: the game's own stand-ins take their places. ----

    static AdManager ads;
    static OfferWallManager offers;
    static MetricsManager metrics;
    static FLD.FacebookManager facebook;
    static FLD.TwitterManager twitter;
    static ReviewManager review;
    static PurchaseManager shop;
    static PopupManager messages;

    [Replace(typeof(AdManager), "get_Instance")]
    public static AdManager Ads() { return ads ?? (ads = new DummyAdManager()); }

    [Replace(typeof(OfferWallManager), "get_Instance")]
    public static OfferWallManager Offers() { return offers ?? (offers = new DummyOfferWallManager()); }

    [Replace(typeof(MetricsManager), "get_Instance")]
    public static MetricsManager Metrics() { return metrics ?? (metrics = new DummyMetricsManager()); }

    [Replace(typeof(FLD.FacebookManager), "get_Instance")]
    public static FLD.FacebookManager Facebook() { return facebook ?? (facebook = new DummyFacebookManager()); }

    /// The stand-in knows its list of permissions only after its start; the game asks earlier.
    [Replace(typeof(PlayerProfile), "get_IsConnectedToFacebook")]
    public static bool NotOnFacebook(PlayerProfile player) { return false; }

    [Replace(typeof(FLD.TwitterManager), "get_Instance")]
    public static FLD.TwitterManager Twitter() { return twitter ?? (twitter = new DummyTwitterManager()); }

    [Replace(typeof(ReviewManager), "get_Instance")]
    public static ReviewManager Review() { return review ?? (review = new DummyReviewManager()); }

    /// Offers of other companies and coins for a "like".
    [Replace(typeof(PlayerProfile), "get_IsFreeOffersEnabled")]
    public static bool NoOffers(PlayerProfile player) { return false; }

    /// The server's settings never come: the game goes on with its own, as it did without a network.
    [Replace(typeof(LiveSettingsManager), "LoadFromInternet")]
    public static void NoServer(LiveSettingsManager settings)
    {
        var done = settings._loadedCallback;
        settings._loadedCallback = null;
        if (done != null) done();
    }

    [Replace(typeof(WebUtility), "OpenURL")]
    public static void NoPage(string address, bool inside) { }

    [Replace(typeof(CreditsMenuState), "OnFLDButton")]
    public static void NoCompanyPage(CreditsMenuState page) { }

    // ---- Store: everything is free. ----

    /// The shop asks this before a purchase; nothing uses the network.
    [Instead(typeof(Application), "get_internetReachability")]
    public static NetworkReachability Online() { return NetworkReachability.ReachableViaLocalAreaNetwork; }

    [Replace(typeof(PurchaseManager), "get_Instance")]
    public static PurchaseManager Shop() { return shop ?? (shop = new FreeShop()); }

    // ---- Messages of the phone's system come in the game's own window. ----

    [Replace(typeof(PopupManager), "get_Instance")]
    public static PopupManager Messages() { return messages ?? (messages = new OwnMessages()); }

    // ---- Back, pace ----

    static bool held, pressed;

    /// Runs once in a frame, before the pages' LateUpdate. The game's engine library has no GetKeyDown.
    [Replace(typeof(GameContext), "Update")]
    public static void EveryFrame(GameContext game)
    {
        var now = Input.GetKey(KeyCode.Escape);
        pressed = now && !held;
        held = now;
        game.Update();
    }

    /// One press closes one page; the game asked for a held key, and closed a page under a message too.
    [Replace(typeof(MenuState), "LateUpdate")]
    public static void Back(MenuState page)
    {
        if (!pressed) return;
        var pages = page._menuStateCollection;
        if (pages.IsSwitchingStates || (pages.ActivePopup != null && pages.ActivePopup != page)) return;
        pressed = false;
        page.LateUpdate();
    }

    [Instead(typeof(Application), "set_targetFrameRate")]
    public static void Pace(int wanted) { Application.targetFrameRate = 120; }
}

public sealed class FreeShop : PurchaseManager
{
    public override bool IsAvailable { get { return true; } }
    public override void Purchase(string id, int count)
    {
        _pendingQuantity = count;
        SignalPurchaseSuccess(id, "local");
    }
    public override void RestorePurchases() { }
    public override void RequestData(string[] ids) { }
    public override PurchaseProductData GetProductData(string id) { return new PurchaseProductData { Price = "FREE", CurrencySymbol = "" }; }
}

public sealed class OwnMessages : DummyPopupManager
{
    public override void ShowMessageWithButton(string title, string text, string button, MessageCallback answer) { Show(text, answer, button); }
    public override void ShowMessageWithButtons(string title, string text, string first, string second, MessageCallback answer) { Show(text, answer, first, second); }

    static void Show(string text, MessageCallback answer, params string[] buttons)
    {
        var pages = UnityEngine.Object.FindObjectOfType(typeof(MenuStateCollection)) as MenuStateCollection;
        if (pages == null) return;
        pages.ShowPopup("Message", new MessagePopup.Parameters
        {
            Message = text,
            ButtonCount = buttons.Length,
            ButtonLabels = buttons,
            ButtonCallback = button => { if (answer != null) answer(button); return true; },
        });
    }
}
