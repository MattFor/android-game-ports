package port;

import android.content.Context;
import android.content.SharedPreferences;
import android.net.ConnectivityManager;
import android.net.NetworkCapabilities;
import android.widget.Toast;

import com.revo.game.GameActivity;
import com.revo.game.GameRenderer;
import com.revo.game.natives.Utils;

import java.util.HashSet;
import java.util.Set;

/** The answers of the dead store, given on the render thread after a frame. */
public final class Frame {
    private static final int PURCHASED = 2, NOT_BOUGHT = 6;

    private static boolean started;
    private static int restoreFor;
    private static boolean restore;

    public static void after() {
        if (!started && GameActivity.firstLoadingEnded) {
            started = true;
            for (String id : bought()) Utils.PurchaseResponse(0, id, PURCHASED, 0);
        }
        String id = GameRenderer.billingProductId;
        if (id != null) {
            GameRenderer.billingProductId = null;
            Set<String> all = bought();
            all.add(id);
            store().edit().putStringSet("bought", all).commit();
            Utils.PurchaseResponse(GameRenderer.cbMarketPtr, id, PURCHASED, 1);
        }
        if (restore) {
            restore = false;
            Set<String> all = bought();
            for (String each : all) Utils.PurchaseResponse(restoreFor, each, PURCHASED, 1);
            if (all.isEmpty()) Utils.PurchaseResponse(restoreFor, "", NOT_BOUGHT, 1);
            say(all.isEmpty() ? "Nothing bought yet" : "Purchases restored");
        }
    }

    /** The restore button, called from inside the game's update: the answer waits for the end of the frame. */
    public static void restore(int market) {
        restoreFor = market;
        restore = true;
    }

    /** 2: Wi-Fi, 1: another network, 0: none. */
    public static int network() {
        ConnectivityManager manager =
                (ConnectivityManager) GameActivity.selfreference.getSystemService(Context.CONNECTIVITY_SERVICE);
        NetworkCapabilities now = manager.getNetworkCapabilities(manager.getActiveNetwork());
        if (now == null) return 0;
        return now.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) ? 2 : 1;
    }

    private static void say(String text) {
        GameActivity activity = GameActivity.selfreference;
        activity.runOnUiThread(() -> Toast.makeText(activity, text, Toast.LENGTH_SHORT).show());
    }

    private static SharedPreferences store() {
        return GameActivity.selfreference.getSharedPreferences("port_store", Context.MODE_PRIVATE);
    }

    private static Set<String> bought() {
        return new HashSet<>(store().getStringSet("bought", new HashSet<>()));
    }
}
