#!/usr/bin/env python3
# Splash + mode online untuk Flutter, Kotlin, dan Web2APK.
# Pakai: splash_mode.py <root_project> <online|offline|skip>
import json, re, sys
from pathlib import Path

ANIMS = "diam denyut zoom fade putar naik pantul flip detak goyang jatuh geser".split()
LOADERS = "bulat garis teks kosong besar".split()

HEAD = r"""
import android.app.Activity;
import android.app.Application;
import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.graphics.*;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.*;
import android.widget.*;
"""

TAIL = r"""
    @Override public boolean onCreate() {
        ((Application) getContext().getApplicationContext()).registerActivityLifecycleCallbacks(this);
        return true;
    }
    @Override public void onActivityCreated(Activity a, Bundle b) { }
    @Override public void onActivityStarted(Activity a) { }
    @Override public void onActivityStopped(Activity a) { }
    @Override public void onActivitySaveInstanceState(Activity a, Bundle b) { }
    @Override public void onActivityDestroyed(Activity a) { }
    @Override public Cursor query(Uri u, String[] p, String s, String[] a, String o) { return null; }
    @Override public String getType(Uri u) { return null; }
    @Override public Uri insert(Uri u, ContentValues v) { return null; }
    @Override public int delete(Uri u, String s, String[] a) { return 0; }
    @Override public int update(Uri u, ContentValues v, String s, String[] a) { return 0; }
}
"""

