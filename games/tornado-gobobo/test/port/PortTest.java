package port;

/** Frame clock, finger length and ground, without a phone. run.sh runs it. */
public final class PortTest {
	public static void main(String[] args) {
		for (int hz : new int[] {60, 90, 120}) {
			long due = 0;
			int frames = 0;
			for (int i = 0; i < 10 * hz; i++) {
				long now = 5_000_000_000L + i * 1_000_000_000L / hz + i % 3 * 200_000L;
				if (!Port.isDue(now, due)) continue;
				due = Port.next(now, due);
				frames++;
			}
			check(Math.abs(frames - 600) <= 2, hz + " Hz gives " + frames + " frames in 10 s");
		}
		check(Port.gain(1, 230) == 1, "an old phone keeps its pull");
		check(Math.abs(Port.gain(3, 505) - 1.31f) < 0.02f, "S24 Ultra: " + Port.gain(3, 505));
		// for every shape and speed there is ground from the left to the right edge, and no tile goes with roots still ahead
		for (float edge = 0; edge <= 240; edge += 40) {
			for (float speed = 5; speed <= 630; speed += 12.5f) {
				float b = 540, c = 1259;
				for (int i = 0; i < 500; i++) {
					b -= speed;
					c -= speed;
					int gone = Field.gone(b, c, 719, edge);
					if (gone == 0) b = c + 719;
					if (gone == 1) c = b + 719;
					check(Math.max(b, c) + 719 >= 718 + edge, "gap on the right: " + b + " " + c + " edge " + edge);
				}
			}
		}
		check(Field.gone(-479, 240, 719, 240) == -1, "a tile that reaches the edge stays");
		Old.Sprite s = new Old.Sprite();
		s.e = new Old.Point(100, 100);
		s.n = new Old.Size(200, 40);
		check(Port.hit(s, 101, 97) && Port.hit(s, 299, 143) && !Port.hit(s, 99, 120) && !Port.hit(s, 200, 145), "touch area of a flat button");
		s.m = 1;
		check(Port.hit(s, 1, 77) && !Port.hit(s, 201, 100), "touch area around the middle");
		check(Port.answer(9, 2) == 0 && Port.answer(10, 2) == 0 && Port.answer(3, 2) == 2 && Port.answer(0, 1) == 1, "answers");
		System.out.println("tests passed");
	}

	private static void check(boolean ok, String what) {
		if (!ok) throw new AssertionError(what);
	}
}
