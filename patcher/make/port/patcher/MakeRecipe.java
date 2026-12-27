package port.patcher;

import java.awt.image.BufferedImage;
import java.io.*;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.Files;
import java.util.*;
import java.util.stream.*;
import java.util.zip.*;
import javax.imageio.ImageIO;

/**
 * Compares a finished, unsigned port with the player's own files and writes down how to make one from the other.
 * It stops when a file of the port is neither old, nor a part of this project, nor close to an old file.
 */
final class MakeRecipe {
    private static final int OWN_BYTES = 1024;
    private static final java.util.regex.Pattern SIGNATURE = java.util.regex.Pattern.compile("META-INF/(MANIFEST\\.MF|[^/]+\\.(SF|RSA|DSA|EC))");
    private final List<String> originals = new ArrayList<>();
    private final List<File> files = new ArrayList<>();
    private final List<ZipFile> zips = new ArrayList<>();
    private final Map<String, String[]> byHash = new HashMap<>(), byPixels = new HashMap<>();
    private final Map<String, List<String[]>> byName = new HashMap<>();
    private final List<String[]> wholes = new ArrayList<>();
    private final Map<String, String> parts = new HashMap<>();
    private final Map<String, String[]> drawn = new HashMap<>();
    private final List<String> lines = new ArrayList<>();
    private final Map<String, Integer> count = new TreeMap<>();
    private final Path out, partsFolder;
    private final Recipe.Host host = new Recipe.Host() {
        @Override
        public InputStream open(String name) throws IOException {
            return Files.newInputStream(name.startsWith("parts/") ? partsFolder.resolve(name.substring(6)) : out.resolve(name));
        }

        @Override
        public Picture jpeg(byte[] data) throws IOException {
            BufferedImage image = ImageIO.read(new ByteArrayInputStream(data));
            int w = image.getWidth(), h = image.getHeight();
            ByteBuffer pixels = ByteBuffer.allocate(4 * w * h);
            for (int pixel : image.getRGB(0, 0, w, h, null, 0, w)) pixels.putInt(Integer.rotateLeft(pixel, 8));
            return new Picture(w, h, pixels.array());
        }
    };
    private final List<String> refused = new ArrayList<>();
    private byte[] proxy = {};
    private String proxyName;
    private int deltas, changed, news;

    private MakeRecipe(Path out, Path partsFolder) {
        this.out = out;
        this.partsFolder = partsFolder;
    }

    public static void main(String[] args) throws IOException {
        if (args.length < 5) {
            System.err.println("MakeRecipe OUT_DIR HEAD PARTS_DIR PICTURES PORT.apk INPUT... (HEAD: the first lines, PICTURES: how port.py drew them)");
            System.exit(2);
        }
        MakeRecipe recipe = new MakeRecipe(Path.of(args[0]), Path.of(args[2]));
        recipe.lines.addAll(Files.readAllLines(Path.of(args[1])));
        for (String line : Files.readAllLines(Path.of(args[3]))) recipe.drawn.put(line.split("\t")[0], line.split("\t"));
        recipe.run(new File(args[4]), Arrays.stream(args).skip(5).map(File::new).collect(Collectors.toList()));
    }

    private void run(File port, List<File> inputs) throws IOException {
        for (File input : inputs) read(input);
        try (Stream<Path> found = Files.walk(partsFolder)) {
            for (Path part : found.filter(Files::isRegularFile).sorted().collect(Collectors.toList())) {
                byte[] data = Files.readAllBytes(part);
                String name = partsFolder.relativize(part).toString();
                parts.put(hash(data), name);
                if (name.endsWith("/libarm32proxy.so")) {
                    proxy = data;
                    proxyName = name;
                }
            }
        }
        try (ZipFile zip = new ZipFile(port)) {
            for (ZipEntry entry : Collections.list(zip.entries())) {
                String name = entry.getName();
                if (entry.isDirectory() || SIGNATURE.matcher(name).matches()) continue;
                if (name.matches(".*[\\t\\r\\n].*")) throw new IOException("a tab in the name " + name);
                step(name, entry.getMethod() == ZipEntry.STORED ? "stored" : "deflated", zip.getInputStream(entry).readAllBytes());
            }
        }
        Files.write(out.resolve("recipe.txt"), lines);
        System.out.println(count + ", new bytes in the deltas: " + news);
        Collections.sort(originals);
        Files.write(out.resolve("original.txt"), originals.stream().distinct().collect(Collectors.toList()));
        if (refused.isEmpty()) prove(port, inputs);
        if (refused.isEmpty()) return;
        refused.forEach(System.err::println);
        System.exit(1);
    }

