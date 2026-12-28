package in.jobastra.app;
import android.app.*;
import android.app.job.*;
import android.content.*;
import org.json.*;
import java.io.*;
import java.net.*;
import java.text.SimpleDateFormat;
import java.util.*;

/**
 * Runs about twice a day when the user has switched notifications on.
 * 1. Reminds about saved jobs 3 days, 1 day and 0 days before the last date (works without internet).
 * 2. Looks at the JobAstra website for new jobs, job news and official notices.
 */
public class Check extends JobService {
  static final String SITE = "https://nandinikalita19-web.github.io/jobastra/";

  static void plan(Context c, boolean on) {
    JobScheduler s = (JobScheduler) c.getSystemService(Context.JOB_SCHEDULER_SERVICE);
    if (!on) { s.cancel(1); return; }
    s.schedule(new JobInfo.Builder(1, new ComponentName(c, Check.class)).setPeriodic(8 * 3600_000L).setPersisted(true).build());
  }
  static SharedPreferences prefs(Context c) { return c.getSharedPreferences("ja", MODE_PRIVATE); }

  @Override public boolean onStartJob(final JobParameters p) {
    new Thread() { @Override public void run() {
      try { reminders(Check.this); } catch (Exception e) { }
      try { news(Check.this); } catch (Exception e) { }
      jobFinished(p, false);
    } }.start();
    return true;
  }
  @Override public boolean onStopJob(JobParameters p) { return true; }

  static JSONObject cfg(Context c) throws JSONException { return new JSONObject(prefs(c).getString("cfg", "{}")); }

  static void reminders(Context c) throws Exception {
    JSONObject f = cfg(c);
    if (!f.optBoolean("on")) return;
    JSONArray a = f.optJSONArray("saved");
    if (a == null) return;
    Set<String> done = new HashSet<String>(prefs(c).getStringSet("done", new HashSet<String>()));
    SimpleDateFormat d = new SimpleDateFormat("yyyy-MM-dd", Locale.US);
    long today = d.parse(d.format(new Date())).getTime();
    for (int i = 0; i < a.length(); i++) {
      JSONObject j = a.getJSONObject(i);
      String l = j.optString("l");
      if (l.length() != 10) continue;
      long n = Math.round((d.parse(l).getTime() - today) / 864e5);
      if (n != 3 && n != 1 && n != 0) continue;
      String key = j.getString("id") + ":" + n;
      if (!done.add(key)) continue;
      String txt = n == 0 ? f.optString("today") : n == 1 ? f.optString("tom") : f.optString("left").replace("{n}", "" + n);
      show(c, j.getString("id").hashCode(), j.optString("t"), txt + " · " + j.optString("o"), j.getString("id"));
    }
    prefs(c).edit().putStringSet("done", done).apply();
  }

  static void news(Context c) throws Exception {
    JSONObject f = cfg(c);
    if (!f.optBoolean("on")) return;
    String st = f.optString("st");
    Set<String> seen = new HashSet<String>(prefs(c).getStringSet("seen", new HashSet<String>()));
    boolean first = seen.isEmpty();
    List<String[]> fresh = new ArrayList<String[]>();
    try {
      boolean firstNews = true;
      for (String k : seen) if (k.startsWith("k:")) { firstNews = false; break; }
      JSONArray ks = new JSONObject(get(SITE + "news.json")).getJSONArray("news");
      for (int i = 0; i < ks.length(); i++) {
        JSONObject n = ks.getJSONObject(i);
        if (seen.add("k:" + n.getString("id")) && !firstNews && mine(st, n.optString("s"))) fresh.add(new String[]{n.getJSONArray("t").getString(f.optInt("en")), n.getJSONArray("b").getString(f.optInt("en")), n.getString("id")});
      }
    } catch (Exception e) { }
    JSONArray jobs = new JSONObject(get(SITE + "jobs.json")).getJSONArray("jobs");
    for (int i = 0; i < jobs.length(); i++) {
      JSONObject j = jobs.getJSONObject(i);
      if (seen.add(j.getString("id")) && mine(st, j.optString("s")) && open(st, j.optJSONArray("z"))) fresh.add(new String[]{j.optString("t"), j.optString("o"), j.getString("id")});
    }
    try {
      JSONArray ns = new JSONObject(get(SITE + "notices.json")).getJSONArray("notices");
      for (int i = 0; i < ns.length(); i++) {
        JSONObject n = ns.getJSONObject(i);
        if (seen.add("n" + (n.optString("o") + n.optString("t")).hashCode()) && n.has("d") && mine(st, n.optString("s"))) fresh.add(new String[]{n.optString("t"), n.optString("o"), "home"});
      }
    } catch (Exception e) { }
    prefs(c).edit().putStringSet("seen", seen).apply();
    if (first || fresh.isEmpty()) return;
    String[] x = fresh.get(0);
    if (fresh.size() == 1) show(c, 7, x[0], x[1], x[2]);
    else show(c, 7, f.optString("newN") + ": " + fresh.size(), x[0] + ", " + fresh.get(1)[0], "home");
  }
  /** Some central jobs are only for people of certain states. */
  static boolean open(String st, JSONArray z) {
    if (z == null || st.isEmpty()) return true;
    for (int i = 0; i < z.length(); i++) if (st.equals(z.optString(i))) return true;
    return false;
  }
  static boolean mine(String st, String s) { return st.isEmpty() || st.equals(s) || "IN".equals(s); }

  static String get(String u) throws IOException {
    HttpURLConnection h = (HttpURLConnection) new URL(u).openConnection();
    h.setConnectTimeout(15000); h.setReadTimeout(20000);
    try {
      if (h.getResponseCode() != 200) throw new IOException("HTTP " + h.getResponseCode());
      ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] b = new byte[8192]; InputStream in = h.getInputStream();
      for (int n; (n = in.read(b)) > 0; ) { o.write(b, 0, n); if (o.size() > 8_000_000) throw new IOException("too big"); }
      return o.toString("UTF-8");
    } finally { h.disconnect(); }
  }

  static void show(Context c, int id, String title, String text, String go) {
    NotificationManager m = (NotificationManager) c.getSystemService(NOTIFICATION_SERVICE);
    Notification.Builder b = null;
    if (android.os.Build.VERSION.SDK_INT >= 26) try { // channels need API 26; this project is compiled against API 23
      Class<?> k = Class.forName("android.app.NotificationChannel");
      Object ch = k.getConstructor(String.class, CharSequence.class, int.class).newInstance("jobs", "JobAstra", 3);
      NotificationManager.class.getMethod("createNotificationChannel", k).invoke(m, ch);
      b = Notification.Builder.class.getConstructor(Context.class, String.class).newInstance(c, "jobs");
    } catch (Exception e) { return; }
    if (b == null) b = new Notification.Builder(c);
    Intent i = new Intent(c, MainActivity.class).putExtra("go", go).setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
    b.setSmallIcon(R.drawable.note).setColor(0xff0c3c96).setContentTitle(title).setContentText(text)
      .setStyle(new Notification.BigTextStyle().bigText(text)).setAutoCancel(true)
      .setContentIntent(PendingIntent.getActivity(c, id, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
    m.notify(id, b.build());
  }
}
