from PIL import Image, ImageDraw, ImageFont

S = 2
W, H = 560 * S, 280 * S
img = Image.new("RGB", (W, H), "#0E1B2E")
d = ImageDraw.Draw(img, "RGBA")

for x in range(0, W, 28 * S):
    d.line([(x, 0), (x, H)], fill=(255, 255, 255, 10), width=1)
for y in range(0, H, 28 * S):
    d.line([(0, y), (W, y)], fill=(255, 255, 255, 10), width=1)
d.rectangle([0, 0, 6 * S, H], fill="#4C8DFF")

F = "/usr/share/fonts/truetype/noto/"
f_tag  = ImageFont.truetype(F + "NotoSans-Bold.ttf", 7 * S)
f_h1   = ImageFont.truetype(F + "NotoSans-ExtraBold.ttf", 25 * S)
f_sub  = ImageFont.truetype(F + "NotoSans-Medium.ttf", 9 * S)
f_sub2 = ImageFont.truetype(F + "NotoSans-Medium.ttf", 8 * S)
f_pill = ImageFont.truetype(F + "NotoSans-Bold.ttf", 10 * S)
f_small= ImageFont.truetype(F + "NotoSans-Medium.ttf", 8 * S)
f_big  = ImageFont.truetype(F + "NotoSans-ExtraBold.ttf", 14 * S)

d.text((16 * S, 13 * S), "PHYSICAL-ENGINEERING'S LAST EXAM  ·  KAGGLE HACKATHON", font=f_tag, fill="#7FB3FF")
d.text((14 * S, 30 * S), "Don't let the", font=f_h1, fill="#FFFFFF")
d.text((14 * S, 60 * S), "agent say “done”", font=f_h1, fill="#FFFFFF")
print("title width:", d.textlength("agent say “done”", font=f_h1) / S)
d.text((16 * S, 100 * S), "nudges · deliverable gate · recomputing verifier", font=f_sub, fill="#C9D6E8")
d.text((16 * S, 116 * S), "harness-only changes on an unchanged ReAct worker", font=f_sub2, fill="#8FA3BF")

px, pw, ph = 300 * S, 244 * S, 30 * S
labels = [("1", "deliverable nudge", "#1B3355", "#7FB3FF"),
          ("2", "final-answer gate", "#1B3355", "#7FB3FF"),
          ("3", "recomputing verifier", "#14532D", "#6EE7A8")]
ys = [30 * S, 80 * S, 130 * S]
for i, (num, txt, bg, fg) in enumerate(labels):
    y = ys[i]
    d.rounded_rectangle([px, y, px + pw, y + ph], radius=7 * S, fill=bg, outline=fg, width=1 * S)
    d.text((px + 10 * S, y + 7 * S), txt, font=f_pill, fill="#FFFFFF")
    d.ellipse([px + pw - 26 * S, y + 6 * S, px + pw - 8 * S, y + 24 * S], fill=fg)
    d.text((px + pw - 21 * S, y + 8 * S), num, font=f_small, fill="#0E1B2E")

d.rounded_rectangle([px, 180 * S, px + pw, 232 * S], radius=7 * S, fill="#2B1B4A", outline="#B794F6", width=1 * S)
d.text((px + 12 * S, 188 * S), "rubric dev runs, before → after", font=f_small, fill="#C4B5FD")
d.text((px + 12 * S, 204 * S), "0.00", font=f_big, fill="#C4B5FD")
d.text((px + 42 * S, 206 * S), "→", font=f_big, fill="#FFFFFF")
print("arrow ok:", d.textlength("→", font=f_big))
d.text((px + 66 * S, 204 * S), "0.10–0.30", font=f_big, fill="#FFFFFF")

d.text((16 * S, 256 * S), "lex-ple-harness  ·  github.com/ijok86037-cyber/ple-harness", font=f_small, fill="#8FA3BF")

img.resize((560, 280), Image.LANCZOS).save("cover_560x280.png", optimize=True)
print("saved")
