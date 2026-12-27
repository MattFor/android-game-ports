using System;
using FLD;
using Palringo.Localisation;
using UnityEngine;

/// Menus, texts and the places of things. The game's unit: the screen is 2 high; one unit is 240 of the game's pixels.
public static class Page
{
    // ---- Pages and buttons that only led to dead servers ----

    [Replace(typeof(TextButtonList), "AddPalringoButton")]
    public static MenuTextButton NoPalringoButton(TextButtonList list, string id, string text) { return null; }

    [Replace(typeof(MenuInstructions), "CanShowSharePage")]
    public static bool NoSharePage(MenuInstructions page) { return false; }

    /// Links to the old company.
    [Instead(typeof(Application), "OpenURL")]
    public static void NoLink(string address) { }

    [Replace(typeof(MenuMain), "Rebuild")]
    public static void Main(MenuMain page)
    {
        page.ButtonList.Spacing = Row;
        page.Rebuild();
        page.FacebookRelaxBubble.gameObject.SetActive(false);
    }

    [Replace(typeof(MenuPause), "Start")]
    public static void Pause(MenuPause page)
    {
        page.ButtonList.Spacing = Row;
        page.Start();
    }

    /// 7 mm from one line of a menu to the next.
    const float Row = 0.195f;

    [Replace(typeof(MenuMain), "ClearAndAddStandardTickerMessages")]
    public static void Welcome(MenuMain page)
    {
        page.Ticker.Clear();
        foreach (var key in new[] { "t.menu.0", "t.menu.1", "t.menu.2_touch", "t.menu.3" }) page.Ticker.AddMessage(Say(key));
    }

    [Replace(typeof(MenuPostgame), "ShowTickerHint")]
    public static void Hint(MenuPostgame page)
    {
        int hint;
        do hint = UnityEngine.Random.Range(0, page.HintCount);
        while (hint == 28);  // "More awesome games in our app!"
        page.Ticker.Clear();
        page.Ticker.AddMessage(Say("t.hints." + hint));
        page.Ticker.Show();
    }

    static string Say(string key) { return LocalisationManager.Instance.GetTextValue(key, new object[0]); }

    [Replace(typeof(MenuPostgame), "OnEnable")]
    public static void Result(MenuPostgame page)
    {
        page._shareOnPalringoButton.gameObject.SetActive(true);  // the game's code reads its text
        page.OnEnable();
        page._shareOnPalringoButton.gameObject.SetActive(false);
    }

    [Replace(typeof(MenuHighscore), "RebuildPalringoScores")]
    public static void OnlyOwnScores(MenuHighscore page) { page.PalringoHint.gameObject.SetActive(false); }

    /// The daily reward keeps the row that works: "Play daily".
    [Replace(typeof(FriendBoostPopup), "SetupPopup")]
    public static void Daily(FriendBoostPopup popup)
    {
        popup.SetupPopup();
        popup._connectButton.gameObject.SetActive(false);
        foreach (var row in new[] { popup._beConnectedRewardBtn, popup._FewFriendsRewardBtn, popup._ManyFriendsRewardBtn }) row.gameObject.SetActive(false);
        popup._playDailyRewardBtn.transform.localPosition += Vector3.down * 0.4f;
        popup._container.Find("Header").gameObject.SetActive(false);  // "Friend Boost"
    }

    // ---- The player's name ----

    const string Key = "port.name";

    public static string Name
    {
        get { var name = PlayerPrefs.GetString(Key, ""); return name == "" ? Say("ch.harold") : name; }
        set { PlayerPrefs.SetString(Key, value.Trim()); PlayerPrefs.Save(); }
    }

    [Replace(typeof(MenuTextField), "AddPalringoScore")]
    public static Transform Score(MenuTextField list, int score, string name, string id) { return list.AddPalringoScore(score, Name, null); }

    [Replace(typeof(MenuProfile), "RebuildPalringo")]
    public static void Profile(MenuProfile page, int attempt)
    {
        page.PlayerPalringoPortrait.GetComponent<Renderer>().material.mainTexture = page.PortraitHarold;
        page.PlayerPalringoPortraitLoader.SetActive(false);
        page.PlayerPalringoNameText.gameObject.SetActive(false);
        var name = page.PalringoConnectHint;
        name.Localize = false;
        name.Wrapping = DynamicFont.WrapType.NONE;
        name.transform.localScale = Vector3.one;
        name.Text = LocalisationManager.Instance.ConvertForRendering(Name);
        name.transform.localScale = Vector3.one * Mathf.Min(1f, 0.95f / name.Width);
        var hint = page.PlayerPalringoIDText;
        hint.gameObject.SetActive(true);
        hint.Localize = false;
        hint.Text = LocalisationManager.Instance.ConvertForRendering(TapToChange);
    }

