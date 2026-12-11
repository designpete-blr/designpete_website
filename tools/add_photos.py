"""Add photos to the site.

Usage:  python3 tools/add_photos.py /path/to/photo-folder

Every file in the folder whose name matches a photo's name in photos.json
(for example "Evening crowd.jpg") or its slot (home-03.jpg) is resized and
saved as img/<slot>.webp. Case, commas, colons, dashes and underscores don't matter,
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
        try:
            im = ImageOps.exif_transpose(Image.open(os.path.join(folder, fn)))
            logo = CATALOG[stem].get('fit') == 'contain'
            im.thumbnail((LOGO_SIDE,) * 2 if logo else (MAX_SIDE,) * 2, Image.LANCZOS)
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
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
