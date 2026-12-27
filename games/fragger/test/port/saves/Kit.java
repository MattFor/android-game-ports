package port.saves;

import java.io.File;
import java.util.Map;
import java.util.Set;

/** Opens the save kit's archive for DataCheck. */
public final class Kit {
    public static void pack(File zip, File data, Set<String> skip) throws Exception {
        new SaveArchive("game", Map.of("data", data), skip).pack(zip);
    }

    public static void restore(File zip, File data, Set<String> skip) throws Exception {
        new SaveArchive("game", Map.of("data", data), skip).restore(zip, () -> {});
    }
}
