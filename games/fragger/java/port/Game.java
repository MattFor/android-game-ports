package port;

import android.app.Activity;
import android.app.Dialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.opengl.GLSurfaceView;
import android.os.Build;
import android.os.Bundle;
import android.util.SparseArray;
import android.view.DisplayCutout;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import com.miniclip.nativeJNI.CocoJNI;

import java.io.IOException;
import java.util.Locale;

import javax.microedition.khronos.egl.EGLConfig;
import javax.microedition.khronos.opengles.GL10;

/** The one screen of the game. Everything of the library runs on the drawing thread. */
public final class Game extends Activity implements GLSurfaceView.Renderer, View.OnTouchListener {
    public static Game game;
    public static Sound sound;
    private final SparseArray<Dialog> boxes = new SparseArray<>();
    private FrameLayout root;
    private GLSurfaceView view;
    private ImageView cover;
    private boolean started;
    private int pictures;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        game = this;
        sound = new Sound(this);
        root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        cover = new ImageView(this);
        cover.setImageResource(id("drawable", "default1"));
        cover.setScaleType(ImageView.ScaleType.CENTER_CROP);
        root.addView(cover);
        root.addOnLayoutChangeListener(new View.OnLayoutChangeListener() {
            @Override
            public void onLayoutChange(View v, int l, int t, int r, int b, int ol, int ot, int or, int ob) {
                root.post(() -> fit(root.getWidth(), root.getHeight()));
            }
        });
        setContentView(root);
    }

    private int id(String type, String name) {
        return getResources().getIdentifier(name, type, getPackageName());
    }

    /** The library takes its size once. After a fold or a new window size the finished picture is scaled, and touches with it. */
    private void fit(int width, int height) {
        if (view == null) {
            if (width < height && !isInMultiWindowMode()) return; // the screen has still to turn
            view = new GLSurfaceView(this);
            view.setPreserveEGLContextOnPause(true);
            view.setRenderer(this);
            view.setOnTouchListener(this);
            // The pages are made for 3:2 and wider. A 4:3 screen keeps a bar above and below.
            root.addView(view, 0, new FrameLayout.LayoutParams(width, Math.min(height, width * 2 / 3), Gravity.CENTER));
            return;
        }
        int own = view.getLayoutParams().width, tall = view.getLayoutParams().height;
        float scale = Math.min((float) width / own, (float) height / tall);
        view.setScaleX(scale);
        view.setScaleY(scale);
    }

    @Override
    public void onSurfaceCreated(GL10 gl, EGLConfig config) {
        if (!started) return;
        // Android dropped the pictures of the graphics chip, which is rare: start again, the save is on the disk.
        startActivity(Intent.makeRestartActivityTask(getComponentName()));
        System.exit(0);
    }

    @Override
    public void onSurfaceChanged(GL10 gl, int width, int height) {
        if (started) return;
        String files = getFilesDir().getAbsolutePath();
        try {
            PackageInfo info = getPackageManager().getPackageInfo(getPackageName(), 0);
            Data.prepare(getDataDir().toPath().resolve("unpack"), getFilesDir().toPath().resolve("Contents/Resources"),
                    "" + info.lastUpdateTime, getAssets().list("unpack"), name -> getAssets().open("unpack/" + name));
        } catch (IOException | PackageManager.NameNotFoundException e) {
            throw new IllegalStateException("The game's files could not be unpacked", e);
        }
        CocoJNI.MsetMainActivity(this);
        CocoJNI.MsetCountryCode(Locale.getDefault().getLanguage());
        CocoJNI.MsetAppVersionNumber(version());
        CocoJNI.MsetFilesPath(files, files);
        CocoJNI.MsetDensity(getResources().getDisplayMetrics().density);
        CocoJNI.MpreserveContext(1);
        CocoJNI.MsetIsRetina(1);
        CocoJNI.MrealDisplayInfo(width, height);
        CocoJNI.MdisplayInfo(width, height);
        float density = getResources().getDisplayMetrics().density, plan = 640f / height;
        CocoJNI.edges(Math.max(44 * density, hole()) * plan, 14 * density * plan);
        CocoJNI.MsetAPKPath(getApplicationInfo().sourceDir);
        CocoJNI.Mrun();
        started = true;
    }

    /** The width of the camera hole's strip. Both sides use it, because the phone can be turned over. */
    private int hole() {
        DisplayCutout cutout = Build.VERSION.SDK_INT < 29 ? null : getWindowManager().getDefaultDisplay().getCutout();
        return cutout == null ? 0 : Math.max(cutout.getSafeInsetLeft(), cutout.getSafeInsetRight());
    }

    @Override
    public void onDrawFrame(GL10 gl) {
        CocoJNI.Mrender();
        // The library's own first picture has black sides.
        if (++pictures == 3) runOnUiThread(() -> root.removeView(cover));
    }

    @Override
    public boolean onTouch(View v, MotionEvent event) {
        int n = event.getPointerCount(), i = event.getActionIndex(), id = event.getPointerId(i);
        float x = event.getX(i), y = event.getY(i);
        int[] ids = new int[n];
        float[] xs = new float[n], ys = new float[n];
        for (int k = 0; k < n; k++) {
            ids[k] = event.getPointerId(k);
            xs[k] = event.getX(k);
            ys[k] = event.getY(k);
        }
        switch (event.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
            case MotionEvent.ACTION_POINTER_DOWN:
                run(() -> CocoJNI.MtouchesBegin(id, x, y));
                break;
            case MotionEvent.ACTION_MOVE:
                run(() -> CocoJNI.MtouchesMove(ids, xs, ys));
                break;
            case MotionEvent.ACTION_UP:
            case MotionEvent.ACTION_POINTER_UP:
                run(() -> CocoJNI.MtouchesEnd(id, x, y));
                break;
            case MotionEvent.ACTION_CANCEL:
                run(() -> {
                    CocoJNI.cancelTouches(1);
                    for (int k = 0; k < n; k++) CocoJNI.MtouchesEnd(ids[k], xs[k], ys[k]);
                    CocoJNI.cancelTouches(0);
                });
                break;
        }
        return true;
    }

    /** Hands work to the library; nothing reaches it before it has started. */
    private void run(Runnable work) {
        if (view == null) return;
        view.queueEvent(() -> {
            if (started) work.run();
        });
    }

    @Override
    public void onBackPressed() {
        run(CocoJNI::MpressedBackButton);
    }

    @Override
    protected void onPause() {
        super.onPause();
        sound.away(true);
        run(CocoJNI::Mpause);
        if (view != null) view.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        sound.away(false);
        if (view != null) view.onResume();
        run(CocoJNI::Mresume);
    }

    /** The library cannot start twice in one process. */
    @Override
    protected void onDestroy() {
        super.onDestroy();
        System.exit(0);
    }

    public String version() {
        try {
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
        } catch (PackageManager.NameNotFoundException e) {
            throw new IllegalStateException(e);
        }
    }

    /** A link of the game, for example "More games". Without a browser nothing happens. */
    public void open(String address) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(address)));
        } catch (ActivityNotFoundException e) {
            // The game goes on.
        }
    }

    public void note(String text) {
        runOnUiThread(() -> Toast.makeText(this, text, Toast.LENGTH_SHORT).show());
    }

    /** A question of the library; it gets the number of the button. */
    public void show(int number, String title, String message, String[] buttons) {
        runOnUiThread(() -> {
            close(number);
            boxes.put(number, box(title, message, buttons, button -> run(() -> CocoJNI.MonMessageBoxButtonPressed(number, button))));
        });
    }

    public void close(int number) {
        runOnUiThread(() -> {
            if (boxes.get(number) != null) boxes.get(number).dismiss();
            boxes.remove(number);
        });
    }

    /** The info button of the title. */
    public void showInfo() {
        runOnUiThread(() -> {
            Bundle texts;
            Drawable cup;
            try {
                cup = new BitmapDrawable(getResources(), getAssets().open("port-cup.png"));
                texts = getPackageManager().getApplicationInfo(getPackageName(), PackageManager.GET_META_DATA).metaData;
            } catch (IOException | PackageManager.NameNotFoundException e) {
                throw new IllegalStateException(e);
            }
            String[] buttons = {texts.getString("port.support.text"), "OK"};
            Dialog info = box("Fragger", "Original game: Miniclip.com\n" + texts.getString("port.edition"), buttons, button -> {
                if (button == 0) Start.support();
            });
            Button support = info.findViewById(id("id", "positiveButton"));
            LinearLayout.LayoutParams place = (LinearLayout.LayoutParams) support.getLayoutParams();
            float dp = getResources().getDisplayMetrics().density;
            place.weight = 5;
            place.setMargins((int) (6 * dp), (int) (6 * dp), (int) (6 * dp), (int) (6 * dp));
            GradientDrawable plate = new GradientDrawable(); // the orange of the info button on the title
            plate.setColor(0xFFE46104);
            plate.setStroke((int) (2 * dp), 0xFF5A2300);
            plate.setCornerRadius(6 * dp);
            support.setBackground(plate);
            cup.setBounds(0, 0, (int) (39 * dp), (int) (26 * dp));
            support.setCompoundDrawables(cup, null, null, null);
            support.setCompoundDrawablePadding((int) (10 * dp));
            support.setPadding((int) (14 * dp), 0, (int) (14 * dp), 0);
            support.setMinHeight((int) (54 * dp));
            support.setAllCaps(false);
            support.setTextColor(Color.WHITE);
            support.setTypeface(Typeface.DEFAULT_BOLD);
            support.setTextSize(17);
            support.setShadowLayer(dp, 0, dp, 0xFF5A2300);
            support.setText(support.getText().toString().replace(" on Ko", " on\u00a0Ko")); // the line breaks before "on"
            support.setSingleLine(false);
            info.setOnCancelListener(null);
        });
    }

    private interface Answer {
        void button(int number);
    }

    /** A box in the game's own style. Back is the first button, which is the harmless one. */
    private Dialog box(String title, String message, String[] texts, Answer answer) {
        Dialog dialog = new Dialog(this, id("style", "Dialog"));
        dialog.setContentView(id("layout", "dialog"));
        ((TextView) dialog.findViewById(id("id", "title"))).setText(title);
        ((TextView) dialog.findViewById(id("id", "message"))).setText(message);
        String[] names = {"positiveButton", "negativeButton", "neutralButton"};
        for (int i = 0; i < names.length; i++) {
            Button button = dialog.findViewById(id("id", names[i]));
            int number = i;
            if (i >= texts.length) {
                button.setVisibility(View.GONE);
                continue;
            }
            button.setText(texts[i]);
            button.setOnClickListener(v -> {
                dialog.dismiss();
                answer.button(number);
            });
        }
        dialog.setCanceledOnTouchOutside(false);
        dialog.setOnCancelListener(d -> answer.button(0));
        dialog.show();
        Start.full(dialog.getWindow());
        return dialog;
    }
}
