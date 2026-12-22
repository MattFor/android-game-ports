// Changes to the game at run time. Its library stays as it is; it exports its functions, so they are found by name.
#include <GLES/gl.h>
#include <android/log.h>
#include <dlfcn.h>
#include <jni.h>
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#define LOG(...) __android_log_print(ANDROID_LOG_ERROR, "port", __VA_ARGS__)

static void *game;
static char *base;  // where the game's library lies

static void *find(const char *name) {
    void *p = dlsym(game, name);
    if (!p) LOG("not in the game: %s", name);
    return p;
}

// Leads a function to ours and gives back a way to the old one. Its first two instructions are moved: `head` is what they
// must be, none of them may use its own address.
static void *replace(const char *name, const uint32_t head[2], void *ours) {
    static uint32_t *room;
    static int used;
    uint32_t *at = find(name);
    if (!at) return 0;
    if (memcmp(at, head, 8)) return LOG("other code: %s", name), (void *)0;
    if (!room) room = mmap(0, 4096, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    uintptr_t page = (uintptr_t)at & -4096u;
    if (room == MAP_FAILED || mprotect((void *)page, 8192, PROT_READ | PROT_WRITE | PROT_EXEC)) return LOG("no room: %s", name), (void *)0;
    uint32_t *way = room + used, jump = 0xe51ff004;  // ldr pc, [pc, #-4]
    used += 4;
    way[0] = at[0], way[1] = at[1], way[2] = jump, way[3] = (uint32_t)(at + 2);
    at[0] = jump, at[1] = (uint32_t)ours;
    __builtin___clear_cache((char *)way, (char *)(way + 4));
    __builtin___clear_cache((char *)at, (char *)(at + 2));
    return way;
}

// The flat pictures. One with two textures leaves the second list of texture places on, and it points to the stack. The
// world is drawn next with that list on: a driver that copies every list then reads past the end of the stack.
static struct { int texture, on, unused; } *units;
static int *client;
static int (*draw2d)(int);
static void (*take)(void), (*give)(void);
static int draw2d_ours(int a) {
    int r = draw2d(a);
    take();
    if (units[1].on & 1) {
        units[1].on &= ~1;
        if (*client != GL_TEXTURE1) glClientActiveTexture(*client = GL_TEXTURE1);
        glDisableClientState(GL_TEXTURE_COORD_ARRAY);
    }
    give();
    return r;
}

JNIEXPORT jint JNI_OnLoad(JavaVM *vm, void *unused) {
    game = dlopen("libParsons.so", RTLD_NOW);
    char *load = game ? dlsym(game, "JNI_OnLoad") : 0;
    if (!load) return LOG("no game: %s", dlerror()), JNI_VERSION_1_4;
    base = load - 0x4ff6ec;
    client = find("g_StateClientActiveTexture");
    take = find("_Z34bz_Threading_AcquireGraphicsSystemv");
    give = find("_Z34bz_Threading_ReleaseGraphicsSystemv");
    units = *(void **)(base + 0x66f714);
    if (client && take && give)
        draw2d = replace("_Z8PDDraw2Db", (uint32_t[]){0xe92d4ff0, 0xed2d8b06}, draw2d_ours);
    return JNI_VERSION_1_4;
}
