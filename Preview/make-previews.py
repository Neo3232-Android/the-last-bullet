#!/usr/bin/env python3
"""Build #19 preview mockups for The Last Bullet.

NOT real screenshots: honest PIL mockups of the planned menu redesign
(MenuController.cs) and in-game HUD (HUDController.cs + TwinStickInput.cs),
drawn at the phone's match-width reference area (720 x 1583) with every
label, colour and position taken from the code. Dynamic values are the real
ones for 2026-12-05, computed from the game's own data files:
  - selected map City Street, 55m x 75m, Outdoor
  - daily map Sewer (day-of-year 339 % 20 = 19), mutation Tougher
  - daily missions: Kill 150 zombies (0/150), Kill a boss (0/1),
    Kill 3 elite zombies (0/3)  (System.Random(338) shuffle, verified by
    compiling the real ProgressionData.cs)
  - fresh profile: Coins 0, Best wave 0, Total kills 0, Bestiary 0/21
  - character defaults: skin #C68642, hair Short #1A1A1A, outfit #FFD700,
    weapon Pistol, perk DamageUp; Quality High, Sound On
  - HUD at run start: full health, ~15% XP, Pistol 12/12, Wave 1, 0:00
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = "/usr/share/fonts/truetype/dejavu"
BOLD = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")
REG = os.path.join(FONT_DIR, "DejaVuSans.ttf")

W, H = 720, 1583          # match-width visible reference area on 1264x2780
STRIP = 40                # caption strip: "PREVIEW - mockup, not a screenshot"
GOLD = (255, 215, 0)
WHITE = (255, 255, 255)
BTN_FACE = (71, 71, 92)
BTN_FACE_SEL = (115, 92, 20)
HUD_FACE = (51, 51, 66)

def font(path, size):
    return ImageFont.truetype(path, size)

def fit_font(draw, text, path, size, max_w):
    """Shrink until the text fits max_w (Unity would clip/overflow instead)."""
    while size > 8:
        f = font(path, size)
        if draw.textlength(text, font=f) <= max_w:
            return f
        size -= 1
    return font(path, size)

def gradient_bg():
    """Vertical gradient, deep navy top -> near-black bottom, + vignette."""
    top = np.array([26, 28, 51], dtype=np.float32)
    bot = np.array([5, 5, 10], dtype=np.float32)
    t = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    img = (top * (1 - t) + bot * t).repeat(W, axis=1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx + 0.5 - W / 2) / (W / 2)
    dy = (yy + 0.5 - H / 2) / (H / 2)
    d = np.sqrt(dx * dx + dy * dy)
    a = np.clip((d - 0.55) / 0.45, 0, 1) * 0.55
    img = img * (1 - a[..., None])
    return Image.fromarray(img.astype(np.uint8), "RGB")

def button(draw, cx, cy, w, h, label, face=BTN_FACE, label_size=20,
           border=True, label_color=GOLD, face_alpha=1.0):
    """Unity bare-Image button: sharp rectangle, optional 3px gold frame."""
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    if border:
        draw.rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], fill=(204, 172, 0))
    draw.rectangle([x0, y0, x1, y1], fill=face)
    f = fit_font(draw, label, BOLD, label_size, w - 8)
    draw.text((cx, cy), label, font=f, fill=label_color, anchor="mm")

def header(draw, text, y):
    f = font(BOLD, 20)
    draw.text((W / 2, y), text, font=f, fill=GOLD, anchor="ma")
    draw.rectangle([W / 2 - 280, y + 28, W / 2 + 280, y + 30], fill=(89, 75, 0))

def caption_strip(img):
    out = Image.new("RGB", (W, H + STRIP), (10, 10, 12))
    out.paste(img, (0, 0))
    d = ImageDraw.Draw(out)
    f = font(REG, 18)
    d.text((W / 2, H + STRIP / 2), "PREVIEW \u2014 mockup of the planned design, not a real screenshot",
           font=f, fill=(170, 170, 170), anchor="mm")
    return out

# ---------------------------------------------------------------- menu ---
def menu():
    img = gradient_bg()
    d = ImageDraw.Draw(img)
    # Title (64 bold gold) + thin gold rule.
    f = fit_font(d, "THE LAST BULLET", BOLD, 64, 700)
    d.text((W / 2, 24), "THE LAST BULLET", font=f, fill=GOLD, anchor="ma")
    d.rectangle([W / 2 - 280, 104, W / 2 + 280, 107], fill=(204, 172, 0))
    d.text((W / 2, 118), "20 maps. 200 levels. Survive.", font=font(REG, 22),
           fill=WHITE, anchor="ma")
    d.text((W / 2, 152), "Coins: 0    Best wave: 0    Total kills: 0",
           font=font(REG, 24), fill=WHITE, anchor="ma")
    d.text((W / 2, 184), "City Street  \u2014  55m x 75m  (Outdoor)",
           font=font(REG, 24), fill=WHITE, anchor="ma")

    header(d, "MAPS", 222)
    maps = ["City Street", "Graveyard", "Mall", "Farm",
            "Hospital", "Subway", "Rooftop", "Snow Town",
            "Prison", "Airport", "Casino", "School",
            "Junkyard", "Beach", "Forest", "Laboratory",
            "Desert", "Castle", "Stadium", "Sewer"]
    for i, name in enumerate(maps):
        col, row = i % 4, i // 4
        cx = W / 2 - 255 + col * 170
        cy = 256 + row * 64 + 27
        button(d, cx, cy, 160, 54, name,
               face=BTN_FACE_SEL if i == 0 else BTN_FACE)

    header(d, "LEVELS", 578)
    for lvl in range(1, 11):
        cx = W / 2 - 297 + (lvl - 1) * 66
        cy = 614 + 29
        if lvl == 1:
            button(d, cx, cy, 58, 58, str(lvl))
        else:  # locked: dimmed face + grey number (Button.interactable=false)
            button(d, cx, cy, 58, 58, str(lvl), face=(40, 40, 50),
                   label_color=(150, 150, 150))

    button(d, W / 2, 690 + 32, 300, 64, "PLAY LEVEL")
    button(d, W / 2, 772 + 32, 300, 64, "ENDLESS")

    d.text((W / 2, 854),
           "MODES  \u2014  Today: Sewer (Tougher: Zombies have 50% more health today.)",
           font=fit_font(d, "MODES  \u2014  Today: Sewer (Tougher: Zombies have 50% more health today.)",
                         BOLD, 20, 700), fill=GOLD, anchor="ma")
    modes = [("TIMED 5:00", -235), ("DEFEND", 0), ("ESCORT", 235),
             ("BOSS RUSH", -235), ("HARDCORE", 0), ("DAILY", 235)]
    for j, (label, dx) in enumerate(modes):
        cy = (898 if j < 3 else 958) + 25
        button(d, W / 2 + dx, cy, 200, 50, label)

    header(d, "CHARACTER", 1020)
    d.text((W / 2, 1058), "You: skin #C68642  hair Short #1A1A1A  outfit #FFD700",
           font=font(REG, 18), fill=WHITE, anchor="ma")
    d.text((W / 2, 1080), "weapon Pistol  perk DamageUp",
           font=font(REG, 18), fill=WHITE, anchor="ma")
    for j, label in enumerate(["Skin", "Hair", "Outfit", "Style"]):
        button(d, W / 2 - 240 + j * 160, 1112 + 27, 140, 54, label)

    header(d, "SETTINGS", 1178)
    d.text((W / 2, 1216), "Quality: High    Sound: On",
           font=font(REG, 24), fill=WHITE, anchor="ma")
    button(d, W / 2 - 90, 1256 + 27, 160, 54, "Quality")
    button(d, W / 2 + 90, 1256 + 27, 160, 54, "Mute")

    d.text((W / 2, 1320),
           "Streak: 0d  \u2022  Bestiary: 0/21  \u2022  Drone: No  \u2022  Daily streak: 0",
           font=font(REG, 18), fill=WHITE, anchor="ma")
    d.text((W / 2, 1342),
           "Kill 150 zombies (0/150)  \u2022  Kill a boss (0/1)  \u2022  Kill 3 elite zombies (0/3)",
           font=font(REG, 18), fill=WHITE, anchor="ma")
    return caption_strip(img)

# ----------------------------------------------------------------- HUD ---
def hud():
    # Arena floor: asphalt with a faint grid, a few props, barrels, coins.
    img = Image.new("RGB", (W, H), (35, 38, 43))
    d = ImageDraw.Draw(img)
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=(44, 47, 53), width=1)
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=(44, 47, 53), width=1)
    for (x, y, w, h) in [(40, 300, 120, 80), (540, 260, 140, 90), (80, 900, 100, 130),
                         (560, 1000, 120, 80), (300, 420, 90, 60), (430, 1150, 110, 70)]:
        d.rectangle([x, y, x + w, y + h], fill=(28, 30, 35))
    for (x, y) in [(200, 500), (500, 700), (150, 1150), (620, 550), (330, 980)]:
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(150, 70, 20))
    for (x, y) in [(250, 350), (480, 900), (180, 700), (560, 1250)]:
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=GOLD)
    # Zombies (green circles) closing in from the edges.
    for (x, y, r) in [(90, 250, 22), (640, 320, 24), (60, 760, 20), (670, 820, 22),
                      (200, 150, 18), (520, 180, 20), (120, 1080, 22), (640, 1120, 20),
                      (300, 250, 18), (450, 1250, 22)]:
        d.ellipse([x - r, y - r, x + r, y + r], fill=(90, 143, 60))
        d.ellipse([x - r, y - r, x + r, y + r], outline=(40, 70, 30), width=2)
    # Player: gold circle with a gun tick, soft light around him.
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for r, a in [(260, 18), (200, 28), (140, 40)]:
        od.ellipse([360 - r, 800 - r, 360 + r, 800 + r], fill=(255, 220, 120, a))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    d = ImageDraw.Draw(img)
    d.ellipse([360 - 26, 800 - 26, 360 + 26, 800 + 26], fill=(217, 164, 65))
    d.ellipse([360 - 26, 800 - 26, 360 + 26, 800 + 26], outline=(120, 85, 20), width=3)
    d.line([(360, 800), (388, 772)], fill=(40, 40, 40), width=7)

    # HUD top-left: health bar (full red) + XP bar (~15% blue).
    d.rectangle([20, 20, 320, 48], fill=(0, 0, 0))
    d.rectangle([20, 20, 320, 48], fill=(217, 38, 51))
    d.rectangle([20, 56, 320, 66], fill=(0, 0, 0))
    d.rectangle([20, 56, 65, 66], fill=(77, 179, 255))
    # HUD top-right.
    for j, text in enumerate(["Coins: 0", "Kills: 0", "Wave 1", "0:00"]):
        d.text((700, 20 + j * 32), text, font=font(REG, 24), fill=WHITE, anchor="ra")
    # Pause (top-centre).
    d.rectangle([332, 20, 388, 76], fill=HUD_FACE)
    d.text((360, 48), "II", font=font(BOLD, 20), fill=GOLD, anchor="mm")
    # Ammo (bottom-right, above the aim stick).
    d.text((700, 1353), "Pistol \u2014 12/12", font=font(REG, 24), fill=WHITE, anchor="ra")
    # Build buttons (bottom-centre).
    for j, label in enumerate(["Barricade 100", "Turret 300", "Trap 75"]):
        cx = 220 + j * 140
        d.rectangle([cx - 65, 1515, cx + 65, 1571], fill=HUD_FACE)
        f = fit_font(d, label, BOLD, 20, 122)
        d.text((cx, 1543), label, font=f, fill=GOLD, anchor="mm")
    # Dodge + swap (bottom-right cluster, above the aim stick).
    for label, cx in [("SWAP", 150), ("DODGE", 270)]:
        d.rectangle([cx - 55, 1425, cx + 55, 1481], fill=HUD_FACE)
        d.text((cx, 1453), label, font=font(BOLD, 20), fill=GOLD, anchor="mm")
    # Twin sticks as proper CIRCLES (runtime circle sprite, not squares).
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for (bx, by, kx, ky, knob) in [(110, 1300, 85, 1270, (255, 215, 0, 140)),
                                    (600, 1400, 630, 1430, (255, 64, 64, 140))]:
        od.ellipse([bx - 110, by - 110, bx + 110, by + 110], fill=(255, 255, 255, 26))
        od.ellipse([kx - 55, ky - 55, kx + 55, ky + 55], fill=knob)
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    return caption_strip(img)

if __name__ == "__main__":
    menu().save(os.path.join(OUT, "menu-preview.png"))
    hud().save(os.path.join(OUT, "hud-preview.png"))
    print("wrote", os.path.join(OUT, "menu-preview.png"))
    print("wrote", os.path.join(OUT, "hud-preview.png"))
