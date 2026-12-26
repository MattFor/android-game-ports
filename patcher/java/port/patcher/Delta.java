package port.patcher;

import java.io.*;
import java.util.Arrays;
import java.util.zip.InflaterInputStream;

/**
 * Rebuilds a file from an old one. A delta is a list of steps: take LENGTH bytes of the old file and add the stored
 * differences to them, take EXTRA new bytes, move JUMP in the old file.
 */
final class Delta {
    private Delta() {
    }

    /** What a delta may copy from. Old compiled resources hold UTF-16 texts, new ones UTF-8: every second byte is the same text. */
    static byte[] source(byte[] old) {
        boolean resources = old.length > 4 && (old[0] == 2 && old[2] == 12 || old[0] == 3 && old[2] == 8) && old[1] == 0 && old[3] == 0;
        if (!resources) return old;
        byte[] all = Arrays.copyOf(old, 2 * old.length);
        int even = old.length, odd = old.length + (old.length + 1) / 2;
        for (int i = 0; i < old.length; i++) all[i % 2 == 0 ? even++ : odd++] = old[i];
        return all;
    }

    static byte[] apply(byte[] old, InputStream delta) throws IOException {
        byte[] from = source(old);
        try (DataInputStream in = new DataInputStream(new BufferedInputStream(new InflaterInputStream(delta), 1 << 16))) {
            byte[] to = new byte[in.readInt()];
            int[] steps = new int[Math.multiplyExact(3, in.readInt())];
            for (int i = 0; i < steps.length; i++) steps[i] = in.readInt();
            int at = 0;
            for (int i = 0; i < steps.length; i += 3) {
                in.readFully(to, at, steps[i]);
                at += steps[i] + steps[i + 1];
            }
            at = 0;
            for (int i = 0, place = 0; i < steps.length; i += 3) {
                for (int end = at + steps[i]; at < end; ) to[at++] += from[place++];
                in.readFully(to, at, steps[i + 1]);
                at += steps[i + 1];
                place += steps[i + 2];
            }
            if (at != to.length || in.read() >= 0) throw new IOException("a delta of another size");
            return to;
        } catch (IndexOutOfBoundsException | NegativeArraySizeException | ArithmeticException e) {
            throw new IOException("a broken delta", e);
        }
    }
}
