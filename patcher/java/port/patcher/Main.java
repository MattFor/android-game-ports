package port.patcher;

import android.app.*;
import android.content.*;
import android.content.pm.*;
import android.graphics.*;
import android.net.Uri;
import android.os.Bundle;
import android.provider.DocumentsContract;
import android.view.*;
import android.widget.*;

import java.io.*;
import java.security.*;
import java.security.cert.CertificateException;
import java.util.*;

/** One page: the files that the player has, the build, and Android's own installer. */
public final class Main extends Activity {
    private static final String INSTALLED = "port.patcher.INSTALLED";

    private Recipe recipe;
    private File[] files;
    private TextView[] states;
    private Button go;
    private ProgressBar bar;
    private TextView note, warning;
    private File ready;
    private boolean busy, inFront;
    /** Android's question about an installation, while another app is in front: a start from the background shows nothing. */
    private Intent question;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        try {
            recipe = new Recipe(new Recipe.Host() {
                @Override
                public InputStream open(String name) throws IOException {
                    return getAssets().open(name);
                }

                @Override
                public Picture jpeg(byte[] data) throws IOException {
                    Bitmap image = BitmapFactory.decodeByteArray(data, 0, data.length);
                    if (image == null) throw new IOException("Android cannot read a JPEG file of the original");
                    java.nio.ByteBuffer pixels = java.nio.ByteBuffer.allocate(4 * image.getWidth() * image.getHeight());
                    image.copyPixelsToBuffer(pixels); // red, green, blue, alpha
                    return new Picture(image.getWidth(), image.getHeight(), pixels.array());
                }
            });
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
        ready = file("ready.apk");
        for (File old : getNoBackupFilesDir().listFiles()) if (state == null || !old.equals(ready)) old.delete();
        files = new File[recipe.inputs.size()];
        states = new TextView[files.length];

        LinearLayout page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        ScrollView scroll = new ScrollView(this);
        scroll.addView(page);
        int side = dp(24);
        scroll.setOnApplyWindowInsetsListener((view, insets) -> {
            Insets bars = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
            page.setPadding(side + bars.left, side + bars.top, side + bars.right, side + bars.bottom);
            return insets;
        });
        setContentView(scroll);

        text(page, recipe.game, 24, 0).setTypeface(Typeface.DEFAULT_BOLD);
        text(page, "Version " + recipe.versionName + ", made on this phone from the player's own copy. This app has no files of the game.", 16, 4);
        for (int i = 0; i < files.length; i++) {
            Recipe.Input input = recipe.inputs.get(i);
            text(page, input.what, 16, 24);
            states[i] = text(page, "", 14, 4);
            int number = i;
            button(page, "Choose file", view -> pick(number));
        }
        warning = text(page, "", 16, 24);
        go = button(page, "Build and install", view -> go());
        bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        page.addView(bar);
        note = text(page, "", 16, 8);
        registerReceiver(answers, new IntentFilter(INSTALLED), RECEIVER_NOT_EXPORTED);
    }

    @Override
    protected void onDestroy() {
        unregisterReceiver(answers);
        super.onDestroy();
    }

    @Override
    protected void onResume() {
        super.onResume();
        inFront = true;
        show(); // the game may be gone or updated since
        ask();
    }

    @Override
    protected void onPause() {
        inFront = false;
        super.onPause();
    }

    /** Not in the cache: Android empties that when the storage gets short, also between the choice and the build. */
    private File file(String name) {
        return new File(getNoBackupFilesDir(), name);
    }

    private void needStorage(long bytes) throws IOException {
        String problem = Words.storage(bytes, getNoBackupFilesDir().getUsableSpace());
        if (problem != null) throw new IOException(problem);
    }

    private int dp(int size) {
        return Math.round(size * getResources().getDisplayMetrics().density);
    }

    private TextView text(ViewGroup page, String words, int size, int above) {
        TextView view = new TextView(this);
        view.setText(words);
        view.setTextSize(size);
        view.setPadding(0, dp(above), 0, 0);
        page.addView(view);
        return view;
    }

    private Button button(ViewGroup page, String words, View.OnClickListener click) {
        Button button = new Button(this);
        button.setText(words);
        button.setAllCaps(false);
        button.setOnClickListener(click);
        LinearLayout.LayoutParams place = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        place.topMargin = dp(8);
        page.addView(button, place);
        return button;
    }

    private void show() {
        String problem = problem();
        warning.setText(problem);
        warning.setVisibility(problem == null ? View.GONE : View.VISIBLE);
        go.setText(ready.exists() ? "Install" : "Build and install");
        go.setEnabled(!busy && problem == null && (ready.exists() || !Arrays.asList(files).contains(null)));
        bar.setVisibility(busy ? View.VISIBLE : View.GONE);
    }

    private String problem() {
        PackageManager packages = getPackageManager();
        PackageInfo old;
        try {
            old = packages.getPackageInfo(recipe.id, PackageManager.GET_SIGNING_CERTIFICATES);
        } catch (PackageManager.NameNotFoundException e) {
            return null;
        }
        try {
            java.security.cert.X509Certificate own = Key.certificate();
            boolean ourKey = own != null && packages.hasSigningCertificate(recipe.id, own.getEncoded(), PackageManager.CERT_INPUT_RAW_X509);
            return Words.conflict(recipe.game, ourKey, old.getLongVersionCode(), recipe.versionCode, packages.resolveContentProvider(recipe.id + ".saves", 0) != null);
        } catch (GeneralSecurityException | IOException e) {
            return "Android does not show the signing key of this app: " + e.getMessage();
        }
    }