    /** Builds the game as the phone does, and compares each file of it with the port. */
    private void prove(File port, List<File> inputs) throws IOException {
        File made = File.createTempFile("patched", ".apk", port.getAbsoluteFile().getParentFile());
        try {
            new Recipe(host).build(inputs, made, percent -> {
            });
            int equal = 0, pictures = 0, close = 0;
            try (ZipFile a = new ZipFile(port); ZipFile b = new ZipFile(made)) {
                Set<String> left = new HashSet<>();
                for (ZipEntry entry : Collections.list(b.entries())) left.add(entry.getName());
                for (ZipEntry want : Collections.list(a.entries())) {
                    String name = want.getName();
                    if (want.isDirectory() || SIGNATURE.matcher(name).matches()) continue;
                    ZipEntry have = b.getEntry(name);
                    left.remove(name);
                    if (have == null || have.getMethod() != want.getMethod()) refused.add(name + ": lost or packed differently");
                    else if (hash(a.getInputStream(want)).equals(hash(b.getInputStream(have)))) equal++;
                    else {
                        byte[] theirs = a.getInputStream(want).readAllBytes(), ours = b.getInputStream(have).readAllBytes();
                        String pixels = pixels(name, theirs);
                        if (pixels != null && pixels.equals(pixels(name, ours))) pictures++;
                        else if (pixels != null && name.endsWith(".jpg") && difference(theirs, ours) <= 3) close++;
                        else refused.add(name + ": other content");
                    }
                }
                for (String name : left) refused.add(name + ": not in the port");
            }
            System.out.println("proof: " + equal + " files are equal, " + pictures + " PNG files have the same pixels, " + close
                    + " pictures from a JPEG file differ by 3 of 255 at most, " + refused.size() + " files differ");
        } finally {
            made.delete();
        }
    }

    private void read(File file) throws IOException {
        int number = zips.size();
        String whole = hash(new FileInputStream(file));
        byHash.put(whole, new String[]{"" + number, "*"});
        originals.add(whole.substring(0, 16));
        ZipFile zip = null;
        try {
            zip = new ZipFile(file);
        } catch (ZipException e) {
            System.out.println(file.getName() + ": not a ZIP file, used as a whole");
            wholes.add(new String[]{"" + number, "*"});
        }
        files.add(file);
        zips.add(zip);
        if (zip == null) return;
        for (ZipEntry entry : Collections.list(zip.entries())) {
            if (entry.isDirectory()) continue;
            String[] place = {"" + number, entry.getName()};
            String hash = hash(zip.getInputStream(entry));
            byHash.putIfAbsent(hash, place);
            if (entry.getSize() > 64) originals.add(hash.substring(0, 16));
            byName.computeIfAbsent(base(entry.getName()), n -> new ArrayList<>()).add(place);
            if (entry.getName().endsWith(".png")) {
                String pixels = pixels(entry.getName(), zip.getInputStream(entry).readAllBytes());
                if (pixels != null) byPixels.putIfAbsent(pixels, place);
            }
        }
    }

    private void step(String name, String method, byte[] data) throws IOException {
        String part = parts.get(hash(data)), pixels = name.endsWith(".png") ? pixels(name, data) : null;
        String[] old = byHash.get(hash(data)), same = pixels == null ? null : byPixels.get(pixels);
        if (part != null) {
            add(name, method, "part", part);
        } else if (proxy.length > 0 && data.length > proxy.length && data.length < proxy.length + 256 && Arrays.equals(data, 0, proxy.length, proxy, 0, proxy.length)) {
            add(name, method, "part", proxyName, new String(data, proxy.length, data.length - proxy.length, StandardCharsets.UTF_8).replace("\n", "\\n"));
        } else if (old != null) {
            add(name, method, "same", old);
        } else if (same != null) {
            count.merge("same picture, packed again", 1, Integer::sum);
            add(name, method, "same", same);
        } else if (drawn.containsKey(name)) {
            picture(name, method, drawn.get(name));
        } else {
            delta(name, method, data);
        }
    }

    private void picture(String name, String method, String[] how) throws IOException {
        List<String> words = new ArrayList<>();
        for (String from : how[1].split("\\|"))
            words.addAll(from.startsWith("parts/") ? List.of("part", from.substring(6)) : List.of(nearest(from, 0).get(0)));
        String file = "picture-" + count.getOrDefault("picture", 0) + ".txt";
        Files.writeString(out.resolve(file), String.join("\n", Arrays.copyOfRange(how, 4, how.length)) + "\n");
        words.addAll(2, List.of(how[2], how[3], file));
        add(name, method, "picture", words.toArray(new String[0]));
    }

