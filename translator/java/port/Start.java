package port;

import android.app.Activity;
import android.app.Application;
import android.content.ActivityNotFoundException;
import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.graphics.Rect;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.ViewTreeObserver;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;

import java.util.Collections;

/** Runs before the game's own code: every screen of the game fills the display, camera cutout too, and stays on. */
public final class Start extends ContentProvider implements Application.ActivityLifecycleCallbacks {
    private static Context app;
    private static String support;
    private int refresh;

    /** The support link of an info page: opens the browser. Any thread may call it. */
    public static void support() {
        try {
            app.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(support)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        } catch (ActivityNotFoundException e) {
            // No browser: the game goes on.
        }
    }

    @Override
    public boolean onCreate() {
        Context context = getContext();
        app = context;
        try {
            Bundle data = context.getPackageManager()
                    .getApplicationInfo(context.getPackageName(), PackageManager.GET_META_DATA).metaData;
            refresh = data.getInt("port.refresh");
            support = data.getString("port.support");
        } catch (PackageManager.NameNotFoundException e) {
            throw new IllegalStateException(e);
        }
        ((Application) context.getApplicationContext()).registerActivityLifecycleCallbacks(this);
        return true;
    }

    @Override
    public void onActivityCreated(Activity activity, Bundle state) {
        // Flags and attributes only: touching the decor view here would break the game's own requestWindowFeature.
        Window window = activity.getWindow();
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if (Build.VERSION.SDK_INT < 30) return;
        WindowManager.LayoutParams attributes = window.getAttributes();
        attributes.preferredRefreshRate = refresh;
        attributes.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS;
        window.setAttributes(attributes);
    }

    /** Touches near the edges belong to the game: the first swipe from an edge shows the bars, the next one goes back. */
    @Override
    public void onActivityPostCreated(Activity activity, Bundle state) {
        View decor = activity.getWindow().getDecorView();
        decor.addOnLayoutChangeListener(new View.OnLayoutChangeListener() {
            @Override
            public void onLayoutChange(View view, int l, int t, int r, int b, int ol, int ot, int or, int ob) {
                view.setSystemGestureExclusionRects(Collections.singletonList(new Rect(0, 0, r - l, b - t)));
                noFocusFrame(view.findFocus());
            }
        });
        decor.getViewTreeObserver().addOnGlobalFocusChangeListener(new ViewTreeObserver.OnGlobalFocusChangeListener() {
            @Override
            public void onGlobalFocusChanged(View old, View now) {
                noFocusFrame(now);
            }
        });
    }

    /** After a key of a keyboard or a pad, Android tints the view that has the focus: here the whole game. */
    private static void noFocusFrame(View view) {
        if (view != null) view.setDefaultFocusHighlightEnabled(false);
    }

    @Override
    public void onActivityResumed(Activity activity) {
        full(activity.getWindow());
    }

    /** No system bars while this window has the focus. */
    static void full(Window window) {
        if (Build.VERSION.SDK_INT < 30) return;
        window.setDecorFitsSystemWindows(false);
        WindowInsetsController bars = window.getDecorView().getWindowInsetsController();
        if (bars == null) return;
        bars.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
        bars.hide(WindowInsets.Type.systemBars());
    }

    @Override public void onActivityStarted(Activity activity) {}
    @Override public void onActivityPaused(Activity activity) {}
    @Override public void onActivityStopped(Activity activity) {}
    @Override public void onActivitySaveInstanceState(Activity activity, Bundle state) {}
    @Override public void onActivityDestroyed(Activity activity) {}

    @Override public Cursor query(Uri uri, String[] columns, String where, String[] args, String order) { return null; }
    @Override public String getType(Uri uri) { return null; }
    @Override public Uri insert(Uri uri, ContentValues values) { return null; }
    @Override public int delete(Uri uri, String where, String[] args) { return 0; }
    @Override public int update(Uri uri, ContentValues values, String where, String[] args) { return 0; }
}
