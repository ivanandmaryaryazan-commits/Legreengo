"""Conservative incremental Europe PMC ingestion. No scraping or access bypass.
Run against the isolated science branch; never modifies the live application.
"""
import json, sqlite3, time, urllib.request, urllib.parse, urllib.error, re, hashlib, sys, os
from pathlib import Path
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

ROOT=Path(sys.argv[1]).resolve()/"community04"/"science_data"
OUT=ROOT/"expansion"
OUT.mkdir(exist_ok=True)
STATE=OUT/"state.json"
state=json.loads(STATE.read_text()) if STATE.exists() else {"queries":{},"round":0,"not_before":0,"blocked":False,"runs":0}
now=lambda:int(time.time())
BASE="https://www.ebi.ac.uk/europepmc/webservices/rest/"
TAX={
"hamster":["hamster","Mesocricetus","Phodopus","Cricetulus"],
"rat":["pet rat","fancy rat","companion rat","Rattus norvegicus"],
"mouse":["pet mouse","pet mice","Mus musculus"],
"guinea_pig":["guinea pig","Cavia porcellus"],
"chinchilla":["chinchilla","Chinchilla lanigera"],
"degu":["degu","Octodon degus"],
"gerbil":["gerbil","Meriones unguiculatus"],
"other":["pet rodents","companion rodents","dormouse","jerboa","capybara","prairie dog","African pygmy dormouse"]}
TOPICS={
"clinical":["veterinary","clinical","pet","diagnosis","disease","dentistry","anesthesia","surgery","epidemiology","pathology"],
"welfare":["husbandry","welfare","housing","enrichment","bedding","behaviour","behavior","stress"],
"nutrition":["nutrition","diet","feeding","feed","nutrient","digestibility","vitamin"],
"reproduction":["breeding","reproduction","pregnancy","genetics","neonatal"],
"materials":["wood","substrate","bedding","toxicity","enrichment","running wheel"]}
def expr(xs):return "("+" OR ".join('TITLE_ABS:"'+x+'"' for x in xs)+")"
# Stable historical ranges prevent a rolling newest-first search from endlessly repeating.
QUERIES=[(t,k,y,expr(names)+" AND "+expr(words)+" AND FIRST_PDATE:["+str(y)+"-01-01 TO "+str(y+4)+"-12-31]") for y in (2022,2017,2012,2007,2002,1997,1992,1987,1982,1977,1972,1967,1962,1957,1952,1947,1942,1937,1932,1927,1922) for k,words in TOPICS.items() for t,names in TAX.items()]
ALLOWED={"https://creativecommons.org/licenses/by/4.0/","https://creativecommons.org/publicdomain/zero/1.0/"}
c=sqlite3.connect(OUT/"incremental.sqlite3",uri=True)
c.executescript("""
CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY,doi TEXT,pmid TEXT,pmcid TEXT,title TEXT,year TEXT,authors TEXT,journal TEXT,kind TEXT,oa_flag TEXT,review_status TEXT DEFAULT 'candidate');
CREATE INDEX IF NOT EXISTS ix_doi ON records(doi);
CREATE INDEX IF NOT EXISTS ix_pmid ON records(pmid);
CREATE INDEX IF NOT EXISTS ix_pmcid ON records(pmcid);
CREATE TABLE IF NOT EXISTS tags(id TEXT,taxon TEXT,topic TEXT,PRIMARY KEY(id,taxon,topic));
CREATE TABLE IF NOT EXISTS texts(pmcid TEXT PRIMARY KEY,title TEXT,authors TEXT,doi TEXT,license_url TEXT,sha256 TEXT,body TEXT,source_url TEXT,review_status TEXT DEFAULT 'candidate');
CREATE TABLE IF NOT EXISTS attempts(pmcid TEXT PRIMARY KEY,status TEXT,attempted INTEGER);
""")
c.execute("ATTACH DATABASE ? AS pilot",((ROOT/"rodent_pilot.sqlite3").resolve().as_uri()+"?mode=ro",))
c.execute("ATTACH DATABASE ? AS oldtexts",((ROOT/"rodent_open_texts.sqlite3").resolve().as_uri()+"?mode=ro",))
def save():
    c.commit()
    state["new_records"]=c.execute("SELECT count(*) FROM records").fetchone()[0]
    state["new_texts"]=c.execute("SELECT count(*) FROM texts").fetchone()[0]
    state["last_checked"]=datetime.now(timezone.utc).isoformat()
    tmp=STATE.with_suffix(".tmp");tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2));tmp.replace(STATE)
