package port.patcher;

import java.io.*;
import java.util.*;
import java.util.zip.*;

/** Makes the deltas that Delta applies, by the method of bsdiff, with a hash table in place of the sorted suffixes. */
final class DeltaMaker {
    private static final int BITS = 20, TRIES = 64;
    /** How many equal bytes are a find: fewer in a small file, where the texts are short, and in a .NET library, where many methods are. */
    private final int seed;

    final byte[] delta;
    /** How many bytes of the new file the delta holds itself, and how many of them are code of a dex file. */
    final int extra, code;

    DeltaMaker(byte[] old, byte[] to) throws IOException {
        byte[] source = Delta.source(old), target = to, from = Dex.blank(source, old.length);
        to = Dex.blank(target, target.length);
        seed = to.length < 1 << 16 || target[0] == 'M' && target[1] == 'Z' ? 4 : 8;
        int[] head = new int[1 << BITS], next = new int[from.length];
        Arrays.fill(head, -1);
        for (int i = from.length - seed; i >= 0; i--) {
            int h = hash(from, i);
            next[i] = head[h];
            head[h] = i;
        }
        int[] codeArea = Dex.codeArea(target);
        int code = 0;
        List<Integer> steps = new ArrayList<>();
        ByteArrayOutputStream differences = new ByteArrayOutputStream(), news = new ByteArrayOutputStream();
        int scan = 0, length = 0, place = 0, lastScan = 0, lastPlace = 0, shift = 0;
        while (scan < to.length) {
            int same = 0;
            scan += length;
            for (int ahead = scan; scan < to.length; scan++) {
                length = 0;
                if (scan + seed <= to.length) {
                    int tries = TRIES;
                    for (int i = head[hash(to, scan)]; i >= 0 && tries-- > 0; i = next[i]) {
                        int n = 0;
                        while (i + n < from.length && scan + n < to.length && from[i + n] == to[scan + n]) n++;
                        if (n > length) {
                            length = n;
                            place = i;
                        }
                    }
                }
                for (; ahead < scan + length; ahead++) if (fits(from, to, ahead, shift)) same++;
                if (length == same && length != 0 || length > same + seed) break;
                if (ahead > scan) {
                    if (fits(from, to, scan, shift)) same--;
                } else ahead = scan + 1;
            }
            if (length == same && scan != to.length) continue;
            int forward = 0, back = 0;
            for (int i = 0, s = 0, best = 0; lastScan + i < scan && lastPlace + i < from.length; ) {
                if (from[lastPlace + i] == to[lastScan + i]) s++;
                i++;
                if (2 * s - i > 2 * best - forward) {
                    best = s;
                    forward = i;
                }
            }
            if (scan < to.length) {
                for (int i = 1, s = 0, best = 0; scan >= lastScan + i && place >= i; i++) {
                    if (from[place - i] == to[scan - i]) s++;
                    if (2 * s - i > 2 * best - back) {
                        best = s;
                        back = i;
                    }
                }
            }
            int overlap = lastScan + forward - (scan - back);
            if (overlap > 0) {
                int cut = 0;
                for (int i = 0, s = 0, best = 0; i < overlap; i++) {
                    if (to[lastScan + forward - overlap + i] == from[lastPlace + forward - overlap + i]) s++;
                    if (to[scan - back + i] == from[place - back + i]) s--;
                    if (s > best) {
                        best = s;
                        cut = i + 1;
                    }
                }
                forward += cut - overlap;
                back -= cut;
            }
            for (int i = 0; i < forward; i++) differences.write(target[lastScan + i] - source[lastPlace + i]);
            int more = scan - back - (lastScan + forward);
            news.write(target, lastScan + forward, more);
            code += Math.max(0, Math.min(codeArea[1], lastScan + forward + more) - Math.max(codeArea[0], lastScan + forward));
            steps.addAll(Arrays.asList(forward, more, place - back - (lastPlace + forward)));
            lastScan = scan - back;
            lastPlace = place - back;
            shift = place - scan;
        }
        extra = news.size();
        this.code = code;
        ByteArrayOutputStream packed = new ByteArrayOutputStream();
        try (DataOutputStream out = new DataOutputStream(new DeflaterOutputStream(packed, new Deflater(9)))) {
            out.writeInt(to.length);
            out.writeInt(steps.size() / 3);
            for (int step : steps) out.writeInt(step);
            differences.writeTo(out);
            news.writeTo(out);
        }
        delta = packed.toByteArray();
    }

    private static boolean fits(byte[] from, byte[] to, int at, int shift) {
        return at + shift >= 0 && at + shift < from.length && from[at + shift] == to[at];
    }

    private int hash(byte[] b, int i) {
        long v = 0;
        for (int n = 0; n < seed; n++) v = v << 8 | b[i + n] & 255;
        return (int) (v * 0x9E3779B97F4A7C15L >>> 64 - BITS);
    }
}
