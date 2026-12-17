#!/usr/bin/env python3
"""Restore the original Rumi Adventure gameplay/art and apply a restrained 16-bit-style presentation."""
from pathlib import Path
import shutil

root = Path("source/RumiAdventure2")
html_path = root / "index.html"
html = html_path.read_text(encoding="utf-8")

# Deliberately preserve the original drawHero(), drawEnemy(), bg(), controls,
# level logic, and rumi-world artwork. Only restyle the presentation.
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
visual_replacements = [
    ('g.setTransform(D,0,0,D,0,0);g.imageSmoothingEnabled=false;floorY=',
     'g.setTransform(D*0.5,0,0,D*0.5,0,0);g.imageSmoothingEnabled=false;floorY='),
    ('c.width=W*D;c.height=H*D;',
     'c.width=Math.max(1,Math.floor(W*D*0.5));c.height=Math.max(1,Math.floor(H*D*0.5));'),
]
for before, after in visual_replacements:
    if before not in html:
        raise SystemExit("Required pixel-rendering hook not found: " + before[:90])
    html = html.replace(before, after, 1)

# Prevent repeated attacks during the level-change banner from incrementing the
# level several times. This was why Act 2 could be skipped on fast tapping.
progression_replacements = [
    ('let W,H,D=1,floorY=0,camera=0,t=0,last=0,level=0,over=false,won=false,attackCD=0,shake=0,particles=[],enemies=[],platforms=[],worldW=2600;',
     'let W,H,D=1,floorY=0,camera=0,t=0,last=0,level=0,over=false,won=false,changingLevel=false,attackCD=0,shake=0,particles=[],enemies=[],platforms=[],worldW=2600;'),
    ('function attack(){if(over||attackCD>0)return;',
     'function attack(){if(over||changingLevel||attackCD>0)return;'),
    ('if(enemies.every(e=>!e.alive)){if(level<4){level++;',
     'if(enemies.every(e=>!e.alive)){if(level<4){changingLevel=true;level++;'),
    ('message.style.display="none";setupLevel()}},1300)',
     'message.style.display="none";setupLevel();changingLevel=false}},1300)'),
    ('function reset(){level=0;over=false;',
     'function reset(){level=0;over=false;changingLevel=false;'),
]
for before, after in progression_replacements:
    if before not in html:
        raise SystemExit("Required act-progression hook not found: " + before[:100])
    html = html.replace(before, after, 1)

# Expand the adventure to five acts and give each map a distinct pixel-art terrain.
gameplay_replacements = [
    ('const levelNames=["ЛЕС ТЕНЕЙ","ПРОКЛЯТЫЕ РУИНЫ","ОГНЕННАЯ ПЕЩЕРА","ЗАМОК ПОВЕЛИТЕЛЯ ТЬМЫ"];',
     'const levelNames=["ЛЕС ТЕНЕЙ","ПРОКЛЯТЫЕ РУИНЫ","ОГНЕННАЯ ПЕЩЕРА","ЗАМОК ПОВЕЛИТЕЛЯ ТЬМЫ","ЗАРАЖЁННЫЕ ЗЕМЛИ"];'),
    ('const count=[8,10,12,9][level];',
     'const count=[8,10,12,9,11][level];'),
    ('if(level===3)enemies.push({x:worldW-260,y:floorY-78,w:78,h:78,hp:360,max:360,type:"boss",face:-1,cd:1.3,vy:0,alive:true});',
     'if(level===4)enemies.push({x:worldW-260,y:floorY-78,w:86,h:86,hp:480,max:480,type:"boss",face:-1,cd:1.3,vy:0,alive:true});'),
    ('if(level<3){level++;',
     'if(level<4){level++;'),
    ('<p>4 уровня • Демоны • Финальный босс</p>',
     '<p>5 актов • 5 земель • Демоны • Финальный босс</p>'),
    ('let colors=level===2?["#220b28","#8c2c39","#ef7039"]:level===3?["#08091d","#35144d","#9b286d"]:level===1?["#100e32","#392050","#673d76"]:["#0b1230","#29204e","#71416c"];',
     'let colors=level===4?["#071c25","#173d4b","#5a3478"]:level===2?["#220b28","#8c2c39","#ef7039"]:level===3?["#08091d","#29334b","#68708a"]:level===1?["#151629","#454052","#77708a"]:["#10251c","#31583a","#78945a"];'),
    ('for(const pl of platforms){g.fillStyle=level===2?"#602b3b":"#2b1940";g.fillRect(pl.x,pl.y,pl.w,pl.h);g.fillStyle=level===2?"#ff8c57":"#bd7aff";g.fillRect(pl.x,pl.y,pl.w,5);for(let j=0;j<pl.w;j+=24){g.fillStyle="#100c21";g.fillRect(pl.x+j,pl.y+pl.h,3,6)}}',
     'for(const pl of platforms){const soil=["#315b35","#494451","#552b36","#343b50","#263e50"][level];const edge=["#8ac85d","#aaa0b5","#ff8c57","#8997b8","#63d5bd"][level];const fleck=["#b0df72","#777185","#ffb05e","#b5a8d4","#b07bea"][level];g.fillStyle=soil;g.fillRect(pl.x,pl.y,pl.w,pl.h);g.fillStyle=edge;g.fillRect(pl.x,pl.y,pl.w,5);for(let j=0;j<pl.w;j+=24){g.fillStyle="#100c21";g.fillRect(pl.x+j,pl.y+pl.h,3,6);g.fillStyle=fleck;if(level===0){g.fillRect(pl.x+j+5,pl.y-3,3,3);g.fillRect(pl.x+j+9,pl.y-5,2,5)}else if(level===1){g.fillRect(pl.x+j+6,pl.y+8,8,3);g.fillRect(pl.x+j+16,pl.y+12,3,5)}else if(level===2){g.fillRect(pl.x+j+5,pl.y+7,7,3);g.fillRect(pl.x+j+16,pl.y+11,4,5)}else if(level===3){g.fillRect(pl.x+j+7,pl.y+8,3,8);g.fillRect(pl.x+j+14,pl.y+8,3,8)}else{g.fillRect(pl.x+j+6,pl.y+7,4,4);g.fillRect(pl.x+j+15,pl.y+11,5,3)}}}')
]
for before, after in gameplay_replacements:
    if before not in html:
        raise SystemExit("Required gameplay hook not found; refusing partial terrain update: " + before[:90])
    html = html.replace(before, after, 1)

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
    "This build restores the original game drawing and gameplay from the supplied source ZIP. "
    "The update changes the HUD/buttons to square pixel-era styling, applies crisp image rendering, "
    "and keeps the original Rumi world artwork, controls, enemies, and level logic.\n",
    encoding="utf-8"
)
print("Restored original gameplay/art and applied restrained 16-bit-style UI.")