class Pause(Exception):pass
last=0
def fetch(endpoint,limit):
    global last
    time.sleep(max(0,12-(time.monotonic()-last)))
    last=time.monotonic()
    try:
        req=urllib.request.Request(BASE+endpoint,headers={"User-Agent":"LEGREENGO-Science/1.0 (small sequential research import)","Accept":"application/json, application/xml"})
        with urllib.request.urlopen(req,timeout=25) as r:
            raw=r.read(limit+1)
            if len(raw)>limit:raise ValueError("response too large")
            return raw
    except urllib.error.HTTPError as e:
        if e.code==403:
            state["blocked"]=True;state["last_status"]="HTTP 403: halted, manual review required";raise Pause()
        if e.code==429 or e.code>=500:
            v=e.headers.get("Retry-After","")
            try:delay=int(v)
            except ValueError:
                try:delay=int(parsedate_to_datetime(v).timestamp()-now())
                except Exception:delay=0
            state["not_before"]=now()+max(21600,delay);state["last_status"]="HTTP "+str(e.code)+": cooling down";raise Pause()
        raise
    except (TimeoutError,urllib.error.URLError):
        state["not_before"]=now()+21600;state["last_status"]="Network timeout: cooling down";raise Pause()
def clean(x):return str(x or "").strip()
def ingest(r,t,k):
    sid=clean(r.get("source"))+":"+clean(r.get("id"))
    doi=clean(r.get("doi")).lower();pmid=clean(r.get("pmid") or (r.get("id") if r.get("source")=="MED" else ""));pmcid=clean(r.get("pmcid")).upper()
    if not r.get("title") or sid==":":return 0
    p=(sid,doi,doi,pmid,pmid,pmcid,pmcid)
    where="id=? OR (?<>'' AND lower(doi)=?) OR (?<>'' AND pmid=?) OR (?<>'' AND pmcid=?)"
    old=c.execute("SELECT id FROM pilot.works WHERE "+where+" LIMIT 1",p).fetchone()
    if old:return 0
    found=c.execute("SELECT id FROM records WHERE "+where+" LIMIT 1",p).fetchone()
    if found:sid=found[0]
    else:c.execute("INSERT INTO records(id,doi,pmid,pmcid,title,year,authors,journal,kind,oa_flag) VALUES(?,?,?,?,?,?,?,?,?,?)",(sid,doi,pmid,pmcid,clean(r.get("title")),clean(r.get("pubYear")),clean(r.get("authorString")),clean(r.get("journalTitle")),clean(r.get("pubType")),clean(r.get("isOpenAccess"))))
    c.execute("INSERT OR IGNORE INTO tags VALUES(?,?,?)",(sid,t,k))
    return int(not found)
def search_one():
    idx=state["round"]
    for _ in QUERIES:
        t,k,y,q=QUERIES[idx%len(QUERIES)];idx+=1;key=f"{t}:{k}:{y}"
        cursor=state["queries"].get(key,"*")
        if cursor!="done":break
    else:return
    params={"query":q,"format":"json","resultType":"lite","pageSize":50,"cursorMark":cursor}
    d=json.loads(fetch("search?"+urllib.parse.urlencode(params),3_000_000))
    rows=d.get("resultList",{}).get("result",[])
    added=sum(ingest(r,t,k) for r in rows)
    nxt=d.get("nextCursorMark")
    state["queries"][key]=nxt if rows and nxt and nxt!=cursor else "done"
    state["round"]=idx
    state["last_batch"].append({"query":key,"received":len(rows),"new":added,"hits":d.get("hitCount")})
    save()
