package port;

import android.app.Activity;
import android.content.Context;
import android.graphics.Bitmap;
import android.media.SoundPool;
import android.opengl.GLSurfaceView;
import android.os.Handler;
import android.widget.FrameLayout;
import android.widget.TextView;
import java.util.HashMap;
import javax.microedition.khronos.opengles.GL10;

/** Readable names for the classes of the game that this port uses. Only for the compiler: rename.py puts the real names of names.txt in. */
public class Old {
	public static class Point {
		public float a, b;

		public Point(float a, float b) {
			this.a = a;
			this.b = b;
		}
	}

	public static class Size {
		public float a, b;

		public Size(float a, float b) {
			this.a = a;
			this.b = b;
		}
	}

	public static class Quad {
		public native void a(Point centre);
	}

	// e place, h size, i alpha, j shown
	public static class Sprite {
		public Point e;
		public Size h;
		public int m;
		public Size n;
		public boolean j;

		public native void a(GL10 gl);

		public native void a(float x);

		public native void a(float x, float y);
	}

	// a the buttons, c which are shown
	public static class Buttons {
		public Sprite[] a;
		public boolean[] c;
	}

	// a sprite name to {sheet, x, y, width, height}, c the sheets, d their number
	public static class Atlas {
		public HashMap<String, int[]> a;
		public String[] c;
		public int d;
	}

	// a picture file with its texture
	public static class Sheet {}

	// a, b, c with two numbers are finger down, move, up
	public static class Scene {
		public Sheet[] D;

		public native void a(float x, float y);

		public native void b(float x, float y);

		public native void c(float x, float y);

		public native void c();

		public native void d();
	}

	// a, b size of the surface
	public static class Renderer {
		public int a, b;
	}

	// c in play, q to be released, o the scene
	public static class View extends GLSurfaceView {
		public Old.Renderer a; // not GLSurfaceView.Renderer
		public boolean c, q;
		public Scene o;

		public View(Context context) {
			super(context);
		}

		public native void j();
	}

	public static class Page extends Activity {
		public View i;
	}

	// a root, d place, c kind, k shown
	public static class Root {
		public Point d;
		public int c;
		public boolean k;

		public Root(int x, int width, int height) {}
	}

	// tiles b, c with their dark layers e, f and their roots i, j; k tiles gone by
	public static class Ground {
		public Sprite b, c, e, f;
		public Quad[] g;
		public Quad h;
		public Root[] i, j;
		public int k;

		public native void b();
	}

	// the menu after a round
	public static class Menu {
		public Sprite g, h;
		public Buttons j;
	}

	public static class Sounds {
		public SoundPool b;
	}

	public static class Base extends Activity {
		public Sounds x;
	}

	// b the dialog, c its text, d and f its OK, g the picture, h the question
	public static class WallPage extends Activity {
		public Handler a;
		public FrameLayout b;
		public TextView c;
		public android.widget.Button d;
		public Bitmap g;
		public int h;
	}
}
