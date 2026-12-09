"""Living System 1.0: intent-led discovery, animal identity, role-based work.
Uses existing authenticated services. No edits to habitat planner or admin.
"""
from datetime import date
import time
from flask import request, redirect, abort

SHELLS={"discover":"Открытие","care":"Забота","pro":"Работа"}
INTENTS={
 "start":("PET","Хочу завести питомца","Первый питомец: знания, люди и подготовка.",[("EDU","Что нужно знать","/?view=academy"),("PET","Найти заводчика","/catalog?role=breeder"),("SPACE","Подготовить жилище","/my-home")]),
 "help":("VET","Нужна помощь","Выберите специалиста или откройте свои записи.",[("VET","Найти врача","/catalog?role=doctor"),("CLINIC","Ветеринарные клиники","/catalog?role=clinic"),("EVENT","Мои записи","/bookings")]),
 "home":("SPACE","Обустраиваю дом","От проекта до подходящих изделий.",[("SPACE","Открыть планировщик","/my-home"),("SHOP","Каталог и партнёры","/?view=directory"),("CLUB","Посмотреть опыт других","/structure/club?filter=owners")]),
 "friends":("CLUB","Хочу общаться","Истории, вопросы, встречи и люди.",[("CLUB","Сообщество","/structure/club"),("CHAT","Диалоги","/structure/signal"),("EVENT","Мероприятия","/?view=events")]),
 "learn":("EDU","Хочу узнать больше","Материалы сообщества и образовательные ресурсы.",[("EDU","Академия","/?view=academy"),("CLUB","Экспертные публикации","/structure/journal?edition=expert"),("LAB","Лаборатория","/?view=lab")]),
 "share":("CREATOR","Хочу поделиться опытом","Публикуйте историю и обсуждайте её с людьми.",[("CLUB","Написать в клуб","/structure/club"),("CREATOR","Мои публикации","/demo/publications"),("USER","Мой профиль","/id")])
}
ROLES={"buyer":"Владелец питомца","doctor":"Ветеринар / ратолог","clinic":"Клиника","breeder":"Заводчик / питомник","ambassador":"Амбассадор","store":"Магазин / производитель","organizer":"Организатор"}
ROLE_FOCUS={"buyer":"Уход и наблюдение","doctor":"Приём и консультации","clinic":"Пациенты и команда","breeder":"Питомцы и родословные","ambassador":"Истории и кампании","store":"Ассортимент и клиенты","organizer":"События и участники"}
ART='<svg class="lo-lineart" viewBox="0 0 360 260" fill="none" stroke="currentColor" stroke-width="1.25" stroke-linejoin="round" aria-hidden="true"><g opacity=".35"><circle cx="180" cy="130" r="118"/><circle cx="180" cy="130" r="98"/><path d="M180 0v260M0 130h360M28 34l304 192M28 226 332 34"/></g><g fill="var(--lo-paper)"><path d="M46 156 180 89 314 156 180 223Z M46 156v12l134 67 134-67v-12 M180 223v12"/><path d="M89 140V76l87-44 76 40v65l-87 44Z M89 76l76 40 87-44 M165 116v65"/><path d="M115 153v-36c0-23 29-8 29 10v40"/><path d="M89 76l38-48 49 4 76 40-87 44Z"/><ellipse cx="273" cy="125" rx="26" ry="40" transform="rotate(-25 273 125)"/><ellipse cx="273" cy="125" rx="19" ry="31" transform="rotate(-25 273 125)"/></g><g stroke="var(--lo-accent)"><path d="M46 238h134m-134-5v10m134-10v10M320 84v84m-5-84h10m-10 84h10"/><circle cx="180" cy="89" r="4" fill="var(--lo-accent)"/></g></svg>'

