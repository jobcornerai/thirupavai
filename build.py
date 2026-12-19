#!/usr/bin/env python3
"""Build index.html SECTIONS from sections-data.txt + Thiruppavai DATA already in index.html.
Extra sections (guruparampara, palliyezhuchi, chatushloki, ranganatha...) go in
extra-sections.txt with same format: ##id|chip|title  then groups headed by ###label|title
Names sections: each line is a group line under one group.
"""
import json, pathlib, re, sys
root = pathlib.Path(__file__).parent
html = (root / "index.html").read_text(encoding="utf-8")

# Thiruppavai data: from SECTIONS if already built, else DATA
tp = None
m = re.search(r"const SECTIONS = (\[.*?\]);\nconst main", html, re.S)
if m:
    secs = json.loads(m.group(1))
    for s in secs:
        if s["id"] == "thiruppavai":
            tp = [{"n": g["n"], "title": g["title"], "lines": g["lines"]} for g in s["groups"]]
if tp is None:
    m = re.search(r"const DATA = (\[.*?\]);\nconst main", html, re.S)
    tp = json.loads(m.group(1))
assert tp and len(tp) == 31

def parse(fname):
    p = root / fname
    if not p.exists():
        return []
    sections, cur, grp = [], None, None
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("##") and not line.startswith("###"):
            parts = line[2:].split("|")
            cur = {"id": parts[0], "chip": parts[1] if len(parts) > 2 else parts[1],
                   "title": parts[2] if len(parts) > 2 else parts[1], "groups": []}
            if len(parts) == 2:
                cur["chip"] = parts[1].split(" ")[-2] if False else parts[1]
            sections.append(cur); grp = None
        elif line.startswith("###"):
            parts = line[3:].split("|")
            grp = {"label": parts[0], "title": parts[1] if len(parts) > 1 else "", "lines": []}
            cur["groups"].append(grp)
        elif line.strip() or (grp is not None and line == ""):
            if grp is None:
                grp = {"label": cur["title"], "title": "", "lines": []}
                cur["groups"].append(grp)
            grp["lines"].append(line)
    for s in sections:
        for g in s["groups"]:
            while g["lines"] and g["lines"][-1] == "":
                g["lines"].pop()
    return sections

names = parse("sections-data.txt")
# short chips for name sections
chips = {"24": "24 నామాలు", "krishna108": "కృష్ణ 108", "goda108": "గోదా 108"}
for s in names:
    s["chip"] = chips.get(s["id"], s["chip"])
    # group names in chunks of 12 for readable cards, keep numbering in label
    lines = s["groups"][0]["lines"]
    groups = []
    for i in range(0, len(lines), 12):
        chunk = lines[i:i+12]
        groups.append({"label": f"{i+1}–{i+len(chunk)}", "title": "", "lines": chunk})
    s["groups"] = groups
    print(s["id"], len(lines))

extra = parse("extra-sections.txt")
order = ["24", "krishna108", "goda108", "goda-mangalashasanam", "guruparampara", "palliyezhuchi",
         "thiruppavai", "sattumurai", "chatushloki", "ranganatha"]
by_id = {s["id"]: s for s in names + extra}
by_id["thiruppavai"] = {
    "id": "thiruppavai", "chip": "తిరుప్పావై", "title": "తిరుప్పావై — తనియన్ + 30 పాశురాలు",
    "groups": [{"label": "తనియన్" if d["n"] == 0 else f"పాశురం {d['n']}",
                "title": d["title"], "n": d["n"], "lines": d["lines"]} for d in tp],
}
sections = [by_id[i] for i in order if i in by_id]
print("sections:", [s["id"] for s in sections])