    static string TapToChange
    {
        get
        {
            switch (LocalisationManager.Instance.CurrentlyLoadedCulture.LanguageCode)
            {
                case "ru": return "Нажми, чтобы изменить имя";
                case "pt": return "Toque para mudar o nome";
                case "ar": return "اضغط لتغيير الاسم";
                default: return "Tap to change the name";
            }
        }
    }

    [Replace(typeof(MenuProfile), "OnButtonClicked")]
    public static void AskName(MenuProfile page, MenuButton button)
    {
        if (page == null || button.GetComponent<DynamicFont>() != page.PalringoConnectHint) return;
        var field = page.GetComponent<NameField>();
        (field != null ? field : page.gameObject.AddComponent<NameField>()).Ask(page);
    }

    // ---- Sizes and edges ----

    /// The smallest letters (size 5) were 1.3 mm high on this phone.
    [Replace(typeof(DynamicFont), "RefreshTextMesh")]
    public static void Letters(TextMesh text, DynamicFontSettings.Entry kind, float scale)
    {
        DynamicFont.RefreshTextMesh(text, kind, kind.Size == 5 ? scale * 1.26f : scale);
    }

    /// Things at the left or right end keep the free strip, on top of the game's own places.
    [Replace(typeof(MenuTweenAnimator), "Setup")]
    public static void KeepOffEdges(MenuTweenAnimator it, float inTime, float inDelay, float outTime, float outDelay)
    {
        var box = it.GetBounds();
        if (it._orgPosition.x != 0f && box.size != Vector3.zero)
        {
            var unit = 2f / Screen.height;
            var stretch = MenuManager.Instance.ScreenScale;
            var half = unit * Screen.width / 2f - unit * Phone.Ends;
            var from = it.transform.position;
            var x = it._orgPosition.x * stretch;
            var over = it._orgPosition.x > 0f ? Mathf.Max(0f, x + box.max.x - from.x - half) : Mathf.Min(0f, x + box.min.x - from.x + half);
            it._orgPosition.x -= over / stretch;
            it._orgPosition.y -= Mathf.Max(0f, it._orgPosition.y + box.max.y - from.y - (1f - unit * Phone.Sides));
        }
        it.Setup(inTime, inDelay, outTime, outDelay);
    }

    /// The running text at the bottom keeps the free strip too: the bar is higher, the text in it starts higher.
    [Replace(typeof(Ticker), "Awake")]
    public static void HigherBar(Ticker it)
    {
        it.Awake();
        it._tickerBG.scale = Vector3.Scale(it._tickerBG.scale, new Vector3(1f, 1.4f, 1f));
    }

    [Replace(typeof(Ticker), "Update")]
    public static void HigherText(Ticker it)
    {
        it.Update();
        foreach (var message in it.GetComponentsInChildren<TickerMessage>())
        {
            var place = message.transform.localPosition;
            place.y = 0.095f;
            message.transform.localPosition = place;
        }
    }

    /// The game went closer on screens wider than 16:9, and showed less of the tower.
    [Replace(typeof(GameCameraController), "UpdateCamera")]
    public static void View(GameCameraController it)
    {
        if (Screen.width * 9 <= Screen.height * 16) { it.UpdateCamera(); return; }
        it._verticalOffset = Vector3.zero;
        it.GetComponent<Camera>().orthographicSize = 1f;
    }

    /// Controls for tablets are smaller. The game took every phone over 5 inches for one.
    [Replace(typeof(DeviceInfo), "get_IsDeviceTablet")]
    public static bool Tablet() { return Screen.dpi > 0f && Mathf.Min(Screen.width, Screen.height) / Screen.dpi >= 3.5f; }

    // ---- A tap while a page moves lost the round: the result came without the rescue page and without the score. ----

    [Replace(typeof(MenuManager), "GotoMenu")]
    public static void Goto(MenuManager pages, string name)
    {
        if (name == "Postgame")
        {
            var game = UnityEngine.Object.FindObjectOfType<GameController>();
            if (game != null && game._gameIsRunning) name = "Rescue";
        }
        pages.GotoMenu(name);
    }

    // ---- Options: who made this edition, and the support page ----

    const float Extra = 0.26f;

    [Replace(typeof(MenuOptions), "Rebuild")]
    public static void Options(MenuOptions page)
    {
        var first = page._firstBuild;
        page.Rebuild();
        var list = page.ButtonList;
        if (first)
        {
            list.transform.localPosition += Vector3.up * (Extra / 2f);
            page.Paper.dimensions += new Vector2(0f, Extra * 240f);
            UnityEngine.Object.Destroy(page.Paper.GetComponent<BoxCollider>());
            page.Paper.gameObject.AddComponent<BoxCollider>();
        }
        var back = list._sortedButtonList[list._sortedButtonList.Count - 1].Button;
        back.transform.localPosition += Vector3.down * Extra;
        var middle = page.Paper.transform.position.x;
        var support = page.GetComponentInChildren<SupportButton>();
        if (support == null) support = SupportButton.Make(page.Paper, back);
        support.transform.position = new Vector3(middle, back.transform.position.y + 0.235f, back.transform.position.z);

        var old = list.transform.parent.Find("Edition");
        var line = old != null ? old.GetComponent<DynamicFont>() : Text(1, list.transform.parent, Edition.Name, 0);
        line.name = "Edition";
        var left = LocalisationManager.Instance.CurrentlyLoadedCulture.IsRightToLeft;
        line.Anchor = left ? TextAnchor.MiddleLeft : TextAnchor.MiddleRight;
        line.Refresh();
        line.transform.position = new Vector3(middle + (left ? -0.68f : 0.68f), back.transform.position.y, back.transform.position.z);
    }

