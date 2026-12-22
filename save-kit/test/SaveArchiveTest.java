package port.saves;

import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

public final class SaveArchiveTest {
    static Path base;
    static int checks;

    public static void main(String[] args) throws Exception {
        base = Files.createTempDirectory("saves");
        String saved = "data/app_x/a=1;data/cache/c=keep;data/files/save=old;data/files/sub/=;data/lib/l=keep;external/files/e=old;external/files/obb/big=keep";
        String played = "data/cache/c=keep;data/files/later=new;data/files/save=new;data/lib/l=keep;external/files/e=new;external/files/obb/big=keep";

        SaveArchive a = app("app.one", "a");
        put("a", saved);
        File zip = base.resolve("a.zip").toFile();
        a.pack(zip);
        try (ZipFile packed = new ZipFile(zip)) {
            is("skipped folder not packed", "null", "" + packed.getEntry("external/files/obb/big"));
        }
        clear("a");
        put("a", played);
        int[] stopped = {0};
        a.restore(zip, () -> stopped[0]++);
        is("round trip", saved, read("a"));
        is("game stopped once", "1", "" + stopped[0]);

        fails("another game", "another game", () -> app("app.two", "a").restore(zip, () -> {}));
        is("unchanged", saved, read("a"));

        byte[] good = Files.readAllBytes(zip.toPath());
        for (int cut : new int[]{0, 10, good.length / 2, good.length - 5}) {
            File bad = base.resolve("cut.zip").toFile();
            Files.write(bad.toPath(), Arrays.copyOf(good, cut));
            fails("cut at " + cut, "", () -> a.restore(bad, () -> {}));
        }
        File flipped = base.resolve("flip.zip").toFile();
        int wrong = 0;
        for (int i = 0; i < good.length; i++) {
            byte[] copy = good.clone();
            copy[i] ^= 0x10;
            Files.write(flipped.toPath(), copy);
            try {
                a.restore(flipped, () -> {});
            } catch (IOException | RuntimeException e) {
                if (!read("a").equals(saved)) wrong++;
                continue;
            }
            // A changed date or attribute may pass, changed content may not
            if (!read("a").equals(saved)) {
                if (wrong++ < 3) System.out.println("byte " + i + ": " + read("a"));
                clear("a");
                put("a", saved);
            }
        }
        is("one wrong byte anywhere never harms the save", "0", "" + wrong);

        for (String path : new String[]{"data/../x", "data/files/../../x", "/etc/x", "x", "data/", "other/x", "data/cache/x", "data/.port-saves/x", "data/files\\..\\x"}) {
            File evil = base.resolve("evil.zip").toFile();
            try (ZipOutputStream out = new ZipOutputStream(new FileOutputStream(evil))) {
                for (String[] e : new String[][]{{"save-backup.txt", "app=app.one\n"}, {path, "bad"}}) {
                    out.putNextEntry(new ZipEntry(e[0]));
                    if (!e[0].endsWith("/")) out.write(e[1].getBytes());
                    out.closeEntry();
                }
            }
            fails("path " + path, "", () -> a.restore(evil, () -> {}));
        }
        is("unchanged after bad files", saved, read("a"));

        // A backup from before the folder was skipped: the folder on the phone wins, also when the backup has nothing else there
        File older = base.resolve("older.zip").toFile();
        try (ZipOutputStream out = new ZipOutputStream(new FileOutputStream(older))) {
            for (String[] e : new String[][]{{"save-backup.txt", "app=app.one\n"}, {"data/files/save", "old"}, {"external/files/obb/big", "bad"}}) {
                out.putNextEntry(new ZipEntry(e[0]));
                out.write(e[1].getBytes());
                out.closeEntry();
            }
        }
        a.restore(older, () -> {});
        is("older backup", "data/cache/c=keep;data/files/save=old;data/lib/l=keep;external/files/obb/big=keep", read("a"));

        fails("empty", "no save", () -> {
            Files.createDirectories(base.resolve("n/data"));
            Files.createDirectories(base.resolve("n/external"));
            app("app.one", "n").pack(base.resolve("n.zip").toFile());
        });

        // Stop the restore at each file step: afterwards the save is all old or all new, never a mix
        // The recovery is stopped too, at a different step each time
        int steps = 0;
        for (int stop = 1; ; stop++) {
            clear("a");
            put("a", played);
            boolean ended = halting(zip.getPath(), stop);
            halting("recover", 1 + stop % 9);
            app("app.one", "a").recover();
            String now = read("a");
            if (!now.equals(played) && !now.equals(saved)) throw new AssertionError("mix after stop " + stop + ": " + now);
            if (Files.exists(base.resolve("a/data/.port-saves")) || Files.exists(base.resolve("a/external/.port-saves")))
                throw new AssertionError("waste left after stop " + stop);
            steps = stop;
            if (ended) break;
        }
        if (steps < 30) throw new AssertionError("only " + steps + " steps");
        checks++;
        System.out.println("ok, " + checks + " checks, stopped at " + (steps - 1) + " points");
    }

