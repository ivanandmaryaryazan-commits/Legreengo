"""Read-only research snapshot and conservative owner help. No diagnosis or photo inference on free Render."""
from flask import request, make_response, abort
from pathlib import Path
from contextlib import closing
from datetime import date
import sqlite3,re
ROOT=Path(__file__).parent/"science_data"
SPECIES={"hamster":"Хомяк","rat":"Крыса","mouse":"Мышь","guinea_pig":"Морская свинка","chinchilla":"Шиншилла","degu":"Дегу","gerbil":"Песчанка","other":"Другой / не уверен"}
RED={"breathing":"Тяжёлое дыхание / открытый рот","collapse":"Не реагирует / потеря сознания","bleeding":"Сильное кровотечение","seizure":"Судороги","trauma":"Серьёзная травма","poison":"Подозрение на отравление","urine":"Не может помочиться"}
URGENT=re.compile(r'задыха|не\s+дыш|тяж[её]л\w*\s+дыш|дыш\w*\s+тяж|открыт\w*\s+рот|судорог|потер\w*\s+сознани|не\s+реагир|сильн\w*\s+кровотеч|отрав|не\s+мож\w*\s+помоч',re.I)
APPETITE=re.compile(r'не\s+(ест|кушает|какает)|отказ\w*\s+от\s+(еды|корма)|перестал\w*\s+есть|нет\s+(кала|стула|испражнений)',re.I)
CLINICS=[
 ("Рязань","Доктор ВЕТ","ул. Новосёлов 37","+7 (4912) 772-422","https://doctorvet62.ru/lechenie-gryzunov"),
 ("Москва","Белый Клык — Пресня","Красная Пресня 6/2","+7 (967) 255-32-90","https://bkvet.ru/contacts/presnya/"),
 ("Санкт-Петербург","Свой Доктор","ул. Дыбенко 8 корп. 3","+7 (812) 220-10-44","https://svoydoctor-spb.ru/ratolog"),
 ("Казань","Казанская ветеринарная больница","ул. Татарстан 52","293-07-00 (местный номер)","https://kazvethospital.net/ratologiya"),
 ("Екатеринбург","Доктор Айболит","ул. Рассветная 3Б","+7 (343) 288-72-04","https://doktor-aybolit.com/")]
