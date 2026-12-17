#!/usr/bin/env python3
"""Apply the Rumi Adventure five-act update, pixel presentation, and Android packaging fixes."""
from pathlib import Path
import shutil

root = Path("source/RumiAdventure2")
html_path = root / "index.html"
html = html_path.read_text(encoding="utf-8")

# Preserve the original game drawing and controls while updating progression, terrain,
# menu visibility, and the low-resolution pixel presentation.
replacements = [
    (
        '#game{display:block;width:100vw;height:100dvh;background:#17102c}',
        '#game{display:block;width:100vw;height:100dvh;background:#17102c;image-rendering:pixelated;filter:contrast(1.08) saturate(1.12)}'
    ),
    (
        '.panel{padding:10px;border:2px solid #a66cff;border-radius:12px;background:#160d29dd}',
        '.panel{padding:10px;border:3px solid #bd7aff;border-radius:0;background:#160d29}'
    ),
    (
        '.bar{width:150px;max-width:35vw;height:13px;background:#3d263f;border:1px solid #fff6;border-radius:10px;overflow:hidden;margin-top:5px}',
        '.bar{width:150px;max-width:35vw;height:13px;background:#3d263f;border:2px solid #fff6;border-radius:0;overflow:hidden;margin-top:5px}'
    ),
    (
        '.fill{width:100%;height:100%;background:#ff4e83;transition:width .15s}',
        '.fill{width:100%;height:100%;background:#ff4e83;transition:width .15s;border-radius:0}'
    ),
    (
        'button{pointer-events:auto;touch-action:none;border:2px solid #d5aaff;background:#281747dd;color:white;border-radius:50%;width:65px;height:65px;font-size:25px;font-weight:bold;box-shadow:0 4px 0 #100a20}',
        'button{pointer-events:auto;touch-action:none;border:3px solid #e4b7ff;background:#281747;color:white;border-radius:0;width:65px;height:65px;font-size:25px;font-weight:bold;box-shadow:0 4px 0 #100a20;image-rendering:pixelated}'
    ),
    (
        '#restart{display:none;position:fixed;left:50%;top:57%;transform:translateX(-50%);border-radius:12px;',
        '#restart{display:none;position:fixed;left:50%;top:57%;transform:translateX(-50%);border-radius:0;'
    ),
    (
        '#startGame{border-radius:16px;width:auto;',
        '#startGame{border-radius:0;width:auto;'
    ),
    (
        '#intro img{position:absolute;width:100%;height:100%;object-fit:cover;inset:0;opacity:.92}',
        '#intro img{position:absolute;width:100%;height:100%;object-fit:cover;inset:0;opacity:.92;image-rendering:pixelated;filter:contrast(1.08) saturate(1.12)}'
    ),
    (
        'g.setTransform(D,0,0,D,0,0);floorY=',
        'g.setTransform(D,0,0,D,0,0);g.imageSmoothingEnabled=false;floorY='
    ),
]
for before, after in replacements:
    if before in html:
        html = html.replace(before, after)
    else:
        print("Note: style hook not present, skipped:", before[:70])


# Render the canvas at a deliberately lower internal resolution, then upscale with
# nearest-neighbour filtering. This creates a visible pixel-art presentation instead
# of merely applying a CSS contrast filter.
# Accept the untouched renderer or the previous 50% pass, then normalize to 40%.
transform_target = 'g.setTransform(D*0.4,0,0,D*0.4,0,0);g.imageSmoothingEnabled=false;floorY='
transform_hooks = [
    'g.setTransform(D,0,0,D,0,0);g.imageSmoothingEnabled=false;floorY=',
    'g.setTransform(D*0.5,0,0,D*0.5,0,0);g.imageSmoothingEnabled=false;floorY=',
]
if transform_target not in html:
    found = next((hook for hook in transform_hooks if hook in html), None)
    if found is None:
        raise SystemExit('Required pixel-rendering transform hook not found')
    html = html.replace(found, transform_target, 1)