SPLASH = r"""package com.buildbot.splash;
__HEAD__
import android.graphics.drawable.GradientDrawable;
import android.animation.ValueAnimator;

public final class SplashProvider extends ContentProvider implements Application.ActivityLifecycleCallbacks {
    public static volatile boolean ready = false;
    private static final boolean WAIT_PAGE = __WAIT__;
    private boolean shown = false;

    private static int dp(Context c, float v) {
        return Math.round(v * c.getResources().getDisplayMetrics().density);
    }

    private static int alpha(int color, int a) {
        return (color & 0x00FFFFFF) | (Math.max(0, Math.min(255, a)) << 24);
    }

    // Cahaya lembut + gelombang di belakang ikon
    private static final class Glow extends View {
        final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        final int fg;
        float t;
        Glow(Context c, int fg) { super(c); this.fg = fg; }
        @Override protected void onDraw(Canvas cv) {
            float x = getWidth() / 2f, y = getHeight() / 2f;
            p.setStyle(Paint.Style.FILL);
            p.setShader(new RadialGradient(x, y, x, alpha(fg, 80), alpha(fg, 0), Shader.TileMode.CLAMP));
            cv.drawCircle(x, y, x, p);
            p.setShader(null);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(dp(getContext(), 1.5f));
            for (int i = 0; i < 3; i++) {
                float k = (t + i / 3f) % 1f;
                p.setColor(alpha(fg, (int) (110 * (1 - k))));
                cv.drawCircle(x, y, x * (0.45f + 0.55f * k), p);
            }
        }
    }

    private static final class Loader extends View {
        final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        final int fg;
        final String type;
        float t;
        Loader(Context c, int fg, String type) { super(c); this.fg = fg; this.type = type; }
        @Override protected void onDraw(Canvas cv) {
            float x = getWidth() / 2f, y = getHeight() / 2f;
            p.setStrokeCap(Paint.Cap.ROUND);
            p.setStyle(Paint.Style.STROKE);
            if (type.equals("bulat") || type.equals("besar")) {
                float r = dp(getContext(), type.equals("besar") ? 26 : 16);
                p.setStrokeWidth(dp(getContext(), type.equals("besar") ? 5 : 3));
                RectF o = new RectF(x - r, y - r, x + r, y + r);
                p.setColor(alpha(fg, 45));
                cv.drawOval(o, p);
                p.setColor(fg);
                cv.drawArc(o, t * 360f, 70f + 80f * (float) Math.sin(t * Math.PI), false, p);
            } else if (type.equals("garis")) {
                float half = dp(getContext(), 80);
                p.setStrokeWidth(dp(getContext(), 4));
                p.setColor(alpha(fg, 45));
                cv.drawLine(x - half, y, x + half, y, p);
                float s = x - half - dp(getContext(), 60) + t * (half * 2 + dp(getContext(), 60));
                p.setColor(fg);
                float a = Math.max(x - half, s), b = Math.min(x + half, s + dp(getContext(), 60));
                if (b > a) cv.drawLine(a, y, b, y, p);
            } else if (type.equals("teks")) {
                p.setStyle(Paint.Style.FILL);
                for (int i = 0; i < 3; i++) {
                    float k = (float) Math.sin((t - i * 0.15f) * Math.PI * 2);
                    p.setColor(alpha(fg, 140 + (int) (115 * k)));
                    cv.drawCircle(x + (i - 1) * dp(getContext(), 16), y - k * dp(getContext(), 5), dp(getContext(), 4), p);
                }
            }
        }
    }

    @Override public void onActivityResumed(final Activity activity) {
        if (shown || activity.getClass().getName().startsWith("com.buildbot.")) return;
        shown = true;
        final ViewGroup root = (ViewGroup) activity.getWindow().getDecorView();
        final int c1 = Color.parseColor("#__C1__");
        final int c2 = Color.parseColor("#__C2__");
        int fg = Color.parseColor("#__FG__");

        final FrameLayout screen = new FrameLayout(activity);
        screen.setClickable(true);
        screen.setBackground(new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[]{c1, c2}));
        if (android.os.Build.VERSION.SDK_INT >= 21) screen.setElevation(dp(activity, 100));

        LinearLayout box = new LinearLayout(activity);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        screen.addView(box, new FrameLayout.LayoutParams(-1, -1));

        FrameLayout stage = new FrameLayout(activity);
        final Glow glow = new Glow(activity, fg);
        stage.addView(glow, new FrameLayout.LayoutParams(-1, -1));

        FrameLayout card = new FrameLayout(activity);
        GradientDrawable glass = new GradientDrawable();
        glass.setColor(alpha(fg, 34));
        glass.setStroke(dp(activity, 1), alpha(fg, 90));
        glass.setCornerRadius(dp(activity, 32));
        card.setBackground(glass);
        ImageView icon = new ImageView(activity);
        icon.setImageDrawable(activity.getApplicationInfo().loadIcon(activity.getPackageManager()));
        card.addView(icon, new FrameLayout.LayoutParams(dp(activity, 88), dp(activity, 88), Gravity.CENTER));
        stage.addView(card, new FrameLayout.LayoutParams(dp(activity, 120), dp(activity, 120), Gravity.CENTER));
        box.addView(stage, new LinearLayout.LayoutParams(dp(activity, 240), dp(activity, 240)));

        TextView title = new TextView(activity);
        title.setText(activity.getApplicationInfo().loadLabel(activity.getPackageManager()));
        title.setTextColor(fg);
        title.setTextSize(22);
        title.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        title.setGravity(Gravity.CENTER);
        title.setPadding(dp(activity, 24), 0, dp(activity, 24), 0);
        title.setAlpha(0f);
        title.setTranslationY(dp(activity, 16));
        box.addView(title, new LinearLayout.LayoutParams(-1, -2));
        title.animate().alpha(1f).translationY(0f).setStartDelay(250).setDuration(600).start();

        final Loader loader = new Loader(activity, fg, "__LOADER__");
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(activity, 200), dp(activity, 64));
        lp.topMargin = dp(activity, 28);
        box.addView(loader, lp);

        TextView foot = new TextView(activity);
        foot.setText("Powered by @digitecid_official\n\u00a9 2026-2027");
        foot.setTextColor(alpha(fg, 200));
        foot.setTextSize(12);
        foot.setLetterSpacing(0.04f);
        foot.setLineSpacing(dp(activity, 4), 1f);
        foot.setGravity(Gravity.CENTER);
        foot.setPadding(dp(activity, 16), 0, dp(activity, 16), dp(activity, 48));
        screen.addView(foot, new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM));

        root.addView(screen, new ViewGroup.LayoutParams(-1, -1));
        animateIcon(card, "__ANIM__");

        final ValueAnimator clock = ValueAnimator.ofFloat(0f, 1f);
        clock.setDuration(1600);
        clock.setRepeatCount(ValueAnimator.INFINITE);
        clock.setInterpolator(new android.view.animation.LinearInterpolator());
        clock.addUpdateListener(new ValueAnimator.AnimatorUpdateListener() {
            @Override public void onAnimationUpdate(ValueAnimator v) {
                glow.t = loader.t = (Float) v.getAnimatedValue();
                glow.invalidate();
                loader.invalidate();
            }
        });
        clock.start();

        final long start = android.os.SystemClock.uptimeMillis();
        final Handler h = new Handler(Looper.getMainLooper());
        h.post(new Runnable() {
            @Override public void run() {
                long el = android.os.SystemClock.uptimeMillis() - start;
                if ((el < 1800 || (WAIT_PAGE && !ready)) && el < 8000) {
                    h.postDelayed(this, 100);
                    return;
                }
                screen.animate().alpha(0f).scaleX(1.08f).scaleY(1.08f).setDuration(400).withEndAction(new Runnable() {
                    @Override public void run() {
                        clock.cancel();
                        root.removeView(screen);
                    }
                }).start();
            }
        });
    }

    private void animateIcon(View v, String type) {
        Context c = v.getContext();
        android.view.animation.Animation a = null;
        int self = android.view.animation.Animation.RELATIVE_TO_SELF;
        boolean loop = false;
        if (type.equals("denyut") || type.equals("detak")) {
            a = new android.view.animation.ScaleAnimation(0.92f, 1.08f, 0.92f, 1.08f, self, 0.5f, self, 0.5f);
            loop = true;
        } else if (type.equals("zoom")) {
            a = new android.view.animation.ScaleAnimation(0.2f, 1f, 0.2f, 1f, self, 0.5f, self, 0.5f);
            a.setInterpolator(new android.view.animation.OvershootInterpolator());
        } else if (type.equals("fade")) {
            a = new android.view.animation.AlphaAnimation(0f, 1f);
        } else if (type.equals("putar")) {
            a = new android.view.animation.RotateAnimation(0f, 360f, self, 0.5f, self, 0.5f);
            a.setRepeatCount(android.view.animation.Animation.INFINITE);
        } else if (type.equals("naik")) {
            a = new android.view.animation.TranslateAnimation(0, 0, dp(c, 200), 0);
        } else if (type.equals("pantul") || type.equals("jatuh")) {
            a = new android.view.animation.TranslateAnimation(0, 0, -dp(c, 260), 0);
            if (type.equals("pantul")) a.setInterpolator(new android.view.animation.BounceInterpolator());
        } else if (type.equals("goyang")) {
            a = new android.view.animation.RotateAnimation(-12f, 12f, self, 0.5f, self, 0.5f);
            loop = true;
        } else if (type.equals("geser")) {
            a = new android.view.animation.TranslateAnimation(-dp(c, 250), 0, 0, 0);
        } else if (type.equals("flip")) {
            v.animate().rotationY(360f).setDuration(900).start();
        }
        if (a == null) return;
        if (loop) {
            a.setRepeatMode(android.view.animation.Animation.REVERSE);
            a.setRepeatCount(android.view.animation.Animation.INFINITE);
        }
        a.setDuration(type.equals("putar") ? 1200 : 700);
        v.startAnimation(a);
    }

    @Override public void onActivityPaused(Activity a) { }
__TAIL__"""

