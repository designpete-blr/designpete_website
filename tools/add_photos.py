"""Add photos to the site.

Usage:  python3 tools/add_photos.py /path/to/photo-folder [--focus "Name=x,y" ...]

Every file in the folder whose name matches a photo's name in photos.json
(for example "Evening crowd.jpg") or its slot (home-03.jpg) is resized and
saved as img/<slot>.webp, cropped to the shape of its box on the page
(photos.json "box", desktop size) so the box never changes size. The crop is
centred; --focus "Evening crowd=0.5,0.3" moves its centre (0-1 across, 0-1 down).
Logos are not cropped. Case, commas, colons, dashes and underscores don't matter,
so "Map - Bengaluru city.jpg" matches "Map: Bengaluru city".
Files with other names are skipped and listed. Re-running replaces
existing photos. Then run `python3 build.py` and commit img/ and index.html.
"""
import json, os, re, sys
from PIL import Image, ImageOps

try:  # iPhone photos
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG = {c['id']: c for c in json.load(open(os.path.join(HERE, 'photos.json')))}
OUT = os.path.join(HERE, 'img')

def norm(s):
    s = s.lower().replace('\u2019', "'").replace('\u2018', "'")
    return re.sub(r'\s+', ' ', re.sub(r'[:,/\\\-_]', ' ', s)).strip()

LOOKUP = {}
for c in CATALOG.values():
    for key in (c['id'], c.get('name', '')):
        if key:
            assert LOOKUP.setdefault(norm(key), c['id']) == c['id'], 'two slots share the name ' + key
MAX_SIDE = 2000      # long side in px; plenty for full-width at 2x on most screens
LOGO_SIDE = 800

FOCUS = {}

def crop_to_box(im, box, focus):
    """Largest crop of im with the box's aspect ratio, centred on focus."""
    want = box[0] / box[1]
    w, h = im.size
    if w / h > want:
        cw, ch = round(h * want), h
    else:
        cw, ch = w, round(w / want)
    x = min(max(round(focus[0] * w - cw / 2), 0), w - cw)
    y = min(max(round(focus[1] * h - ch / 2), 0), h - ch)
    return im.crop((x, y, x + cw, y + ch))

def footer_version(im):
    """Colour copy of a logo for the dark footer. Colours stay as they are;
    only near-neutral dark ink (black or grey text) is flipped to light so it
    shows on black. Transparency is kept."""
    import numpy as np
    a = np.asarray(im.convert('RGBA')).astype(np.float32)
    rgb = a[..., :3]
    if a[..., 3].min() == 255:  # no transparency: knock out the white background
        a[..., 3] = np.where(rgb.min(-1) > 235, 0, 255)
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    flip = (sat < 0.2) & (lum < 140)
    rgb[flip] = 255 - rgb[flip]
    a[..., :3] = rgb
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')

def save_footer(im, stem):
    im = im.copy()
    im.thumbnail((LOGO_SIDE,) * 2, Image.LANCZOS)
    footer_version(im).save(os.path.join(OUT, stem + '-dark.webp'), 'WEBP', quality=90, method=6)

def main(folder):
    os.makedirs(OUT, exist_ok=True)
    done, skipped, failed, seen = [], [], [], {}
    for fn in sorted(os.listdir(folder)):
        if fn.startswith('.'):
            continue
        stem = LOOKUP.get(norm(os.path.splitext(fn)[0]))
        if not stem:
            skipped.append(fn)
            continue
        if stem in seen:
            failed.append(f'{fn}: same slot as {seen[stem]} ({stem}); kept {seen[stem]}')
            continue
        seen[stem] = fn
        if fn.lower().endswith('.svg'):  # vector logos are copied as they are
            for old in os.listdir(OUT):
                if os.path.splitext(old)[0] == stem:
                    os.remove(os.path.join(OUT, old))
            data = open(os.path.join(folder, fn), 'rb').read()
            if b'<script' in data.lower() or b'onload' in data.lower():
                failed.append(f'{fn}: SVG contains script; not added')
                continue
            open(os.path.join(OUT, stem + '.svg'), 'wb').write(data)
            import cairosvg, io
            save_footer(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=data, output_width=LOGO_SIDE))), stem)
            done.append(f'{fn} -> {stem} (SVG, copied as is)')
            continue
        try:
            im = ImageOps.exif_transpose(Image.open(os.path.join(folder, fn)))
            logo = CATALOG[stem].get('fit') == 'contain'
            if not logo:
                im = crop_to_box(im, CATALOG[stem]['box'], FOCUS.get(stem, (0.5, 0.5)))
            im.thumbnail((LOGO_SIDE,) * 2 if logo else (MAX_SIDE,) * 2, Image.LANCZOS)
            if logo:
                save_footer(im, stem)
            if im.mode not in ('RGB', 'RGBA'):
                im = im.convert('RGBA' if 'A' in im.getbands() or logo else 'RGB')
            for old in os.listdir(OUT):
                if os.path.splitext(old)[0] == stem:
                    os.remove(os.path.join(OUT, old))
            dest = os.path.join(OUT, stem + '.webp')
            im.save(dest, 'WEBP', quality=90 if logo else 80, method=6)
            done.append(f'{fn} -> {stem} ({im.width}x{im.height}, {os.path.getsize(dest) // 1024} KB)')
        except Exception as e:  # unreadable file
            failed.append(f'{fn}: {e}')
    print(f'Added {len(done)}:'); print('\n'.join('  ' + d for d in done))
    if skipped: print(f'Skipped {len(skipped)} (name is not a slot):'); print('\n'.join('  ' + s for s in skipped))
    if failed: print(f'Not added {len(failed)}:'); print('\n'.join('  ' + f for f in failed))
    have = {os.path.splitext(f)[0] for f in os.listdir(OUT)}
    print(f'Slots filled: {len(have & set(CATALOG))} of {len(CATALOG)}')

if __name__ == '__main__':
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    folder, rest = args[0], args[1:]
    while rest:
        flag, val = rest[0], rest[1] if len(rest) > 1 else ''
        if flag != '--focus' or '=' not in val:
            sys.exit(__doc__)
        name, xy = val.rsplit('=', 1)
        slot = LOOKUP.get(norm(name))
        if not slot:
            sys.exit('No slot named ' + name)
        FOCUS[slot] = tuple(float(v) for v in xy.split(','))
        rest = rest[2:]
    main(folder)
