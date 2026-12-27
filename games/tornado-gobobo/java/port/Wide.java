package port;

import android.app.Activity;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** Puts the wide pictures of art.py in the place of the 720 units wide ones. */
public final class Wide {
	static final int WIDTH = 1200;

	private Wide() {}

	public static void add(Old.Atlas a, Activity activity) {
		List<String> sheets = new ArrayList<>(Arrays.asList(a.c));
		for (String line : lines(activity, "wide.txt")) {
			String[] v = line.split(",");
			if (!a.a.containsKey(v[0])) continue;
			a.a.put(v[0], new int[] {sheets.size(), 0, 0, Integer.parseInt(v[2]), Integer.parseInt(v[3])});
			sheets.add(v[1]);
		}
		a.c = sheets.toArray(new String[0]);
		a.d = a.c.length;
	}

	static List<String> lines(Activity activity, String asset) {
		List<String> all = new ArrayList<>();
		try (BufferedReader in = new BufferedReader(new InputStreamReader(activity.getAssets().open(asset), "UTF-8"))) {
			for (String line = in.readLine(); line != null; line = in.readLine()) all.add(line);
		} catch (IOException e) {
			throw new IllegalStateException(asset, e);
		}
		return all;
	}
}
