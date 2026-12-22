package port;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.res.Configuration;
import android.graphics.Point;
import android.graphics.Rect;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.media.SoundPool;
import android.net.Uri;
import android.os.Build;
import android.util.Log;
import android.view.Display;
import android.view.View;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowManager;
import java.util.Collections;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;

/** Screen fit for the 320x480 design of the game: one uniform scale, taken from the width. */
public final class Port {
    // layout stable, layout under both bars, hide both bars, immersive sticky
    private static final int IMMERSIVE = 0x1706;

    private static int shortSide;
    private static int longSide;
    private static int inset;

    private static AudioManager audio;
    private static boolean music = true;
    private static MediaPlayer interrupted;
    private static final Set<Integer> LOADING = Collections.synchronizedSet(new HashSet<>());

    private Port() {}

    /** Call from onCreate, after super.onCreate. */
    public static void attach(Activity a) {
        Window w = a.getWindow();
        WindowManager.LayoutParams lp = w.getAttributes();
        if (Build.VERSION.SDK_INT >= 28) {
            lp.layoutInDisplayCutoutMode = Build.VERSION.SDK_INT >= 30
                    ? WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
                    : WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
        }
        lp.preferredDisplayModeId = fastest(a.getWindowManager().getDefaultDisplay());
        w.setAttributes(lp);
        w.getDecorView().setSystemUiVisibility(IMMERSIVE);
        audio = (AudioManager) a.getSystemService(Context.AUDIO_SERVICE);
        measure(a);
        if (Build.VERSION.SDK_INT >= 29) {
            // the ground floor, where customers are picked up, is free of the back gesture
            w.getDecorView().setSystemGestureExclusionRects(Collections.singletonList(
                    new Rect(0, longSide - shortSide / 2, shortSide, longSide)));
        }
    }

    /** The scale of the points in the stage bar, which has room for five digits. */
    public static float fit(String number, float scale) {
        return number.length() > 5 ? scale * 5.2f / number.length() : scale;
    }

    /** Is a touch, in design units from the middle of the link line, on that line? */
    public static boolean onLink(float x, float y) {
        return Math.abs(x) <= 140 && Math.abs(y) <= 13;
    }

    /** The browser, or nothing where none answers. */
    public static void open(Activity a, String url) {
        try {
            a.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
        } catch (ActivityNotFoundException | SecurityException e) {
            Log.w("Port", "no browser: " + e);
        }
    }

    /** The mode of the current resolution with the highest refresh rate. */
    private static int fastest(Display d) {
        Display.Mode best = d.getMode();
        for (Display.Mode m : d.getSupportedModes()) {
            if (m.getPhysicalWidth() == best.getPhysicalWidth() && m.getPhysicalHeight() == best.getPhysicalHeight()
                    && m.getRefreshRate() > best.getRefreshRate()) {
                best = m;
            }
        }
        return best.getModeId();
    }

    private static void measure(Activity a) {
        Point p = size(a.getWindowManager());
        shortSide = Math.min(p.x, p.y);
        longSide = Math.max(p.x, p.y);
        if (Build.VERSION.SDK_INT >= 30) {
            inset = a.getWindowManager().getCurrentWindowMetrics().getWindowInsets()
                    .getInsets(WindowInsets.Type.displayCutout()).top;
        }
    }

    /** Size of the window with bars and cutout; smaller than the display on a tablet (minAspectRatio). */
    private static Point size(WindowManager wm) {
        Point p = new Point();
        if (Build.VERSION.SDK_INT >= 30) {
            Rect r = wm.getCurrentWindowMetrics().getBounds();
            p.set(r.width(), r.height());
        } else {
            wm.getDefaultDisplay().getRealSize(p);
        }
        return p;
    }

    /** Stands in for Display.getWidth() and getHeight(), which leave out the bars and the cutout. */
    public static int width(Display ignored) {
        return shortSide;
    }

    public static int height(Display ignored) {
        return longSide;
    }

    /** Stands in for View.setSystemUiVisibility(LOW_PROFILE). */
    public static void immersive(View v, int ignored) {
        v.setSystemUiVisibility(IMMERSIVE);
    }

    /** Call from attachBaseContext: the window is 320dp wide, as the layouts expect. */
    public static void fitWidth(Activity a, Context base) {
        // the game looks up its data with String.format("%d"), which needs 0-9 in every language
        Locale.setDefault(Locale.Category.FORMAT, Locale.US);
        Point p = size((WindowManager) base.getSystemService(Context.WINDOW_SERVICE));
        Configuration c = new Configuration();
        c.densityDpi = Math.min(p.x, p.y) * 160 / 320;
        c.smallestScreenWidthDp = c.screenWidthDp = 320;
        c.screenHeightDp = Math.max(p.x, p.y) * 160 / c.densityDpi;
        c.fontScale = 1f;
        a.applyOverrideConfiguration(c);
    }

    /** The music switch of the options screen. Muted: no audio focus, so the music of another app plays on. */
    public static void music(boolean on) {
        music = on;
    }

    public static void start(MediaPlayer p) {
        interrupted = null;
        if (music && audio != null) {
            audio.requestAudioFocus(focus(p), AudioManager.STREAM_MUSIC, AudioManager.AUDIOFOCUS_GAIN);
        }
        p.start();
    }

    public static void pause(MediaPlayer p) {
        p.pause();
        release();
    }

    public static void stop(MediaPlayer p) {
        p.stop();
        release();
    }

    private static AudioManager.OnAudioFocusChangeListener focus;

    private static AudioManager.OnAudioFocusChangeListener focus(MediaPlayer p) {
        if (focus == null) {  // the game has one player for its whole life
            focus = change -> {
                if (change == AudioManager.AUDIOFOCUS_GAIN) {
                    if (interrupted != null) interrupted.start();
                    interrupted = null;
                } else if (change != AudioManager.AUDIOFOCUS_LOSS_TRANSIENT_CAN_DUCK && p.isPlaying()) {
                    p.pause();
                    interrupted = change == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT ? p : null;
                }
            };
        }
        return focus;
    }

    private static void release() {
        interrupted = null;
        if (focus != null) audio.abandonAudioFocus(focus);
    }

    /** Plays a sample that was loaded a moment ago: at once if it is ready, else when it is. */
    public static int play(SoundPool pool, int sound, float left, float right, int priority, int loop, float rate) {
        LOADING.add(sound);
        pool.setOnLoadCompleteListener((q, id, status) -> {
            if (LOADING.remove(id) && status == 0) q.play(id, left, right, priority, loop, rate);
        });
        int stream = pool.play(sound, left, right, priority, loop, rate);
        if (stream != 0) LOADING.remove(sound);
        return stream;
    }

    /** Design units to pixels. */
    public static float px(float units) {
        return units * shortSide / 320;
    }

    /** Design y (0..480, down) to GL y (up): the design sits in the middle of the taller screen. */
    public static float centreY(float y, float height, float scale) {
        return height / 2 + (240 - y) * scale;
    }

    /** As centreY, but the upper half hangs below the cutout and the lower half stands on the bottom edge. */
    public static float hudY(float y, float height, float scale) {
        return hudY(y, height, scale, inset);
    }

    static float hudY(float y, float height, float scale, int inset) {
        return y < 240 ? height - inset - y * scale : (480 - y) * scale;
    }
}
