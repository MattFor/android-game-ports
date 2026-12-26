package port.patcher;

import java.nio.*;
import java.util.Arrays;

/**
 * Blanks the numbers that code refers to things by. One new method moves the numbers of all methods after it, so without
 * this a delta would find little of the old code in the new file and would hold the rest of it itself.
 */
final class Dex {
    private static final int CODE_ITEMS = 0x2001;
    private static final int[] LENGTHS = new int[256];

    static {
        Arrays.fill(LENGTHS, 1);
        int[][] ranges = {{0x02, 0x02, 2}, {0x03, 0x03, 3}, {0x05, 0x05, 2}, {0x06, 0x06, 3}, {0x08, 0x08, 2}, {0x09, 0x09, 3},
                {0x13, 0x13, 2}, {0x14, 0x14, 3}, {0x15, 0x16, 2}, {0x17, 0x17, 3}, {0x18, 0x18, 5}, {0x19, 0x1a, 2}, {0x1b, 0x1b, 3},
                {0x1c, 0x1c, 2}, {0x1f, 0x20, 2}, {0x22, 0x23, 2}, {0x24, 0x26, 3}, {0x29, 0x29, 2}, {0x2a, 0x2c, 3}, {0x2d, 0x3d, 2},
                {0x44, 0x6d, 2}, {0x6e, 0x72, 3}, {0x74, 0x78, 3}, {0x90, 0xaf, 2}, {0xd0, 0xe2, 2}, {0xfa, 0xfb, 4}, {0xfc, 0xfd, 3},
                {0xfe, 0xff, 2}};
        for (int[] range : ranges) Arrays.fill(LENGTHS, range[0], range[1] + 1, range[2]);
    }

    private Dex() {
    }

    /** A copy to compare with. It has the same size, and only a dex file is changed. */
    static byte[] blank(byte[] file, int size) {
        byte[] copy = file.clone();
        read(copy, size);
        return copy;
    }

    /** Where the code of the methods starts and ends. */
    static int[] codeArea(byte[] file) {
        return read(file.clone(), file.length);
    }

    private static int[] read(byte[] file, int size) {
        if (size < 0x70 || file[0] != 'd' || file[1] != 'e' || file[2] != 'x' || file[3] != '\n') return new int[2];
        ByteBuffer in = ByteBuffer.wrap(file, 0, size).order(ByteOrder.LITTLE_ENDIAN);
        int map = in.getInt(0x34);
        for (int i = 0; i < in.getInt(map); i++) {
            int item = map + 4 + 12 * i, start = in.getInt(item + 8);
            if (in.getShort(item) != CODE_ITEMS) continue;
            in.position(start);
            for (int count = in.getInt(item + 4); count > 0; count--) code(in);
            return new int[]{start, in.position()};
        }
        return new int[2];
    }

    private static void code(ByteBuffer in) {
        int start = in.position() + 3 & ~3, tries = in.getShort(start + 6) & 0xffff, units = in.getInt(start + 12);
        in.putInt(start + 8, 0); // where the line numbers are
        int first = start + 16, end = first + 2 * units;
        for (int at = first; at < end; ) at += 2 * instruction(in, at);
        in.position(end);
        if (tries == 0) return;
        in.position((end + 3 & ~3) + 8 * tries);
        for (int lists = (int) number(in, false); lists > 0; lists--) {
            int size = (int) number(in, true); // zero or less: one more place, for "catch all"
            for (int n = 2 * Math.abs(size) + (size <= 0 ? 1 : 0); n > 0; n--) number(in, false);
        }
    }

    /** The length of one instruction in units of two bytes. */
    private static int instruction(ByteBuffer in, int at) {
        int op = in.get(at) & 255, kind = in.get(at + 1);
        if (op == 0 && kind == 1) return 4 + 2 * (in.getShort(at + 2) & 0xffff);
        if (op == 0 && kind == 2) return 2 + 4 * (in.getShort(at + 2) & 0xffff);
        if (op == 0 && kind == 3) return 4 + (in.getShort(at + 2) * in.getInt(at + 4) + 1) / 2;
        boolean refers = op >= 0x1a && op <= 0x25 && op != 0x1d && op != 0x1e && op != 0x21 || op >= 0x52 && op <= 0x78 && op != 0x73 || op >= 0xfa;
        if (refers) in.putShort(at + 2, (short) 0);
        if (op == 0x1b) in.putShort(at + 4, (short) 0);
        if (op == 0xfa || op == 0xfb) in.putShort(at + 6, (short) 0);
        return LENGTHS[op];
    }

    private static long number(ByteBuffer in, boolean signed) {
        long value = 0;
        int shift = 0, b;
        do {
            b = in.get();
            value |= (long) (b & 127) << shift;
            shift += 7;
        } while (b < 0);
        return signed ? value << 64 - shift >> 64 - shift : value;
    }
}
