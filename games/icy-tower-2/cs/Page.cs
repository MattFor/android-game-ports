using FLD;
using UnityEngine;

/// Where things stand on the screen. The game's unit: a screen of 2:3 is 20 high; the outermost buttons and texts are Side and End from its middle.
public static class Page
{
    const float Wide = 20f / 3f, High = 10f, Side = 6.5f, End = 9.9f;

    static float FreeSides { get { return 1f - 2f * Phone.Sides / Screen.width; } }
    static float FreeEnds { get { return 1f - 2f * Phone.Ends / Screen.height; } }

    /// Half the height of the screen, in units, so that everything fits between the free strips.
    static float Half
    {
        get
        {
            return Mathf.Max(Mathf.Max(Wide, Side / FreeSides) * Screen.height / Screen.width, Mathf.Max(High, End / FreeEnds));
        }
    }

    [Replace(typeof(DynamicOrthoScale), "UpdateScale")]
    public static void Scale(DynamicOrthoScale page)
    {
        var times = Half / High;
        page.camera.orthographicSize = page._originalOrthoSize * times;
        var cut = page.GetComponent<ScissorRectangle>();
        if (cut != null) cut.Scale = times;
    }

    /// How far things that belong to an edge move outwards from their places on a screen of 2:3.
    static Vector3 Out { get { var half = Half; return new Vector3(half * Screen.width / Screen.height * FreeSides - Side, half * FreeEnds - End, 0f); } }

    [Replace(typeof(TransformBistateOffsetManager), "GetCornerOffsetForCamera")]
    public static Vector3 Corner(Camera camera) { return Out; }

    [Replace(typeof(TransformBistate), "GetOffset")]
    public static Vector3 Place(TransformBistate it, TransformBistate.State state)
    {
        var by = Out;
        if (state == it.OutState && state.Scale != Vector3.zero)  // it leaves the screen
        {
            var half = Half;
            by = new Vector3(half * Screen.width / Screen.height - Wide, half - High, 0f);
        }
        switch (state.Anchor)
        {
            case TransformBistate.PositionAnchor.TopLeft: return new Vector3(-by.x, by.y, 0f);
            case TransformBistate.PositionAnchor.TopCenter: return new Vector3(0f, by.y, 0f);
            case TransformBistate.PositionAnchor.TopRight: return new Vector3(by.x, by.y, 0f);
            case TransformBistate.PositionAnchor.CenterLeft: return new Vector3(-by.x, 0f, 0f);
            case TransformBistate.PositionAnchor.CenterRight: return new Vector3(by.x, 0f, 0f);
            case TransformBistate.PositionAnchor.BottomLeft: return new Vector3(-by.x, -by.y, 0f);
            case TransformBistate.PositionAnchor.BottomCenter: return new Vector3(0f, -by.y, 0f);
            case TransformBistate.PositionAnchor.BottomRight: return new Vector3(by.x, -by.y, 0f);
            default: return Vector3.zero;
        }
    }

    // ---- Things that waited outside the screen, at a fixed place that a high screen shows ----

    static float Away { get { return 6f + Half; } }

    [Replace(typeof(WarningSign), "Awake")]
    public static void Warning(WarningSign sign)
    {
        sign.Awake();
        var end = new TweenConfig().localPosition(new Vector3(sign._startPosition.x, Away, sign._startPosition.z));
        ((TweenFlow)sign._tween).insert(2.1f, new Tween(sign.transform, 0.1f, end));
    }

    [Replace(typeof(WarningSign), "SnapOut")]
    public static void HideWarning(WarningSign sign)
    {
        sign.transform.localPosition = new Vector3(sign._startPosition.x, -Away, sign._startPosition.z);
    }

    /// The lower end of the tower's visible part, seen from the camera.
    static float Bottom(TrackingCamera camera)
    {
        var eye = camera.transform.position;
        return camera.Camera.ViewportToWorldPoint(new Vector3(0.5f, 0f, -eye.z)).y - eye.y;
    }

