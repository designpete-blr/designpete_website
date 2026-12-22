import re, json, urllib.parse, os, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(HERE, 'src'))
# Photos: img/<id>.<ext> fills the placeholder tagged data-img="<id>". photos.json lists every slot.
CATALOG = json.load(open(os.path.join(HERE, 'photos.json')))
ALT = {c['id']: c['photo'] for c in CATALOG}
FIT = {c['id']: c['fit'] for c in CATALOG if c.get('fit')}
NAME = {c['id']: c.get('name', c['id']) for c in CATALOG}
IMG, DARK = {}, {}
IMGDIR = os.path.join(HERE, 'img')
for fn in sorted(os.listdir(IMGDIR)) if os.path.isdir(IMGDIR) else []:
    stem, ext = os.path.splitext(fn)
    if ext.lower() not in ('.webp', '.jpg', '.jpeg', '.png', '.avif', '.gif', '.svg'):
        continue
    v = hashlib.md5(open(os.path.join(IMGDIR, fn), 'rb').read()).hexdigest()[:8]
    if stem in ALT:
        IMG[stem] = f'img/{fn}?v={v}'
    elif stem.endswith('-dark') and stem[:-5] in ALT:  # white logo for the dark footer
        DARK[stem[:-5]] = f'img/{fn}?v={v}'
PAGES = [('Main', 'home'), ('Perspectives', 'perspectives'), ('Markets-Bazaars', 'markets-bazaars'),
         ('Modern-City-Life', 'cities-urban-life'), ('India-Indianness', 'india-indianness'),
         ('Brand-Bengaluru', 'brand-bengaluru'), ('Place', 'place'), ('Proposal', 'proposal'),
         ('People', 'people'), ('Intervention', 'brief')]
FILE2PAGE = {f + '.dc.html': p for f, p in PAGES}
TITLES = {'home': 'Designpete Bengaluru', 'perspectives': 'Perspectives', 'markets-bazaars': 'Markets & Bazaars',
          'cities-urban-life': 'Cities & Urban Life', 'india-indianness': 'India & Indianness',
          'brand-bengaluru': 'Brand Bengaluru', 'place': 'Veerapillai Street', 'proposal': 'Designpete proposal',
          'people': 'People', 'brief': 'Intervention brief'}

def scope_css(css, sc):
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    out = []; i = 0
    while i < len(css):
        j = css.find('{', i)
        if j < 0: break
        sel = css[i:j].strip()
        if sel.startswith('@media'):
            depth = 1; k = j + 1
            while depth:
                if css[k] == '{': depth += 1
                elif css[k] == '}': depth -= 1
                k += 1
            out.append(sel + '{' + scope_css(css[j+1:k-1], sc) + '}'); i = k; continue
        if sel.startswith('@'):
            # keep the whole block (keyframes, font-face...), matching nested braces
            depth = 1; k = j + 1
            while depth and k < len(css):
                if css[k] == '{': depth += 1
                elif css[k] == '}': depth -= 1
                k += 1
            out.append(sel + css[j:k]); i = k; continue
        k = css.find('}', j)
        body = css[j+1:k]
        if sel in ('body', 'html'): out.append(f'{sc}{{{body}}}')
        else: out.append(','.join(f'{sc} {s.strip()}' for s in sel.split(',')) + '{' + body + '}')
        i = k + 1
    return '\n'.join(out)

def fix_links(t, page):
    def r(m):
        href = m.group(1)
        if href.startswith(('http', 'mailto:', 'tel:')) or '{{' in href: return m.group(0)
        if href.startswith('#'):
            return f'href="#{page}" data-goto="{href[1:]}"' if href[1:] else m.group(0)
        f, _, anchor = href.partition('#')
        if f not in FILE2PAGE and not f.endswith('.dc.html'): return m.group(0)
        p = FILE2PAGE.get(f, 'home')
        return f'href="#{p}"' + (f' data-goto="{anchor}"' if anchor else '')
    return re.sub(r'href="([^"]*)"', r, t)

