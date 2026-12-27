package port;

import android.app.Activity;
import android.media.MediaPlayer;
import java.util.IdentityHashMap;
import java.util.Map;

/** No sound while the game is not in front; a sound that was cut off goes on after the return. */
public final class Sound {
	private static final Map<MediaPlayer, Activity> ALL = new IdentityHashMap<>(); // players that should be heard
	private static Activity front, last;

	private Sound() {}

	public static synchronized void resume(Old.Base a) {
		front = last = a;
		if (a.x != null) a.x.b.autoResume();
		for (Map.Entry<MediaPlayer, Activity> e : ALL.entrySet()) {
			if (e.getValue() == a && !e.getKey().isPlaying()) e.getKey().start();
		}
	}

	public static synchronized void pause(Old.Base a) {
		if (front == a) front = null;
		if (a.x != null) a.x.b.autoPause();
		for (Map.Entry<MediaPlayer, Activity> e : ALL.entrySet()) {
			if (e.getValue() == a && e.getKey().isPlaying()) e.getKey().pause();
		}
	}

	public static synchronized void start(MediaPlayer p) {
		ALL.put(p, front != null ? front : last);
		if (front != null) p.start();
	}

	public static synchronized void stop(MediaPlayer p) {
		ALL.remove(p);
		if (p.isPlaying()) p.pause();
	}

	public static synchronized boolean isPlaying(MediaPlayer p) {
		return ALL.containsKey(p);
	}
}
