package port;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Rect;
import android.net.Uri;
import android.os.Build;
import android.util.DisplayMetrics;
import android.util.Log;
import android.view.Choreographer;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.widget.FrameLayout;
import java.util.ArrayDeque;
import java.util.Collections;
import java.util.Locale;
import javax.microedition.khronos.opengles.GL10;

/** Window, screen fit, frame clock and touch for a game that was drawn for 720x480 units at 60 frames a second. */
public final class Port {
	static final float WIDTH = 720, HEIGHT = 480;
	private static final long STEP = 1_000_000_000L / 60;
	private static final float OLD_UNIT = 0.115f; // mm of one unit on the phones of 2013
	private static final int SHARP = 4; // text is drawn with this many pixels for one unit

	/** Pixels of one unit, and the units that the screen shows. The design is in the middle. */
	static float scale = 1, wide = WIDTH, high = HEIGHT;

	private static float gain = 1;

	private Port() {}

	// window

	public static void open(Activity a) {
		Window w = a.getWindow();
		w.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
		WindowManager.LayoutParams lp = w.getAttributes();
		if (Build.VERSION.SDK_INT >= 28) {
			lp.layoutInDisplayCutoutMode = Build.VERSION.SDK_INT >= 30
					? WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
					: WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
		}
		lp.preferredRefreshRate = 60;
		w.setAttributes(lp);
		focus(a);
	}

	public static void focus(Activity a) {
		// layout stable, layout under both bars, hide both bars, immersive sticky
		a.getWindow().getDecorView().setSystemUiVisibility(0x1706);
	}

	/** Centre a layout that was made for 720x480 pixels. */
	public static void fit(Context c, ViewGroup base) {
		View page = base.getChildAt(base.getChildCount() - 1);
		if (page.getLayoutParams().width <= 0) return;
		page.setLayoutParams(new FrameLayout.LayoutParams((int) WIDTH, (int) HEIGHT, Gravity.CENTER));
		base.addOnLayoutChangeListener((v, l, t, r, b, ol, ot, or, ob) -> {
			float s = Math.min((r - l) / WIDTH, (b - t) / HEIGHT);
			page.setScaleX(s);
			page.setScaleY(s);
		});
	}

	public static void browse(Activity a, String url) {
		try {
			a.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
		} catch (ActivityNotFoundException | SecurityException e) {
			Log.w("Port", "no browser: " + e);
		}
	}

	public static boolean japanese() {
		return Locale.getDefault().getLanguage().equals("ja");
	}

	// frames

	/** Asks for 60 frames a second: the rules of the game count frames. */
	private static final class Clock implements Choreographer.FrameCallback {
		private final Old.View view;
		private long due;

		Clock(Old.View view) {
			this.view = view;
		}

		@Override
		public void doFrame(long now) {
			if (clock != this) return;
			Choreographer.getInstance().postFrameCallback(this);
			if (!isDue(now, due)) return;
			due = next(now, due);
			if (view.c || view.q) view.requestRender();
		}
	}

	private static Clock clock;

	static boolean isDue(long now, long due) {
		return now + STEP / 4 >= due;
	}

	static long next(long now, long due) {
		return Math.max(due, now - STEP) + STEP;
	}

	public static void resume(Old.View v) {
		synchronized (TOUCHES) {
			TOUCHES.clear();
		}
		clock = new Clock(v);
		Choreographer.getInstance().postFrameCallback(clock);
		if (Build.VERSION.SDK_INT >= 29) { // the pull starts at the edge: no back gesture there
			v.setSystemGestureExclusionRects(Collections.singletonList(new Rect(0, 0, 1 << 14, 1 << 14)));
		}
	}

	public static void pause(Old.View v) {
		if (clock != null && clock.view == v) clock = null;
	}

	/** A lost GL context takes the pictures with it: start the page again. */
	public static void surface(Old.View v) {
		if (v.o != null && v.o.D != null) v.post(((Activity) v.getContext())::recreate);
	}

	public static void draw(GL10 gl, Old.View v) {
		measure(v.a.a, v.a.b, v.getResources().getDisplayMetrics());
		gl.glMatrixMode(GL10.GL_PROJECTION);
		gl.glLoadIdentity();
		gl.glOrthof((WIDTH - wide) / 2, (WIDTH + wide) / 2, (HEIGHT - high) / 2, (HEIGHT + high) / 2, 0.5f, -0.5f);
		gl.glMatrixMode(GL10.GL_MODELVIEW);
		gl.glLoadIdentity();
		if (!v.c) {
			if (v.q) v.j();
			return;
		}
		Old.Scene s = v.o;
		if (s == null) return;
		for (float[] t = take(); t != null; t = take()) {
			if (t[0] == DOWN) s.a(t[1], t[2]);
			else if (t[0] == MOVE) s.b(t[1], t[2]);
			else s.c(t[1], t[2]);
		}
		s.c();
		s.d();
		if (high > HEIGHT + 1) {
			// shortcut: a plain earth band above and below on screens under 3:2, draw taller pictures if a tablet matters
			bar(gl, -wide, HEIGHT, 2 * wide, high, 0x281400);
			bar(gl, -wide, -high, 2 * wide, 0, 0x281400);
		}
	}

	static void measure(int w, int h, DisplayMetrics m) {
		scale = Math.min(w / WIDTH, h / HEIGHT);
		wide = w / scale;
		high = h / scale;
		float dpi = m.xdpi > 100 ? m.xdpi : m.densityDpi;
		gain = gain(scale, dpi);
	}

