package port.patcher;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.util.*;
import java.util.zip.*;

/**
 * Builds a game from the player's own files. recipe.txt has one line for each file of the result, with tabs between the words:
 *
 * <pre>
 * file NAME stored|deflated same     INPUT ENTRY                   an old file as it is; ENTRY "*" is the whole input
 * file NAME stored|deflated delta    INPUT ENTRY DELTA SHA256      an old file, or a whole input, with changes
 * file NAME stored|deflated movie    INPUT ENTRY DELTA SHA256      an old .gfx file, unpacked, with changes
 * file NAME stored|deflated picture  INPUT ENTRY WIDTH HEIGHT PARTS [INPUT ENTRY]...  a picture from parts of old ones; INPUT "part": of ours
 * file NAME stored|deflated part     PART [TAIL]                   a file of this project, and a text after its end
 * file NAME stored|deflated own      FILE                          a small file of the recipe
 * </pre>
 * <p>
 * Before them: "game" and its name, "package", "version" with the code and the name, and "input" with SHA256, WHAT and SIZE for each file that
 * the player must have.
 */
final class Recipe {
    /** What the phone and the computer do in different ways. */
    interface Host {
        /** A file of the recipe, or under parts/ of this project. */
        InputStream open(String name) throws IOException;

        Picture jpeg(byte[] data) throws IOException;
    }

    interface Progress {
        void at(int percent);
    }

    static final class Input {
        final String sha256, what;
        final long size;

        Input(String[] words) {
            sha256 = words[1];
            what = words[2];
            size = Long.parseLong(words[3]);
        }
    }

    final List<Input> inputs = new ArrayList<>();
    String game, id, versionName;
    long versionCode;
    private final List<String[]> lines = new ArrayList<>();
    private final Host files;

    Recipe(Host files) throws IOException {
        this.files = files;
        try (BufferedReader in = text("recipe.txt")) {
            for (String line; (line = in.readLine()) != null; ) {
                String[] words = line.split("\t", -1);
                if (words[0].equals("file")) lines.add(words);
                else if (words[0].equals("input")) inputs.add(new Input(words));
                else if (words[0].equals("game")) game = words[1];
                else if (words[0].equals("package")) id = words[1];
                else if (words[0].equals("version")) {
                    versionCode = Long.parseLong(words[1]);
                    versionName = words[2];
                }
            }
        }
        if (game == null || id == null || versionName == null || inputs.isEmpty() || lines.isEmpty()) throw new IOException("an empty recipe");
    }

    private BufferedReader text(String name) throws IOException {
        return new BufferedReader(new InputStreamReader(files.open(name), StandardCharsets.UTF_8));
    }

    /** Writes the unsigned package. The inputs must be the right files: their hash is the only check of what is only copied. */
    void build(List<File> from, File to, Progress progress) throws IOException {
        List<ZipFile> zips = new ArrayList<>();
        try (Out out = new Out(new BufferedOutputStream(new FileOutputStream(to), 1 << 16))) {
            for (File file : from) zips.add(isZip(file) ? new ZipFile(file) : null);
            for (int i = 0; i < lines.size(); i++) {
                String[] line = lines.get(i);
                String name = line[1], kind = line[3];
                boolean stored = line[2].equals("stored");
                if (kind.equals("part") || kind.equals("own")) {
                    ByteArrayOutputStream data = new ByteArrayOutputStream();
                    try (InputStream in = files.open((kind.equals("part") ? "parts/" : "") + line[4])) {
                        copy(in, data);
                    }
                    if (line.length > 5) data.write(line[5].replace("\\n", "\n").getBytes(StandardCharsets.UTF_8));
                    out.add(name, stored, data.toByteArray());
                } else {
                    int input = Integer.parseInt(line[4]);
                    if (kind.equals("same") && line[5].equals("*")) out.add(name, stored, from.get(input));
                    else if (kind.equals("same")) out.add(name, stored, zips.get(input), entry(zips.get(input), line[5]));
                    else if (kind.equals("delta")) out.add(name, stored, delta(old(from.get(input), zips.get(input), line[5]), line));
                    else if (kind.equals("movie")) out.add(name, stored, delta(movie(old(from.get(input), zips.get(input), line[5])), line));
                    else if (kind.equals("picture")) out.add(name, stored, picture(from, zips, line));
                    else throw new IOException("unknown step " + kind);
                }
                progress.at(100 * (i + 1) / lines.size());
            }
        } finally {
            for (ZipFile zip : zips) if (zip != null) zip.close();
        }
    }

    private byte[] delta(byte[] old, String[] line) throws IOException {
        byte[] made;
        try (InputStream in = files.open(line[6])) {
            made = Delta.apply(old, in);
        }
        if (!hex(sha256().digest(made)).equals(line[7])) throw new IOException(line[1] + " came out wrong");
        return made;
    }

    /** A screen of Scaleform: 16 bytes, then the movie as a zlib stream. */
    static byte[] movie(byte[] gfx) throws IOException {
        ByteArrayOutputStream data = new ByteArrayOutputStream();
        data.write(gfx, 0, 16);
        copy(new InflaterInputStream(new ByteArrayInputStream(gfx, 16, gfx.length - 16)), data);
        return data.toByteArray();
    }

