"""What the figure scripts share: the black-and-white line styles of the paper, the
conversion of a colour drawing to greyscale.

The paper's figures are black and white. Figures 2, B.1, B.2 and B.3 tell their
series apart by line style, label or shading, so they are drawn in colour and
converted to greyscale (to_grey); the colour drawing is kept as *_colour.png.
Figures 1 and 3 tell their series apart by colour in the colour version, so the
black-and-white version is drawn with its own colours and line styles (BW) and then
converted, and the colour version with COLOUR. No output."""
from PIL import Image

BLACK, GREY = '#000000', '#777777'
DASH, DASHDOT = (0, (5, 2)), (0, (7, 2, 1.5, 2))
# hl2, hl4: legend handle lengths of the UK-US and channels panels (None: matplotlib's default)
BW = dict(uk=BLACK, us=GREY, va=BLACK, cap=GREY, hrs=GREY, hrs_ls=DASHDOT, drag=BLACK,
          bank=BLACK, rest=GREY, grey=True, hl2=3.2, hl4=3.6)
COLOUR = dict(uk='#c1440e', us='#14213d', va='#c1440e', cap='#a8790a', hrs='#5b8e7d',
              hrs_ls='-', drag='#14213d', bank='#eb6834', rest='#2a78d6', grey=False,
              hl2=None, hl4=None)


def to_grey(src, dst):
    """Greyscale copy of a PNG on a white background, same pixels and resolution."""
    im = Image.open(src)
    dpi = im.info.get('dpi')
    im = im.convert('RGBA')
    im = Image.alpha_composite(Image.new('RGBA', im.size, (255, 255, 255, 255)), im).convert('L')
    im.save(dst, **({'dpi': dpi} if dpi else {}))

