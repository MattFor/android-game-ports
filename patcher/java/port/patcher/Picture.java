package port.patcher;

import java.io.*;
import java.nio.ByteBuffer;
import java.util.zip.*;

/** A picture that the recipe puts together from parts of an old one, with the arithmetic of Pillow, so that a build gives the same. */
final class Picture {
    private static final byte[] HEAD = {(byte) 0x89, 'P', 'N', 'G', '\r', '\n', 0x1a, '\n'};

    final int width, height;
    /** Red, green, blue and alpha of each pixel. */
    final byte[] pixels;

    Picture(int width, int height, byte[] pixels) {
        this.width = width;
        this.height = height;
        this.pixels = pixels;
    }

    /** Lines of eight numbers: the place and size of a part of this picture, then its place and size in the new one; below zero: mirrored. */
    Picture draw(int toWidth, int toHeight, BufferedReader parts) throws IOException {
        Picture to = new Picture(toWidth, toHeight, new byte[Math.multiplyExact(4, Math.multiplyExact(toWidth, toHeight))]);
        for (String line; (line = parts.readLine()) != null; ) {
            String[] words = line.split(" ");
            int[] n = new int[8];
            for (int i = 0; i < 8; i++) n[i] = Integer.parseInt(words[i]);
            Picture part = part(n[0], n[1], n[2], n[3]);
            int w = Math.abs(n[6]), h = Math.abs(n[7]);
            if (n[2] != w || n[3] != h) part = part.resize(w, h);
            if (n[6] < 0 || n[7] < 0) part = part.mirror(n[6] < 0, n[7] < 0);
            for (int y = 0; y < part.height; y++)
                System.arraycopy(part.pixels, 4 * y * part.width, to.pixels, 4 * ((n[5] + y) * toWidth + n[4]), 4 * part.width);
        }
        return to;
    }

    private Picture part(int left, int top, int w, int h) {
        byte[] to = new byte[4 * w * h];
        for (int y = 0; y < h; y++) System.arraycopy(pixels, 4 * ((top + y) * width + left), to, 4 * y * w, 4 * w);
        return new Picture(w, h, to);
    }

    private Picture mirror(boolean across, boolean down) {
        byte[] to = new byte[pixels.length];
        for (int y = 0; y < height; y++)
            for (int x = 0; x < width; x++)
                System.arraycopy(pixels, 4 * (y * width + x), to, 4 * ((down ? height - 1 - y : y) * width + (across ? width - 1 - x : x)), 4);
        return new Picture(width, height, to);
    }

    /** Image.resize(size, LANCZOS) of Pillow: with the colours times alpha, first the rows, then the columns, in whole numbers. */
    private Picture resize(int w, int h) {
        premultiply(); // this picture is a part, and nobody needs it after this
        byte[] from = pixels;
        byte[] rows = w == width ? from : stretch(from, width, w, height, 4, 4 * width, 4, 4 * w);
        byte[] to = h == height ? rows : stretch(rows, height, h, w, 4 * w, 4, 4 * w, 4);
        for (int i = 0; i < to.length; i++) {
            int alpha = to[i | 3] & 255;
            if (i % 4 != 3 && alpha != 0 && alpha != 255) to[i] = (byte) Math.min(255, 255 * (to[i] & 255) / alpha);
        }
        return new Picture(w, h, to);
    }

    /** Each colour times alpha. */
    void premultiply() {
        for (int i = 0; i < pixels.length; i++) if (i % 4 != 3) pixels[i] = (byte) times(pixels[i], pixels[i | 3]);
    }

    static int times(byte colour, byte alpha) {
        int product = (colour & 255) * (alpha & 255) + 128;
        return product + (product >> 8) >> 8;
    }

    private static byte[] stretch(byte[] from, int size, int toSize, int lines, int step, int line, int toStep, int toLine) {
        byte[] to = new byte[4 * toSize * lines];
        double scale = (double) size / toSize, wide = Math.max(scale, 1), support = 3 * wide;
        for (int x = 0; x < toSize; x++) {
            double centre = (x + 0.5) * scale;
            int first = Math.max(0, (int) (centre - support + 0.5)), count = Math.min(size, (int) (centre + support + 0.5)) - first;
            double[] weights = new double[count];
            double sum = 0;
            for (int i = 0; i < count; i++) sum += weights[i] = lanczos((first + i - centre + 0.5) * (1 / wide));
            int[] whole = new int[count];
            for (int i = 0; i < count; i++) {
                double weight = weights[i] / sum * (1 << 22);
                whole[i] = (int) (weight < 0 ? weight - 0.5 : weight + 0.5);
            }
            for (int y = 0; y < lines; y++) {
                for (int channel = 0; channel < 4; channel++) {
                    int value = 1 << 21;
                    for (int i = 0; i < count; i++) value += (from[y * line + (first + i) * step + channel] & 255) * whole[i];
                    to[y * toLine + x * toStep + channel] = (byte) Math.max(0, Math.min(255, value >> 22));
                }
            }
        }
        return to;
    }

    private static double lanczos(double x) {
        return x < -3 || x >= 3 ? 0 : sinc(x) * sinc(x / 3);
    }

