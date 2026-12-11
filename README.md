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

## Pages
home · perspectives · markets-bazaars · cities-urban-life · india-indianness · brand-bengaluru ·
place · proposal · people · brief (intervention template)

## Known gaps
- Comments on the four Perspectives pages need a backend on Vercel (planned: Supabase, no login).
  The current code saves through Claude's artifact storage, which only exists on the Claude-hosted copy.
- No phone-specific layouts beyond the responsive rules; sign-painting visual style not added.
