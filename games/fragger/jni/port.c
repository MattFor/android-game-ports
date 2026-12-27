// Changes to Fragger at run time. The game's own library stays as it is (patch.py changes two of its tables for the loader);
// it exports its Objective-C runtime, so methods can be replaced by name. All lengths are pixels of the 640 pixel high plan.
#include <jni.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

typedef struct { float x, y; } Point;
typedef struct { float width, height; } Size;
typedef struct objc *id;
typedef const char *SEL;
typedef void (*IMP)(void);
extern IMP objc_msg_lookup(id, SEL);
extern SEL sel_registerName(const char *);
extern id objc_getClass(const char *);
extern id class_getInstanceMethod(id, SEL);
extern id class_getClassMethod(id, SEL);
extern IMP method_setImplementation(id, IMP);

#define TYPED(ret, imp, ...) ((ret (*)(id, SEL, ##__VA_ARGS__))(imp))
#define SEND(ret, obj, name, ...) TYPED(ret, objc_msg_lookup(obj, sel_registerName(name)), ##__VA_ARGS__)
static id get(id o, const char *name) { return SEND(id, o, name)(o, sel_registerName(name)); }
static id with(id o, const char *name, id value) { return SEND(id, o, name, id)(o, sel_registerName(name), value); }
static int count(id o, const char *name) { return SEND(int, o, name)(o, sel_registerName(name)); }
static id at(id o, const char *name, int n) { return SEND(id, o, name, int)(o, sel_registerName(name), n); }
static float number(id o, const char *name) { return SEND(float, o, name)(o, sel_registerName(name)); }
static void set(id o, const char *name, float v) { SEND(void, o, name, float)(o, sel_registerName(name), v); }
static void flag(id o, const char *name, int v) { SEND(void, o, name, int)(o, sel_registerName(name), v); }
static Point where(id o) { return SEND(Point, o, "position")(o, sel_registerName("position")); }
static void place(id o, float x, float y) { SEND(void, o, "setPosition:", Point)(o, sel_registerName("setPosition:"), (Point){x, y}); }
static void anchor(id o, float x, float y) { SEND(void, o, "setAnchorPoint:", Point)(o, sel_registerName("setAnchorPoint:"), (Point){x, y}); }
static Size size(id o, const char *name) { return SEND(Size, o, name)(o, sel_registerName(name)); }
static void add(id parent, id node, int z) { SEND(void, parent, "addChild:z:", id, int)(parent, sel_registerName("addChild:z:"), node, z); }
static id child(id o, int n) { return at(get(o, "children"), "objectAtIndex:", n); }
#define TEXT(s) SEND(id, objc_getClass("NSString"), "stringWithUTF8String:", const char *)(objc_getClass("NSString"), sel_registerName("stringWithUTF8String:"), s)
static int is(id o, const char *cls) { return get(o, "class") == objc_getClass(cls); }

/** The plan is 640 high and at least 960 wide. */
static float screenWidth(void) {
    Size s = size(get(objc_getClass("CCDirector"), "sharedDirector"), "winSize");
    return s.width * 640 / s.height;
}

/** A new sprite of one part of a picture; y counts from above. */
static id part(id texture, float x, float y, float width, float height) {
    typedef struct { Point from; Size size; } Rect;
    id cls = objc_getClass("CCSprite");
    return SEND(id, cls, "spriteWithTexture:rect:", id, Rect)(cls, sel_registerName("spriteWithTexture:rect:"), texture, (Rect){{x, y}, {width, height}});
}

static IMP replace(const char *cls, const char *name, IMP now) {
    return method_setImplementation(class_getInstanceMethod(objc_getClass(cls), sel_registerName(name)), now);
}

// --- Edges: buttons and texts keep away from the round corners and the camera hole. Java sets the two distances before the start.
static float edge, rim;  // at the sides; above and below
JNIEXPORT void Java_com_miniclip_nativeJNI_CocoJNI_edges(JNIEnv *env, jclass cls, jfloat side, jfloat ends) { edge = side, rim = ends; }

