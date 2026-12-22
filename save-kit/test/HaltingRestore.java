package port.saves;

import java.io.File;
import java.util.*;

/** Restores or recovers, and ends the JVM without any clean-up before the n-th change on disk. */
public final class HaltingRestore {
    static int left;

    public static void main(String[] args) throws Exception {
        left = Integer.parseInt(args[2]);
        SaveArchive.beforeChange = () -> {
            if (--left == 0) Runtime.getRuntime().halt(7);
        };
        SaveArchiveTest.base = new File(args[0]).toPath();
        SaveArchive archive = SaveArchiveTest.app("app.one", "a");
        if (args[1].equals("recover")) archive.recover();
        else archive.restore(new File(args[1]), () -> {});
    }
}