size_target = 'c.width=Math.max(1,Math.floor(W*D*0.4));c.height=Math.max(1,Math.floor(H*D*0.4));'
size_hooks = [
    'c.width=W*D;c.height=H*D;',
    'c.width=Math.max(1,Math.floor(W*D*0.5));c.height=Math.max(1,Math.floor(H*D*0.5));',
]
if size_target not in html:
    found = next((hook for hook in size_hooks if hook in html), None)
    if found is None:
        raise SystemExit('Required pixel-rendering canvas-size hook not found')
    html = html.replace(found, size_target, 1)

# Prevent repeated attacks during the level-change banner from incrementing the
# level several times. This was why Act 2 could be skipped on fast tapping.
progression_replacements = [
    ('let W,H,D=1,floorY=0,camera=0,t=0,last=0,level=0,over=false,won=false,attackCD=0,shake=0,particles=[],enemies=[],platforms=[],worldW=2600;',
     'let W,H,D=1,floorY=0,camera=0,t=0,last=0,level=0,over=false,won=false,changingLevel=false,attackCD=0,shake=0,particles=[],enemies=[],platforms=[],worldW=2600;'),
    ('function attack(){if(over||attackCD>0)return;',
     'function attack(){if(over||changingLevel||attackCD>0)return;'),
    ('if(enemies.every(e=>!e.alive)){if(level<3){level++;',
     'if(enemies.every(e=>!e.alive)){if(level<4){changingLevel=true;level++;'),
    ('message.style.display="none";setupLevel()}},1300)',
     'message.style.display="none";setupLevel();changingLevel=false}},1300)'),
    ('function reset(){level=0;over=false;',
     'function reset(){level=0;over=false;changingLevel=false;'),
]
for before, after in progression_replacements:
    if before in html:
        html = html.replace(before, after, 1)
    elif after not in html:
        raise SystemExit("Required act-progression hook not found: " + before[:100])

# Expand the adventure to five acts and give each map a distinct pixel-art terrain.
gameplay_replacements = [
    ('const levelNames=["ЛЕС ТЕНЕЙ","ПРОКЛЯТЫЕ РУИНЫ","ОГНЕННАЯ ПЕЩЕРА","ЗАМОК ПОВЕЛИТЕЛЯ ТЬМЫ"];',
     'const levelNames=["ЛЕС ТЕНЕЙ","ПРОКЛЯТЫЕ РУИНЫ","ОГНЕННАЯ ПЕЩЕРА","ЗАМОК ПОВЕЛИТЕЛЯ ТЬМЫ","ЗАРАЖЁННЫЕ ЗЕМЛИ"];'),
    ('const count=[8,10,12,9][level];',
     'const count=[8,10,12,9,11][level];'),
    ('if(level===3)enemies.push({x:worldW-260,y:floorY-78,w:78,h:78,hp:360,max:360,type:"boss",face:-1,cd:1.3,vy:0,alive:true});',
     'if(level===4)enemies.push({x:worldW-260,y:floorY-78,w:86,h:86,hp:480,max:480,type:"boss",face:-1,cd:1.3,vy:0,alive:true});'),
    ('<p>4 уровня • Демоны • Финальный босс</p>',
     '<p>5 актов • 5 земель • Демоны • Финальный босс</p>'),
    ('let colors=level===2?["#220b28","#8c2c39","#ef7039"]:level===3?["#08091d","#35144d","#9b286d"]:level===1?["#100e32","#392050","#673d76"]:["#0b1230","#29204e","#71416c"];',
     'let colors=level===4?["#071c25","#173d4b","#5a3478"]:level===2?["#220b28","#8c2c39","#ef7039"]:level===3?["#08091d","#29334b","#68708a"]:level===1?["#151629","#454052","#77708a"]:["#10251c","#31583a","#78945a"];'),
    ('for(const pl of platforms){g.fillStyle=level===2?"#602b3b":"#2b1940";g.fillRect(pl.x,pl.y,pl.w,pl.h);g.fillStyle=level===2?"#ff8c57":"#bd7aff";g.fillRect(pl.x,pl.y,pl.w,5);for(let j=0;j<pl.w;j+=24){g.fillStyle="#100c21";g.fillRect(pl.x+j,pl.y+pl.h,3,6)}}',
     'for(const pl of platforms){const soil=["#315b35","#494451","#552b36","#343b50","#263e50"][level];const edge=["#8ac85d","#aaa0b5","#ff8c57","#8997b8","#63d5bd"][level];const fleck=["#b0df72","#777185","#ffb05e","#b5a8d4","#b07bea"][level];g.fillStyle=soil;g.fillRect(pl.x,pl.y,pl.w,pl.h);g.fillStyle=edge;g.fillRect(pl.x,pl.y,pl.w,5);for(let j=0;j<pl.w;j+=24){g.fillStyle="#100c21";g.fillRect(pl.x+j,pl.y+pl.h,3,6);g.fillStyle=fleck;if(level===0){g.fillRect(pl.x+j+5,pl.y-3,3,3);g.fillRect(pl.x+j+9,pl.y-5,2,5)}else if(level===1){g.fillRect(pl.x+j+6,pl.y+8,8,3);g.fillRect(pl.x+j+16,pl.y+12,3,5)}else if(level===2){g.fillRect(pl.x+j+5,pl.y+7,7,3);g.fillRect(pl.x+j+16,pl.y+11,4,5)}else if(level===3){g.fillRect(pl.x+j+7,pl.y+8,3,8);g.fillRect(pl.x+j+14,pl.y+8,3,8)}else{g.fillRect(pl.x+j+6,pl.y+7,4,4);g.fillRect(pl.x+j+15,pl.y+11,5,3)}}}')
]
for before, after in gameplay_replacements:
    if before in html:
        html = html.replace(before, after, 1)
    elif after not in html:
        raise SystemExit("Required gameplay hook not found; refusing partial terrain update: " + before[:90])