css_all, sections, tpls, comps = [], [], {}, []
for f, page in PAGES:
    s = open(f + '.dc.html').read()
    helmet = re.search(r'<helmet>(.*?)</helmet>', s, re.S).group(1)
    style = '\n'.join(re.findall(r'<style>(.*?)</style>', helmet, re.S))
    css_all.append(f'/* {page} */\n' + scope_css(style, f'#p-{page}'))
    body = re.search(r'</helmet>(.*?)</x-dc>', s, re.S).group(1)
    body = fix_links(body, page)
    if 'id="comments"' in body:
        i = body.index('<section id="comments"'); j = body.index('</section>', i)
        sec = body[i:j]
        sec = sec.replace('Leave a thought, a memory or a question. No sign-up needed.', 'Leave a thought, a memory or a question.')
        sec = sec.replace('<input type="text" placeholder="Anonymous"', '<input type="text" maxlength="60" data-cname placeholder="Anonymous"')
        sec = sec.replace('<textarea rows="4"', '<textarea rows="4" maxlength="1200" data-ctext')
        sec = sec.replace('<span style="font-size:13px;color:#5C5C5C">Be kind. Comments are public.</span>', '<span data-cmsg role="status" style="font-size:13px;color:#5C5C5C">Be kind. Comments are public.</span>')
        sec = sec.replace('<button type="button" style="font:inherit;font-size:15px;font-weight:500;background:#F1E59A', '<button type="button" data-cpost style="font:inherit;font-size:15px;font-weight:500;background:#F1E59A')
        k = sec.index('<div class="lb">3 comments</div>')
        sec = sec[:k] + '<div class="lb" data-ccount>Comments</div><div data-clist style="display:flex;flex-direction:column;max-width:760px;margin-top:8px"><p style="margin:20px 0 0;font-size:15px;color:#5C5C5C">Loading comments…</p></div></div></div>'
        assert all(x in sec for x in ['data-cname','data-ctext','data-cmsg','data-cpost'])
        body = body[:i] + sec + body[j:]
    tpls[page] = body
    js = re.search(r'<script type="text/x-dc" data-dc-script[^>]*>(.*?)</script>', s, re.S).group(1)
    js = js.replace('class Component extends DCLogic', 'C[' + json.dumps(page) + '] = class extends DCLogic', 1)
    comps.append('{' + js + '}')
    sections.append(f'<section class="page" id="p-{page}" data-page="{page}"></section>')

def jsstr(x): return json.dumps(x).replace('</', '<\\/')
fav = 'data:image/svg+xml,' + urllib.parse.quote(open('logo.svg').read())