/** Many pages count from the right edge. While one is made, the screen can be that much narrower. */
static float narrow;
static IMP winSizeScale;
static Size newWinSizeScale(id self, SEL cmd) {
    Size s = TYPED(Size, winSizeScale)(self, cmd);
    s.width -= narrow / 2;  // these lengths are for a height of 320
    return s;
}

/** Moves a picture inwards from its corner: side and end are the empty distances that it had. */
static void inwards(id node, int right, int top, float side, float end) {
    float x = edge > side ? edge - side : 0, y = rim > end ? rim - end : 0;
    place(node, where(node).x + (right ? -x : x), where(node).y + (top ? -y : y));
}

// --- Title: the scene is 854 wide and stood at the left edge; the panel with the buttons stands at the right edge.
static IMP menuScene;

/** The panel moves away from the edge of the screen. Its last column runs out into its middle grey, with the grain of a wall. */
static void metal(id scene, id panel) {
    id cls = objc_getClass("CCColorLayer"), grey = SEND(id, cls, "layerWithColor:width:height:", unsigned, float, float)(cls, sel_registerName("layerWithColor:width:height:"), 0xff505254, edge, 640);
    place(grey, screenWidth() - edge, 0);
    add(scene, grey, 0);
    id grain = part(get(with(objc_getClass("CCSprite"), "spriteWithFile:", TEXT("bg-coverflow.png")), "texture"), 400, 0, edge, 640);
    anchor(grain, 0, 0);
    place(grain, screenWidth() - edge, 0);
    SEND(void, grain, "setColor:", int)(grain, sel_registerName("setColor:"), 0xcce4ff);  // the wall is blue
    flag(grain, "setOpacity:", 110);
    add(scene, grain, 0);
    for (int n = 8; n; n--) {
        id band = part(panel, 1, 529, 640, 2);  // the panel lies on its side in the file
        set(band, "setRotation:", 270);
        set(band, "setScaleY:", 2 * n);
        place(band, screenWidth() - edge + 2 * n, 320);
        flag(band, "setOpacity:", 255 / n);
        add(scene, band, 0);
    }
}

static id newMenuScene(id self, SEL cmd) {
    narrow = edge;
    self = TYPED(id, menuScene)(self, cmd);
    narrow = 0;
    metal(self, get(child(self, 1), "texture"));
    float room = screenWidth() - edge - 307, more = room / 854;
    if (more <= 1) return self;
    // The whole scene grows by up to a fifth; only its sky and its ground are drawn wider beyond that.
    id scene = child(self, 0), logo = child(self, 2);
    float grow = more < 1.2f ? more : 1.2f;
    anchor(scene, 0, 0);
    set(scene, "setScale:", grow);
    place(scene, room / 2, 320 + (grow - 1) * 190);
    set(child(scene, 0), "setScaleX:", 1.1f * 1.02f * more / grow);
    set(child(scene, 3), "setScaleX:", 1.1f * 1.02f * more / grow);
    place(logo, where(logo).x + (room - 653) * 0.1f, where(logo).y);
    return self;
}

/** "Scores" said "Coming soon!". It now shows the sum of the best scores, which the game counts already. */
static void newScores(id self, SEL cmd) {
    id box = get(objc_getClass("UIAlertView"), "alloc");
    char text[40];
    snprintf(text, sizeof text, "Total score: %d", count(get(objc_getClass("Score"), "global"), "totalScore"));
    static const char init[] = "initWithTitle:message:delegate:cancelButtonTitle:otherButtonTitles:";
    box = ((id (*)(id, SEL, id, id, id, id, id, ...))objc_msg_lookup(box, sel_registerName(init)))(box, sel_registerName(init), TEXT("Scores"), TEXT(text), 0, TEXT("OK"), 0);
    get(box, "show");
}

