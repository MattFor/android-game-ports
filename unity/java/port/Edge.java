package port;

import android.content.Context;
import android.content.res.Resources;
import android.graphics.Point;
import android.hardware.display.DisplayManager;
import android.view.Display;
import android.view.DisplayCutout;

/** How far from the edges of the screen buttons and text start, in pixels. The same on opposite sides: the phone can be turned. */
public final class Edge {
    private Edge() {}

    /** Left and right in landscape, top and bottom in portrait. */
    public static int ends(Context context) {
        return Math.max(dp(44), cutout(context));
    }

    /** The two long sides. */
    public static int sides() {
        return dp(14);
    }

    /** A finger that moves less than this has tapped. */
    public static int tap() {
        return dp(8);
    }

    private static int dp(int value) {
        return Math.round(value * Resources.getSystem().getDisplayMetrics().density);
    }

    private static int cutout(Context context) {
        Display display = context.getSystemService(DisplayManager.class).getDisplay(Display.DEFAULT_DISPLAY);
        DisplayCutout cutout = display.getCutout();
        if (cutout == null) return 0;
        Point size = new Point();
        display.getRealSize(size);
        return size.x > size.y
                ? Math.max(cutout.getSafeInsetLeft(), cutout.getSafeInsetRight())
                : Math.max(cutout.getSafeInsetTop(), cutout.getSafeInsetBottom());
    }
}
