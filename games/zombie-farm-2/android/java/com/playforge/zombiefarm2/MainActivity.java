package com.playforge.zombiefarm2;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Insets;
import android.graphics.Rect;
import android.net.Uri;
import android.os.Bundle;
import android.util.Log;
import android.view.Display;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.Toast;
import android.window.OnBackInvokedDispatcher;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.List;
import java.util.Map;

/** Shows the built web game from the APK's own assets. The app has no INTERNET permission. */
public final class MainActivity extends Activity {
    private static final String TAG = "ZombieFarm2";
    /** Reserved by Google for files served inside an app; it never exists on the network. */
    private static final String HOST = "appassets.androidplatform.net";
    private static final int IMPORT = 1;
    private static final int EXPORT = 2;
    private static final Map<String, String> TYPES = Map.of(
            "html", "text/html", "js", "text/javascript", "css", "text/css",
            "json", "application/json", "webmanifest", "application/manifest+json",
            "png", "image/png", "gif", "image/gif", "webp", "image/webp",
            "mp3", "audio/mpeg", "wav", "audio/wav");

    private FrameLayout root;
    /** Null only while Android has taken the page away in the background. */
    private WebView web;
    private boolean resumed;
    private ValueCallback<Uri[]> importTarget;
    private String exportText;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        Window window = getWindow();
        window.setDecorFitsSystemWindows(false);
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        WindowManager.LayoutParams attributes = window.getAttributes();
        attributes.preferredDisplayModeId = fastestMode();
        window.setAttributes(attributes);

