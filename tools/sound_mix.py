"""Write the 'Sound mix' tab of the Designpete website data sheet into src/Place.dc.html.
Usage: python3 tools/sound_mix.py mix.json   (mix.json = get_values of 'Sound mix'!A3:H50: the values list, or the whole result)
Columns: Time of day | Sound | volume % in A B C D E F. One row per sound per time; empty or 0 = silent in that part."""
import json, re, sys
FILES = {'Vendor calls': 'vendor', 'Hammering': 'hammering', 'Traffic': 'traffic', 'Temple bells': 'bells', 'Brooms': 'brooms',
         'Carts': 'carts', 'Shutters': 'shutters', 'Markets': 'markets', 'Crowd': 'crowd', 'Music from shops': 'music', 'Horns': 'horns', 'Darshini': 'darshini'}
TIMES = ['Dawn', 'Morning', 'Afternoon', 'Evening', 'Night']
rows = json.load(open(sys.argv[1]))
if isinstance(rows, dict): rows = rows.get('values', [])
def num(x):
    try: return max(0, min(100, float(x)))
    except (TypeError, ValueError): return 0
out = []
for r in rows:
    r = list(r) + [''] * (8 - len(r))
    t, name = str(r[0]).strip(), str(r[1]).strip()
    if not t or not name: continue
    if t not in TIMES: sys.exit('Unknown time of day: ' + t)
    if name not in FILES: sys.exit('No audio file for sound: ' + name)
    v = [round(num(x) / 100, 2) for x in r[2:8]]
    out.append("{ n: %s, f: '%s', t: %d, v: %s }" % (json.dumps(name), FILES[name], TIMES.index(t), json.dumps(v)))
js = 'const MIX = [\n' + ',\n'.join(out) + '\n];'
p = 'src/Place.dc.html'; s = open(p).read()
s, n = re.subn(r'const MIX = \[.*?\n\];', lambda m: js, s, flags=re.S)
if n != 1: sys.exit('MIX block not found')
open(p, 'w').write(s); print(js)