def text_one():
    r=c.execute("""SELECT pmcid,title,authors,doi FROM (
      SELECT pmcid,title,authors,doi,kind,oa_flag FROM pilot.works UNION ALL
      SELECT pmcid,title,authors,doi,kind,oa_flag FROM records
    ) w WHERE oa_flag='Y' AND pmcid LIKE 'PMC%' AND lower(coalesce(kind,'')) NOT LIKE '%retract%' AND lower(coalesce(kind,'')) NOT LIKE '%preprint%'
    AND NOT EXISTS(SELECT 1 FROM attempts a WHERE a.pmcid=w.pmcid)
    AND NOT EXISTS(SELECT 1 FROM oldtexts.texts a WHERE a.pmcid=w.pmcid)
    AND NOT EXISTS(SELECT 1 FROM texts a WHERE a.pmcid=w.pmcid)
    ORDER BY (CASE WHEN lower(title) LIKE '%pet %' OR lower(title) LIKE '%companion%' OR lower(title) LIKE '%veterinary%' THEN 4 ELSE 0 END + CASE WHEN lower(title) LIKE '%welfare%' OR lower(title) LIKE '%clinical%' OR lower(title) LIKE '%dent%' THEN 2 ELSE 0 END) DESC,pmcid LIMIT 1""").fetchone()
    if not r:return
    pmcid,title,authors,doi=r
    if not re.fullmatch(r"PMC\d+",pmcid):
        c.execute("INSERT OR IGNORE INTO attempts VALUES(?,?,?)",(pmcid,"invalid_id",now()));return
    status="not_eligible"
    try:
        raw=fetch(pmcid+"/fullTextXML",10_000_000)
        if re.search(br"<!ENTITY",raw,re.I):raise ValueError("unsafe XML")
        root=ET.fromstring(raw);licenses=set()
        for lic in root.findall("./front/article-meta/permissions/license"):
            for el in lic.iter():
                for key,val in el.attrib.items():
                    if key.endswith("href") and "creativecommons.org/" in val:
                        licenses.add(val.replace("http://","https://").rstrip("/")+"/")
        body=root.find("./body")
        if len(licenses)==1 and licenses.issubset(ALLOWED) and body is not None:
            paragraphs=[]
            def walk(el):
                if el.tag in ("fig","table-wrap","supplementary-material","media","graphic","boxed-text"):return
                if el.tag in ("p","title"):
                    t=" ".join("".join(el.itertext()).split())
                    if t:paragraphs.append(t)
                else:
                    for ch in el:walk(ch)
            walk(body)
            if paragraphs:
                c.execute("INSERT INTO texts(pmcid,title,authors,doi,license_url,sha256,body,source_url) VALUES(?,?,?,?,?,?,?,?)",(pmcid,title,authors,doi,next(iter(licenses)),hashlib.sha256(raw).hexdigest(),"\n\n".join(paragraphs),"https://europepmc.org/articles/"+pmcid))
                status="stored"
    except urllib.error.HTTPError as e:status="http_"+str(e.code)
    except (ValueError,ET.ParseError):status="invalid_or_oversize"
    c.execute("INSERT OR REPLACE INTO attempts VALUES(?,?,?)",(pmcid,status,now()))
    state["last_batch"].append({"pmcid":pmcid,"status":status})
    save()
if state.get("blocked") or state.get("not_before",0)>now():
    print("DEFERRED",state.get("last_status"));sys.exit(0)
state["runs"]+=1;state["last_batch"]=[];state["last_status"]="ok"
try:
    for fn in (search_one,search_one,text_one,text_one):fn()
except Pause:pass
finally:
    save()
assert c.execute("PRAGMA main.integrity_check").fetchone()[0]=="ok"
print("IMPORT_SUMMARY",json.dumps({k:state[k] for k in ("runs","new_records","new_texts","last_status","last_batch")},ensure_ascii=False))
c.close()