    /** Runs a second JVM that halts before the given change. True when it came to its end. */
    static boolean halting(String zipOrRecover, int stop) throws Exception {
        int code = new ProcessBuilder(System.getProperty("java.home") + "/bin/java", "-XX:TieredStopAtLevel=1", "-cp",
            System.getProperty("java.class.path"), "port.saves.HaltingRestore", base.toString(), zipOrRecover, "" + stop)
            .inheritIO().start().waitFor();
        if (code != 0 && code != 7) throw new AssertionError("exit " + code);
        return code == 0;
    }

    static SaveArchive app(String name, String dir) {
        Map<String, File> roots = new LinkedHashMap<>();
        roots.put("data", base.resolve(dir + "/data").toFile());
        roots.put("external", base.resolve(dir + "/external").toFile());
        return new SaveArchive(name, roots, Arrays.asList("data/cache", "data/lib", "external/cache", "external/files/obb"));
    }

    static void put(String dir, String files) throws IOException {
        for (String f : files.split(";")) {
            String[] kv = f.split("=", -1);
            Path p = base.resolve(dir).resolve(kv[0]);
            if (kv[0].endsWith("/")) Files.createDirectories(p);
            else {
                Files.createDirectories(p.getParent());
                Files.write(p, kv[1].getBytes());
            }
        }
    }

    static String read(String dir) throws IOException {
        List<String> all = new ArrayList<>();
        Path top = base.resolve(dir);
        try (java.util.stream.Stream<Path> s = Files.walk(top)) {
            for (Path p : (Iterable<Path>) s::iterator) {
                String name = top.relativize(p).toString();
                if (name.endsWith("port-saves.lock")) continue;
                if (Files.isRegularFile(p)) all.add(name + "=" + new String(Files.readAllBytes(p)));
                else if (p.toFile().list().length == 0) all.add(name + "/=");
            }
        }
        Collections.sort(all);
        return String.join(";", all);
    }

    static void clear(String dir) throws IOException {
        try (java.util.stream.Stream<Path> s = Files.walk(base.resolve(dir))) {
            for (Path p : (Iterable<Path>) s.sorted(Comparator.reverseOrder())::iterator) Files.delete(p);
        }
    }

    static void is(String what, String want, String got) {
        checks++;
        if (!want.equals(got)) throw new AssertionError(what + "\n want " + want + "\n got  " + got);
    }

    interface Action {
        void run() throws Exception;
    }

    static void fails(String what, String text, Action action) throws Exception {
        checks++;
        try {
            action.run();
        } catch (IOException | IllegalArgumentException e) {
            if (!String.valueOf(e.getMessage()).contains(text)) throw new AssertionError(what + ": " + e);
            return;
        }
        throw new AssertionError(what + " was accepted");
    }
}
