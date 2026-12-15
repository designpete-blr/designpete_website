"""Write the 'Sound mix' tab of the Designpete website data sheet into src/Place.dc.html.
Usage: python3 tools/sound_mix.py mix.json   (mix.json = get_values of 'Sound mix'!A3:M, a list of rows)
Columns: Sound | Dawn Morning Afternoon Evening Night | A B C D E F | Volume %.
A sound plays at a time when that time is ticked, only in the ticked parts, at its volume."""
import json, re, sys
FILES = {'Vendor calls': 'vendor', 'Hammering': 'hammering', 'Traffic': 'traffic', 'Temple bells': 'bells', 'Brooms': 'brooms',
         'Carts': 'carts', 'Shutters': 'shutters', 'Markets': 'markets', 'Crowd': 'crowd', 'Music from shops': 'music', 'Horns': 'horns'}
rows = json.load(open(sys.argv[1]))
rows = rows.get('values', rows) if isinstance(rows, dict) else rows
tb = lambda v: str(v).upper() == 'TRUE'
out = []
for r in rows:
    if not r or not str(r[0]).strip(): continue
    r = list(r) + [''] * (13 - len(r))
    name = str(r[0]).strip()
    if name not in FILES: sys.exit('No audio file for sound: ' + name)
    times = [i for i in range(5) if tb(r[1 + i])]
    parts = [i for i in range(6) if tb(r[6 + i])]
    vol = max(0, min(100, float(r[12] or 0)))
    out.append("{ n: %s, f: '%s', t: %s, p: %s, v: %s }" % (json.dumps(name), FILES[name], times, parts, round(vol / 100, 2)))
js = 'const MIX = [\n' + ',\n'.join(out) + '\n];'
p = 'src/Place.dc.html'; s = open(p).read()
s, n = re.subn(r'const MIX = \[.*?\n\];', lambda m: js, s, flags=re.S)
if n != 1: sys.exit('MIX block not found')
open(p, 'w').write(s); print(js)
