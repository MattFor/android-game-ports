package port;

/** Layout maths on the host: 1440x3120, scale 4.5, cutout 140 px. */
public class PortTest {
    static void eq(float want, float got) {
        if (Math.abs(want - got) > 0.01f) throw new AssertionError(want + " != " + got);
    }

    public static void main(String[] a) {
        eq(1560, Port.centreY(240, 3120, 4.5f));
        eq(2640, Port.centreY(0, 3120, 4.5f));
        eq(480, Port.centreY(480, 3120, 4.5f));
        eq(1440, Port.centreY(0, 1440, 3));  // 2:3 screen: the old layout
        eq(2980, Port.hudY(0, 3120, 4.5f, 140));
        eq(0, Port.hudY(480, 3120, 4.5f, 140));
        eq(1035, Port.hudY(250, 3120, 4.5f, 140));
        eq(4.5f, Port.fit("12345", 4.5f));
        eq(3.9f, Port.fit("123456", 4.5f));
        eq(1, Port.onLink(-140, 13) ? 1 : 0);
        eq(0, Port.onLink(0, 14) ? 1 : 0);
        System.out.println("PortTest ok");
    }
}