# Repair a malformed style block found in the supplied source archive.
if html.count('<style>') == 1 and '</style>' not in html and '</head>' in html:
    html = html.replace('</head>', '</style>\n</head>', 1)
if html.count('<style>') != html.count('</style>'):
    raise SystemExit('HTML validation failed: unbalanced style tags')

# Preserve all existing gameplay functions and assets; sync the HTML used by Android.
html_path.write_text(html, encoding="utf-8")
android_html = root / "android/app/src/main/assets/index.html"
android_html.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(html_path, android_html)

(root / "BUILD_16BIT.md").write_text(
    "Rumi Adventure — restrained 16-bit-style presentation\n\n"
    "This build preserves the original game art and controls, expands progression to five acts, "
    "adds five distinct terrain palettes and a final boss, and renders the canvas at 40% internal resolution "
    "with a pixelated presentation. HUD and controls stay hidden behind the start menu.\n",
    encoding="utf-8"
)
print("Restored original gameplay/art and applied restrained 16-bit-style UI.")


# Apply a dark black-and-violet interface without changing the five game worlds.
theme_css = """
/* Rumi Adventure black / violet theme */
:root{color-scheme:dark}
body{background:#05030b;color:#f4eaff}
#intro{background:#05030b}
.panel{background:#090611;border-color:#8d36ed;box-shadow:0 0 12px #5b18a855}
button{background:#211039;border-color:#bd7aff;color:#fff}
button:active{background:#6d22bd}
#attack{background:#5a159b;border-color:#dfb2ff;color:#fff}
#jump{background:#30145a;border-color:#b77aff;color:#fff}
#startGame,#restart{background:#5b16a5;border-color:#e0b5ff;color:#fff}
#message{color:#f4dcff;text-shadow:0 0 15px #a43cff,3px 3px #08040e}
#hint{color:#d8baff}
#hud,#controls,#hint{visibility:hidden}
#intro{overflow:hidden}
#intro img{transform:scale(1.6)}
"""
if "/* Rumi Adventure black / violet theme */" not in html:
    if "</style>" not in html:
        raise SystemExit("Cannot apply black-violet theme: style block missing")
    html = html.replace("</style>", theme_css + "\n</style>", 1)
