package port.patcher;

final class WordsTest {
    public static void main(String[] args) throws java.io.IOException {
        check(Words.conflict("Game", true, 5, 5, true) == null, "an update must go through");
        String newer = Words.conflict("Game", true, 6, 5, true);
        check(newer.contains("newer version") && newer.contains("deletes the save"), "an older version must stop");
        String kit = Words.conflict("Game", false, 1, 5, true), none = Words.conflict("Game", false, 1, 5, false);
        for (String words : new String[]{kit, none})
            check(words.indexOf("Do not remove it yet. Android deletes the save") > 0, "the warning is missing");
        check(kit.indexOf("deletes the save") < kit.indexOf("Back up save") && kit.indexOf("Back up save") < kit.indexOf("Remove the game"), "wrong order");
        for (String words : new String[]{kit, Words.installed("Game")})
            check(words.indexOf("Start the new game once") > 0 && words.indexOf("Start the new game once") < words.indexOf("Restore save"), "a new icon has no entry before the first start");
        check(none.contains("the progress is lost") && !none.contains("Remove the game"), "a copy without a backup must not be removed");
        check(Words.installed("Game").contains("\"Clear storage\" also deletes the key"), "the key warning is missing");
        check(Words.storage(5, 5) == null && Words.storage(300 << 20, 20 << 20).contains("needs 300 MB") && Words.storage(300 << 20, 20 << 20).contains("has 20 MB"), "wrong storage message");
        java.io.InputStream five = new java.io.ByteArrayInputStream(new byte[5]), six = new java.io.ByteArrayInputStream(new byte[6]);
        java.io.OutputStream away = java.io.OutputStream.nullOutputStream();
        check(Recipe.copy(five, away, 5) && !Recipe.copy(six, away, 5), "a longer file than the original must stop");
        System.out.println("words ok");
    }

    private static void check(boolean right, String message) {
        if (!right) throw new AssertionError(message);
    }
}