// --- Level: a field of 854 and a column of buttons beside it, in the middle of the screen between two black layers.
// The field stays where it is, the buttons go to the right edge, and the picture goes on to both sides, mirrored and darker.
static IMP levelScene, replayScene;

static void mirror(id level, id picture, int z) {
    if (!picture) return;
    id cls = objc_getClass("CCSprite"), texture = get(picture, "texture");
    float width = size(picture, "contentSize").width;
    for (int side = -1; side <= 1; side += 2) {
        id copy = with(cls, "spriteWithTexture:", texture);
        anchor(copy, 0, 0);
        flag(copy, "setFlipX:", 1);
        place(copy, side * width, 0);
        SEND(void, copy, "setColor:", int)(copy, sel_registerName("setColor:"), 0x909090);
        add(level, copy, z);
    }
}

/** The score and the detonator belong to the left end of the field: they do not go right with the column. */
static void keepLeft(id node, float side) {
    id all = get(node, "children");
    for (int i = 0, n = all ? count(all, "count") : 0; i < n; i++) {
        id o = at(all, "objectAtIndex:", i);
        if (is(o, "CCSpriteSheet")) keepLeft(o, side);
        else if (where(o).x < 427) place(o, where(o).x - side, where(o).y - (rim > 15 ? rim - 15 : 0));
    }
}

static void widen(id level, id hud, float side) {
    if (side <= 0) return;
    float in = edge > 32 ? edge - 32 : 0, right = side > in ? side - in : 0;  // the column never covers the field
    place(hud, where(hud).x + right, where(hud).y);
    keepLeft(hud, right);
    id wall = *(id *)((char *)hud + 0xd4), more = with(objc_getClass("CCSprite"), "spriteWithTexture:", get(wall, "texture"));
    anchor(more, 0, 0.5f);
    flag(more, "setFlipX:", 1);
    place(more, where(wall).x + size(wall, "contentSize").width, where(wall).y);
    add(hud, more, 0);
    id all = get(level, "children");
    for (int i = 0, n = count(all, "count"); i < n; i++)
        if (count(at(all, "objectAtIndex:", i), "zOrder") == 1 && is(at(all, "objectAtIndex:", i), "CCSprite")) {
            mirror(level, at(all, "objectAtIndex:", i), 1);  // the sky
            break;
        }
    mirror(level, at(level, "getChildByTag:", 5), 5);
    mirror(level, at(level, "getChildByTag:", 50), 50);
}

static id newLevelScene(id self, SEL cmd, int number, int world, int reset) {
    self = TYPED(id, levelScene, int, int, int)(self, cmd, number, world, reset);
    id box = child(self, 0), all = get(box, "children"), level = 0;
    for (int i = 0, n = count(all, "count"); i < n; i++) {
        id o = at(all, "objectAtIndex:", i);
        if (is(o, "CCColorLayer")) flag(o, "setVisible:", 0);
        else if (!is(o, "NormalHUDLayer")) level = o;
    }
    widen(level, get(self, "hud"), where(box).x);
    return self;
}

static id newReplayScene(id self, SEL cmd, int number, int world, id file, int dialog) {
    self = TYPED(id, replayScene, int, int, id, int)(self, cmd, number, world, file, dialog);
    float side = (screenWidth() - 1000) / 2;  // a replay stood at the left edge
    if (side <= 0) return self;
    id level = child(self, 0), hud = get(self, "hud"), all = get(level, "children");
    for (int i = 0, n = count(all, "count"); i < n; i++)
        if (is(at(all, "objectAtIndex:", i), "CCColorLayer")) flag(at(all, "objectAtIndex:", i), "setVisible:", 0);
    place(level, side, 0);
    widen(level, hud, side);
    return self;
}

