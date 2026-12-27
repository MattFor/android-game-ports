using System;
using UnityEngine;

/// Our static method takes the place of the game's method; an object method gets the object first. A call of the same method from our code runs the old one.
[AttributeUsage(AttributeTargets.Method, AllowMultiple = true)]
public sealed class Replace : Attribute { public Replace(Type type, string method) { } }

/// Every call of this method from the game's code goes to ours. For methods of the engine.
[AttributeUsage(AttributeTargets.Method, AllowMultiple = true)]
public sealed class Instead : Attribute { public Instead(Type type, string method) { } }

/// All methods of the class do nothing: bridges to services that are gone.
[AttributeUsage(AttributeTargets.Assembly, AllowMultiple = true)]
public sealed class Silent : Attribute { public Silent(Type type) { } }

public static class Phone
{
    static int ends, sides, tap;

    /// Pixels between the left or right edge (portrait: top or bottom) and the first button or text.
    public static int Ends { get { Load(); return ends; } }
    /// The same for the two long sides.
    public static int Sides { get { Load(); return sides; } }
    /// Pixels that a finger may move in a tap.
    public static int Tap { get { Load(); return tap; } }

    static void Load()
    {
        if (tap != 0) return;
        using (var player = new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
        using (var activity = player.GetStatic<AndroidJavaObject>("currentActivity"))
        using (var edge = new AndroidJavaClass("port.Edge"))
        {
            ends = edge.CallStatic<int>("ends", activity);
            sides = edge.CallStatic<int>("sides");
            tap = edge.CallStatic<int>("tap");
        }
    }

    /// Opens the support page in the browser.
    public static void Support()
    {
        using (var start = new AndroidJavaClass("port.Start")) start.CallStatic("support");
    }

#if BUTTON
    /// The picture of the support button (BUTTON_LOOK in game.sh), drawn like this thing. Middle and height are in units of the parent.
    public static Renderer Button(Renderer like, Transform parent, Vector3 middle, float height)
    {
        var picture = new Texture2D(2, 2, TextureFormat.ARGB32, false) { wrapMode = TextureWrapMode.Clamp };
        picture.LoadImage(Convert.FromBase64String(Edition.Picture));
        float x = 0.5f * height * picture.width / picture.height, y = 0.5f * height;
        var plate = new GameObject("SupportButton") { layer = like.gameObject.layer };
        plate.transform.parent = parent;
        plate.transform.localPosition = middle;
        plate.transform.localRotation = Quaternion.identity;
        plate.transform.localScale = Vector3.one;
        plate.AddComponent<MeshFilter>().mesh = new Mesh
        {
            vertices = new[] { new Vector3(-x, -y), new Vector3(-x, y), new Vector3(x, y), new Vector3(x, -y) },
            uv = new[] { new Vector2(0f, 0f), new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(1f, 0f) },
            colors = new[] { Color.white, Color.white, Color.white, Color.white },
            triangles = new[] { 0, 1, 2, 0, 2, 3 },
        };
        var drawn = plate.AddComponent<MeshRenderer>();
        drawn.sharedMaterial = like.sharedMaterial;
        drawn.material.mainTexture = picture;
        return drawn;
    }
#endif
}