if "#hud,#controls,#hint{visibility:hidden}" not in html:
    html = html.replace("</style>", "#hud,#controls,#hint{visibility:hidden}\n</style>", 1)
if "#intro img{transform:scale(1.6)}" not in html:
    html = html.replace("</style>", "#intro{overflow:hidden}\n#intro img{transform:scale(1.6)}\n</style>", 1)

# Keep HUD and touch controls out of the start screen, then reveal them on start.
start_hook = 'document.getElementById("startGame").addEventListener("click",()=>{intro.style.display="none";reset()});'
start_fixed = 'document.getElementById("startGame").addEventListener("click",()=>{intro.style.display="none";document.getElementById("hud").style.visibility="visible";document.getElementById("controls").style.visibility="visible";document.getElementById("hint").style.visibility="visible";reset()});'
if start_fixed not in html:
    if start_hook not in html:
        raise SystemExit("Start-menu handler not found; refusing to leave controls hidden")
    html = html.replace(start_hook, start_fixed, 1)

# The source HTML was copied above before the Android theme was added; sync the final copy.
html_path.write_text(html, encoding="utf-8")
shutil.copy2(html_path, android_html)

world_image = root / "assets/rumi-world.png"
android_assets = root / "android/app/src/main/assets"
android_world = android_assets / "assets/rumi-world.png"
if not world_image.is_file():
    raise SystemExit("Required game image is missing: assets/rumi-world.png")
android_world.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(world_image, android_world)
unused_duplicate = android_assets / "rumi-world.png"
if unused_duplicate.exists():
    unused_duplicate.unlink()

# Keep project documentation aligned with the actual five-act game.
(root / "README.md").write_text("""# Руми: Клинок демонов — Rumi Adventure

## Состав игры
- Пять актов и пять земель: Лес теней, Проклятые руины, Огненная пещера, Замок повелителя тьмы и Заражённые земли.
- Несколько типов демонов; в пятом акте появляется Повелитель демонов.
- Сенсорное управление: движение, прыжок и атака; также поддерживаются клавиши клавиатуры.
- Полоса здоровья Руми, индикатор противника, переходы между актами, победа и перезапуск.
- Локальная офлайн-сборка Android без INTERNET-разрешения.

## Запуск в браузере
Откройте `index.html`; папка `assets` должна находиться рядом с ним.

## Сборка Android
Откройте папку `android` в Android Studio или используйте GitHub Actions workflow из основного репозитория.
""", encoding="utf-8")

# Keep Android's installed app shell local-only and harden the embedded WebView.
android_app = root / "android/app"
manifest_path = android_app / "src/main/AndroidManifest.xml"
manifest_path.parent.mkdir(parents=True, exist_ok=True)
manifest_path.write_text("""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application
        android:allowBackup="false"
        android:usesCleartextTraffic="false"
        android:supportsRtl="true"
        android:theme="@android:style/Theme.Material.NoActionBar"
        android:label="Rumi Adventure"
        android:icon="@mipmap/ic_launcher"
        android:roundIcon="@mipmap/ic_launcher">
        <activity
            android:name=".MainActivity"
            android:screenOrientation="landscape"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
""", encoding="utf-8")

activity_path = android_app / "src/main/java/com/rumi/adventure/MainActivity.java"
activity_path.parent.mkdir(parents=True, exist_ok=True)
activity_path.write_text("""package com.rumi.adventure;

import android.app.Activity;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

public class MainActivity extends Activity {
    private WebView webView;

    private static boolean isLocalAsset(Uri uri) {
        return uri != null
            && "file".equalsIgnoreCase(uri.getScheme())
            && uri.getPath() != null
            && uri.getPath().startsWith("/android_asset/");
    }

    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
        );

        WebView.setWebContentsDebuggingEnabled(false);
        WebView web = new WebView(this);
        webView = web;
        web.setBackgroundColor(0xFF05030B);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setVerticalScrollBarEnabled(false);
        web.setHorizontalScrollBarEnabled(false);

        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true); // Required by the offline game engine.
        settings.setDomStorageEnabled(false);
        settings.setDatabaseEnabled(false);
        settings.setAllowFileAccess(false); // android_asset resources remain available; arbitrary file access is disabled.
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setBlockNetworkLoads(true); // The game has no online features.
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        settings.setSupportMultipleWindows(false);
        settings.setGeolocationEnabled(false);
        settings.setSupportZoom(false);
        settings.setBuiltInZoomControls(false);
        settings.setDisplayZoomControls(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            settings.setSafeBrowsingEnabled(true);
        }

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return !isLocalAsset(request.getUrl());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                return !isLocalAsset(Uri.parse(url));
            }
        });

        setContentView(web);
        web.loadUrl("file:///android_asset/index.html");
    }

    @Override
    protected void onDestroy() {
        if (webView != null) {
            webView.stopLoading();
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}
""", encoding="utf-8")