// --- Speed: the level makes one step of its physics for each picture and was made for 40 pictures a second. It keeps its 40
// steps; on a faster screen the pictures between two steps show the moved parts between their two places.
#define STEP 0.025f
typedef struct { id node; Point from, to; float turn, turned; } Part;
typedef struct { id level; float time; int used; Part part[512]; } Pace;
static Pace paces[2];  // two levels are alive while one page slides over the other
static int inStep, uses;
static IMP levelTick, replayTick;

/** Visits the pictures of a level: how 0 notes the place before a step, 1 the place after it, 2 puts all there, 3 between. */
static void visit(Pace *p, id parent, int *n, int how, float share) {
    id all = get(parent, "children");
    for (int i = 0, end = all ? count(all, "count") : 0; i < end && *n < 512; i++) {
        id o = at(all, "objectAtIndex:", i);
        Part *a = &p->part[(*n)++];
        if (how == 0) *a = (Part){o, where(o), where(o), number(o, "rotation"), number(o, "rotation")};
        else if (a->node != o) { if (how == 1) a->node = 0; }
        else if (how == 1) a->to = where(o), a->turned = number(o, "rotation");
        else if (a->from.x != a->to.x || a->from.y != a->to.y || a->turn != a->turned) {
            float s = how == 2 ? 1 : share;
            place(o, a->from.x + (a->to.x - a->from.x) * s, a->from.y + (a->to.y - a->from.y) * s);
            set(o, "setRotation:", a->turn + (a->turned - a->turn) * s);
        }
        if (is(o, "CCSpriteSheet")) visit(p, o, n, how, share);
    }
}

static void all(Pace *p, int how, float share) { int n = 0; visit(p, p->level, &n, how, share); }

static void paced(id self, SEL cmd, float dt, IMP step) {
    Pace *p = paces[0].level == self ? paces : paces[1].level == self ? paces + 1 : paces[0].used < paces[1].used ? paces : paces + 1;
    if (p->level != self) memset(p->part, 0, sizeof p->part), p->level = self, p->time = STEP;
    else p->time += dt;
    p->used = ++uses;
    if (p->time > 2 * STEP) p->time = 2 * STEP;  // a slow phone slows the game, as before
    if (p->time >= STEP) all(p, 2, 1);
    while (p->time >= STEP) {
        p->time -= STEP;
        all(p, 0, 0);
        inStep = 1;
        TYPED(void, step, float)(self, cmd, STEP);
        inStep = 0;
        all(p, 1, 0);
    }
    all(p, 3, p->time / STEP);
}

static void newLevelTick(id self, SEL cmd, float dt) {
    if (inStep) TYPED(void, levelTick, float)(self, cmd, dt);  // the end of a replay's own step
    else paced(self, cmd, dt, levelTick);
}
static void newReplayTick(id self, SEL cmd, float dt) { paced(self, cmd, dt, replayTick); }

/** The list of the shop rolls out a little at each picture. */
static IMP listDraw;
static void newListDraw(id self, SEL cmd) {
    static double last;
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    double now = t.tv_sec + t.tv_nsec / 1e9;
    if (now - last < STEP - 0.002) return;
    last = now;
    TYPED(void, listDraw)(self, cmd);
}

// --- Touches: the level and the buttons beside it compared the finger's place on the screen with places in their own box.
static float shift;
static IMP convert;

static float onScreen(id node) {
    float x = 0;
    for (; node; node = get(node, "parent")) x += where(node).x;
    return x;
}

/** A finger beyond the outermost buttons, on the bare edge of the screen, counts as a finger on them. */
static float lastButton(id director) {
    id scene = get(director, "runningScene");
    if (is(scene, "MenuScene")) return screenWidth() - edge - 60;
    if (is(scene, "LevelScene")) return onScreen(get(scene, "hud")) + 900;
    return INFINITY;
}
static const char *const TOUCHES[] = {"ccTouchesBegan:withEvent:", "ccTouchesMoved:withEvent:", "ccTouchesEnded:withEvent:", "ccTouchesCancelled:withEvent:"};

