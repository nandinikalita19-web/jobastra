package in.jobastra.app;
import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.*;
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
    setContentView(w);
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
        catch (Exception e) { Toast.makeText(MainActivity.this, "Phone mein browser nahi mila", Toast.LENGTH_LONG).show(); }
        return true;
      }
    });
    w.addJavascriptInterface(new Bridge(), "JA");
    if (b == null || w.restoreState(b) == null) w.loadUrl(HOME + go(getIntent()));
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
  @Override public void onRequestPermissionsResult(int c, String[] p, int[] r) {
    if (c == 5) w.evaluateJavascript("window.jaNotify&&window.jaNotify(" + (r.length > 0 && r[0] == 0) + ")", null);
  }
  @Override protected void onSaveInstanceState(Bundle b) { super.onSaveInstanceState(b); w.saveState(b); }
  @Override public void onBackPressed() {
    w.evaluateJavascript("window.jaBack?window.jaBack():0", new ValueCallback<String>() {
      @Override public void onReceiveValue(String v) { if (!"1".equals(v)) finish(); }
    });
  }
  @Override protected void onDestroy() { w.destroy(); super.onDestroy(); }
}
