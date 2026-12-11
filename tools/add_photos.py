"""Add photos to the site.

Usage:  python3 tools/add_photos.py /path/to/photo-folder

Every file in the folder named after a slot in photos.json (for example
home-01.jpg, place-12.png) is resized and saved as img/<id>.webp.
Files with other names are skipped and listed. Re-running replaces
existing photos. Then run `python3 build.py` and commit img/ and index.html.
"""
import json, os, sys
from PIL import Image, ImageOps

try:  # iPhone photos
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG = {c['id']: c for c in json.load(open(os.path.join(HERE, 'photos.json')))}
OUT = os.path.join(HERE, 'img')
MAX_SIDE = 2000      # long side in px; plenty for full-width at 2x on most screens
LOGO_SIDE = 800

def main(folder):
    os.makedirs(OUT, exist_ok=True)
    done, skipped, failed = [], [], []
    for fn in sorted(os.listdir(folder)):
        if fn.startswith('.'):
            continue
        stem = os.path.splitext(fn)[0].strip().lower()
        if stem not in CATALOG:
            skipped.append(fn)
            continue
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
            done.append(f'{fn} -> img/{stem}.webp ({im.width}x{im.height}, {os.path.getsize(dest) // 1024} KB)')
        except Exception as e:  # unreadable file
            failed.append(f'{fn}: {e}')
    print(f'Added {len(done)}:'); print('\n'.join('  ' + d for d in done))
    if skipped: print(f'Skipped {len(skipped)} (name is not a slot):'); print('\n'.join('  ' + s for s in skipped))
    if failed: print(f'Could not read {len(failed)}:'); print('\n'.join('  ' + f for f in failed))
    have = {os.path.splitext(f)[0] for f in os.listdir(OUT)}
    print(f'Slots filled: {len(have & set(CATALOG))} of {len(CATALOG)}')

if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