RUNTIME = r'''
class DCLogic{constructor(){this.state={};this.props={};}setState(o){Object.assign(this.state,o);if(this.__r)this.__r();}}
const C={};
'''
ENGINE = r'''

function paintPhotos(root){root.querySelectorAll('[data-img]').forEach(el=>{const id=el.dataset.img;if(!id)return;const src=IMG[id];
 const lab=el.firstElementChild&&el.firstElementChild.tagName==='SPAN'?el.firstElementChild:null;
 if(src){const st=el.style,fit=FIT[id];st.setProperty('background-image','url("'+src+'")','important');st.setProperty('background-size',fit||'cover','important');
  st.setProperty('background-position','center','important');st.setProperty('background-repeat','no-repeat','important');st.setProperty('border-color','transparent','important');
  if(fit){st.setProperty('background-color','#FFFFFF','important');st.setProperty('background-origin','content-box','important');st.setProperty('padding','12px','important');}
  el.classList.add('has-img');el.setAttribute('role','img');el.setAttribute('aria-label',ALT[id]||'');if(lab)lab.style.visibility='hidden';return;}
 if(el.querySelector('.phid'))return;const t=document.createElement('b');t.className='phid';t.textContent=NAME[id]||id;t.title=id;
 if(lab){lab.prepend(t);}else{t.style.cssText='position:absolute;top:10px;left:10px';if(getComputedStyle(el).position==='static')el.style.position='relative';el.append(t);}});
root.querySelectorAll('[data-logo]').forEach(el=>{const id=el.dataset.logo,src=DARK[id]||IMG[id];if(!src)return;const st=el.style;
 st.backgroundColor='transparent';st.backgroundImage='url("'+src+'")';st.backgroundSize='contain';st.backgroundPosition='center';st.backgroundRepeat='no-repeat';st.backgroundOrigin='content-box';st.padding='4px';st.color='transparent';st.borderColor='transparent';
 el.setAttribute('role','img');el.setAttribute('aria-label',ALT[id]||'');});}
const COLS=['#DDECE9','#F1E59A','#3D7CFF','#AAB49E'];
const SB='https://cfktbnoftxvbpnmruutn.supabase.co/rest/v1/comments',SBK='sb_publishable_2-x3CvW5c5uvFsqSBmuLQQ_rfS9L97L';
let CDATA=null,CERR=false;
function paintComments(page){const root=document.getElementById('p-'+page);const sec=root&&root.querySelector('#comments');if(!sec)return;
 const list=sec.querySelector('[data-clist]');const cnt=sec.querySelector('[data-ccount]');if(!list)return;
 list.replaceChildren();
 if(!CDATA){const p=document.createElement('p');p.style.cssText='margin:20px 0 0;font-size:15px;color:#5C5C5C';p.textContent=CERR?'Comments could not load right now. Please try again later.':'Loading comments…';list.append(p);if(cnt)cnt.textContent='Comments';return;}
 const items=CDATA.filter(c=>c.page===page).sort((a,b)=>(b.at||0)-(a.at||0));
 if(cnt)cnt.textContent=items.length===1?'1 comment':items.length+' comments';
 if(!items.length){const p=document.createElement('p');p.style.cssText='margin:20px 0 0;font-size:15px;color:#5C5C5C';p.textContent='No comments yet. Be the first to share a thought.';list.append(p);return;}
 items.forEach((c,i)=>{const row=document.createElement('div');row.style.cssText='padding:28px 0;border-bottom:1px solid #D5DACF;display:flex;flex-direction:column;gap:10px';
  const head=document.createElement('div');head.style.cssText='display:flex;align-items:center;gap:12px';
  const dot=document.createElement('span');dot.setAttribute('aria-hidden','true');dot.style.cssText='width:40px;height:40px;border-radius:50%;flex:none;background:'+COLS[i%4];
  const who=document.createElement('div');const nm=document.createElement('div');nm.style.cssText='font-size:16px;font-weight:600';nm.textContent=(c.name||'').trim()||'Anonymous';
  const dt=document.createElement('div');dt.style.cssText='font-size:13px;color:#5C5C5C;margin-top:2px';dt.textContent=c.at?new Date(c.at).toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'}):'';
  who.append(nm,dt);head.append(dot,who);
  const tx=document.createElement('p');tx.style.cssText='margin:0;padding-left:52px;max-width:64ch;font-size:17px;line-height:1.7;color:#2E2E2C;white-space:pre-line';tx.textContent=String(c.text||'');
  row.append(head,tx);list.append(row);});
}
const DPA={els:{},stop:null};window.__dpa=DPA;
window.dpAudio=function(list,stop){if(list.length)DPA.stop=stop;const want={};list.forEach(t=>{want[t.src]=t.vol;});
 Object.keys(DPA.els).forEach(k=>{if(!(k in want)){const a=DPA.els[k];a.pause();}});
 list.forEach(t=>{let a=DPA.els[t.src];if(!a){a=new Audio(t.src);a.loop=true;a.preload='auto';DPA.els[t.src]=a;}a.volume=Math.max(0,Math.min(1,t.vol));if(a.paused){const p=a.play();if(p&&p.catch)p.catch(()=>{});}});};
window.addEventListener('hashchange',()=>{const playing=Object.values(DPA.els).some(a=>!a.paused);Object.values(DPA.els).forEach(a=>a.pause());if(playing&&DPA.stop){const f=DPA.stop;DPA.stop=null;f();}});
function paintAll(){Object.keys(T).forEach(paintComments);}
function setMsg(sec,t){const m=sec.querySelector('[data-cmsg]');if(m)m.textContent=t;}
document.addEventListener('click',async e=>{const b=e.target.closest('[data-cpost]');if(!b)return;e.preventDefault();
 const sec=b.closest('#comments');const page=b.closest('.page').dataset.page;
 const name=(sec.querySelector('[data-cname]').value||'').trim().slice(0,60);const text=(sec.querySelector('[data-ctext]').value||'').trim().slice(0,1200);
 if(!text){setMsg(sec,'Write a comment first.');return;}
 b.disabled=true;b.style.opacity='.6';setMsg(sec,'Posting…');
 try{const r=await fetch(SB,{method:'POST',headers:{apikey:SBK,'Content-Type':'application/json',Prefer:'return=minimal'},body:JSON.stringify({page,name,body:text})});
  if(!r.ok)throw new Error(r.status);
  sec.querySelector('[data-ctext]').value='';setMsg(sec,'Thanks, your comment is up.');await loadComments();}
 catch(err){setMsg(sec,'Your comment could not be posted. Please try again in a moment.');}
 b.disabled=false;b.style.opacity='';});
async function loadComments(){try{const r=await fetch(SB+'?select=page,name,body,created_at&order=created_at.desc&limit=1000',{headers:{apikey:SBK}});
 if(!r.ok)throw new Error(r.status);const rows=await r.json();CERR=false;
 CDATA=rows.map(v=>({page:String(v.page||''),name:String(v.name||''),text:String(v.body||''),at:Date.parse(v.created_at)||0}));}
 catch(e){if(!CDATA)CERR=true;}paintAll();}
loadComments();setInterval(()=>{if(!document.hidden)loadComments();},30000);
const HOLE=/\{\{\s*([\w.$]+)\s*\}\}/g;
function look(ctx,p){p=p.trim();if(p==='true')return true;if(p==='false')return false;let c=ctx;for(const k of p.split('.')){if(c==null)return '';c=c[k];}return c==null?'':c;}
function sub(str,ctx){return str.replace(HOLE,(m,p)=>{const v=look(ctx,p);return (typeof v==='object'||typeof v==='function')?'':String(v);});}
function one(a){const m=/\{\{\s*([\w.$]+)\s*\}\}/.exec(a||'');return m?m[1]:'';}
function onSet(el,ty,fn){el.__on=el.__on||{};el.__on[ty]=fn;el.__lis=el.__lis||{};if(!el.__lis[ty]){el.__lis[ty]=1;el.addEventListener(ty,e=>{const f=el.__on&&el.__on[ty];if(f)f(e);});}}
function morphEl(o,n){for(const a of [...n.attributes])if(o.getAttribute(a.name)!==a.value)o.setAttribute(a.name,a.value);
 for(const a of [...o.attributes])if(!n.hasAttribute(a.name)&&a.name!=='open')o.removeAttribute(a.name);
 if(o.__on)Object.keys(o.__on).forEach(k=>{o.__on[k]=null;});if(n.__on)Object.keys(n.__on).forEach(k=>onSet(o,k,n.__on[k]));
 if(o.tagName==='TEXTAREA'||o.tagName==='INPUT'||o.tagName==='SELECT')return;morphKids(o,n);}
function morphKids(o,n){const nk=[...n.childNodes];nk.forEach((b,i)=>{const a=o.childNodes[i];
 if(!a){o.appendChild(b);return;}
 if(a.nodeType!==b.nodeType||(a.nodeType===1&&a.tagName!==b.tagName)){o.replaceChild(b,a);return;}
 if(a.nodeType!==1){if(a.nodeValue!==b.nodeValue)a.nodeValue=b.nodeValue;return;}
 morphEl(a,b);});
 while(o.childNodes.length>nk.length)o.removeChild(o.lastChild);}
function walk(node,ctx){
 for(const ch of [...node.childNodes]){
  if(ch.nodeType===3){if(ch.nodeValue.indexOf('{{')>=0)ch.nodeValue=sub(ch.nodeValue,ctx);continue;}
  if(ch.nodeType!==1)continue;
  const tag=ch.tagName.toLowerCase();
  if(tag==='sc-for'){const lst=look(ctx,one(ch.getAttribute('list')))||[];const v=ch.getAttribute('as');const out=[];
   (Array.isArray(lst)?lst:[]).forEach((it,i)=>{const c=Object.assign({},ctx);c[v]=it;c.$index=i;const t=document.createElement('div');ch.childNodes.forEach(n=>t.appendChild(n.cloneNode(true)));walk(t,c);out.push(...t.childNodes);});
   ch.replaceWith(...out);continue;}
  if(tag==='sc-if'){if(look(ctx,one(ch.getAttribute('value')))){const t=document.createElement('div');while(ch.firstChild)t.appendChild(ch.firstChild);walk(t,ctx);ch.replaceWith(...t.childNodes);}else ch.remove();continue;}
  for(const a of [...ch.attributes]){
   if(a.name.startsWith('hint-placeholder')){ch.removeAttribute(a.name);continue;}
   if(a.value.indexOf('{{')<0)continue;
   if(a.name.startsWith('on')){const fn=look(ctx,one(a.value));ch.removeAttribute(a.name);if(typeof fn==='function')onSet(ch,a.name.slice(2).toLowerCase(),fn);}
   else ch.setAttribute(a.name,sub(a.value,ctx));}
  walk(ch,ctx);}
}
function mount(page){const root=document.getElementById('p-'+page);const comp=new C[page]();
 const r=()=>{const open=[...root.querySelectorAll('details')].map(d=>d.open);const ctx=comp.renderVals()||{};const t=document.createElement('template');t.innerHTML=T[page];walk(t.content,ctx);if(root.firstChild)morphKids(root,t.content);else root.replaceChildren(t.content);
  root.querySelectorAll('details').forEach((d,i)=>{if(open[i])d.open=true;});paintPhotos(root);paintComments(page);};
 comp.__r=r;r();}
Object.keys(T).forEach(mount);
const PAGES=Object.keys(T);let pending=null;
const show=()=>{const h=location.hash.slice(1);const p=PAGES.includes(h)?h:'home';let el=null;
 document.querySelectorAll('.page').forEach(s=>{const on=s.dataset.page===p;s.classList.toggle('on',on);if(on)el=s;});
 document.title=TITLES[p]+(p==='home'?'':' · Designpete');
 document.querySelectorAll('details.mnav').forEach(d=>d.open=false);
 const t=pending&&el?el.querySelector('[id="'+pending+'"]'):null;pending=null;
 if(t)requestAnimationFrame(()=>t.scrollIntoView({behavior:'smooth'}));else window.scrollTo(0,0);};
document.addEventListener('click',e=>{const a=e.target.closest('a[href^="#"]');if(!a)return;pending=a.dataset.goto||null;
 if(a.getAttribute('href')===location.hash||(a.getAttribute('href')==='#home'&&!location.hash)){e.preventDefault();show();}});
document.addEventListener('submit',e=>e.preventDefault());
window.addEventListener('hashchange',show);show();
let lastY=scrollY;
addEventListener('scroll',()=>{const y=scrollY,d=y-lastY;const hd=document.querySelector('.page.on header');
 const busy=hd&&(hd.matches(':hover')||hd.contains(document.activeElement)||hd.querySelector('details[open]'));
 if(y<=(hd?hd.offsetHeight:80)||busy)document.body.classList.remove('hdr-hide');
 else if(d>6)document.body.classList.add('hdr-hide');
 else if(d<-6)document.body.classList.remove('hdr-hide');
 if(Math.abs(d)>6)lastY=y;},{passive:true});
document.addEventListener('focusin',e=>{if(e.target.closest('.page header'))document.body.classList.remove('hdr-hide');});
'''

