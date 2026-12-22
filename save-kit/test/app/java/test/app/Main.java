package test.app;

import android.app.Activity;
import android.os.Bundle;
import android.widget.TextView;

import java.io.*;

/** Counts its starts in a preference, a file and an external file, and shows the three numbers. */
public final class Main extends Activity {
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        int prefs = getSharedPreferences("p", 0).getInt("n", 0) + 1;
        getSharedPreferences("p", 0).edit().putInt("n", prefs).commit();
        TextView view = new TextView(this);
        view.setTextSize(40);
        view.setPadding(80, 300, 0, 0);
        String text = "prefs " + prefs + " file " + count(new File(getFilesDir(), "n")) + " external " + count(new File(getExternalFilesDir(null), "n"));
        view.setText(text);
        android.util.Log.i("savekittest", text);
        setContentView(view);
    }

    private static int count(File file) {
        int n = 1;
        try (DataInputStream in = new DataInputStream(new FileInputStream(file))) {
            n = in.readInt() + 1;
        } catch (IOException ignored) {
            // First start
        }
        try (DataOutputStream out = new DataOutputStream(new FileOutputStream(file))) {
            out.writeInt(n);
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
        return n;
    }
}
