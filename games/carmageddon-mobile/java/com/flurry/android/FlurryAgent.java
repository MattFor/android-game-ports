package com.flurry.android;

import java.util.Map;

/** The statistics library is gone. The game's native code looks these two methods up and calls them; they do nothing. */
public final class FlurryAgent {
    private FlurryAgent() {}
    public static void logEvent(String event) {}
    public static void logEvent(String event, Map<String, String> details) {}
}
