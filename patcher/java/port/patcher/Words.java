package port.patcher;

/** What the page says about a copy of the game that is already on the phone. */
final class Words {
    /** The game adds the entries of its icon when it starts. */
    private static final String RESTORE = "Start the new game once and close it. Then hold its icon and tap \"Restore save\".";

    private Words() {
    }

    /**
     * Why Android would refuse this copy, or null. Without this, the way out that a player finds first deletes the save.
     * ourKey: this app signed the copy on the phone. saveKit: that copy can back up its save.
     */
    static String conflict(String game, boolean ourKey, long oldVersion, long newVersion, boolean saveKit) {
        if (ourKey) {
            if (oldVersion <= newVersion) return null;
            return "A newer version of " + game + " is on this phone. Android does not replace it with an older one.\n\n"
                    + "Do not remove it. Android deletes the save together with the game.";
        }
        String start = game + " is already on this phone with a different signature, so Android cannot install this copy over it.\n\n"
                + "Do not remove it yet. Android deletes the save together with the game.\n\n";
        if (!saveKit) return start + "The copy on this phone cannot back up its save. If it is removed, the progress is lost.";
        return start + "1. Hold the icon of the game and tap \"Back up save\". Keep the file.\n2. Remove the game.\n"
                + "3. Come back here and install this copy.\n4. " + RESTORE;
    }

    static String installed(String game) {
        return game + " is installed.\n\nTo put a save back: " + RESTORE + "\n\n"
                + "Keep this app: it has the key for updates. Without the key, a new version cannot go over the old one. "
                + "\"Clear storage\" also deletes the key.";
    }

    /** Null when the storage is enough. */
    static String storage(long need, long free) {
        return free >= need ? null : "This needs " + (need >> 20) + " MB of free storage. The phone has " + (free >> 20) + " MB.";
    }
}