static Point toGL(id self, SEL cmd, Point p) {
    p = TYPED(Point, convert, Point)(self, cmd, p);
    p.x = fminf(p.x, lastButton(self)) - shift;
    return p;
}

static void shifted(id self, SEL cmd, id touches, id event, IMP old, float by) {
    float before = shift;
    shift = by;
    TYPED(void, old, id, id)(self, cmd, touches, event);
    shift = before;
}

static IMP levelTouch[4], tutorialTouch[3], hudTouch[3];
#define LEVEL_TOUCH(name, old) static void name(id self, SEL cmd, id t, id e) { shifted(self, cmd, t, e, old, where(get(self, "parent")).x); }
LEVEL_TOUCH(levelBegan, levelTouch[0]) LEVEL_TOUCH(levelMoved, levelTouch[1]) LEVEL_TOUCH(levelEnded, levelTouch[2]) LEVEL_TOUCH(levelCancelled, levelTouch[3])
LEVEL_TOUCH(tutorialBegan, tutorialTouch[0]) LEVEL_TOUCH(tutorialMoved, tutorialTouch[1]) LEVEL_TOUCH(tutorialEnded, tutorialTouch[2])
// The first contact takes the parent's place into account by itself, the later ones do not.
static void hudBegan(id self, SEL cmd, id t, id e) { shifted(self, cmd, t, e, hudTouch[0], where(self).x); }
static void hudMoved(id self, SEL cmd, id t, id e) { shifted(self, cmd, t, e, hudTouch[1], onScreen(self)); }

// The level list opened a level only when the finger had not moved sideways at all. Screens now report every tenth of a pixel.
static IMP listEnded;
static void newListEnded(id self, SEL cmd, id touches, id event) {
    float *from = (float *)((char *)self + 0xd4), *last = (float *)((char *)self + 0xdc), *speed = (float *)((char *)self + 0xf0);
    if (fabsf(*last - *from) < 10) *speed = 0;
    TYPED(void, listEnded, id, id)(self, cmd, touches, event);
}

// Android takes a touch away (Home gesture, a call). The library's own entry for that is empty: the level then waited for a finger
// that never came up, and no grenade flew any more.
static IMP touchesEnded;
static int cancelling;
static void newTouchesEnded(id self, SEL cmd, id touches, id event) {
    if (cancelling) SEND(void, self, "touchesCancelled:withEvent:", id, id)(self, sel_registerName("touchesCancelled:withEvent:"), touches, event);
    else TYPED(void, touchesEnded, id, id)(self, cmd, touches, event);
}
JNIEXPORT void Java_com_miniclip_nativeJNI_CocoJNI_cancelTouches(JNIEnv *env, jclass cls, jint now) { cancelling = now; }

// --- Pages over a level or the shop: they are made for the middle of the screen, but hang on something that is moved.
static IMP addChild;

static void newAddChild(id self, SEL cmd, id node, int z, int tag) {
    if (SEND(signed char, node, "isKindOfClass:", id)(node, sel_registerName("isKindOfClass:"), objc_getClass("DialogLayer"))) {
        place(node, -onScreen(self), where(node).y);
        id all = get(node, "children");
        for (int i = 0, n = all ? count(all, "count") : 0; i < n; i++) {  // the boxes of a replay use the middle of a 3:2 screen
            id o = at(all, "objectAtIndex:", i);
            if (where(o).x == 480) place(o, screenWidth() / 2, where(o).y);
        }
    }
    TYPED(void, addChild, id, int, int)(self, cmd, node, z, tag);
}

/** Goes on with the outermost columns of a picture that has a plain sky at its ends. The picture hangs by its middle. */
static void stretch(id parent, id picture, float side, int z) {
    Size s = size(picture, "contentSize");
    for (int right = 0; right < 2; right++) {
        id band = part(get(picture, "texture"), right ? s.width - 4 : 0, 0, 4, s.height);
        anchor(band, right ? 0 : 1, 0.5f);
        place(band, where(picture).x + (right ? s.width : -s.width) / 2, where(picture).y);
        set(band, "setScaleX:", side / 4 + 1);
        add(parent, band, z);
    }
}

