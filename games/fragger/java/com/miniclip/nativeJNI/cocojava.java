package com.miniclip.nativeJNI;

import android.content.SharedPreferences;

import port.Game;

/**
 * What the game's library asks from Android; it finds these methods by name. The calls for advertising, statistics and social networks
 * have an empty body, because the library looks them up.
 */
public final class cocojava {
    // The library waits for the answer of a shop that is gone, and gets it at once: 1, done. It counts what the player has by itself.
    private static int give(String item, int callback, int self) {
        CocoJNI.MsetInAppResponce(1, callback, self, item);
        return 1;
    }
    public static void callInAppGetJar(String item, int price, String title, int callback, int self, int bought) {
        give(item, callback, self);
        if (bought == 0) Game.game.note("+ " + title); // on the title, where no counter shows it
    }
    public static void callManagedInAppGetJar(String item, int price, String title, int callback, int self, int dialog) { give(item, callback, self); }
    public static int callInAppPurchase(String item, int callback, int self) { return give(item, callback, self); }
    public static int callInAppPurchaseManaged(String item, int callback, int self) { return give(item, callback, self); }
    public static int callInAppPurchaseRemoveAds(String item, int callback, int self) { return give(item, callback, self); }
    public static int callInAppPurchaseRemoveAdsManaged(String item, int callback, int self) { return give(item, callback, self); }
    public static int getAdsDisabled() { return 1; }

    // Sound.
    public static int preloadEffect(String file) { return Game.sound.load(file); }
    public static void unloadEffect(String file) {}
    public static void playEffect(int id) { Game.sound.play(id, Game.sound.effects, Game.sound.effects, 0, 1); }
    public static void playEffect(int id, float left, float right, int loops, float pitch) { Game.sound.play(id, left, right, loops, pitch); }
    public static void pauseEffect(int id) { Game.sound.pause(id); }
    public static void stopEffect(int id) { Game.sound.stop(id); }
    public static void setEffectPitch(int id, float pitch) { Game.sound.pitch(id, pitch); }
    public static void setEffectLooping(int id, boolean loop) { Game.sound.loop(id, loop); }
    public static void setEffectGain(int id, float gain) { Game.sound.gain(id, gain); }
    public static float getEffectsVolume() { return Game.sound.effects; }
    public static void setEffectsVolume(float volume) { Game.sound.effects = volume; }
    public static void pauseAllSounds() { Game.sound.pauseEffects(); }
    public static void resumeAllSounds() { Game.sound.resumeEffects(); }
    public static int getDurationForSound(String file) { return Game.sound.length(file); }
    public static void playBackgroundMusic(String file, boolean loop) { Game.sound.playMusic(file, loop); }
    public static void stopBackgroundMusic() { Game.sound.stopMusic(); }
    public static void pauseBackgroundMusic() { Game.sound.pauseMusic(); }
    public static void resumeBackgroundMusic() { Game.sound.resumeMusic(); }
    public static void rewindBackgroundMusic() { Game.sound.rewindMusic(); }
    public static boolean isBackgroundMusicPlaying() { return Game.sound.isMusicPlaying(); }
    public static float getBackgroundMusicVolume() { return Game.sound.music; }
    public static void setBackgroundMusicVolume(float volume) { Game.sound.setMusicVolume(volume); }
    public static void end() {}

    // Windows and other apps.
    public static void showMessageBox(int box, String title, String message, String[] buttons) { Game.game.show(box, title, message, buttons); }
    public static void hideMessageBox(int box) { Game.game.close(box); }
    public static void closeMessageBox(int box) { Game.game.close(box); }
    /** The info button of the title: it opened a web page of the studio that is gone. */
    public static void showHtmlDialog(String page, int path) { Game.game.showInfo(); }
    public static void openLink(String address) { Game.game.open(address); }
    public static void exitApplication() { Game.game.runOnUiThread(Game.game::finish); }

    // Settings of the library.
    private static SharedPreferences settings() { return Game.game.getSharedPreferences("GAME_INFO", 0); }
    public static int SharedPreferences_getInt(String key) { return settings().getInt(key, 0); }
    public static void SharedPreferences_setInt(String key, int value) { settings().edit().putInt(key, value).commit(); }
    public static String SharedPreferences_getString(String key) { return settings().getString(key, ""); }
    public static void SharedPreferences_setString(String key, String value) { settings().edit().putString(key, value).commit(); }

    // The device.
    public static int getAndroidVersion() { return android.os.Build.VERSION.SDK_INT; }
    public static String getAppVersionNumber() { return Game.game.version(); }
    public static int getAppVersionCode() { return 1; }
    public static int DeviceSupportsMultitouch() { return 1; }
    public static int getNumCores() { return 1; }
    public static boolean isSDcardPresent() { return true; }
    public static float availableMemoryOnDevice() { return 1000; }
    public static float availableMemoryOnSDcard() { return 1000; }

    /** The library asks for 40 pictures a second. The level counts its own steps now (port.c), so the screen sets the speed. */
    public static void setFPS(float rate) {}