    [Replace(typeof(ShortcutPower), "SwitchOn")]
    public static void Rocket(ShortcutPower power, Player player, float height, float speed, bool magnet, bool coins)
    {
        power.SwitchOn(player, height, speed, magnet, coins);
        if (power._activeCameraEffects == null) return;
        foreach (var effect in power._activeCameraEffects)
        {
            var place = effect.transform.localPosition;
            effect.transform.localPosition = new Vector3(place.x, Mathf.Min(-18f, Bottom(player.GameContext.TrackingCamera) - 2f), place.z);
        }
    }

    [Replace(typeof(Pickup), "ResetAndPlace")]
    public static void Token(Pickup thing, GameContext game, Vector2 place, Transform parent)
    {
        if (thing is RewardTokenPickup) place.y = Mathf.Min(place.y, game.TrackingCamera.transform.position.y + Bottom(game.TrackingCamera) - 2f);
        thing.ResetAndPlace(game, place, parent);
    }

    /// The camera of the ice cube had no scale: the cube grew with the height of the screen, the page around it with the width.
    [Replace(typeof(RewardTokenCashinMenuState), "EnterState")]
    public static void Cube(RewardTokenCashinMenuState page, object what)
    {
        var camera = page.GetComponentInChildren<Camera>();
        if (camera != null) camera.transform.localPosition = new Vector3(0f, 0f, -10f - Half);  // the cube is at -10, the camera was at -20
        page.EnterState(what);
    }

    /// While a message is open only its own buttons answer. The game's click blocker missed the rows of the shop, and high screens.
    static MenuStateCollection pages;

    [Replace(typeof(MenuStateCollection), "Awake")]
    public static void Remember(MenuStateCollection all)
    {
        pages = all;
        all.Awake();
    }

    [Replace(typeof(tk2dButton), "Update")]
    public static void Press(tk2dButton button)
    {
        if (pages != null && pages.ActivePopup != null && !button.transform.IsChildOf(pages.PopupContainer.transform)) return;
        button.Update();
    }

    // ---- Results: without Facebook and Twitter ----

    [Replace(typeof(PostgameSocialPane), "Refresh")]
    public static void NoFriends(PostgameSocialPane pane)
    {
        pane.LeaderboardTray.gameObject.SetActive(false);
        pane.PlzConnectPane.SetActive(false);
    }

    [Replace(typeof(PostgameMenuState), "RealEnterState")]
    public static void Results(PostgameMenuState page, object what)
    {
        page.TwitterButton.InState.Scale = page.TwitterButton.OutState.Scale = Vector3.zero;
        page.RealEnterState(what);
        page.ScoreContainer.localPosition = -0.45f * Vector3.up;  // the game's place for a table without buttons
    }

    // ---- Settings: the unused button "Restore purchases" opens the support page, under it stands the edition. ----

    static tk2dTextMesh edition;

    [Replace(typeof(SettingsMenuState), "EnterState")]
    public static void Settings(SettingsMenuState page, object what)
    {
        page.EnterState(what);
        var button = page.RestoreButton;
        if (edition == null)
        {
            var text = button.GetComponentInChildren<tk2dTextMesh>();
            edition = (tk2dTextMesh)Object.Instantiate(text);
            edition.transform.parent = button.transform;
            edition.transform.localRotation = Quaternion.identity;
            edition.transform.localScale = Vector3.one;
            edition.transform.localPosition = new Vector3(0f, -2f, -0.1f);
            Write(edition, Edition.Name, 0.8f);
            Write(text, Edition.Button.Replace(" on ", "\non "), 0.75f);
            text.transform.localPosition -= new Vector3(0.7f, 0f, 0f);
            Phone.Button(button.GetComponentInChildren<tk2dBaseSprite>().renderer, button.transform, new Vector3(3.5f, 0f, -0.1f), 1.7f);
        }
        button.InState.Scale = Vector3.one;
        button.ApplyChanges();
        button.TweenIn();
    }

    static void Write(tk2dTextMesh text, string words, float size)
    {
        text.maxChars = words.Length;
        text.text = words;
        text.scale = new Vector3(size, size, 1f);
        text.Commit();
    }

    [Replace(typeof(SettingsMenuState), "OnRestoreButton")]
    public static void Support(SettingsMenuState page) { Phone.Support(); }
}