NET = r"""package com.buildbot.net;
__HEAD__
import android.net.ConnectivityManager;
import android.net.NetworkInfo;

public final class NetGuard extends ContentProvider implements Application.ActivityLifecycleCallbacks {
    private final Handler handler = new Handler(Looper.getMainLooper());
    private Activity current;
    private TextView cover;
    private final Runnable checker = new Runnable() {
        @Override public void run() {
            if (current == null) return;
            ConnectivityManager cm = (ConnectivityManager) current.getSystemService(Context.CONNECTIVITY_SERVICE);
            NetworkInfo info = cm == null ? null : cm.getActiveNetworkInfo();
            if (info != null && info.isConnected()) {
                hide();
            } else if (cover == null) {
                cover = new TextView(current);
                cover.setText("Butuh koneksi internet\n\nNyalakan data seluler atau Wi-Fi.");
                cover.setTextColor(Color.WHITE);
                cover.setTextSize(18);
                cover.setGravity(Gravity.CENTER);
                cover.setBackgroundColor(Color.rgb(17, 24, 39));
                cover.setClickable(true);
                if (android.os.Build.VERSION.SDK_INT >= 21) cover.setElevation(10000f);
                ((ViewGroup) current.getWindow().getDecorView()).addView(cover, new ViewGroup.LayoutParams(-1, -1));
            }
            handler.postDelayed(this, 2000L);
        }
    };

    private void hide() {
        if (cover != null && cover.getParent() != null) ((ViewGroup) cover.getParent()).removeView(cover);
        cover = null;
    }

    @Override public void onActivityResumed(Activity a) {
        current = a;
        handler.removeCallbacks(checker);
        handler.post(checker);
    }
    @Override public void onActivityPaused(Activity a) {
        handler.removeCallbacks(checker);
        hide();
        current = null;
    }
__TAIL__"""