    private byte[] picture(List<File> from, List<ZipFile> zips, String[] line) throws IOException {
        List<Picture> pictures = new ArrayList<>();
        for (int i = 4; i < line.length; i += i == 4 ? 5 : 2) {
            if (line[i].equals("part")) {
                try (InputStream in = files.open("parts/" + line[i + 1])) {
                    pictures.add(Picture.read(in));
                }
                continue;
            }
            int input = Integer.parseInt(line[i]);
            byte[] old = old(from.get(input), zips.get(input), line[i + 1]);
            pictures.add(old[0] == (byte) 0xff ? files.jpeg(old) : Picture.read(new ByteArrayInputStream(old)));
        }
        try (BufferedReader parts = text(line[8])) {
            return Picture.draw(pictures, Integer.parseInt(line[6]), Integer.parseInt(line[7]), parts).write();
        }
    }

    private static byte[] old(File file, ZipFile zip, String name) throws IOException {
        if (name.equals("*")) return java.nio.file.Files.readAllBytes(file.toPath());
        ByteArrayOutputStream data = new ByteArrayOutputStream();
        try (InputStream in = zip.getInputStream(entry(zip, name))) {
            copy(in, data);
        }
        return data.toByteArray();
    }

    private static ZipEntry entry(ZipFile zip, String name) throws IOException {
        ZipEntry entry = zip == null ? null : zip.getEntry(name);
        if (entry == null) throw new IOException("no " + name + " in the original");
        return entry;
    }

    private static boolean isZip(File file) throws IOException {
        try (InputStream in = new FileInputStream(file)) {
            return in.read() == 'P' && in.read() == 'K' && in.read() == 3;
        }
    }

    static MessageDigest sha256() {
        try {
            return MessageDigest.getInstance("SHA-256");
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    static String hex(byte[] bytes) {
        StringBuilder text = new StringBuilder();
        for (byte b : bytes) text.append(String.format("%02x", b));
        return text.toString();
    }

    static void copy(InputStream in, OutputStream out) throws IOException {
        copy(in, out, Long.MAX_VALUE);
    }

    /** False when there is more than this; the rest is not read. */
    static boolean copy(InputStream in, OutputStream out, long most) throws IOException {
        byte[] buffer = new byte[1 << 16];
        for (int n; (n = in.read(buffer)) > 0; ) {
            if ((most -= n) < 0) return false;
            out.write(buffer, 0, n);
        }
        return true;
    }

    /** A ZIP file as Android wants it: what is not packed starts at a multiple of 4 bytes, a library at a multiple of 16 KB. */
    private static final class Out implements Closeable {
        private static final int ALIGNMENT = 0xd935; // the mark that zipalign and apksigner use too
        private final Counter counter;
        private final ZipOutputStream zip;
        private final long time = new GregorianCalendar(1981, Calendar.JANUARY, 1).getTimeInMillis();

        Out(OutputStream out) {
            counter = new Counter(out);
            zip = new ZipOutputStream(counter);
        }

        void add(String name, boolean stored, byte[] data) throws IOException {
            CRC32 sum = new CRC32();
            sum.update(data);
            start(name, stored, data.length, sum.getValue());
            zip.write(data);
            zip.closeEntry();
        }

        void add(String name, boolean stored, ZipFile from, ZipEntry entry) throws IOException {
            start(name, stored, entry.getSize(), entry.getCrc());
            try (InputStream in = from.getInputStream(entry)) {
                copy(in, zip);
            }
            zip.closeEntry();
        }

        void add(String name, boolean stored, File file) throws IOException {
            CRC32 sum = new CRC32();
            try (InputStream in = new CheckedInputStream(new FileInputStream(file), sum)) {
                byte[] buffer = new byte[1 << 16];
                while (in.read(buffer) > 0) ;
            }
            start(name, stored, file.length(), sum.getValue());
            try (InputStream in = new FileInputStream(file)) {
                copy(in, zip);
            }
            zip.closeEntry();
        }

        private void start(String name, boolean stored, long size, long sum) throws IOException {
            ZipEntry entry = new ZipEntry(name);
            entry.setTime(time);
            if (stored) {
                entry.setMethod(ZipEntry.STORED);
                entry.setSize(size);
                entry.setCrc(sum);
                int unit = name.endsWith(".so") ? 1 << 14 : 4;
                long data = counter.written + 30 + name.getBytes(StandardCharsets.UTF_8).length + 6;
                byte[] extra = new byte[6 + (int) (-data & unit - 1)];
                extra[0] = (byte) ALIGNMENT;
                extra[1] = (byte) (ALIGNMENT >> 8);
                extra[2] = (byte) (extra.length - 4);
                extra[3] = (byte) (extra.length - 4 >> 8);
                extra[4] = (byte) unit;
                extra[5] = (byte) (unit >> 8);
                entry.setExtra(extra);
            }
            zip.putNextEntry(entry);
        }

        @Override
        public void close() throws IOException {
            zip.close();
        }
    }

    private static final class Counter extends FilterOutputStream {
        long written;

        Counter(OutputStream out) {
            super(out);
        }

        @Override
        public void write(int b) throws IOException {
            out.write(b);
            written++;
        }

        @Override
        public void write(byte[] b, int off, int len) throws IOException {
            out.write(b, off, len);
            written += len;
        }
    }
}