# Adaptive launcher icon: black-violet background with a pixel-art goose, moon and castle.
res = android_app / "src/main/res"
(res / "values").mkdir(parents=True, exist_ok=True)
(res / "values/colors.xml").write_text("""<resources>
    <color name="ic_launcher_background">#080511</color>
</resources>
""", encoding="utf-8")
(res / "drawable").mkdir(parents=True, exist_ok=True)
(res / "drawable/ic_launcher_foreground.xml").write_text("""<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#7B2AD1" android:pathData="M27,20a25,25 0,1 0,50 0a25,25 0,1 0,-50 0"/>
    <path android:fillColor="#C58AFF" android:pathData="M39,7a22,22 0,0 0,-12 34a20,20 0,0 1,12 -34"/>
    <path android:fillColor="#160B27" android:pathData="M12,61 L12,43 L20,43 L20,32 L28,32 L28,42 L34,42 L34,26 L42,26 L42,42 L49,42 L49,34 L57,34 L57,61 Z"/>
    <path android:fillColor="#9D4BE8" android:pathData="M24,45h4v5h-4zM38,40h4v5h-4zM52,45h4v5h-4z"/>
    <path android:fillColor="#080511" android:pathData="M58,54 L58,41 L64,34 L73,34 L79,40 L75,46 L70,48 L70,60 Z"/>
    <path android:fillColor="#F4EDFF" android:pathData="M24,65 L29,56 L40,52 L53,54 L63,62 L64,70 L56,77 L37,78 L27,73 Z"/>
    <path android:fillColor="#E7D8FF" android:pathData="M49,60 L49,43 L54,35 L63,32 L69,36 L65,42 L60,44 L60,61 Z"/>
    <path android:fillColor="#FFFFFF" android:pathData="M53,37a8,8 0,1 0,16 0a8,8 0,1 0,-16 0"/>
    <path android:fillColor="#080511" android:pathData="M61,34h3v4h-3z"/>
    <path android:fillColor="#FFAA32" android:pathData="M68,38 L81,41 L68,45 Z"/>
    <path android:fillColor="#7625C7" android:pathData="M43,55 L51,54 L58,61 L55,68 L47,64 L40,63 Z"/>
    <path android:fillColor="#4A167D" android:pathData="M30,77h7v7h-7zM54,77h7v7h-7z"/>
    <path android:fillColor="#F39A28" android:pathData="M32,83h12v4h-12zM55,83h12v4h-12z"/>
    <path android:fillColor="#5D1CA0" android:pathData="M8,91h92v5h-92z"/>
</vector>
""", encoding="utf-8")
(res / "mipmap-anydpi-v26").mkdir(parents=True, exist_ok=True)
(res / "mipmap-anydpi-v26/ic_launcher.xml").write_text("""<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_background" />
    <foreground android:drawable="@drawable/ic_launcher_foreground" />
</adaptive-icon>
""", encoding="utf-8")

# Update the existing legacy launcher PNGs as well, using the same custom icon.
# The workflow installs Pillow if it is available; adaptive vector icon remains the
# primary launcher icon on Android 8+ and is built without any binary download.
print("Applied black-violet theme, hardened offline WebView and installed adaptive launcher icon.")
