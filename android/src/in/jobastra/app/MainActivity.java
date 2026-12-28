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
        try { startActivity(new Intent(Intent.ACTION_VIEW, u).addCategory(Intent.CATEGORY_BROWSABLE)); }
        catch (Exception e) { Toast.makeText(MainActivity.this, "Phone mein browser nahi mila", Toast.LENGTH_LONG).show(); }
        return true;
      }
    });
    if (b == null || w.restoreState(b) == null) w.loadUrl(HOME);
  }
  @Override protected void onSaveInstanceState(Bundle b) { super.onSaveInstanceState(b); w.saveState(b); }
  @Override public void onBackPressed() {
    w.evaluateJavascript("window.jaBack?window.jaBack():0", new ValueCallback<String>() {
      @Override public void onReceiveValue(String v) { if (!"1".equals(v)) finish(); }
    });
  }
  @Override protected void onDestroy() { w.destroy(); super.onDestroy(); }
}