        root = new FrameLayout(this);
        // Only the keyboard makes the page smaller; the page itself keeps clear of the cutout.
        root.setOnApplyWindowInsetsListener((view, insets) -> {
            view.setPadding(0, 0, 0, insets.getInsets(WindowInsets.Type.ime()).bottom);
            return new WindowInsets.Builder(insets).setInsets(WindowInsets.Type.ime(), Insets.NONE).build();
        });
        // The farm is dragged from edge to edge: the edges belong to the game, not to the Back gesture.
        // With the bars hidden, a swipe that first shows them brings the Back gesture back.
        root.addOnLayoutChangeListener((view, left, top, right, bottom, l, t, r, b) ->
                view.setSystemGestureExclusionRects(List.of(new Rect(0, 0, right - left, bottom - top))));
        setContentView(root);
        hideBars();
        getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::back);
        openGame();
    }

    private void openGame() {
        web = new WebView(this);
        web.setBackgroundColor(getColor(R.color.farm));
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setTextZoom(100); // the system font size would break the game's panels
        web.addJavascriptInterface(new Bridge(), "ZFNative");
        web.setWebViewClient(new Client());
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> target, FileChooserParams params) {
                finishImport(null);
                importTarget = target;
                // Any type: file managers often do not know what a .json file is.
                return pick(new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*"), IMPORT);
            }
        });
        root.addView(web, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        web.loadUrl("https://" + HOST + "/index.html");
    }

    /** The highest refresh rate that the display has at its present resolution. */
    private int fastestMode() {
        Display display = getDisplay();
        Display.Mode best = display.getMode();
        for (Display.Mode mode : display.getSupportedModes()) {
            if (mode.getPhysicalWidth() == best.getPhysicalWidth()
                    && mode.getPhysicalHeight() == best.getPhysicalHeight()
                    && mode.getRefreshRate() > best.getRefreshRate()) {
                best = mode;
            }
        }
        return best.getModeId();
    }

    private void hideBars() {
        WindowInsetsController bars = getWindow().getInsetsController();
        if (bars == null) return;
        bars.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
        bars.hide(WindowInsets.Type.systemBars());
    }

    /** Back closes the game's open panel; with nothing open it leaves, as Home does. */
    private void back() {
        web.evaluateJavascript("!!(window.__zfBack && __zfBack())", handled -> {
            if (!"true".equals(handled)) moveTaskToBack(true);
        });
    }

    // onPause hides the page: the game then stops its sound and saves by itself.
    @Override
    protected void onPause() {
        resumed = false;
        web.onPause();
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        resumed = true;
        if (web == null) openGame();
        web.onResume();
    }

    @Override
    public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (focused) hideBars();
    }

    @Override
    protected void onDestroy() {
        if (web != null) {
            root.removeView(web);
            web.destroy();
        }
        super.onDestroy();
    }

    private boolean pick(Intent intent, int request) {
        try {
            startActivityForResult(intent.addCategory(Intent.CATEGORY_OPENABLE), request);
            return true;
        } catch (ActivityNotFoundException e) {
            Log.e(TAG, "no file picker", e);
            toast("This phone has no file picker.");
            if (request == IMPORT) importTarget = null;
            return false;
        }
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        Uri file = result == RESULT_OK && data != null ? data.getData() : null;
        if (request == IMPORT) {
            finishImport(file);
        } else if (request == EXPORT && file != null) {
            // Android can restart the app while the picker is open; the text is gone then.
            if (exportText == null) {
                toast("The farm was not exported. Try again.");
                return;
            }
            try (OutputStream out = getContentResolver().openOutputStream(file, "wt")) {
                out.write(exportText.getBytes(StandardCharsets.UTF_8));
                toast("Farm exported.");
            } catch (IOException | RuntimeException e) {
                Log.e(TAG, "export failed", e);
                toast("The farm was not exported: " + e.getMessage());
            }
            exportText = null;
        }
    }

    private void finishImport(Uri file) {
        if (importTarget != null) importTarget.onReceiveValue(file == null ? null : new Uri[]{file});
        importTarget = null;
    }

    private void toast(String text) {
        Toast.makeText(this, text, Toast.LENGTH_LONG).show();
    }

    private final class Client extends WebViewClient {
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            Uri url = request.getUrl();
            String path = url.getPath();
            if (!HOST.equals(url.getHost()) || path == null) return answer(403, "Forbidden", null, nothing());
            String type = TYPES.get(path.substring(path.lastIndexOf('.') + 1));
            try {
                return answer(200, "OK", type, getAssets().open("www" + path));
            } catch (IOException e) {
                return answer(404, "Not Found", null, nothing());
            }
        }

        private InputStream nothing() {
            return new ByteArrayInputStream(new byte[0]);
        }

        // The cache lives as long as the page process, so an app update never meets old files.
        private WebResourceResponse answer(int status, String reason, String type, InputStream body) {
            return new WebResourceResponse(type == null ? "application/octet-stream" : type, "utf-8",
                    status, reason, Map.of("Cache-Control", "max-age=86400"), body);
        }

        /** The Guide links to the project page: a browser opens it, never this window. */
        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            Uri url = request.getUrl();
            if (HOST.equals(url.getHost())) return false;
            if ("https".equals(url.getScheme())) {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, url));
                } catch (ActivityNotFoundException e) {
                    Log.w(TAG, "no browser", e);
                }
            }
            return true;
        }

        /** Android can take the page's process away in the background: start the game again from its save. */
        @Override
        public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
            if (detail.didCrash()) return false; // a real crash must show, not restart for ever
            root.removeView(view);
            view.destroy();
            web = null;
            if (resumed) openGame();
            return true;
        }
    }

    /** Called from public/native.js and src/nativeShell.ts, on a thread of the WebView. */
    private final class Bridge {
        private final File current = new File(getFilesDir(), "farm.json");
        private final File previous = new File(getFilesDir(), "farm.previous.json");

        @JavascriptInterface
        public String readSave(boolean old) {
            try {
                return new String(Files.readAllBytes((old ? previous : current).toPath()), StandardCharsets.UTF_8);
            } catch (IOException e) {
                return "";
            }
        }

        @JavascriptInterface
        public synchronized boolean writeSave(String text, boolean keepOld) {
            File fresh = new File(getFilesDir(), "farm.new.json");
            try (FileOutputStream out = new FileOutputStream(fresh)) {
                out.write(text.getBytes(StandardCharsets.UTF_8));
                out.getFD().sync();
            } catch (IOException e) {
                Log.e(TAG, "save copy failed", e);
                return false;
            }
            if (keepOld) current.renameTo(previous);
            return fresh.renameTo(current);
        }

        @JavascriptInterface
        public void exportSave(String text, String name) {
            runOnUiThread(() -> {
                exportText = text;
                pick(new Intent(Intent.ACTION_CREATE_DOCUMENT).setType("application/json").putExtra(Intent.EXTRA_TITLE, name), EXPORT);
            });
        }
    }
}
