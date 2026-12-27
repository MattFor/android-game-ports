package port;

import android.content.Context;
import android.content.res.AssetFileDescriptor;
import android.media.AudioAttributes;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.media.SoundPool;
import android.util.SparseIntArray;

import java.io.File;
import java.io.IOException;
import java.util.HashMap;
import java.util.Map;

/** Effects and music. The game calls from its drawing thread, Android from the main thread. */
public final class Sound implements AudioManager.OnAudioFocusChangeListener {
    public volatile float effects = 0.5f;
    public volatile float music = 0.5f;
    private final Context context;
    private final AudioManager manager;
    private final SoundPool pool;
    private final Map<String, Integer> sounds = new HashMap<>();
    private final SparseIntArray streams = new SparseIntArray(); // the last stream of each sound
    private MediaPlayer player;
    private String track;
    private boolean wanted, paused; // what the game asked for
    private boolean away = true, focus; // what Android allows

    Sound(Context context) {
        this.context = context;
        manager = (AudioManager) context.getSystemService(Context.AUDIO_SERVICE);
        pool = new SoundPool.Builder().setMaxStreams(10).setAudioAttributes(new AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build()).build();
    }

    public synchronized int load(String file) {
        Integer known = sounds.get(file);
        if (known != null) return known;
        int id = -1;
        try (AssetFileDescriptor data = context.getAssets().openFd(file)) {
            id = pool.load(data, 1);
        } catch (IOException e) {
            // The library names some sounds that the package never had.
        }
        sounds.put(file, id);
        return id;
    }

    public synchronized void play(int id, float left, float right, int loops, float pitch) {
        stop(id);
        if (!away) streams.put(id, pool.play(id, left * effects, right * effects, 1, loops, rate(pitch)));
    }

    private static float rate(float pitch) {
        return Math.max(0.5f, Math.min(2, pitch));
    }

    public synchronized void stop(int id) { pool.stop(streams.get(id)); }
    public synchronized void pause(int id) { pool.pause(streams.get(id)); }
    public synchronized void pitch(int id, float pitch) { pool.setRate(streams.get(id), rate(pitch)); }
    public synchronized void loop(int id, boolean loop) { pool.setLoop(streams.get(id), loop ? -1 : 0); }
    public synchronized void gain(int id, float gain) { pool.setVolume(streams.get(id), gain, gain); }
    public void pauseEffects() { pool.autoPause(); }
    public void resumeEffects() { pool.autoResume(); }

    public int length(String file) {
        MediaPlayer one = open(file);
        if (one == null) return -1;
        int length = one.getDuration();
        one.release();
        return length;
    }

    private MediaPlayer open(String file) {
        MediaPlayer one = new MediaPlayer();
        try (AssetFileDescriptor data = context.getAssets().openFd(new File(file).getName())) {
            one.setDataSource(data);
            one.prepare();
            return one;
        } catch (IOException e) {
            one.release();
            return null;
        }
    }

    public synchronized void playMusic(String file, boolean loop) {
        if (!file.equals(track) || player == null) {
            if (player != null) player.release();
            player = open(file);
            track = file;
        } else {
            player.seekTo(0);
        }
        if (player != null) player.setLooping(loop);
        setMusicVolume(music);
        wanted = true;
        update();
    }

    public synchronized void stopMusic() {
        wanted = paused = false;
        update();
    }

    public synchronized void pauseMusic() {
        paused = wanted;
        wanted = false;
        update();
    }

    public synchronized void resumeMusic() {
        if (paused) wanted = true;
        paused = false;
        update();
    }

    public synchronized void rewindMusic() {
        if (player != null) player.seekTo(0);
        wanted = true;
        update();
    }

    public synchronized boolean isMusicPlaying() { return player != null && wanted; }

    public synchronized void setMusicVolume(float volume) {
        music = volume;
        if (player != null) player.setVolume(volume, volume);
    }

    private void update() {
        if (player == null) return;
        boolean play = wanted && !away && focus;
        if (play && !player.isPlaying()) player.start();
        if (!play && player.isPlaying()) player.pause();
    }

    /** The game leaves the screen or comes back. */
    synchronized void away(boolean now) {
        away = now;
        if (now) {
            pool.autoPause();
            manager.abandonAudioFocus(this);
        } else {
            focus = manager.requestAudioFocus(this, AudioManager.STREAM_MUSIC, AudioManager.AUDIOFOCUS_GAIN) == AudioManager.AUDIOFOCUS_REQUEST_GRANTED;
            pool.autoResume();
        }
        update();
    }

    /** Another app starts or ends its sound, for example a call. */
    @Override
    public synchronized void onAudioFocusChange(int change) {
        if (change == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT_CAN_DUCK) return;
        focus = change == AudioManager.AUDIOFOCUS_GAIN;
        update();
    }
}