// --- The page after the last level: a picture of 960 between black bars. It also says "You have unlocked a new world", but this
// package has one world: clear sky from beside and below the line covers it, darker towards the top like the sky around it.
static IMP worldDone;

static void cover(id page, id picture, float x, float y, float width, float height, Point to, Size size, int tint) {
    id sky = part(get(picture, "texture"), x, y, width, height);
    anchor(sky, 0, 1);
    place(sky, where(picture).x - 480 + to.x, where(picture).y + 320 - to.y);
    set(sky, "setScaleX:", size.width / width);
    set(sky, "setScaleY:", size.height / height);
    SEND(void, sky, "setColor:", int)(sky, sel_registerName("setColor:"), tint);
    add(page, sky, 1);
}

static void clearSky(id page, id picture) {
    cover(page, picture, 806, 111, 90, 11, (Point){132, 111}, (Size){40, 11}, 0xffffff);
    cover(page, picture, 806, 113, 90, 7, (Point){218, 113}, (Size){44, 7}, 0xffffff);
    cover(page, picture, 806, 119, 90, 45, (Point){132, 119}, (Size){664, 45}, 0xffffff);
    cover(page, picture, 806, 160, 90, 6, (Point){745, 160}, (Size){50, 6}, 0xffffff);
    for (int i = 0; i < 6; i++) cover(page, picture, 290, 165, 400, 4, (Point){290, 119 + 7.5f * i}, (Size){400, 7.5f}, 0x9fe2f8 + i * 0x100501);
}

static id newWorldDone(id self, SEL cmd, int world, id target, SEL selector) {
    self = TYPED(id, worldDone, int, id, SEL)(self, cmd, world, target, selector);
    id page = child(self, 1);
    float side = (screenWidth() - 960) / 2;
    clearSky(page, child(page, 1));
    if (side > 0) stretch(page, child(page, 1), side, 1);
    return self;
}

// --- Shop: a picture of 960 between two black layers, which also hide the list when it slides out. The wall of the page before
// takes their place.
static IMP storeScene, coinScene;

static id page(id self) {
    id box = child(self, 0), wall = with(objc_getClass("CCSprite"), "spriteWithFile:", TEXT("bg-coverflow.png"));
    float side = where(box).x, width = size(wall, "contentSize").width;
    for (int right = 0; side > 0 && right < 2; right++) {
        id piece = part(get(wall, "texture"), right ? width - side : 0, 0, side, 640);
        anchor(piece, 0, 0);
        place(piece, right ? 960 : -side, 0);
        SEND(void, piece, "setColor:", int)(piece, sel_registerName("setColor:"), 0x707070);
        add(box, piece, 11);
    }
    return self;
}
static id newStoreScene(id self, SEL cmd) { return page(TYPED(id, storeScene)(self, cmd)); }
static id newCoinScene(id self, SEL cmd) { return page(TYPED(id, coinScene)(self, cmd)); }

// --- The lists of worlds and levels: Back at the lower left, the name of the world at the upper right.
static IMP worldPage, levelPage;
static id newWorldPage(id self, SEL cmd, int world) {
    self = TYPED(id, worldPage, int)(self, cmd, world);
    inwards(child(self, 1), 0, 0, 19, 12);
    return self;
}
static id newLevelPage(id self, SEL cmd, int world, int level) {
    self = TYPED(id, levelPage, int, int)(self, cmd, world, level);
    inwards(child(self, 2), 0, 0, 19, 12);
    inwards(child(self, 3), 1, 1, 0, 0);
    return self;
}

