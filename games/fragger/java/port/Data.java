package port;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;

/** The library wants its pictures and lists as files beside its save. They lie in a folder of their own, with links in the save folder. */
final class Data {
    interface Source {
        InputStream open(String name) throws IOException;
    }

    /** Unpacks when stamp is new. The links are checked at each start: a restored save has none, because the save kit packs no link. */
    static void prepare(Path data, Path save, String stamp, String[] names, Source source) throws IOException {
        Path done = data.resolve(".stamp");
        if (!Files.exists(done) || !stamp.equals(new String(Files.readAllBytes(done), StandardCharsets.UTF_8))) {
            Files.createDirectories(data);
            Files.deleteIfExists(done);
            for (String name : names) {
                try (InputStream in = source.open(name)) {
                    Files.copy(in, data.resolve(name), StandardCopyOption.REPLACE_EXISTING);
                }
            }
            Files.write(done, stamp.getBytes(StandardCharsets.UTF_8));
        }
        Files.createDirectories(save);
        for (String name : names) {
            Path link = save.resolve(name), file = data.resolve(name);
            if (Files.isSymbolicLink(link) && Files.readSymbolicLink(link).equals(file)) continue;
            Files.deleteIfExists(link);
            Files.createSymbolicLink(link, file);
        }
    }
}