    private void pick(int number) {
        if (busy) return;
        Uri downloads = DocumentsContract.buildDocumentUri("com.android.externalstorage.documents", "primary:Download");
        try {
            startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
                    .putExtra(DocumentsContract.EXTRA_INITIAL_URI, downloads), number);
        } catch (ActivityNotFoundException e) {
            note.setText("This phone has no file picker.");
        }
    }

    @Override
    protected void onActivityResult(int number, int result, Intent data) {
        Uri uri = result == RESULT_OK && data != null ? data.getData() : null;
        if (uri == null || busy) return;
        states[number].setText("");
        files[number] = null;
        work("Checking the file…", () -> {
            Recipe.Input input = recipe.inputs.get(number);
            File copy = file("input-" + number);
            copy.delete();
            needStorage(input.size + (10 << 20));
            MessageDigest sum = Recipe.sha256();
            boolean right = false;
            try (InputStream in = getContentResolver().openInputStream(uri); OutputStream out = new DigestOutputStream(new FileOutputStream(copy), sum)) {
                right = Recipe.copy(in, out, input.size) && Recipe.hex(sum.digest()).equals(input.sha256);
            } finally {
                if (!right) copy.delete();
            }
            File found = right ? copy : null;
            runOnUiThread(() -> {
                files[number] = found;
                states[number].setText(found != null ? "This is the right file." : "This is a different file or a different version.");
            });
            return "";
        });
    }

    private void go() {
        if (ready.exists()) {
            work("Starting the installer…", this::install);
            return;
        }
        boolean gone = false;
        for (int i = 0; i < files.length; i++) {
            if (files[i].isFile()) continue;
            files[i] = null;
            states[i].setText("The copy of this file is gone. Choose the file again.");
            gone = true;
        }
        if (gone) show();
        else work("Building…", () -> {
            long size = 0;
            for (File file : files) size += file.length();
            needStorage(3 * size + (100 << 20));
            File unsigned = file("unsigned.apk"), signed = file("signed.apk");
            try {
                recipe.build(Arrays.asList(files), unsigned, percent -> runOnUiThread(() -> bar.setProgress(percent)));
                Key.sign(unsigned, signed);
                if (!signed.renameTo(ready)) throw new IOException("The finished game could not be stored.");
            } finally { // a rest would take the storage of the next try
                unsigned.delete();
                signed.delete();
            }
            for (File file : files) file.delete();
            return install();
        });
    }

    private String install() throws IOException {
        PackageInstaller installer = getPackageManager().getPackageInstaller();
        PackageInstaller.SessionParams params = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        params.setAppPackageName(recipe.id);
        params.setSize(ready.length());
        for (PackageInstaller.SessionInfo old : installer.getMySessions()) installer.abandonSession(old.getSessionId()); // each holds a copy
        int number = installer.createSession(params);
        try (PackageInstaller.Session session = installer.openSession(number)) {
            try (InputStream in = new FileInputStream(ready); OutputStream out = session.openWrite("base.apk", 0, ready.length())) {
                Recipe.copy(in, out);
                session.fsync(out);
            }
            Intent answer = new Intent(INSTALLED).setPackage(getPackageName());
            session.commit(PendingIntent.getBroadcast(this, 0, answer, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_MUTABLE).getIntentSender());
        } catch (IOException | RuntimeException e) {
            installer.abandonSession(number);
            throw e;
        }
        return null; // answer() has the next message
    }

    private final BroadcastReceiver answers = new BroadcastReceiver() {
        @Override
        public void onReceive(Context context, Intent intent) {
            answer(intent);
        }
    };

    private void ask() {
        if (question == null || !inFront) return;
        startActivity(question);
        question = null;
    }

    private void answer(Intent intent) {
        int status = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
        if (status == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            question = intent.getParcelableExtra(Intent.EXTRA_INTENT, Intent.class);
            note.setText("Android asks for a confirmation now. If Play Protect recommends a scan, there are two ways: "
                    + "the scan sends this game to Google, and \"More details\" opens the choice to install without a scan.");
            ask();
        } else if (status == PackageInstaller.STATUS_SUCCESS) {
            ready.delete();
            Arrays.fill(files, null);
            for (TextView state : states) state.setText("");
            note.setText(Words.installed(recipe.game));
        } else {
            String why = intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE);
            note.setText("Not installed" + (why == null ? "." : ": " + why));
        }
        show();
    }

    private interface Job {
        /** The message for the end, or null to keep the one that is there. */
        String run() throws IOException, GeneralSecurityException;
    }

    private void work(String doing, Job job) {
        busy = true;
        note.setText(doing);
        bar.setProgress(0);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        show();
        new Thread(() -> {
            String words;
            try {
                words = job.run();
            } catch (IOException | GeneralSecurityException | RuntimeException | OutOfMemoryError e) {
                words = e.getMessage() == null ? e.toString() : e.getMessage();
            }
            String message = words;
            runOnUiThread(() -> {
                busy = false;
                if (message != null) note.setText(message);
                getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                show();
            });
        }, "patcher-work").start();
    }
}