def find_manifest(root):
    found = [p for p in root.rglob("src/main/AndroidManifest.xml")
             if "build" not in p.relative_to(root).parts
             and "<application" in p.read_text(encoding="utf-8", errors="ignore")]
    if not found:
        sys.exit("AndroidManifest.xml module app tidak ditemukan")

    def score(p):
        s = p.as_posix()
        return ("category.LAUNCHER" not in p.read_text(encoding="utf-8", errors="ignore"),
                not s.endswith("/app/src/main/AndroidManifest.xml"), len(s))
    return min(found, key=score)


def add_provider(manifest, pkg, cls, suffix, code):
    folder = manifest.parent / "java" / Path(*pkg.split("."))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / (cls + ".java")).write_text(code.replace("__HEAD__", HEAD).replace("__TAIL__", TAIL), encoding="utf-8")
    text = manifest.read_text(encoding="utf-8")
    name = f"{pkg}.{cls}"
    if name in text:
        return
    entry = (f'    <provider android:name="{name}" android:authorities="${{applicationId}}.{suffix}" '
             'android:exported="false" />\n    ')
    i = text.rfind("</application>")
    if i < 0:
        sys.exit("</application> tidak ditemukan")
    manifest.write_text(text[:i] + entry + text[i:], encoding="utf-8")


def main():
    root = Path(sys.argv[1])
    mode = sys.argv[2] if len(sys.argv) > 2 else "offline"
    cfg_file = root / "splash.json"
    if not cfg_file.is_file():
        cfg_file = Path("splash.json")
    has_splash = cfg_file.is_file()
    if not has_splash and mode != "online":
        return print("Tanpa splash, mode offline")
    manifest = find_manifest(root)

    if has_splash:
        cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
        for k in ("c1", "c2", "fg"):
            if not re.fullmatch(r"[0-9A-Fa-f]{6}", str(cfg.get(k, ""))):
                sys.exit("splash.json tidak valid")
        anim = cfg.get("anim") if cfg.get("anim") in ANIMS else "diam"
        loader = cfg.get("loader") if cfg.get("loader") in LOADERS else "bulat"
        web = manifest.parent / "java/com/web2apk/app/MainActivity.java"
        wait = False
        if web.is_file():
            src = web.read_text(encoding="utf-8")
            marker = "private void hideSplash() {"
            if marker in src:
                web.write_text(src.replace(marker, marker + " com.buildbot.splash.SplashProvider.ready = true;", 1), encoding="utf-8")
                wait = True
        code = SPLASH
        for k, v in {"C1": cfg["c1"], "C2": cfg["c2"], "FG": cfg["fg"], "ANIM": anim,
                     "LOADER": loader, "WAIT": "true" if wait else "false"}.items():
            code = code.replace(f"__{k}__", v)
        add_provider(manifest, "com.buildbot.splash", "SplashProvider", "buildbotsplash", code)
        print("Splash terpasang")

    if mode == "online":
        add_provider(manifest, "com.buildbot.net", "NetGuard", "buildbotnet", NET)
        text = manifest.read_text(encoding="utf-8")
        for perm in ("INTERNET", "ACCESS_NETWORK_STATE"):
            if f'android.permission.{perm}"' not in text:
                j = text.index("<application")
                text = text[:j] + f'<uses-permission android:name="android.permission.{perm}" />\n    ' + text[j:]
        manifest.write_text(text, encoding="utf-8")
        print("Mode online terpasang")


if __name__ == "__main__":
    main()