def db(name="rodent_pilot.sqlite3"):
    c=sqlite3.connect((ROOT/name).resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
    c.row_factory=sqlite3.Row
    return c
def totals():
    with closing(db()) as c, closing(db("rodent_open_texts.sqlite3")) as t:
        return c.execute("SELECT count(*) FROM works").fetchone()[0],t.execute("SELECT count(*) FROM texts").fetchone()[0]
def route_help(species,description,flags,checked,appetite):
    if flags or URGENT.search(description) or (species in ("guinea_pig","chinchilla","degu") and (appetite or APPETITE.search(description))):
        return "urgent","Свяжитесь с ветеринарной клиникой сейчас. Не ждите ответа чата или анализа фотографии."
    if description.strip() or appetite or not checked:
        return "contact","Свяжитесь с ветеринаром, который принимает этот вид, сегодня; уточните срочность по телефону."
    return "unknown","Данных недостаточно. Отсутствие отметок не исключает заболевание. При изменении состояния обратитесь к ветеринару."
def install(m):
    app=m.app;s=m.s
    def output(title,body):
        response=make_response(m.layout(title,'<div class="va-root">'+body+'</div>'))
        response.headers["Cache-Control"]="no-store"
        response.headers["Referrer-Policy"]="no-referrer"
        return response
    def links():
        return '<div class="va-links"><a href="/vet-ai">Помощь питомцу</a><a href="/vet-ai/library">Научная библиотека</a><a href="/community-help">Найти врача</a></div>'
    @app.route("/vet-ai",methods=["GET","POST"])
    def vet_ai():
        if request.method=="POST" and (request.content_length or 0)>16000:abort(413)
        desc=request.form.get("description","")[:3000] if request.method=="POST" else ""
        species=request.form.get("species","other")
        if species not in SPECIES:species="other"
        city=request.form.get("city","")[:100]
        flags=set(request.form.getlist("red"))&set(RED)
        checked=request.form.get("checked")=="1"
        appetite=request.form.get("appetite")=="1"
        result=""
        if request.method=="POST" and (request.form.get("stage")=="assess" or URGENT.search(desc)):
            level,action=route_help(species,desc,flags,checked,appetite)
            result='<section class="va-result '+level+'"><h2>Маршрут помощи</h2><strong>'+s(action)+'</strong><p>Специалист: ветеринар по экзотическим млекопитающим (ратолог). При срочном состоянии — ближайшая клиника, способная принять и стабилизировать питомца.</p><h3>До обращения</h3><ul><li>Обеспечьте спокойствие, избегайте ненужного удерживания.</li><li>Не давайте лекарства самостоятельно и не проводите процедуры.</li><li>Сообщите врачу, когда появились признаки, как меняются аппетит, выделения, вес и поведение.</li></ul></section>'
            result+='<section class="va-panel"><h2>Клиники по городу</h2>'
            hits=[r for r in CLINICS if r[0].casefold()==city.strip().casefold()] if 0<=(date.today()-date(2026,12,10)).days<=90 else []
            if not hits:result+='<p>В локальном реестре нет актуального совпадения. Позвоните в местную ветеринарную клинику и уточните приём грызунов.</p>'
            for town,name,address,phone,url in hits:
                result+='<article><b>'+s(name)+'</b><p>'+s(address)+' · '+s(phone)+'</p><a href="'+s(url)+'" rel="noopener noreferrer">Официальный сайт</a><p>Проверено 10.12.2026. Наличие врача, приём конкретного вида и время работы уточняйте по телефону.</p></article>'
            result+='</section>'
        fields='<input type="hidden" name="stage" value="assess">'+m.select("Вид питомца","species",SPECIES.items(),species)+m.field("Город проживания","city",city,"text",'maxlength="100"')+m.area("Что беспокоит питомца?","description",desc)
        fields+='<fieldset class="va-check"><legend>Есть ли опасные признаки?</legend>'+''.join('<label><input type="checkbox" name="red" value="'+k+'"'+(' checked' if k in flags else '')+'> '+s(v)+'</label>' for k,v in RED.items())+'<label><input type="checkbox" name="appetite" value="1"'+(' checked' if appetite else '')+'> Отказ от пищи / отсутствие испражнений</label><label><input type="checkbox" name="checked" value="1"'+(' checked' if checked else '')+'> Я проверил указанные признаки (не исключает болезнь)</label></fieldset>'
        n,t=totals()
        body='<section class="va-hero"><small>LEGREENGO · НАУКА И ЗАБОТА</small><h1>Vet AI</h1><p>Помощь владельцу грызуна: описание состояния, ориентир по срочности и поиск специалиста.</p><div class="va-status">Демо · маршрутизация по правилам, AI-модель и фотоанализ на сервере не подключены.</div></section>'+links()+'<section class="va-warning"><strong>Неотложное состояние?</strong> При затруднённом дыхании, судорогах, потере сознания или сильном кровотечении звоните в ветеринарную клинику сейчас.</section>'+result+'<section class="va-panel"><h2>Расскажите о питомце</h2><p>Не указывайте личные данные. Описание не сохраняется в пользовательской базе.</p>'+m.form("/vet-ai",fields,"Получить маршрут помощи")+'</section><section class="va-panel"><h2>Помощь по фотографии</h2><p>Анализ фото доступен в отдельном локальном прототипе после установки модели. На этом сервере загрузка фото отключена: фотография не отправляется и не хранится.</p></section><section class="va-panel"><h2>Научная библиотека</h2><p>'+str(n)+' библиографическая запись · '+str(t)+' лицензированных текста. Материалы не прошли клиническую экспертизу.</p><a href="/vet-ai/library">Открыть библиотеку →</a></section>'
        return output("Vet AI",body)
    @app.get("/vet-ai/library")
    def library():
        q=request.args.get("q","")[:120];tax=request.args.get("tax","")
        if tax not in SPECIES:tax=""
        try:page=max(1,min(500,int(request.args.get("page","1"))))
        except ValueError:page=1
        words=re.findall(r"[\w-]{2,40}",q,re.UNICODE)[:8]
        where=["1=1"];params=[]
        if tax:where.append("EXISTS(SELECT 1 FROM tags t WHERE t.id=w.id AND t.taxon=?)");params.append(tax)
        for word in words:where.append("(w.title LIKE ? OR w.authors LIKE ? OR w.doi LIKE ?)");params.extend(["%"+word+"%"]*3)
        clause=" AND ".join(where)
        with closing(db()) as c, closing(db("rodent_open_texts.sqlite3")) as t:
            count=c.execute("SELECT count(*) FROM works w WHERE "+clause,params).fetchone()[0]
            rows=c.execute("SELECT w.* FROM works w WHERE "+clause+" ORDER BY w.year DESC,w.id LIMIT 30 OFFSET ?",params+[(page-1)*30]).fetchall()
            texts={x["id"] for x in t.execute("SELECT id FROM texts")}
        from urllib.parse import urlencode
        b='<section class="va-hero"><small>LEGREENGO SCIENCE</small><h1>Научная библиотека</h1><p>Библиография по грызунам. Не является каталогом утверждённых медицинских рекомендаций.</p></section>'+links()
        b+='<section class="va-panel"><form method="get" action="/vet-ai/library"><label>Поиск по названию, автору, DOI (англоязычные термины предпочтительны)<input name="q" maxlength="120" value="'+s(q)+'"></label><label>Группа животных<select name="tax"><option value="">Все виды</option>'+''.join('<option value="'+k+'"'+(' selected' if k==tax else '')+'>'+s(v)+'</option>' for k,v in SPECIES.items())+'</select></label><button type="submit">Найти</button></form><p>Найдено: '+str(count)+' · страница '+str(page)+'</p></section><div class="va-library">'
        for r in rows:
            url=r["url"] or ""
            if not url.startswith("https://"):url="https://europepmc.org/"
            b+='<article><small>'+s(str(r["year"] or "—"))+' · '+s(r["kind"] or "Тип не указан")+' · ожидает проверки</small><h3>'+s(r["title"] or "Без названия")+'</h3><p>'+s(r["authors"] or "")+'</p><a href="'+s(url)+'" rel="noopener noreferrer">Первоисточник ↗</a>'
            if r["id"] in texts:b+=' · <a href="/vet-ai/text?'+s(urlencode({"id":r["id"]}))+'">Локальный научный текст</a>'
            b+='</article>'
        b+='</div><div class="va-links">'
        for label,p in (("← Назад",page-1),("Далее →",page+1)):
            if p>=1 and (p-1)*30<count:b+='<a href="/vet-ai/library?'+s(urlencode({"q":q,"tax":tax,"page":p}))+'">'+label+'</a>'
        return output("Научная библиотека",b+'</div>')
    @app.get("/vet-ai/text")
    def text_page():
        sid=request.args.get("id","")[:120]
        with closing(db("rodent_open_texts.sqlite3")) as c:r=c.execute("SELECT * FROM texts WHERE id=?",(sid,)).fetchone()
        if not r:abort(404)
        return output("Научный текст",links()+'<section class="va-panel"><h1>'+s(r["title"])+'</h1><p>'+s(r["authors"] or "")+'</p><p>Лицензия: '+s(r["license_url"])+' · извлечённый текст без рисунков и таблиц</p><p>Не прошёл клиническую экспертизу. <a href="https://europepmc.org/articles/'+s(r["pmcid"])+'">Оригинал</a></p><div class="va-prose">'+s(r["body"])+'</div></section>')
    def home_card(u=None):
        professional=u and u["role"]!="buyer"
        title="Научные знания для вашей работы" if professional else "Что беспокоит вашего питомца?"
        return '<section class="va-entry"><div class="va-entry-head"><span class="va-entry-mark">'+m.icon("VET")+'</span><div><small>LEGREENGO · VET AI</small><h2>'+title+'</h2></div></div><p>Ветеринарная помощь и научная библиотека по грызунам.</p>'+m.form("/vet-ai",'<input type="hidden" name="stage" value="start"><label class="va-entry-label">Описание состояния<input name="description" maxlength="3000" placeholder="Например, питомец перестал есть…"></label>',"Открыть помощника →")+'<div class="va-entry-foot"><a href="/vet-ai/library">Научная библиотека →</a><span>Демо · без диагноза и назначения лечения</span></div></section>'
    return home_card