    /// A text in one of the game's own kinds (1: Arial 5, 8: Arial 7); no language changes it.
    public static DynamicFont Text(int kind, Transform parent, string words, int colour)
    {
        var it = UnityEngine.Object.Instantiate((Transform)Resources.Load("Menu/Text Small", typeof(Transform)));
        it.parent = parent;
        it.localScale = Vector3.one;
        var text = it.GetComponent<DynamicFont>();
        text.SelectedEntry = kind;
        text.Localize = false;
        text.OverrideRightToLeft = true;
        text.Wrapping = DynamicFont.WrapType.NONE;
        text.FontColor = colour;
        text.Text = words;
        return text;
    }
}

/// The phone's own keyboard asks for the name.
public sealed class NameField : MonoBehaviour
{
    TouchScreenKeyboard keys;
    MenuProfile page;

    public void Ask(MenuProfile from)
    {
        page = from;
        keys = TouchScreenKeyboard.Open(Page.Name, TouchScreenKeyboardType.Default, false, false, false, false, "");
    }

    void Update()
    {
        if (keys == null || !keys.done) return;
        if (!keys.wasCanceled)
        {
            var name = keys.text.Replace("\n", " ").Trim();
            Page.Name = name.Length > 16 ? name.Substring(0, 16) : name;
            page.Rebuild();
        }
        keys = null;
    }
}

/// The button to the Ko-fi page, drawn like the game's own rows of the daily reward.
public sealed class SupportButton : MenuButton
{
    const float Width = 1.5f, High = 0.2f, Cup = 0.105f;

    public static SupportButton Make(tk2dSlicedSprite paper, MenuButton like)
    {
        var it = new GameObject("Support") { layer = paper.gameObject.layer };
        it.transform.parent = paper.transform.parent;
        var face = it.AddComponent<tk2dSlicedSprite>();
        face.SetSprite(paper.Collection, "m_friendboost_bluebox");
        face.SetBorder(0.2f, 0.2f, 0.2f, 0.2f);
        face.anchor = tk2dBaseSprite.Anchor.MiddleCenter;
        face.color = new Color(0.75f, 0.75f, 0.75f);  // white letters need a darker blue
        face.dimensions = new Vector2(Width * 240f, High * 240f);
        it.AddComponent<BoxCollider>().size = new Vector3(Width, High, 0.1f);
        var button = it.AddComponent<SupportButton>();
        button.sndClick = like.sndClick;
        button.SndOver = like.SndOver;

        var text = Page.Text(8, it.transform, Edition.Button, 1);
        text.Anchor = TextAnchor.MiddleLeft;
        text.Refresh();
        var cupWide = Cup * 466f / 310f;
        var room = Width - 0.2f - cupWide;
        text.transform.localScale = Vector3.one * Mathf.Min(1f, room / text.Width);
        var left = -(cupWide + 0.05f + text.Width) / 2f;
        text.transform.localPosition = new Vector3(left + cupWide + 0.05f, 0f, -0.1f);

        var picture = new Texture2D(2, 2, TextureFormat.ARGB32, true) { wrapMode = TextureWrapMode.Clamp };
        picture.LoadImage(Convert.FromBase64String(Edition.Picture));
        var cup = new GameObject("Cup") { layer = it.layer };
        cup.transform.parent = it.transform;
        cup.transform.localPosition = new Vector3(left, -Cup / 2f, -0.1f);
        cup.AddComponent<MeshFilter>().mesh = new Mesh
        {
            vertices = new[] { Vector3.zero, new Vector3(cupWide, 0f), new Vector3(0f, Cup), new Vector3(cupWide, Cup) },
            uv = new[] { Vector2.zero, Vector2.right, Vector2.up, Vector2.one },
            colors = new[] { Color.white, Color.white, Color.white, Color.white },
            triangles = new[] { 0, 2, 1, 2, 3, 1 },
        };
        cup.AddComponent<MeshRenderer>().material = new Material(paper.GetComponent<Renderer>().sharedMaterial) { mainTexture = picture };
        return button;
    }

    public override void OnClick()
    {
        base.OnClick();
        Phone.Support();
    }
}