    private void delta(String name, String method, byte[] data) throws IOException {
        DeltaMaker best = null;
        String[] from = null;
        for (String[] old : nearest(name, data.length)) {
            DeltaMaker made = new DeltaMaker(name.endsWith(".gfx") ? Recipe.movie(bytes(old)) : bytes(old), data);
            if (best == null || made.extra < best.extra) {
                best = made;
                from = old;
            }
        }
        if (best == null || best.extra > OWN_BYTES && best.extra > data.length / 3 || best.code > data.length / 50) {
            String close = best == null ? "no old file is like it" : best.extra + " new bytes, " + best.code + " of them code";
            if (data.length <= OWN_BYTES) {
                String own = count.getOrDefault("own", 0) + ".own";
                Files.write(out.resolve(own), data);
                add(name, method, "own", own);
            } else refused.add(name + ", " + data.length + " bytes: " + close);
            return;
        }
        String file = deltas++ + ".delta";
        Files.write(out.resolve(file), best.delta);
        news += best.extra;
        if (best.extra > OWN_BYTES) System.out.println(name + ": " + data.length + " bytes, " + best.extra + " new, " + best.code + " of them code");
        add(name, method, name.endsWith(".gfx") ? "movie" : "delta", from[0], from[1], file, hash(data));
    }

    /** The old files with this name: the one in the same folder alone, else all of them. Else the inputs that are no archive. */
    private List<String[]> nearest(String name, int size) {
        List<String[]> all = byName.getOrDefault(base(name), size > OWN_BYTES ? wholes : List.of());
        for (String[] old : all) if (old[1].equals(name)) return Collections.singletonList(old);
        return all;
    }

    private byte[] bytes(String[] old) throws IOException {
        if (old[1].equals("*")) return Files.readAllBytes(files.get(Integer.parseInt(old[0])).toPath());
        ZipFile zip = zips.get(Integer.parseInt(old[0]));
        return zip.getInputStream(zip.getEntry(old[1])).readAllBytes();
    }

    private void add(String name, String method, String kind, String... rest) {
        count.merge(kind, 1, Integer::sum);
        lines.add(String.join("\t", "file", name, method, kind) + "\t" + String.join("\t", rest));
    }

    /** The name without its folder, without the mark of the translator, and without the number of a dex file. */
    private static String base(String name) {
        return name.substring(name.lastIndexOf('/') + 1).replaceFirst("^libarm32g-", "").replaceFirst("^classes\\d+\\.dex$", "classes.dex");
    }

    private static String hash(byte[] data) {
        return Recipe.hex(Recipe.sha256().digest(data));
    }

    private static String hash(InputStream data) throws IOException {
        try (data) {
            var sum = Recipe.sha256();
            Recipe.copy(data, new java.security.DigestOutputStream(OutputStream.nullOutputStream(), sum));
            return Recipe.hex(sum.digest());
        }
    }

    private static Picture read(byte[] png) {
        try {
            return Picture.read(new ByteArrayInputStream(png));
        } catch (IOException | RuntimeException e) {
            return null;
        }
    }

    private static int difference(byte[] png, byte[] other) {
        Picture a = read(png), b = read(other);
        int most = a == null || b == null || a.width != b.width || a.height != b.height ? 255 : 0;
        for (int i = 0; most < 255 && i < a.pixels.length; i++) most = Math.max(most, Math.abs((a.pixels[i] & 255) - (b.pixels[i] & 255)));
        return most;
    }

    /**
     * What a PNG file shows: its size, its pixels, its colour profile and how it stretches. Null when Picture cannot read it.
     * Android draws a resource with its colours times alpha, and the build tools round them so.
     */
    static String pixels(String name, byte[] png) {
        Picture image = read(png);
        if (image == null) return null;
        var sum = Recipe.sha256();
        sum.update(ByteBuffer.allocate(8).putInt(image.width).putInt(image.height).array());
        if (name.startsWith("res/")) image.premultiply();
        else for (int i = 0; i < image.pixels.length; i += 4) if (image.pixels[i + 3] == 0) Arrays.fill(image.pixels, i, i + 3, (byte) 0); // not seen
        sum.update(image.pixels);
        ByteBuffer in = ByteBuffer.wrap(png, 8, png.length - 8);
        while (in.remaining() >= 12) {
            int size = in.getInt(), next = in.position() + 8 + size;
            byte[] kind = new byte[4];
            in.get(kind);
            byte[] data = new byte[size];
            in.get(data);
            String chunk = new String(kind, StandardCharsets.US_ASCII);
            if (chunk.equals("npTc")) { // three addresses that Android sets itself
                Arrays.fill(data, 4, 12, (byte) 0);
                Arrays.fill(data, 28, 32, (byte) 0);
                for (int i = 32 + 4 * (data[1] + data[2]); i < data.length; i += 4) // the colours of its parts, alpha first
                    for (int c = 1; data[i] != 0 && c < 4; c++) data[i + c] = (byte) Picture.times(data[i + c], data[i]);
            }
            if (Set.of("npTc", "gAMA", "iCCP", "cHRM").contains(chunk)) sum.update(data);
            in.position(next);
            if (chunk.equals("IEND")) { // some pictures have a second file behind their end
                sum.update(in);
                break;
            }
        }
        return Recipe.hex(sum.digest());
    }
}
