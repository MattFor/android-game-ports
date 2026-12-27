package port;

import javax.microedition.khronos.opengles.GL10;

/** The ground of the field and the frame of the practice round, over the whole screen. */
public final class Field {
	private static final Old.Root[] GONE = new Old.Root[8]; // the roots of the tile that was moved to the right last
	private static float goneX;

	private Field() {}

	/** Two tiles follow each other: one that has left the design is put behind the other, a little earlier on a wide screen. */
	public static int wrap(Old.Ground g) {
		float size = g.b.h.a, edge = Math.max(0, (Port.wide - Port.WIDTH) / 2);
		int gone = gone(g.b.e.a, g.c.e.a, size, edge);
		if (gone < 0) return -1;
		Old.Sprite tile = gone == 0 ? g.b : g.c, other = gone == 0 ? g.c : g.b;
		Old.Root[] roots = gone == 0 ? g.i : g.j;
		for (int i = 0; i < GONE.length; i++) {
			Old.Root r = GONE[i] = new Old.Root(0, 0, 0);
			r.d.a = roots[i].d.a;
			r.d.b = roots[i].d.b;
			r.c = roots[i].c;
			r.k = roots[i].k;
		}
		goneX = tile.e.a;
		tile.e.a = other.e.a + size;
		g.k++;
		g.b();
		return gone;
	}

	static int gone(float b, float c, float size, float edge) {
		return b + size < edge ? 0 : c + size < edge ? 1 : -1;
	}

	public static void ground(GL10 gl, Old.Ground g) {
		float size = g.b.h.a, first = Math.min(g.b.e.a, g.c.e.a), edge = (Port.WIDTH - Port.wide) / 2;
		gl.glColor4f(1, 1, 1, 1);
		if (g.k > 0) {
			float move = first - size - goneX;
			for (Old.Root r : GONE) r.d.a += move;
			goneX += move;
			roots(g, GONE);
		}
		roots(g, g.i);
		roots(g, g.j);
		float b = g.b.e.a, e = g.e.e.a;
		for (float x = first - size; x + size > edge; x -= size) {
			g.b.a(x);
			g.e.a(x);
			g.b.a(gl);
			g.e.a(gl);
		}
		g.b.a(b);
		g.e.a(e);
		g.b.a(gl);
		g.e.a(gl);
		g.c.a(gl);
		g.f.a(gl);
	}

	private static void roots(Old.Ground g, Old.Root[] roots) {
		for (Old.Root r : roots) {
			if (r.k) (r.c == -1 ? g.h : g.g[r.c]).a(r.d);
		}
	}

	/** The wooden frame, at the edges of the screen. */
	public static void frame(GL10 gl) {
		float l = (Port.WIDTH - Port.wide) / 2, r = l + Port.wide, h = Port.HEIGHT;
		ring(gl, l, 0, r, h, 12, 0xBF862E, 0xBF862E);
		ring(gl, l + 12, 12, r - 12, h - 12, 3, 0x8A6430, 0xE0B076);
	}

	private static void ring(GL10 gl, float l, float b, float r, float t, float size, int dark, int light) {
		Port.bar(gl, l, t - size, r, t, dark);
		Port.bar(gl, l, b, l + size, t, dark);
		Port.bar(gl, r - size, b, r, t, light);
		Port.bar(gl, l, b, r, b + size, light);
	}
}
