# Designpete Bengaluru

Website for Designpete, Veerapillai Street, Bengaluru (World Design Protopolis).
Live: https://designpetewebsite.vercel.app/ (Vercel auto-deploys every push to `main`).

## How it's built
- `src/*.dc.html` are the page sources, one per page, copied from the Design canvas wireframe
  ("Designpete Website — Wireframes V3 (simplified)"). The canvas is the design master.
- `build.py` turns them into the single static `index.html`: each page's styles are scoped,
  links become hash routes (`#home`, `#place`, `#markets-bazaars` …), and a small in-page
  runtime renders each page's `{{holes}}`, `<sc-for>`, `<sc-if>` and click handlers so the
  interactive parts (atlas, tabs, hotspots, filters, sound buttons) work.
- Edit a page: change its `src/*.dc.html`, run `python3 build.py`, commit `src/` and `index.html`.

## Photos
- Every image placeholder has a slot name in `data-img` (e.g. `home-01`, `place-12`). Until it has a photo,
  the slot name shows as a small black tag on the grey box.
- `photos.csv` lists every slot: page, where on the page, what photo goes there, shape and minimum size.
  `photos.json` is the same list as data (the build uses it for alt text).
- Each slot also has a friendlier file name (`name` in photos.json, "File name" in photos.csv), which
  the grey boxes show. A photo can be named either way: `Evening crowd.jpg` or `home-03.jpg`.
  Case, commas, colons, dashes and underscores are ignored when matching.
- To add photos: put them in one folder (any of jpg/png/webp/heic), then run `python3 tools/add_photos.py <folder>` (needs Pillow). It crops each to its box's shape (photos.json `box`, desktop size; `--focus "Name=x,y"` moves the crop), resizes, and saves WebP in `img/`. Logos are not cropped.
  Then `python3 build.py`, and commit `img/` and `index.html`. Files that don't match a slot are skipped and listed.
- Slots inside repeating lists (research tabs, voices, objects, rig steps, insights, team, partners) get their
  name from an `img` field in the page's script data, not from the HTML.

## Pages
home · perspectives · markets-bazaars · cities-urban-life · india-indianness · brand-bengaluru ·
place · proposal · people · brief (intervention template)

## Known gaps
- Comments on the four Perspectives pages need a backend on Vercel (planned: Supabase, no login).
  The current code saves through Claude's artifact storage, which only exists on the Claude-hosted copy.
- No phone-specific layouts beyond the responsive rules; sign-painting visual style not added.
