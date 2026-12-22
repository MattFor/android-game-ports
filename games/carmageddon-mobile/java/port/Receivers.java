package port;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Intent;
import android.content.IntentFilter;

/** Android 14 wants to know who may send to a receiver. The game's one hears from the Play Store, so others may. */
public final class Receivers {
    private Receivers() {}

    public static Intent register(Activity activity, BroadcastReceiver receiver, IntentFilter filter) {
        return activity.registerReceiver(receiver, filter, 2 /* RECEIVER_EXPORTED */);
    }
}