    private static double sinc(double x) {
        return x == 0 ? 1 : Math.sin(x * Math.PI) / (x * Math.PI);
    }

    static Picture read(InputStream file) throws IOException {
        DataInputStream in = new DataInputStream(new BufferedInputStream(file));
        for (byte b : HEAD) if (in.readByte() != b) throw new IOException("not a PNG file");
        ByteBuffer head = null;
        byte[] palette = {}, clear = {};
        ByteArrayOutputStream packed = new ByteArrayOutputStream();
        for (int kind = 0; kind != 0x49454e44; ) { // IEND
            byte[] data = new byte[in.readInt()];
            kind = in.readInt();
            in.readFully(data);
            in.readInt();
            if (kind == 0x49484452) head = ByteBuffer.wrap(data); // IHDR
            else if (kind == 0x504c5445) palette = data; // PLTE
            else if (kind == 0x74524e53) clear = data; // tRNS
            else if (kind == 0x49444154) packed.write(data); // IDAT
        }
        if (head == null) throw new IOException("a PNG file without a head");
        int width = head.getInt(0), height = head.getInt(4), depth = head.get(8), type = head.get(9);
        if (depth > 8 || head.get(12) != 0) throw new IOException("an interlaced PNG file, or one with 16 bits");
        int samples = type == 2 ? 3 : type == 4 ? 2 : type == 6 ? 4 : 1, bits = samples * depth, before = Math.max(1, bits / 8);
        byte[] line = new byte[(width * bits + 7) / 8], last = new byte[line.length], pixels = new byte[4 * width * height];
        try (DataInputStream raw = new DataInputStream(new InflaterInputStream(new ByteArrayInputStream(packed.toByteArray())))) {
            for (int y = 0; y < height; y++) {
                int filter = raw.readByte();
                raw.readFully(line);
                for (int i = 0; i < line.length; i++) {
                    int left = i < before ? 0 : line[i - before] & 255, up = last[i] & 255, corner = i < before ? 0 : last[i - before] & 255;
                    line[i] += filter == 1 ? left : filter == 2 ? up : filter == 3 ? (left + up) / 2 : filter == 4 ? paeth(left, up, corner) : 0;
                }
                for (int x = 0; x < width; x++) {
                    int to = 4 * (y * width + x), at = x * samples;
                    if (type == 3) {
                        int colour = sample(line, x, depth);
                        System.arraycopy(palette, 3 * colour, pixels, to, 3);
                        pixels[to + 3] = colour < clear.length ? clear[colour] : -1;
                        continue;
                    }
                    int grey = type == 0 ? sample(line, x, depth) : 0;
                    boolean gone = clear.length > 0;
                    for (int channel = 0; channel < 3; channel++) {
                        int value = type == 0 ? grey : line[type == 4 ? at : at + channel] & 255;
                        gone &= clear.length > 0 && value == (clear[type == 0 ? 1 : 2 * channel + 1] & 255);
                        pixels[to + channel] = (byte) (type == 0 ? value * 255 / ((1 << depth) - 1) : value);
                    }
                    pixels[to + 3] = type == 4 || type == 6 ? line[at + samples - 1] : (byte) (gone ? 0 : 255);
                }
                byte[] swap = last;
                last = line;
                line = swap;
            }
        }
        return new Picture(width, height, pixels);
    }

    private static int sample(byte[] line, int x, int depth) {
        return line[x * depth / 8] >> 8 - depth - x * depth % 8 & (1 << depth) - 1;
    }

    private static int paeth(int left, int up, int corner) {
        int a = Math.abs(up - corner), b = Math.abs(left - corner), c = Math.abs(left + up - 2 * corner);
        return a <= b && a <= c ? left : b <= c ? up : corner;
    }

    byte[] write() throws IOException {
        ByteArrayOutputStream raw = new ByteArrayOutputStream(), file = new ByteArrayOutputStream();
        try (DeflaterOutputStream out = new DeflaterOutputStream(raw, new Deflater(9))) {
            for (int y = 0; y < height; y++) {
                out.write(1); // each byte as the difference to the pixel on its left
                byte[] line = new byte[4 * width];
                for (int i = 0; i < line.length; i++) line[i] = (byte) (pixels[4 * y * width + i] - (i < 4 ? 0 : pixels[4 * y * width + i - 4]));
                out.write(line);
            }
        }
        file.write(HEAD);
        chunk(file, "IHDR", ByteBuffer.allocate(13).putInt(width).putInt(height).put(new byte[]{8, 6, 0, 0, 0}).array());
        chunk(file, "IDAT", raw.toByteArray());
        chunk(file, "IEND", new byte[0]);
        return file.toByteArray();
    }

    private static void chunk(ByteArrayOutputStream file, String kind, byte[] data) throws IOException {
        byte[] name = kind.getBytes("US-ASCII");
        CRC32 sum = new CRC32();
        sum.update(name);
        sum.update(data);
        DataOutputStream out = new DataOutputStream(file);
        out.writeInt(data.length);
        out.write(name);
        out.write(data);
        out.writeInt((int) sum.getValue());
    }
}