# --- replace data + rendering ---
render_js = r'''
const main=document.getElementById('main'), nav=document.getElementById('dayNav');
let allLines=[];
function todayPasuram(){
  const now=new Date(); let start=new Date(now.getFullYear(),11,16);
  if(now<start) start=new Date(now.getFullYear()-1,11,16);
  const day=Math.floor((now-start)/86400000)+1;
  return (day>=1&&day<=30)?day:null;
}
const today=todayPasuram();
SECTIONS.forEach(sec=>{
  const head=document.createElement('div'); head.className='sec-head'; head.id='sec-'+sec.id;
  head.innerHTML=`<h2>${sec.title}</h2><button type="button" class="sec-play">▶ ఇక్కడి నుంచి పాడండి</button>`;
  main.appendChild(head);
  const chip=document.createElement('button'); chip.type='button'; chip.textContent=sec.chip;
  chip.addEventListener('click',()=>head.scrollIntoView({behavior:'smooth'}));
  nav.appendChild(chip);
  let firstLineOfSection=null;
  sec.groups.forEach(g=>{
    const card=document.createElement('section'); card.className='pasuram';
    if(sec.id==='thiruppavai') card.id='p'+g.n;
    if(sec.id==='thiruppavai'&&g.n===today) card.classList.add('is-today');
    const gh=document.createElement('div'); gh.className='p-head';
    gh.innerHTML=`<span class="p-num">${g.label}</span>`+(g.title?`<span class="p-title">${g.title}</span>`:'')+
      ((sec.id==='thiruppavai'&&g.n===today)?'<span class="p-today">★ ఈరోజు పాశురం</span>':'');
    card.appendChild(gh);
    g.lines.forEach(txt=>{
      if(txt===''){const sp=document.createElement('div');sp.className='stanza-gap';card.appendChild(sp);return;}
      const d=document.createElement('div'); d.className='line'; d.dataset.text=txt;
      d.dataset.section=sec.chip; d.dataset.label=g.label;
      txt.split(/\s+/).forEach((w,wi,arr)=>{const s=document.createElement('span');s.className='w';s.textContent=w;d.appendChild(s);if(wi<arr.length-1)d.appendChild(document.createTextNode(' '));});
      d.title='ఇక్కడి నుంచి పాడండి';
      d.addEventListener('click',()=>startAt(allLines.indexOf(d)));
      card.appendChild(d); allLines.push(d);
      if(!firstLineOfSection) firstLineOfSection=d;
    });
    main.appendChild(card);
  });
  head.querySelector('.sec-play').addEventListener('click',()=>{if(firstLineOfSection)startAt(allLines.indexOf(firstLineOfSection));});
});
const todayBtn=document.getElementById('todayBtn');
if(today){todayBtn.textContent=`★ ఈరోజు ధనుర్మాసం ${today}వ రోజు — పాశురం ${today} పాడండి`;
  todayBtn.addEventListener('click',()=>{const el=document.querySelector(`#p${today} .line`); startAt(allLines.indexOf(el));});}
else{todayBtn.textContent='▶ మొదటి నుంచి పాడండి'; todayBtn.addEventListener('click',()=>startAt(0));}
'''

# replace old DATA/SECTIONS + rendering up to voice logic
pat = re.compile(r"const (?:DATA|SECTIONS) = .*?\n(?=let idx=-1)", re.S)
new = "const SECTIONS = " + json.dumps(sections, ensure_ascii=False) + ";\n" + render_js.strip() + "\n"
html2, n = pat.subn(lambda m: new, html, count=1)
assert n == 1, "render block not found"
html = html2

# now-text uses section+label
html = html.replace(
    "const el=allLines[i], pn=el.dataset.pasuram;\n    nowEl.textContent=(pn==='0'?'తనియన్':'పాశురం '+pn)+'  ·  లైన్ '+(i+1)+' / '+allLines.length;",
    "const el=allLines[i];\n    nowEl.textContent=el.dataset.section+' · '+el.dataset.label+'  ·  '+(i+1)+' / '+allLines.length;")

# section heading CSS
if ".sec-head" not in html:
    html = html.replace("main{max-width:780px;",
        ".sec-head{display:flex;align-items:center;justify-content:space-between;gap:.8rem;flex-wrap:wrap;margin:1.6rem 0 .9rem;scroll-margin-top:64px}\n"
        ".sec-head h2{font-family:\"Noto Serif Telugu\",serif;font-size:1.45rem;color:var(--maroon)}\n"
        ".sec-play{font-family:inherit;cursor:pointer;border:1px solid var(--gold);background:#fff;color:var(--maroon2);border-radius:999px;padding:.4rem .95rem;font-weight:700;font-size:.88rem;white-space:nowrap}\n"
        "main{max-width:780px;")
(root / "index.html").write_text(html, encoding="utf-8")
print("index bytes", len(html.encode()))