page_html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="description" content="Designpete: a branded design blueprint for Bengaluru's traditional markets, starting with Veerapillai Street. Part of World Design Protopolis Bengaluru.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="{fav}">
<title>Designpete Bengaluru</title>
<style>
:root{{color-scheme:light}}
html{{background:#FFFFFF;scroll-padding-top:24px}}
body{{margin:0;background:#FFFFFF;color:#1E1E1E;font-family:'Helvetica Neue',Helvetica,Arial,sans-serif;overflow-x:clip}}
*{{box-sizing:border-box}}
img{{max-width:100%}}
.page{{display:none}}.page.on{{display:block}}
[hidden]{{display:none!important}}
.page header{{position:sticky!important;top:0;z-index:50!important;transition:transform .28s ease}}
body.hdr-hide .page header{{transform:translateY(-100%)}}
@media(prefers-reduced-motion:reduce){{.page header{{transition:none}}}}
.phid{{display:inline-block;margin-right:6px;padding:2px 6px;background:#1E1E1E;color:#FFFFFF;font:700 11px/1.3 ui-monospace,Menlo,Consolas,monospace;letter-spacing:0;text-transform:none;z-index:2}}
a,button{{transition:background-color .15s,color .15s,border-color .15s,opacity .15s}}
a:focus-visible,button:focus-visible,summary:focus-visible{{outline:3px solid #3D7CFF;outline-offset:3px}}
{chr(10).join(css_all)}
@media(max-width:760px){{.page *{{max-width:100%}}}}
</style>
</head>
<body>
{chr(10).join(sections)}
<script>
{{
{RUNTIME}
const T={{{",".join(jsstr(p)+":"+jsstr(tpls[p]) for _,p in PAGES)}}};
const TITLES={json.dumps(TITLES)};
const IMG={jsstr(IMG)},DARK={jsstr(DARK)},ALT={jsstr(ALT)},FIT={jsstr(FIT)},NAME={jsstr(NAME)};
{chr(10).join(comps)}
{ENGINE}
}}
</script>
</body>
</html>
'''
open(os.path.join(HERE, 'index.html'), 'w').write(page_html)
print('written', len(page_html), '| photos placed:', len(IMG), 'of', len(ALT))
