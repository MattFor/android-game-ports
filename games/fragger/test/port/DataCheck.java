package port;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.stream.Stream;

import port.saves.Kit;

/** Unpack, play, back up, restore, start. run.sh runs it. */
public final class DataCheck {
    static final String[] NAMES = {"a.png", "b.plist"};
    static final Set<String> SKIP = Set.of("data/unpack", "data/files/arm32on64");
    static int unpacked;

    static void start(Path data, String stamp) throws IOException {
        Data.prepare(data.resolve("unpack"), data.resolve("files/Contents/Resources"), stamp, NAMES, name -> {
            unpacked++;
            return new ByteArrayInputStream((name + stamp).getBytes());
        });
    }

    static void is(String what, Object expected, Object found) {
        if (!expected.equals(found)) throw new AssertionError(what + ": expected " + expected + ", found " + found);
    }

    static String read(Path file) throws IOException {
        return new String(Files.readAllBytes(file));
    }

    static String list(Path folder) throws IOException {
        try (Stream<Path> files = Files.list(folder)) {
            return files.map(f -> f.getFileName() + (Files.isSymbolicLink(f) ? "@" : "")).sorted().collect(Collectors.joining(" "));
        }
    }

    public static void main(String[] args) throws Exception {
        Path base = Files.createTempDirectory("fragger"), data = Files.createDirectory(base.resolve("data"));
        Path save = data.resolve("files/Contents/Resources");
        java.io.File zip = base.resolve("save.zip").toFile();

        start(data, "1");
        is("first start", "a.png@ b.plist@", list(save));
        is("the game reads", "a.png1", read(save.resolve("a.png")));
        Files.write(save.resolve("score.dat"), "old".getBytes());

        Kit.pack(zip, data.toFile(), SKIP);
        Files.write(save.resolve("score.dat"), "new".getBytes());
        Kit.restore(zip, data.toFile(), SKIP);
        is("the restore takes the links away", "score.dat", list(save));
        is("unpacked data stays", ".stamp a.png b.plist", list(data.resolve("unpack")));

        start(data, "1");
        is("links are back", "a.png@ b.plist@ score.dat", list(save));
        is("the game reads again", "b.plist1", read(save.resolve("b.plist")));
        is("the save is the old one", "old", read(save.resolve("score.dat")));
        is("unpacked once", 2, unpacked);

        start(data, "2");
        is("an update brings new data", "a.png2", read(save.resolve("a.png")));

        // A backup of another phone, restored into a new app: no data folder, and a link to a place that is not there.
        Path other = Files.createDirectory(base.resolve("other"));
        Kit.restore(zip, other.toFile(), SKIP);
        Files.createSymbolicLink(other.resolve("files/Contents/Resources/a.png"), base.resolve("gone"));
        start(other, "2");
        is("new app", "a.png@ b.plist@ score.dat", list(other.resolve("files/Contents/Resources")));
        is("new app reads", "a.png2", read(other.resolve("files/Contents/Resources/a.png")));

        // Stopped while it unpacked: no stamp, so the next start does it again.
        Files.delete(data.resolve("unpack/.stamp"));
        Files.write(data.resolve("unpack/a.png"), new byte[0]);
        start(data, "2");
        is("cut unpacking", "a.png2", read(save.resolve("a.png")));
        System.out.println("data ok");
    }
}
