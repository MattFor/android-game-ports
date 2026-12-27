package com.miniclip.nativeJNI;

/** The functions of the game's library that this app uses. */
public final class CocoJNI {
    static {
        System.loadLibrary("fragger");
        System.loadLibrary("port"); // ../../../../jni/port.c: changes the library's methods when it loads
    }

    public static native void MsetMainActivity(Object activity);
    public static native void MsetCountryCode(String language);
    public static native void MsetAppVersionNumber(String version);
    public static native void MsetFilesPath(String files, String external);
    public static native void MsetAPKPath(String apk);
    public static native void MsetDensity(float density);
    public static native void MsetIsRetina(int yes);
    public static native void MpreserveContext(int yes);
    public static native void MdisplayInfo(int width, int height);
    public static native void MrealDisplayInfo(int width, int height);
    public static native void Mrun();
    public static native void Mrender();
    public static native void Mpause();
    public static native void Mresume();
    public static native void MpressedBackButton();
    public static native void MtouchesBegin(int id, float x, float y);
    public static native void MtouchesMove(int[] ids, float[] xs, float[] ys);
    public static native void MtouchesEnd(int id, float x, float y);
    /** From jni/port.c: 1 before and 0 after a MtouchesEnd that Android ended, not the finger. */
    public static native void cancelTouches(int now);
    /** From jni/port.c: how far buttons and texts stay from the sides, and from above and below. The screen is 640 high. */
    public static native void edges(float sides, float ends);
    public static native void MonMessageBoxButtonPressed(int box, int button);
    public static native void MsetInAppResponce(int state, int callback, int self, String item);
}