    // Nothing behind these any more, or never used by this game.
    public static int getPendingPurchaseAmount(String item) { return 0; }
    public static void setPendingPurchaseAmount(String item, int amount) {}
    public static int getPendingPurchaseSignatureAmount() { return 0; }
    public static int callLastPendingPurchaseSignature(int callback) { return 0; }
    public static int removeLastPendingPurchaseSignature() { return 0; }
    public static String[] getPurchasedOwnedItems() { return new String[0]; }
    public static int isPurchaseOwned(String item) { return 0; }
    public static int getRecommendedPriceGetJar(int price) { return price; }
    public static int isFullVersion() { return 0; }
    public static void setFullVersion() {}
    public static void permanentlyRemoveAds() {}
    public static String getDeviceId() { return ""; }
    public static int isAppInstalled(String app) { return 0; }
    public static int getNotificationStatus() { return 0; }
    public static void updateNotificationStatus(int status) {}
    public static void setGameState(int state) {}
    public static void setClipboardText(String text) {}
    public static void flashScreen(int color) {}
    public static void vibrateForMS(int time) {}
    public static void copyAsset(String file) {}
    public static void loadTexture(String file) {}
    public static void sendEmail(String to, String subject, String text) {}
    public static void sendSMS(String text) {}
    public static void showDatePickerDialog_JNI(int year, int month, int day) {}
    public static void enableAds() {}
    public static void disableAds() {}
    public static void enableAdsWithPositionForGameplay(float x, float y, float anchorX, float anchorY) {}
    public static void enableAdsWithPositionForGameplayGivenWidth(float x, float y, float anchorX, float anchorY, float width) {}
    public static void enableAdsWithPositionForMenu(float x, float y, float anchorX, float anchorY) {}
    public static void enableAdsWithPositionForMenuGivenWidth(float x, float y, float anchorX, float anchorY, float width) {}
    public static void hideAds() {}
    public static void hideAdsInSeconds(int seconds) {}
    public static void hideHorizontalBanner() {}
    public static void showHorizontalBanner() {}
    public static void hideRotatedBanner() {}
    public static void showRotatedBanner() {}
    public static void showRotatedBanner(int side) {}
    public static void loadFullScreenAd() {}
    public static void showFullScreenAd() {}
    public static void showBigAd() {}
    public static int showChartboostAd(int kind) { return 0; }
    public static void resetAdTriggerCount() {}
    public static void pushInterstitial() {}
    public static void showInterstitialMopubView() {}
    public static void showMiniclipView() {}
    public static void showSimpleTapjoyFeatureAd() {}
    public static void showTJOfferDialog() {}
    public static void showTapJoyOffers() {}
    public static void spendTapPoints(int points) {}
    public static void enableNewsfeed() {}
    public static void disableNewsfeed() {}
    public static int Newsfeed_getNumber() { return 0; }
    public static void Newsfeed_showDialog() {}
    public static int NF_showBoard() { return 0; }
    public static int NF_showUrgentBoard() { return 0; }
    public static void NF_dismissBoard() {}
    public static void NF_setSandBox(int mode) {}
    public static void NF_setShowBadge(int show) {}
    public static void startFlurrySession(String id) {}
    public static void logFlurryEvent(String event, String[] keys, String[] values, boolean timed) {}
    public static void endFlurryTimedEvent(String event) {}
    public static void custom_logEvent(String event, String values) {}
    public static void sendGoogleEvent(String event, int value) {}
    public static void showCheckpoint(String name, int value) {}
    public static int custom_isSignedIn() { return 0; }
    public static void custom_signin(int callback, int self) {}
    public static void custom_signout(int callback, int self) {}
    public static void custom_showAchievements() {}
    public static void custom_showLeaderboard(String board) {}
    public static void custom_showLeaderboards() {}
    public static void custom_updateAchievement(String id, float part) {}
    public static void custom_updateScore(String board, int score) {}
    public static void openFeint_PostScore(String board, int score) {}
    public static void openFeint_PostScoreWithString(String board, int score, String text) {}
    public static void openFeint_UnlockAchievement(String id) {}
    public static void openFeint_UpdateAchievement(String id, float part) {}
    public static void openFeint_login() {}
    public static void openFeint_showAchievements() {}
    public static void openFeint_showDashboard() {}
    public static void openFeint_showLeaderboard(String board) {}
    public static void openFeint_showLeaderboards() {}
    public static int faceBook_isSessionValid() { return 0; }
    public static String faceBook_getAccessToken() { return ""; }
    public static void faceBook_logout() {}
    public static void faceBook_authorize(String permissions) {}
    public static void faceBook_request(String path, int object) {}
    public static void faceBook_dialog(String action, String values) {}
    public static void keyboardInput_Show(String text) {}
    public static void keyboardInput_Show_withMaxLengthLocked(String text, int length) {}
    public static void keyboardInput_Hide() {}
    public static void setKeyboardInputPosition(float x, float y, float width, float height, float anchorX, float anchorY) {}
    public static void setKeyboardInputStyle(int background, int text, float size) {}
    public static void setKeyboardInputVisible(int visible) {}
    public static void setKeyboardInputVisibleDelayed(int visible, int time) {}
    public static void setKeyboardInputText(String text) {}
    public static void setKeyboardInputSingleLine(int yes) {}
    public static void setKeyboardInputTypePassword(int yes) {}
    public static void setKeyboardInputMaxLength(int length) {}
}
