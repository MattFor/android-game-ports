package port;

import android.app.Activity;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.PorterDuff;
import android.graphics.PorterDuffColorFilter;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.opengl.GLUtils;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;
import java.util.List;
import javax.microedition.khronos.opengles.GL10;
import javax.microedition.khronos.opengles.GL11;

/** The edition line and the support button on the earth under the credits. */
public final class Credits {
	private static final RectF BUTTON = new RectF(306, 405, 712, 456);
	private static final RectF LINE = new RectF(8, 405, 300, 456);
	private static final int INK = 0xFF40220F, PAPER = 0xFFFEFEF1, MARKER = 0xFFFF9ADD;
	private static final int DOTS = 4;

	private static Picture line, normal, held;
	private static String address;
	private static Activity activity;
	private static boolean down;

	private Credits() {}

	/** Called on the GL thread, when the title page makes its pictures. */
	public static void load(GL10 gl, Activity a) {
		activity = a;
		List<String> text = Wide.lines(a, "support.txt");
		address = text.get(1);
		down = false;
		line = new Picture(gl, edition(a), LINE);
		normal = new Picture(gl, button(a, text.get(0), false), BUTTON);
		held = new Picture(gl, button(a, text.get(0), true), BUTTON);
	}

	public static void draw(GL10 gl, int slide) {
		line.draw(gl, slide);
		(down ? held : normal).draw(gl, slide);
	}

	public static void down(float x, float y) {
		down = BUTTON.contains(x, y);
	}

	public static void move(float x, float y) {
		down &= BUTTON.contains(x, y);
	}

	public static void up() {
		if (down) activity.runOnUiThread(() -> Port.browse(activity, address));
		down = false;
	}

	private static Bitmap edition(Activity a) {
		String version;
		try {
			version = a.getPackageManager().getPackageInfo(a.getPackageName(), 0).versionName;
		} catch (PackageManager.NameNotFoundException e) {
			throw new IllegalStateException(e);
		}
		Bitmap b = bitmap(LINE);
		text(new Canvas(b), "MattFor Edition v" + version, new RectF(0, 0, b.getWidth(), b.getHeight()), PAPER);
		return b;
	}

	private static Bitmap button(Activity a, String label, boolean held) {
		Bitmap b = bitmap(BUTTON);
		Canvas c = new Canvas(b);
		float w = b.getWidth(), h = b.getHeight(), icon = h * 0.52f;
		Paint p = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
		p.setColor(PAPER);
		c.drawRoundRect(0, 0, w, h, 14 * DOTS, 14 * DOTS, p);
		if (held) {
			p.setColor(MARKER);
			c.drawRoundRect(w * 0.03f, h * 0.24f, w * 0.97f, h * 0.76f, 4 * DOTS, 4 * DOTS, p);
		}
		Bitmap cup;
		try (InputStream in = a.getAssets().open("cup.png")) {
			cup = BitmapFactory.decodeStream(in);
		} catch (IOException e) {
			throw new IllegalStateException(e);
		}
		float left = 14 * DOTS, wide = icon * cup.getWidth() / cup.getHeight();
		p.setColorFilter(new PorterDuffColorFilter(INK, PorterDuff.Mode.SRC_IN));
		c.drawBitmap(cup, null, new RectF(left, (h - icon) / 2, left + wide, (h + icon) / 2), p);
		text(c, label, new RectF(left + wide + 8 * DOTS, 0, w - 12 * DOTS, h), INK);
		return b;
	}

	private static Bitmap bitmap(RectF r) {
		return Bitmap.createBitmap((int) r.width() * DOTS, (int) r.height() * DOTS, Bitmap.Config.ARGB_8888);
	}

	/** One line, as large as the box allows. */
	private static void text(Canvas c, String s, RectF box, int colour) {
		Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
		p.setTypeface(Typeface.create("casual", Typeface.BOLD));
		p.setColor(colour);
		p.setTextSize(100);
		p.setTextSize(Math.min(24 * DOTS, 100 * box.width() / p.measureText(s)));
		c.drawText(s, box.left, box.centerY() - (p.ascent() + p.descent()) / 2, p);
	}

	/** A picture with its own texture, drawn at its place in design units. */
	private static final class Picture {
		private static final FloatBuffer UV = floats(0, 1, 1, 1, 0, 0, 1, 0);
		private final int[] name = new int[1];
		private final FloatBuffer corners;

		Picture(GL10 gl, Bitmap b, RectF r) {
			float top = Port.HEIGHT - r.top, bottom = Port.HEIGHT - r.bottom;
			corners = floats(r.left, bottom, r.right, bottom, r.left, top, r.right, top);
			gl.glGenTextures(1, name, 0);
			gl.glBindTexture(GL10.GL_TEXTURE_2D, name[0]);
			gl.glTexParameterf(GL10.GL_TEXTURE_2D, GL10.GL_TEXTURE_MIN_FILTER, GL10.GL_LINEAR);
			gl.glTexParameterf(GL10.GL_TEXTURE_2D, GL10.GL_TEXTURE_MAG_FILTER, GL10.GL_LINEAR);
			gl.glTexParameterf(GL10.GL_TEXTURE_2D, GL10.GL_TEXTURE_WRAP_S, GL10.GL_CLAMP_TO_EDGE);
			gl.glTexParameterf(GL10.GL_TEXTURE_2D, GL10.GL_TEXTURE_WRAP_T, GL10.GL_CLAMP_TO_EDGE);
			GLUtils.texImage2D(GL10.GL_TEXTURE_2D, 0, b, 0);
			gl.glBindTexture(GL10.GL_TEXTURE_2D, 0);
			b.recycle();
		}

		void draw(GL10 gl, float slide) {
			gl.glMatrixMode(GL10.GL_TEXTURE);
			gl.glLoadIdentity();
			gl.glMatrixMode(GL10.GL_MODELVIEW);
			gl.glColor4f(1, 1, 1, 1);
			gl.glEnable(GL10.GL_BLEND);
			gl.glBlendFunc(GL10.GL_ONE, GL10.GL_ONE_MINUS_SRC_ALPHA);
			gl.glEnable(GL10.GL_TEXTURE_2D);
			gl.glBindTexture(GL10.GL_TEXTURE_2D, name[0]);
			gl.glEnableClientState(GL10.GL_TEXTURE_COORD_ARRAY);
			gl.glEnableClientState(GL10.GL_VERTEX_ARRAY);
			((GL11) gl).glBindBuffer(GL11.GL_ARRAY_BUFFER, 0);
			gl.glTexCoordPointer(2, GL10.GL_FLOAT, 0, UV);
			gl.glVertexPointer(2, GL10.GL_FLOAT, 0, corners);
			gl.glPushMatrix();
			gl.glTranslatef(slide, 0, 0);
			gl.glDrawArrays(GL10.GL_TRIANGLE_STRIP, 0, 4);
			gl.glPopMatrix();
			gl.glBindTexture(GL10.GL_TEXTURE_2D, 0);
			gl.glDisable(GL10.GL_TEXTURE_2D);
			gl.glDisableClientState(GL10.GL_TEXTURE_COORD_ARRAY);
		}

		private static FloatBuffer floats(float... v) {
			FloatBuffer b = ByteBuffer.allocateDirect(v.length * 4).order(ByteOrder.nativeOrder()).asFloatBuffer();
			b.put(v).position(0);
			return b;
		}
	}
}