def install(m,demo_path,task_counts,enter):
    app=m.app
    esc=m.s
    def link(url,label,cls="lo-link",ico=None):
        return '<a class="'+cls+'" href="'+esc(url)+'">'+(m.icon(ico) if ico else "")+'<span>'+esc(label)+'</span></a>'
    def demo(u):return bool(u and demo_path())
    def start(shell,role):
        return m.form("/living/enter",'<input type="hidden" name="shell" value="'+shell+'"><input type="hidden" name="role" value="'+role+'">',"Попробовать без пароля")
    @app.post("/living/enter")
    def living_enter():
        shell=request.form.get("shell","");role=request.form.get("role","")
        if shell not in SHELLS or role not in ROLES:abort(400)
        enter(role)
        return redirect("/living/"+shell)
    @app.post("/living/task/<int:tid>")
    def living_task(tid):
        u=m.fetchuser();shell=request.form.get("shell","");status=request.form.get("status","")
        if not demo(u):abort(403)
        if shell not in ("care","pro") or status not in ("done","open"):abort(400)
        with m.db() as c:
            if c.execute("UPDATE demo_tasks SET status=? WHERE id=? AND uid=?",(status,tid,u["id"])).rowcount!=1:abort(404)
        return redirect("/living/"+shell)
    def tasks(u):
        if not demo(u):return []
        with m.db() as c:return c.execute("SELECT * FROM demo_tasks WHERE uid=? ORDER BY CASE status WHEN 'done' THEN 1 ELSE 0 END,due,id LIMIT 8",(u["id"],)).fetchall()
    def tasklist(u,shell):
        rows=tasks(u);b=''
        for t in rows:
            done=t["status"]=="done"
            b+='<div class="lo-task '+("done" if done else "")+'">'+m.form("/living/task/"+str(t["id"]),'<input type="hidden" name="shell" value="'+shell+'"><input type="hidden" name="status" value="'+("open" if done else "done")+'">',"✓" if done else "○")+'<div><b>'+esc(t["title"])+'</b><small>'+esc(t["due"])+' · '+("Выполнено" if done else "В работе" if t["status"]=="progress" else "К выполнению")+'</small></div></div>'
        return b or '<p class="lo-quiet">Здесь появятся дела вашего профиля. Откройте демо, чтобы проверить сценарий.</p>'
    def signature(shell):
        return '<div class="lo-signature"><a href="/living"><span class="lo-mark" aria-hidden="true"></span><b>legreengo.</b><small>living system</small></a><span>Маленькие питомцы.<br>Большое сообщество.</span></div><nav class="lo-shellnav" aria-label="Режимы Living System">'+''.join('<a href="/living/'+k+'"'+(' aria-current="page"' if k==shell else '')+'><small>0'+str(i)+'</small>'+v+'</a>' for i,(k,v) in enumerate(SHELLS.items(),1))+'</nav>'
    def mobile(shell):
        rows=[("GRID","Открытие","/living/discover","discover"),("PET","Забота","/living/care","care"),("CHAT","Общение","/structure/signal","chat"),("EVENT","Работа","/living/pro","pro"),("USER","ID","/id","id")]
        return '<nav class="lo-dock" aria-label="Основная навигация">'+''.join(link(url,label,"lo-docklink"+(" active" if k==shell else ""),ico) for ico,label,url,k in rows)+'</nav>'
    def heading(n,title,right=""):
        return '<div class="lo-heading"><div><small>'+n+'</small><h2>'+title+'</h2></div>'+right+'</div>'
    def discover(u):
        key=request.args.get("intent","home")
        if key not in INTENTS:key="home"
        ic,title,desc,rows=INTENTS[key]
        b='<div class="lo-scene" data-lo-reveal><div class="lo-scene-copy"><small>01 / Мир, в котором заботятся</small><h1>Жизнь<br>в маленьких<br><em>лапках.</em></h1><p>Питомцы, люди и забота. Начните не с меню, а с того, что важно именно вам.</p>'+link("/living/care","Мой питомец ↗","lo-cta")+'</div><figure class="lo-scene-art"><img src="/editorial-photo" alt="Деревянное изделие LEGREENGO"><figcaption>Среда, созданная для жизни / 01</figcaption><span class="lo-artcross">+</span></figure></div>'
        b+=heading("02 / Намерения","Что хотите сделать?")+'<div class="lo-intents" data-lo-reveal><div class="lo-intentlist" aria-label="Выберите цель">'
        for i,(k,(ico,t,d,links)) in enumerate(INTENTS.items(),1):
            b+='<a href="/living/discover?intent='+k+'#lo-path" class="lo-intent'+(" selected" if key==k else "")+'"'+(' aria-current="true"' if key==k else '')+'><small>'+str(i).zfill(2)+'</small>'+m.icon(ico)+'<b>'+t+'</b><span>↗</span></a>'
        b+='</div><section class="lo-path" id="lo-path"><small>Ваш маршрут / '+str(list(INTENTS).index(key)+1).zfill(2)+'</small><h2>'+title+'</h2><p>'+desc+'</p><ol>'
        for ico,t,url in rows:
            if url=="/demo/publications" and not demo(u):url="/feed"
            b+='<li>'+link(url,t,"lo-step",ico)+'</li>'
        b+='</ol></section></div>'
        b+=heading("03 / Люди рядом","Из сообщества",link("/structure/club","Открыть клуб ↗"))
        if demo(u):
            with m.db() as c:posts=c.execute("SELECT posts.body,profiles.name FROM posts LEFT JOIN profiles ON profiles.uid=posts.uid ORDER BY posts.id DESC LIMIT 3").fetchall()
            b+='<div class="lo-editorials">'+''.join('<article><small>'+esc(p["name"] or "Участник")+'</small><h3>'+esc(p["body"][:140])+("…" if len(p["body"])>140 else "")+'</h3>'+link("/structure/club","Читать и обсуждать ↗")+'</article>' for p in posts)+'</div>'
        else:b+='<div class="lo-editorials"><article><small>Журнал</small><h3>Опыт, который помогает.</h3>'+link("/structure/journal","Читать материалы ↗")+'</article><article><small>Сообщество</small><h3>Найдите единомышленников.</h3>'+link("/structure/club","Открыть ленту ↗")+'</article></div>'
        return b
    def care(u):
        pets=[]
        if u:
            with m.db() as c:pets=c.execute("SELECT id,name,animal,birth FROM pets WHERE uid=? ORDER BY id",(u["id"],)).fetchall()
        chosen=request.args.get("pet",type=int)
        pet=next((x for x in pets if x["id"]==chosen),pets[0] if pets else None)
        b='<div class="lo-caretop"><small>01 / Pet identity</small><div class="lo-pets">'+''.join('<a href="/living/care?pet='+str(p["id"])+'"'+(' aria-current="true"' if pet and p["id"]==pet["id"] else '')+'>'+esc(p["name"])+'</a>' for p in pets)+link("/my-home?tab=pets","＋ Питомцы")+'</div></div><div class="lo-identity" data-lo-reveal><div><small>МОЙ МИР / PET ID</small><h1>'+esc(pet["name"] if pet else "Мой питомец")+'<em>.</em></h1><p>'+esc(pet["animal"] if pet else "Личная история начинается здесь")+'</p>'+link("/my-home?tab=pets","Открыть Pet ID ↗","lo-cta")+'</div><div class="lo-petfigure"><svg viewBox="0 0 240 240" aria-hidden="true"><circle cx="120" cy="120" r="103" fill="none" stroke="currentColor" stroke-dasharray="2 6"/><circle cx="120" cy="120" r="81" fill="none" stroke="currentColor"/><path d="M47 125c0-32 19-62 73-62s73 30 73 62-27 56-73 56-73-24-73-56Z M63 83c-28-42 22-53 34-18M177 83c28-42-22-53-34-18" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="92" cy="117" r="5" fill="currentColor"/><circle cx="148" cy="117" r="5" fill="currentColor"/><path d="M114 137l6 6 6-6 M120 143v7 M75 137l-30-6 M75 145l-30 6 M165 137l30-6 M165 145l30 6" fill="none" stroke="currentColor" stroke-width="2"/></svg><small>Профиль / '+("0"+str(pets.index(pet)+1) if pet else "—")+'</small></div></div>'
        if not u:b+=start("care","buyer")
        b+='<div class="lo-careactions">'+''.join(link(url,t,"lo-action",ic) for ic,t,url in [("VET","Нужен врач","/catalog?role=doctor"),("CARE","Дневник","/workspace?section=care"),("EVENT","Мои записи","/bookings"),("CHAT","Общение","/structure/club")])+'</div><div class="lo-caregrid"><section>'+heading("02 / Ритм жизни","Мои дела",link("/demo/tasks" if demo(u) else "/cabinet","Все дела ↗"))+'<p class="lo-quiet">Дела всего профиля, не медицинская карта выбранного животного.</p><div class="lo-timeline">'+tasklist(u,"care")+'</div></section><section>'+heading("03 / Среда","Мой дом")+'<div class="lo-habitat" data-lo-reveal>'+ART+'<small>Условная схема · не чертёж изделия</small><h3>Пространство для жизни.</h3>'+link("/my-home","Открыть 3D ↗","lo-cta")+'</div></section></div>'
        b+=heading("04 / Вместе","Жизнь сообщества")+link("/structure/club","Истории других питомцев ↗","lo-wide")
        return b
    def pro(u):
        role=u["role"] if u else "doctor";counts=task_counts(u["id"]) if demo(u) else None
        b='<div class="lo-proheading"><div><small>01 / '+esc(ROLES[role])+'</small><h1>'+esc(ROLE_FOCUS[role])+'<em>.</em></h1></div>'+link("/id","Мой ID ↗","lo-cta")+'</div>'
        if not u:b+=start("pro","doctor")
        b+='<div class="lo-ops" data-lo-reveal>'
        for label,key,url in [("Сегодня","today","/demo/tasks?filter=today"),("Открытые дела","open","/demo/tasks"),("Записи","bookings","/bookings"),("Публикации","posts","/demo/publications")]:
            b+='<a href="'+(url if counts or not url.startswith("/demo/") else "/cabinet")+'"><small>'+label+'</small><strong>'+ (str(counts[key]) if counts else "—")+'</strong><span>↗</span></a>'
        b+='</div><div class="lo-progrid"><section>'+heading("02 / Очередь","В работе",link("/demo/tasks" if demo(u) else "/cabinet","Все дела ↗"))+tasklist(u,"pro")+'</section><section>'+heading("03 / Инструменты","Ваши возможности")+'<div class="lo-toolindex">'
        for i,(ico,t,url) in enumerate(m.QUICK[role],1):b+='<div><small>'+str(i).zfill(2)+'</small>'+link(url,t,"lo-tool",ico)+'</div>'
        b+='</div></section></div>'+heading("04 / Связи","Люди и заявки")+'<div class="lo-prolinks">'+link("/structure/signal","Диалоги","lo-wide","CHAT")+link("/bookings","Записи","lo-wide","EVENT")+link("/structure/club","Сообщество","lo-wide","CLUB")+'</div>'
        return b
    @app.get("/living")
    def living_index():
        u=m.fetchuser()
        return redirect("/living/"+("care" if u and u["role"]=="buyer" else "pro" if u else "discover"))
    @app.get("/living/<shell>")
    def living_page(shell):
        if shell not in SHELLS:abort(404)
        u=m.fetchuser()
        body='<div class="lo-root lo-'+shell+'" data-living="'+shell+'">'+signature(shell)+{"discover":discover,"care":care,"pro":pro}[shell](u)+'<footer class="lo-foot">'+link("/living/system","Визуальная система / 1.1")+link("/structure","Архив концепций")+link("/?classic=1","Классический сайт")+'</footer>'+mobile(shell)+'</div>'
        return m.layout("Living System · "+SHELLS[shell],body)
    @app.get("/living/system")
    def living_system():
        b='<div class="lo-root lo-discover" data-living="system">'+signature("discover")+'<small>LEGREENGO / DESIGN SYSTEM</small><h1>Единая ДНК.</h1><p>Принцип: действие, а не плитка. Одна визуальная система для трёх оболочек, всех семи ролей и нативных разделов. Архив концепций и рабочий холст 3D сохраняются отдельно.</p>'+heading("01 / Цвет","Роли цвета")+'<div class="lo-swatches"><div style="background:#F3EEE3;color:#203C32">Paper<br>#F3EEE3</div><div style="background:#203C32;color:#FFFFFF">Forest<br>#203C32</div><div style="background:#B83C2A;color:#FFFFFF">Tomato<br>#B83C2A</div></div>'+heading("02 / Ритм","Типографика и масштаб")+'<h1>Жизнь в лапках.</h1><h2>Пространство для жизни</h2><p>Основной текст · 15 px, line-height 1.5. Отступы 4 / 8 / 12 / 16 / 24 / 32.</p><small>Метаданные · 12 px</small>'+heading("03 / Компоненты","Формы по смыслу")+'<div class="lo-intents"><div class="lo-intentlist"><div class="lo-intent"><small>01</small><b>Intent row / намерение</b><span>↗</span></div><div class="lo-intent"><small>02</small><b>Identity strip / профиль</b><span>↗</span></div><div class="lo-intent"><small>03</small><b>Work queue / действие</b><span>↗</span></div></div><div class="lo-habitat">'+ART+'<small>Habitat diagram / условная схема</small></div></div>'+heading("04 / Движение","GSAP + Lenis + Hairline")+'<p>Появление секций без скачков; нативная прокрутка для Pro и при отключённых эффектах. Hairline используется в исходной иллюстрации Pet ID на классической главной; новые чертежи — отдельные SVG, без изменения 3D.</p>'+heading("05 / Оболочки","Три эталонных экрана")+'<div class="lo-prolinks">'+''.join(link("/living/"+k,v,"lo-wide") for k,v in SHELLS.items())+'</div></div>'
        return m.layout("Living System · Design system",b)
