/* (c) 2026 Nandini Kalita - JobAstra. All rights reserved. See the LICENSE file.
 * Original, copyrighted work. Do not copy, re-brand or republish without
 * the author's written permission. Unauthorised copies are detected and logged. */
package in.jobastra.app;
import android.app.Activity;
import android.content.Intent;
import android.location.*;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.*;
import android.webkit.*;
import android.widget.FrameLayout;
import android.widget.Toast;
import java.io.*;

/** Shows the JobAstra pages packed in assets/. Every outside link opens in the phone's browser. */
public class MainActivity extends Activity {
  static final String HOST = "appassets.androidplatform.net";
  static final String HOME = "https://" + HOST + "/index.html";
  WebView w;

  @Override protected void onCreate(Bundle b) {
    super.onCreate(b);
    w = new WebView(this);
    frame();
    w.setBackgroundColor(0);
    WebSettings s = w.getSettings();
    s.setJavaScriptEnabled(true);
    s.setDomStorageEnabled(true);
    s.setAllowFileAccess(false);
    s.setAllowContentAccess(false);
    w.setWebViewClient(new WebViewClient() {
      @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
        Uri u = r.getUrl();
        if (!HOST.equals(u.getHost())) return null;
        String p = u.getLastPathSegment() == null ? "index.html" : u.getLastPathSegment();
        String t = p.endsWith(".json") ? "application/json" : p.endsWith(".woff2") ? "font/woff2" : "text/html";
        try { return new WebResourceResponse(t, t.startsWith("font") ? null : "utf-8", getAssets().open(p)); }
        catch (IOException e) {
          return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", null, new ByteArrayInputStream(new byte[0]));
        }
      }
      @Override public boolean shouldOverrideUrlLoading(WebView v, String url) {
        Uri u = Uri.parse(url);
        if (HOST.equals(u.getHost())) return false;
        if (!"https".equals(u.getScheme()) && !"http".equals(u.getScheme())) return true;
        Intent i = new Intent(Intent.ACTION_VIEW, u).addCategory(Intent.CATEGORY_BROWSABLE);
        // Opens the official site in a tab on top of JobAstra (Chrome Custom Tab); the cross or Back returns here.
        Bundle x = new Bundle();
        x.putBinder("android.support.customtabs.extra.SESSION", null);
        i.putExtras(x);
        i.putExtra("android.support.customtabs.extra.TOOLBAR_COLOR", 0xff0c3c96);
        i.putExtra("android.support.customtabs.extra.TITLE_VISIBILITY", 1);
        try { startActivity(i); }
        catch (Exception e) { Toast.makeText(MainActivity.this, "No browser found on this phone", Toast.LENGTH_LONG).show(); }
        return true;
      }
    });
    w.addJavascriptInterface(new Bridge(), "JA");
    if (b == null || w.restoreState(b) == null) w.loadUrl(HOME + go(getIntent()));
  }

  /** From Android 15 the app is drawn behind the status and navigation bars. This keeps the page clear of them and of the keyboard. */
  void frame() {
    final FrameLayout top = new FrameLayout(this), body = new FrameLayout(this);
    top.setBackgroundColor(getColor(R.color.top));
    body.setBackgroundColor(getColor(R.color.card));
    body.addView(w);
    top.addView(body);
    setContentView(top);
    top.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
      @Override public WindowInsets onApplyWindowInsets(View v, WindowInsets in) {
        if (Build.VERSION.SDK_INT >= 30) {
          Insets i = in.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
          top.setPadding(i.left, i.top, i.right, 0);
          body.setPadding(0, 0, 0, i.bottom);
          return WindowInsets.CONSUMED;
        }
        top.setPadding(in.getSystemWindowInsetLeft(), in.getSystemWindowInsetTop(), in.getSystemWindowInsetRight(), 0);
        body.setPadding(0, 0, 0, in.getSystemWindowInsetBottom());
        return in.consumeSystemWindowInsets();
      }
    });
    if (Build.VERSION.SDK_INT >= 35) {
      getWindow().setNavigationBarContrastEnforced(false);
      boolean night = (getResources().getConfiguration().uiMode & 0x30) == 0x20;
      int light = WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
      top.getWindowInsetsController().setSystemBarsAppearance(night ? 0 : light, light);
    }
    if (Build.VERSION.SDK_INT >= 33) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(0, new android.window.OnBackInvokedCallback() {
      @Override public void onBackInvoked() { back(); }
    });
  }

  static String go(Intent i) {
    String g = i == null ? null : i.getStringExtra("go");
    return g != null && g.matches("[a-z0-9-]{1,60}") ? "#" + g : "";
  }
  @Override protected void onNewIntent(Intent i) {
    super.onNewIntent(i);
    String g = go(i);
    if (!g.isEmpty()) w.evaluateJavascript("location.hash='" + g + "'", null);
  }

  /** What the page may ask of the app. Only the packed pages ever run in this WebView. */
  class Bridge {
    /** Saves the notification settings and the list of saved jobs. */
    @JavascriptInterface public void sync(String json) {
      Check.prefs(MainActivity.this).edit().putString("cfg", json).apply();
      boolean on = false;
      try { on = new org.json.JSONObject(json).optBoolean("on"); } catch (org.json.JSONException e) { }
      Check.plan(MainActivity.this, on);
    }
    @JavascriptInterface public boolean allowed() {
      return android.os.Build.VERSION.SDK_INT < 33 || checkSelfPermission(NOTIFY) == android.content.pm.PackageManager.PERMISSION_GRANTED;
    }
    @JavascriptInterface public void ask() {
      if (!allowed()) runOnUiThread(new Runnable() { @Override public void run() { requestPermissions(new String[]{NOTIFY}, 5); } });
      else done(true);
    }
    /** Opens the phone's own share sheet (WhatsApp, Telegram and so on). */
    @JavascriptInterface public void share(String text) {
      final Intent i = Intent.createChooser(new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text), null);
      runOnUiThread(new Runnable() { @Override public void run() { try { startActivity(i); } catch (Exception e) { } } });
    }
    /** Finds the phone's rough location once, when the user taps the button. It goes only to the page in this app. */
    @JavascriptInterface public void loc() {
      runOnUiThread(new Runnable() { @Override public void run() {
        if (checkSelfPermission(PLACE) == android.content.pm.PackageManager.PERMISSION_GRANTED) locate();
        else requestPermissions(new String[]{PLACE}, 6);
      } });
    }
    /** This app's version number, or 0 when it came from the Play Store, which updates it by itself. */
    @JavascriptInterface public int ver() {
      try {
        if ("com.android.vending".equals(getPackageManager().getInstallerPackageName(getPackageName()))) return 0;
        return getPackageManager().getPackageInfo(getPackageName(), 0).versionCode;
      } catch (Exception e) { return 0; }
    }
    void done(final boolean ok) { runOnUiThread(new Runnable() { @Override public void run() { w.evaluateJavascript("window.jaNotify&&window.jaNotify(" + ok + ")", null); } }); }
  }
  static final String NOTIFY = "android.permission.POST_NOTIFICATIONS";
  static final String PLACE = "android.permission.ACCESS_COARSE_LOCATION";
  boolean waiting;

  void placed(Location l) {
    if (!waiting) return;
    waiting = false;
    w.evaluateJavascript(l == null ? "window.jaNoLoc&&window.jaNoLoc()" : "window.jaLoc&&window.jaLoc(" + l.getLatitude() + "," + l.getLongitude() + ")", null);
  }
  /** Uses a recent known location if the phone has one, otherwise asks for a new one and waits up to 25 seconds. */
  void locate() {
    waiting = true;
    final LocationManager m = (LocationManager) getSystemService(LOCATION_SERVICE);
    if (m == null) { placed(null); return; }
    Location best = null;
    java.util.List<String> ps = m.getProviders(true);
    for (String p : ps) try {
      Location l = m.getLastKnownLocation(p);
      if (l != null && (best == null || l.getTime() > best.getTime())) best = l;
    } catch (Exception e) { }
    if (best != null && System.currentTimeMillis() - best.getTime() < 12 * 3600_000L) { placed(best); return; }
    final Location old = best;
    final LocationListener n = new LocationListener() {
      @Override public void onLocationChanged(Location l) { placed(l); try { m.removeUpdates(this); } catch (Exception e) { } }
      @Override public void onStatusChanged(String p, int s, Bundle b) { }
      @Override public void onProviderEnabled(String p) { }
      @Override public void onProviderDisabled(String p) { }
    };
    boolean asked = false;
    for (String p : ps) if (!"passive".equals(p)) try {
      m.requestLocationUpdates(p, 0, 0, n, android.os.Looper.getMainLooper());
      asked = true;
    } catch (Exception e) { }
    if (!asked) { placed(old); return; }
    w.postDelayed(new Runnable() { @Override public void run() {
      try { m.removeUpdates(n); } catch (Exception e) { }
      placed(old);
    } }, 25000);
  }
  @Override public void onRequestPermissionsResult(int c, String[] p, int[] r) {
    if (c == 6) { if (r.length > 0 && r[0] == 0) locate(); else w.evaluateJavascript("window.jaNoLoc&&window.jaNoLoc()", null); }
    if (c == 5) w.evaluateJavascript("window.jaNotify&&window.jaNotify(" + (r.length > 0 && r[0] == 0) + ")", null);
  }
  @Override protected void onSaveInstanceState(Bundle b) { super.onSaveInstanceState(b); w.saveState(b); }
  /** Android 12 and older. Newer versions use the callback above. */
  @Override public void onBackPressed() { back(); }
  void back() {
    w.evaluateJavascript("window.jaBack?window.jaBack():0", new ValueCallback<String>() {
      @Override public void onReceiveValue(String v) { if (!"1".equals(v)) finish(); }
    });
  }
  @Override protected void onDestroy() { w.destroy(); super.onDestroy(); }
}