	/** A finger moves as many mm as on an old phone. */
	static float gain(float scale, float dpi) {
		return Math.max(1, scale * 25.4f / dpi / OLD_UNIT);
	}

	/** Fill a part of the screen, in units from the bottom left of the design. */
	static void bar(GL10 gl, float left, float bottom, float right, float top, int rgb) {
		int x = Math.round((left + (wide - WIDTH) / 2) * scale), y = Math.round((bottom + (high - HEIGHT) / 2) * scale);
		gl.glEnable(GL10.GL_SCISSOR_TEST);
		gl.glScissor(x, y, Math.max(0, Math.round((right - left) * scale)), Math.max(0, Math.round((top - bottom) * scale)));
		gl.glClearColor((rgb >> 16) / 255f, (rgb >> 8 & 255) / 255f, (rgb & 255) / 255f, 1);
		gl.glClear(GL10.GL_COLOR_BUFFER_BIT);
		gl.glDisable(GL10.GL_SCISSOR_TEST);
		gl.glClearColor(1, 1, 1, 1);
	}

	/** Place of a picture's middle: the 1200 units wide ones reach over both sides of the design. */
	public static float middle(Old.Sprite s) {
		if (s.m == 1) return s.e.a;
		return s.e.a + (s.n.a >= Wide.WIDTH ? WIDTH : s.n.a) / 2;
	}

	// touch: one finger, in design units, handed to the frame that comes next

	private static final int DOWN = 0, MOVE = 1, UP = 2;
	private static final ArrayDeque<float[]> TOUCHES = new ArrayDeque<>();
	private static int finger = -1;

	public static void touch(Old.View v, MotionEvent e) {
		if (v == null || v.a == null) return;
		int i = e.getActionIndex();
		switch (e.getActionMasked()) {
			case MotionEvent.ACTION_DOWN:
				finger = e.getPointerId(0);
				put(DOWN, v, e.getX(), e.getY());
				break;
			case MotionEvent.ACTION_MOVE:
				i = e.findPointerIndex(finger);
				if (i >= 0) put(MOVE, v, e.getX(i), e.getY(i));
				break;
			case MotionEvent.ACTION_POINTER_UP:
				if (e.getPointerId(i) != finger) break;
				put(UP, v, e.getX(i), e.getY(i));
				i = i == 0 ? 1 : 0; // go on with a finger that is still there
				finger = e.getPointerId(i);
				put(DOWN, v, e.getX(i), e.getY(i));
				break;
			case MotionEvent.ACTION_CANCEL:
				put(MOVE, v, e.getX(), -1e6f); // off the button that it held
				put(UP, v, e.getX(), -1e6f);
				finger = -1;
				break;
			case MotionEvent.ACTION_UP:
				if (e.getPointerId(0) == finger) put(UP, v, e.getX(), e.getY());
				finger = -1;
				break;
			default:
		}
	}

	private static void put(int kind, Old.View v, float x, float y) {
		float[] t = {kind, WIDTH / 2 + (x - v.a.a / 2f) / scale, HEIGHT / 2 + (y - v.a.b / 2f) / scale};
		synchronized (TOUCHES) {
			TOUCHES.add(t);
		}
	}

	/** The next touch; of a row of moves only the last, as the speed of the pull is measured from frame to frame. */
	private static float[] take() {
		synchronized (TOUCHES) {
			float[] t = TOUCHES.poll();
			while (t != null && t[0] == MOVE && !TOUCHES.isEmpty() && TOUCHES.peek()[0] == MOVE) t = TOUCHES.poll();
			return t;
		}
	}

	/** A button takes a finger on at least 48 units, 7 mm on a phone. */
	public static boolean hit(Old.Sprite s, float x, float y) {
		float w = s.n.a, h = s.n.b, half = s.m == 1 ? 0.5f : 0;
		return Math.abs(x - s.e.a - w * (0.5f - half)) < Math.max(w, 48) / 2 && Math.abs(y - s.e.b - h * (0.5f - half)) < Math.max(h, 48) / 2;
	}

	/** The pull uses these longer ways; 540 is the line where the tornado is let go. */
	public static float pullX(float x) {
		return 540 + (x - 540) * gain;
	}

	public static float pullY(float y) {
		return HEIGHT / 2 + (y - HEIGHT / 2) * gain;
	}

	public static float realX(float x) {
		return 540 + (x - 540) / gain;
	}

	public static float realY(float y) {
		return HEIGHT / 2 + (y - HEIGHT / 2) / gain;
	}

	// text pictures

	public static Bitmap sheet(int w, int h, Bitmap.Config c) {
		return Bitmap.createBitmap(w * SHARP, h * SHARP, c);
	}

	public static Canvas canvas(Bitmap b) {
		Canvas c = new Canvas(b);
		c.scale(SHARP, SHARP);
		return c;
	}

	public static int units(Bitmap b) {
		return b.getHeight() / SHARP;
	}

	// pages

	/** Without the buttons for posts there are two left in the menu after a round: they stand as on the title page. */
	public static void menu(Old.Menu m) {
		m.g.j = m.h.j = false;
		m.j.c[2] = m.j.c[3] = m.j.c[5] = false;
		m.j.a[0].a(42, 162);
		m.j.a[1].a(42, 237);
	}

	/** The answer to a question that is now a message: dialogs 9 and 10 asked for a review in the store. */
	public static int answer(int dialog, int button) {
		return dialog >= 9 && button == 2 ? 0 : button;
	}
}
