using System.Collections;
using System.Collections.Generic;
using UnityEngine;

/// The tower moves 50 times a second. The picture shows each thing between its last two steps; the rules never see that place.
public sealed class Smooth : MonoBehaviour
{
    sealed class Thing
    {
        public Transform It;
        public Vector3 Place, OldPlace, Size, OldSize;
        public Quaternion Turn, OldTurn;

        public void Read() { Place = It.localPosition; Turn = It.localRotation; Size = It.localScale; }
        public void Step() { OldPlace = Place; OldTurn = Turn; OldSize = Size; Read(); }

        public void Show(float part)
        {
            Read();  // a page may have moved it since the step
            if ((Place - OldPlace).sqrMagnitude < 0.16f) It.localPosition = Vector3.Lerp(OldPlace, Place, part);  // farther: a new round
            if (Quaternion.Angle(OldTurn, Turn) < 45f) It.localRotation = Quaternion.Slerp(OldTurn, Turn, part);
            It.localScale = Vector3.Lerp(OldSize, Size, part);
        }

        public void Back() { It.localPosition = Place; It.localRotation = Turn; It.localScale = Size; }
    }

    readonly List<Thing> things = new List<Thing>();
    bool shown;

    [Replace(typeof(GameController), "Start")]
    public static void Begin(GameController game)
    {
        game.Start();
        var it = game._camera.gameObject.AddComponent<Smooth>();
        it.Add(game._camera.transform);
        it.Add(game._player.transform);
        it.Add(game._player._sprite.transform);
        it.Add(game._player._comboRewardClass.Sprite.transform);
        it.Add(game.Clock.HurryUpScroller.transform);
        foreach (var layer in FindObjectsOfType<ParallaxLayer>()) it.Add(layer.transform);
    }

    void Add(Transform it)
    {
        var thing = new Thing { It = it };
        thing.Read();
        thing.Step();
        things.Add(thing);
    }

    IEnumerator Start()
    {
        var step = new WaitForFixedUpdate();  // comes after every script's step
        while (true)
        {
            yield return step;
            foreach (var thing in things) thing.Step();
        }
    }

    void OnPreCull()
    {
        if (shown) return;
        shown = true;
        var part = Mathf.Clamp01((Time.time - Time.fixedTime) / Time.fixedDeltaTime);
        foreach (var thing in things) thing.Show(part);
    }

    void OnPostRender()
    {
        if (!shown) return;
        shown = false;
        foreach (var thing in things) thing.Back();
    }
}