// --- Worlds: only the first is in this package; the server with the others is gone.
static IMP addCover;
static void newAddCover(id self, SEL cmd, id cover, id grey, int world, int download, Point p) {
    if (world == 1) TYPED(void, addCover, id, id, int, int, Point)(self, cmd, cover, grey, world, download, p);
}

/** "Rate this game" opened a shop page that is gone. */
static int yes(id self, SEL cmd) { return 1; }

/** The tracker is gone. One of its calls stopped the game after the last level: it was given a number where it wants a text. */
static void nothing(id self, SEL cmd) {}
static const char *const TRACKER[] = {"startSession:", "logEvent:", "logEvent:withParameters:", "logEvent:timed:", "logEvent:withParameters:timed:",
    "endTimedEvent:withParameters:", "logError:message:exception:", "logError:message:error:", "countPageViews:", "countPageView"};

JNIEXPORT jint JNI_OnLoad(JavaVM *vm, void *reserved) {
    winSizeScale = replace("CCDirectorIOS", "winSizeScale", (IMP)newWinSizeScale);
    menuScene = replace("MenuScene", "init", (IMP)newMenuScene);
    worldPage = replace("SelectWorldScene", "initWithWorld:", (IMP)newWorldPage);
    levelPage = replace("SelectLevelScene", "initWithWorld:Level:", (IMP)newLevelPage);
    replace("MenuLayer", "scores:", (IMP)newScores);
    levelScene = replace("LevelScene", "initWithLevel:World:Reset:", (IMP)newLevelScene);
    replayScene = replace("LevelScene", "initReplayWithLevel:World:File:initialDialog:", (IMP)newReplayScene);
    storeScene = replace("StoreScene", "init", (IMP)newStoreScene);
    worldDone = replace("ModeCompletedDialog", "initWithWorld:target:selectorTouch:", (IMP)newWorldDone);
    levelTick = replace("LevelLayer", "tick:", (IMP)newLevelTick);
    replayTick = replace("ReplayLevel", "tick:", (IMP)newReplayTick);
    listDraw = replace("StoreItemList", "draw", (IMP)newListDraw);
    addChild = replace("CCNode", "addChild:z:tag:", (IMP)newAddChild);
    coinScene = replace("BuyGoldGrenades", "init", (IMP)newCoinScene);
    addCover = replace("SelectWorldLayer", "addCoverItem:bwCover:world:downloadId:position:", (IMP)newAddCover);
    convert = replace("CCDirectorIOS", "convertToGL:", (IMP)toGL);
    static const IMP level[] = {(IMP)levelBegan, (IMP)levelMoved, (IMP)levelEnded, (IMP)levelCancelled};
    static const IMP tutorial[] = {(IMP)tutorialBegan, (IMP)tutorialMoved, (IMP)tutorialEnded};
    static const IMP hud[] = {(IMP)hudBegan, (IMP)hudMoved};
    for (int i = 0; i < 4; i++) levelTouch[i] = replace("LevelLayer", TOUCHES[i], level[i]);
    for (int i = 0; i < 3; i++) tutorialTouch[i] = replace("TutorialLevelLayer", TOUCHES[i], tutorial[i]);
    for (int i = 0; i < 2; i++) hudTouch[i] = replace("NormalHUDLayer", TOUCHES[i], hud[i]);
    listEnded = replace("SelectLevelLayer", "ccTouchesEnded:withEvent:", (IMP)newListEnded);
    touchesEnded = replace("CCTouchDispatcher", "touchesEnded:withEvent:", (IMP)newTouchesEnded);
    replace("Configuration", "gameRateShowed", (IMP)yes);
    replace("FraggerAppDelegate", "updateWorld:", (IMP)nothing);  // fetched worlds from the server that is gone
    for (unsigned i = 0; i < sizeof TRACKER / sizeof *TRACKER; i++)
        method_setImplementation(class_getClassMethod(objc_getClass("FlurryAPI"), sel_registerName(TRACKER[i])), (IMP)nothing);
    return JNI_VERSION_1_4;
}
