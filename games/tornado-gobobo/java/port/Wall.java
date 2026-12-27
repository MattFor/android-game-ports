package port;

import android.app.WallpaperManager;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.net.Uri;
import android.os.Build;
import android.provider.MediaStore;
import android.util.Log;
import android.view.View;
import java.io.IOException;
import java.io.OutputStream;

/** The wallpaper, the reward for a full collection: saved to the pictures of the phone without a permission. */
public final class Wall {
	private static final int ASK_SAVE = 0, NOT_SAVED = 1, SAVED_ASK_SET = 2, NOT_SET = 3, SET = 4;

	private Wall() {}

	public static void click(Old.WallPage p, View v, int picture) {
		if (v != p.d) {
			p.b.setVisibility(View.INVISIBLE);
			return;
		}
		if (p.h == ASK_SAVE) {
			p.g = BitmapFactory.decodeResource(p.getResources(), picture);
			say(p, save(p.getContentResolver(), p.g) ? SAVED_ASK_SET : NOT_SAVED);
		} else if (p.h == SAVED_ASK_SET) {
			boolean ok = true;
			try {
				WallpaperManager.getInstance(p).setBitmap(p.g);
			} catch (IOException | RuntimeException e) {
				Log.w("Port", "wallpaper: " + e);
				ok = false;
			}
			say(p, ok ? SET : NOT_SET);
		}
	}

	private static void say(Old.WallPage p, int message) {
		p.h = message;
		p.a.sendEmptyMessage(message);
	}

	private static boolean save(ContentResolver r, Bitmap b) {
		if (Build.VERSION.SDK_INT < 29) return false; // older ones need a permission for it
		ContentValues v = new ContentValues();
		v.put(MediaStore.Images.Media.DISPLAY_NAME, "gobobo_wallpaper.png");
		v.put(MediaStore.Images.Media.MIME_TYPE, "image/png");
		v.put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/Gobobo");
		Uri u = null;
		try {
			u = r.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, v);
			try (OutputStream out = r.openOutputStream(u)) {
				return b.compress(Bitmap.CompressFormat.PNG, 100, out);
			}
		} catch (IOException | RuntimeException e) {
			Log.w("Port", "wallpaper: " + e);
			if (u != null) r.delete(u, null, null);
			return false;
		}
	}
}
