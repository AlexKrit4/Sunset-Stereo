from pathlib import Path
from urllib.request import urlretrieve
from PIL import Image, ImageDraw, ImageFont, ImageFilter

root = Path('/opt/sunset-stereo-redesign/design')
root.mkdir(exist_ok=True)
fonts = {
    'outfit-regular.ttf': 'https://fonts.gstatic.com/s/outfit/v15/QGYyz_MVcBeNP4NjuGObqx1XmO1I4TC1C4E.ttf',
    'outfit-semibold.ttf': 'https://fonts.gstatic.com/s/outfit/v15/QGYyz_MVcBeNP4NjuGObqx1XmO1I4e6yC4E.ttf',
    'outfit-bold.ttf': 'https://fonts.gstatic.com/s/outfit/v15/QGYyz_MVcBeNP4NjuGObqx1XmO1I4deyC4E.ttf',
    'racing.ttf': 'https://fonts.gstatic.com/s/racingsansone/v17/sykr-yRtm7EvTrXNxkv5jfKKyDCwLw.ttf',
}
for name, url in fonts.items():
    if not (root / name).exists():
        urlretrieve(url, root / name)
for family in ['outfit', 'racingsansone']:
    license_path = root / f'{family}-OFL.txt'
    if not license_path.exists():
        urlretrieve(f'https://raw.githubusercontent.com/google/fonts/main/ofl/{family}/OFL.txt', license_path)

size = (1320, 730)
mask = Image.new('L', size)
draw = ImageDraw.Draw(mask)
racing = ImageFont.truetype(str(root / 'racing.ttf'), 310)
small = ImageFont.truetype(str(root / 'outfit-bold.ttf'), 141)
text = 'Sunset'
box = draw.textbbox((0, 0), text, font=racing)
x = (size[0] - (box[2] - box[0])) // 2
draw.text((x, 20), text, font=racing, fill=255, stroke_width=1)
letters = 'STEREO'
width = sum(draw.textlength(c, font=small) for c in letters) + 28 * (len(letters)-1)
x2 = (size[0] - width) / 2
for char in letters:
    draw.text((x2, 340), char, font=small, fill=255)
    x2 += draw.textlength(char, font=small) + 28
shadow = Image.new('RGBA', size, (0,0,0,0))
outline = mask.filter(ImageFilter.MaxFilter(13))
shadow.paste((54, 29, 34, 255), (0, 14), outline)
shadow.paste((222, 120, 86, 255), (0, 7), mask)
gradient = Image.new('RGBA', size)
pixels = ImageDraw.Draw(gradient)
for y in range(size[1]):
    t = min(1, max(0, (y-120)/440))
    color = tuple(round(a+(b-a)*t) for a,b in zip((255,248,221),(247,172,115))) + (255,)
    pixels.line((0,y,size[0],y),fill=color)
shadow.paste(gradient, (0,0), mask)
draw = ImageDraw.Draw(shadow)
draw.polygon([(260,546),(1070,518),(1050,531),(285,567)], fill='#e5a070')
shadow.crop((100,70,1220,590)).save(root / 'sunset-wordmark.png', optimize=True)
print('Local fonts and original Sunset Stereo wordmark generated.')
