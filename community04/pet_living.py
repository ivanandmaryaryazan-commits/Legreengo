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

AIR_CSS = '''
<style>
html:has(.air-root){--ls-paper:#f8fafc;--ls-ink:#26364b;--ls-muted:#657489;--ls-line:#e4e9ef;--ls-surface:#fff;--ls-soft:#edf3fa;--ls-accent:#416ba0;--ls-on:#fff;--paper:#f8fafc;--ink:#26364b;--line:#e4e9ef;--sage:#edf3fa;--accent:#416ba0}
html:has(.air-root) body.public-body{background:#f8fafc;color:#26364b}html:has(.air-root) .lp-picker{display:none}html:has(.air-root) body.public-body header,html:has(.air-root) body.public-body .sidebar,html:has(.air-root) body.public-body #site-nav{background:#fff;border-color:#edf0f4;color:#26364b}
.air-root{--air-ink:#26364b;--air-muted:#637489;--air-blue:#e9f2fe;--air-mint:#e9f5ef;--air-lilac:#f0edfc;--air-peach:#fdf1e6;--air-line:#e6ebf0;color:var(--air-ink);max-width:1250px;margin:0 auto;padding:10px 0 42px;font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
.air-root *{box-sizing:border-box;min-width:0}.air-root h1,.air-root h2,.air-root h3,.air-root p{margin:0}.air-root a{text-decoration:none;color:inherit}.air-root a:hover{text-decoration:none}.air-root small{color:var(--air-muted);font-size:12px}.air-root svg{width:24px;height:24px;flex-shrink:0}.air-root h1{font-size:clamp(34px,5vw,68px)!important;font-weight:650!important;letter-spacing:-.055em!important;line-height:1.04!important}.air-root h2{font-size:clamp(22px,2.7vw,32px);font-weight:650;letter-spacing:-.04em}.air-root h3{font-size:19px;font-weight:650;letter-spacing:-.025em}.air-root p{color:var(--air-muted);max-width:55ch}.air-root a:focus-visible,.air-root button:focus-visible{outline:2px solid #416ba0;outline-offset:3px}
.air-bar{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:0 0 32px}.air-brand{display:flex;align-items:center;gap:9px;font-size:19px;font-weight:720;letter-spacing:-.045em}.air-brand i{width:24px;height:24px;border-radius:9px 13px 10px 13px;background:#d9e8fb;display:inline-grid;place-items:center;font-style:normal;color:#416ba0;font-size:16px}.air-tabs{display:flex;gap:4px;padding:4px;background:white;border:1px solid var(--air-line);border-radius:100px;max-width:100%;overflow:auto}.air-tabs a{padding:9px 15px;white-space:nowrap;font-size:12px;font-weight:600;border-radius:100px}.air-tabs a[aria-current]{background:#e8f0fc;color:#365c8f}.air-back{font-size:12px;color:var(--air-muted)!important;white-space:nowrap}
.air-intro{display:flex;align-items:end;justify-content:space-between;gap:20px;margin-bottom:26px}.air-intro p{margin-top:12px}.air-grid{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:16px;align-items:stretch}.air-tile{position:relative;display:flex;flex-direction:column;align-items:flex-start;justify-content:space-between;gap:15px;overflow:hidden;padding:24px;border-radius:25px;background:#fff;border:1px solid var(--air-line);min-height:145px}.air-tile.air-blue{background:var(--air-blue);border-color:transparent}.air-tile.air-mint{background:var(--air-mint);border-color:transparent}.air-tile.air-lilac{background:var(--air-lilac);border-color:transparent}.air-tile.air-peach{background:var(--air-peach);border-color:transparent}.air-tile.air-hero{grid-column:span 8;min-height:325px;display:grid;grid-template-columns:1.05fr .95fr;align-items:center;gap:16px;padding:32px}.air-hero img{display:block;width:100%;max-height:270px;object-fit:contain;mix-blend-mode:multiply;border-radius:20px}.air-hero h1{margin:13px 0}.air-hero p{margin-bottom:20px}.air-side{grid-column:span 4;display:grid;gap:16px}.air-side .air-tile{min-height:150px}.air-4{grid-column:span 4}.air-5{grid-column:span 5}.air-7{grid-column:span 7}.air-8{grid-column:span 8}.air-12{grid-column:span 12}.air-3{grid-column:span 3}.air-tile .air-ico{display:grid;place-items:center;width:47px;height:47px;border-radius:17px;background:#ffffffb8;color:#47678c}.air-tile p{font-size:13px;margin-top:5px}.air-arrow{font-size:20px;align-self:flex-end;color:#516d91}.air-tile.air-action:hover{transform:translateY(-2px);box-shadow:0 9px 25px #26364b0b}.air-action{transition:transform .18s,box-shadow .18s}.air-root .air-pill{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:42px;padding:9px 17px;border-radius:100px;background:#365b89;color:#fff;font-size:13px;font-weight:650}.air-root .air-pill.alt{background:#fff;color:#365b89;border:1px solid #dfe7f1}.air-section{display:flex;justify-content:space-between;align-items:end;gap:15px;margin:39px 0 15px}.air-section a{font-size:13px;color:#416ba0}.air-story{min-height:180px}.air-story h3{font-size:17px;overflow-wrap:anywhere}.air-story .air-avatar{display:grid;place-items:center;border-radius:50%;width:35px;height:35px;background:#e8f0fc;color:#416ba0;font-weight:700}.air-posttop{display:flex;align-items:center;gap:8px}.air-taskpanel .lo-task{width:100%;border-color:#edf0f4}.air-taskpanel .lo-task form button{background:#e9f2fe!important;color:#365b89!important;border:0!important;border-radius:50%!important}.air-taskpanel .lo-task small{color:var(--air-muted)}.air-taskpanel .lo-task b{font-weight:550}.air-root .air-taskpanel .lo-task{padding:12px 0}.air-taskpanel{display:block}.air-taskpanel>h2{margin-bottom:14px}.air-metric strong{display:block;font-size:45px;line-height:1;letter-spacing:-.07em;font-weight:650}.air-metric{min-height:145px}.air-pets{display:flex;gap:8px;flex-wrap:wrap}.air-pets a{border:1px solid #dfe7f1;background:white;border-radius:100px;padding:7px 12px;font-size:13px}.air-pets a[aria-current]{background:#e8f0fc;color:#365b89}.air-pet-art{display:grid;place-items:center;min-height:170px}.air-pet-art svg{width:100%;max-width:190px;height:auto;color:#6b91b6}.air-pet-art .lo-lineart{max-width:260px}.air-root .air-tile .lo-lineart{width:100%;height:auto;color:#6c8a9e;--lo-paper:#f7fbff;--lo-accent:#5078a5}.air-list{width:100%;display:flex;flex-direction:column;gap:6px}.air-list a{display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:13px;background:#f8fafc;font-size:13px}.air-list a svg{width:20px;height:20px;color:#5579a3}.air-list a span{flex:1}.air-list a:after{content:"↗";color:#607b9c}.air-foot{margin-top:40px;padding:16px 0;border-top:1px solid var(--air-line);display:flex;gap:14px;flex-wrap:wrap;justify-content:space-between;color:var(--air-muted);font-size:12px}
@media(max-width:900px){.air-tile{padding:20px}.air-tile.air-hero{grid-column:span 12;min-height:260px}.air-side{grid-column:span 12;grid-template-columns:1fr 1fr}.air-7,.air-5,.air-8{grid-column:span 6}.air-4{grid-column:span 4}.air-3{grid-column:span 3}}
@media(max-width:600px){.air-root{padding:4px 0 65px}.air-bar{margin-bottom:23px;gap:8px}.air-tabs{order:3;width:100%;justify-content:space-between}.air-tabs a{flex:1;text-align:center;padding:9px 7px}.air-intro{align-items:flex-start;flex-direction:column;gap:10px;margin-bottom:18px}.air-grid{grid-template-columns:repeat(6,minmax(0,1fr));gap:10px}.air-tile{border-radius:20px;padding:15px;min-height:132px;gap:10px}.air-tile.air-hero{grid-column:span 6;min-height:230px;padding:19px;grid-template-columns:1.15fr .85fr;gap:7px}.air-hero h1{font-size:clamp(29px,8vw,42px)!important}.air-hero p{font-size:12px;margin-bottom:12px}.air-hero img{max-height:175px}.air-side{grid-column:span 6;gap:10px}.air-side .air-tile{min-height:145px}.air-4,.air-3{grid-column:span 3}.air-5,.air-7,.air-8,.air-12{grid-column:span 6}.air-section{margin:29px 0 12px}.air-section h2{font-size:23px}.air-tile h3{font-size:16px}.air-tile p{font-size:12px}.air-tile .air-ico{width:40px;height:40px;border-radius:14px}.air-metric strong{font-size:37px}.air-story{min-height:155px}.air-root .air-pill{padding:8px 12px;font-size:12px}.air-foot{margin-top:28px}.air-pet-art{min-height:120px}.air-pet-art svg{max-width:125px}}
@media(prefers-reduced-motion:reduce){.air-root *{transition:none!important;animation:none!important}}
</style>
'''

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
        return redirect(("/air/" if request.form.get("experience")=="air" else "/living/")+shell)
    @app.post("/living/task/<int:tid>")
    def living_task(tid):
        u=m.fetchuser();shell=request.form.get("shell","");status=request.form.get("status","")
        if not demo(u):abort(403)
        if shell not in ("care","pro") or status not in ("done","open"):abort(400)
        with m.db() as c:
            if c.execute("UPDATE demo_tasks SET status=? WHERE id=? AND uid=?",(status,tid,u["id"])).rowcount!=1:abort(404)
        return redirect(("/air/" if request.form.get("experience")=="air" else "/living/")+shell)
    def tasks(u):
        if not demo(u):return []
        with m.db() as c:return c.execute("SELECT * FROM demo_tasks WHERE uid=? ORDER BY CASE status WHEN 'done' THEN 1 ELSE 0 END,due,id LIMIT 8",(u["id"],)).fetchall()
    def tasklist(u,shell,experience="living"):
        rows=tasks(u);b=''
        for t in rows:
            done=t["status"]=="done"
            b+='<div class="lo-task '+("done" if done else "")+'">'+m.form("/living/task/"+str(t["id"]),'<input type="hidden" name="experience" value="'+experience+'"><input type="hidden" name="shell" value="'+shell+'"><input type="hidden" name="status" value="'+("open" if done else "done")+'">',"✓" if done else "○")+'<div><b>'+esc(t["title"])+'</b><small>'+esc(t["due"])+' · '+("Выполнено" if done else "В работе" if t["status"]=="progress" else "К выполнению")+'</small></div></div>'
        return b or '<p class="lo-quiet">Здесь появятся дела вашего профиля. Откройте демо, чтобы проверить сценарий.</p>'
    def signature(shell):
        return '<div class="lo-signature"><a href="/living"><span class="lo-mark" aria-hidden="true"></span><b>legreengo.</b><small>living system</small></a><span><a href="/air/'+shell+'">Попробовать Air ↗</a></span></div><nav class="lo-shellnav" aria-label="Режимы Living System">'+''.join('<a href="/living/'+k+'"'+(' aria-current="page"' if k==shell else '')+'><small>0'+str(i)+'</small>'+v+'</a>' for i,(k,v) in enumerate(SHELLS.items(),1))+'</nav>'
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

    # Air is a distinct spatial composition, not a Living palette.
    def air_tile(url,title,desc,ico,classes="air-4",tone=""):
        return '<a class="air-tile air-action '+classes+' '+tone+'" href="'+esc(url)+'"><span class="air-ico">'+m.icon(ico)+'</span><div><h3>'+esc(title)+'</h3><p>'+esc(desc)+'</p></div><span class="air-arrow" aria-hidden="true">↗</span></a>'
    def air_section(title,url="",label=""):
        return '<div class="air-section"><h2>'+esc(title)+'</h2>'+ (link(url,label,"air-section-link") if url else "")+'</div>'
    def air_start(shell,role):
        return m.form("/living/enter",'<input type="hidden" name="shell" value="'+shell+'"><input type="hidden" name="role" value="'+role+'"><input type="hidden" name="experience" value="air">',"Попробовать демо без пароля")
    def air_stories(u):
        b=air_section("Истории рядом","/structure/club","Все истории ↗")+'<div class="air-grid">'
        if demo(u):
            with m.db() as db: posts=db.execute("SELECT posts.body,profiles.name FROM posts LEFT JOIN profiles ON profiles.uid=posts.uid ORDER BY posts.id DESC LIMIT 3").fetchall()
            for i,p in enumerate(posts):
                name=p["name"] or "Участник";body=p["body"]
                b+='<a class="air-tile air-story air-action '+("air-4" if i else "air-4")+'" href="/structure/club"><div class="air-posttop"><span class="air-avatar">'+esc(name[:1])+'</span><small>'+esc(name)+'</small></div><h3>'+esc(body[:125])+("…" if len(body)>125 else "")+'</h3><span class="air-arrow">↗</span></a>'
        else:
            b+=air_tile("/structure/club","Люди и питомцы","Общайтесь с единомышленниками.","CLUB","air-7","air-lilac")+air_tile("/structure/journal","Полезный опыт","Истории и материалы сообщества.","EDU","air-5")
        return b+'</div>'
    def air_discover(u):
        b='<div class="air-grid"><section class="air-tile air-hero air-blue"><div><small>Мир маленьких питомцев</small><h1>Забота.<br>В своём<br>ритме.</h1><p>Здесь можно найти своих людей, обустроить дом и сделать жизнь питомца лучше.</p>'+link("/air/care","Мой питомец ↗","air-pill")+'</div><img src="/editorial-photo" alt="Деревянное изделие LEGREENGO"></section><div class="air-side">'
        b+=air_tile("/catalog?role=doctor","Ветеринар рядом","Найти врача и записаться.","VET","","air-mint")
        b+=air_tile("/structure/club","Свои люди","Клуб и живое общение.","CHAT","","air-lilac")
        b+='</div></div>'+air_section("Что важно сегодня?")+'<div class="air-grid">'
        b+=air_tile("/my-home","Дом для питомца","Создайте своё пространство в 3D.","SPACE","air-7","air-peach")
        b+=air_tile("/catalog?role=breeder","Найти питомца","Заводчики и питомники.","PET","air-5")
        b+=air_tile("/?view=academy","Узнать больше","Академия и полезные материалы.","EDU","air-4")
        b+=air_tile("/?view=events","Встречи","Мероприятия сообщества.","EVENT","air-4","air-blue")
        b+=air_tile("/?view=directory","Маркет","Изделия и партнёры.","SHOP","air-4")
        return b+'</div>'+air_stories(u)
    def air_care(u):
        pets=[]
        if u:
            with m.db() as db:pets=db.execute("SELECT id,name,animal,birth FROM pets WHERE uid=? ORDER BY id",(u["id"],)).fetchall()
        chosen=request.args.get("pet",type=int)
        pet=next((x for x in pets if x["id"]==chosen),pets[0] if pets else None)
        b='<div class="air-intro"><div><small>Личное пространство</small><h1>Мой мир.</h1><p>Маленькие привычки, большие моменты.</p></div><div class="air-pets">'+''.join('<a href="/air/care?pet='+str(p["id"])+'"'+(' aria-current="true"' if pet and p["id"]==pet["id"] else '')+'>'+esc(p["name"])+'</a>' for p in pets)+link("/my-home?tab=pets","＋ Питомец")+'</div></div>'
        if not u:b+=air_start("care","buyer")
        b+='<div class="air-grid"><section class="air-tile air-hero air-mint"><div><small>Pet ID</small><h1>'+esc(pet["name"] if pet else "Мой питомец")+'</h1><p>'+esc(pet["animal"] if pet else "Начните историю своего питомца.")+'</p>'+link("/my-home?tab=pets","Профиль питомца ↗","air-pill")+'</div><div class="air-pet-art"><svg viewBox="0 0 200 200" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><circle cx="100" cy="100" r="85" fill="#ffffff85" stroke="none"/><circle cx="61" cy="67" r="24" fill="#fff"/><circle cx="139" cy="67" r="24" fill="#fff"/><ellipse cx="100" cy="111" rx="62" ry="51" fill="#fff"/><circle cx="80" cy="102" r="4" fill="currentColor"/><circle cx="120" cy="102" r="4" fill="currentColor"/><path d="M94 118l6 5 6-5M100 123v8m-31-12-18-4m80 4 18-4" stroke-linecap="round"/></svg></div></section><div class="air-side">'
        b+=air_tile("/catalog?role=doctor","Нужен врач","Найти специалиста.","VET","","air-blue")+air_tile("/bookings","Мои записи","Ближайшие приёмы.","EVENT","","air-lilac")+'</div></div>'
        b+=air_section("Ваш день","/demo/tasks" if demo(u) else "/cabinet","Все дела ↗")+'<div class="air-grid"><section class="air-tile air-taskpanel air-7"><h2>Дела и забота</h2>'+tasklist(u,"care","air")+'</section><section class="air-tile air-5 air-peach">'+ART+'<div><small>Условная схема</small><h2>Мой дом</h2><p>Пространство, которое растёт вместе с вами.</p></div>'+link("/my-home","Открыть 3D ↗","air-pill alt")+'</section></div>'
        b+=air_section("Всё под рукой")+'<div class="air-grid">'+air_tile("/workspace?section=care","Дневник","Наблюдения и уход.","CARE","air-4")+air_tile("/structure/signal","Диалоги","Ваши сообщения.","CHAT","air-4","air-blue")+air_tile("/structure/club","Сообщество","Другие питомцы и их люди.","CLUB","air-4")+'</div>'
        return b
    def air_pro(u):
        role=u["role"] if u else "doctor"; counts=task_counts(u["id"]) if demo(u) else None
        b='<div class="air-intro"><div><small>'+esc(ROLES[role])+' / рабочее пространство</small><h1>'+esc(ROLE_FOCUS[role])+'</h1><p>Спокойный обзор дня и быстрый доступ к важному.</p></div>'+link("/id","Мой профиль ↗","air-pill alt")+'</div>'
        if not u:b+=air_start("pro","doctor")
        b+='<div class="air-grid">'
        for label,key,url,tone,span in [("Сегодня","today","/demo/tasks?filter=today","air-blue","air-5"),("Открытые дела","open","/demo/tasks","air-mint","air-7"),("Записи","bookings","/bookings","","air-7"),("Публикации","posts","/demo/publications","air-lilac","air-5")]:
            b+='<a class="air-tile air-metric air-action '+span+' '+tone+'" href="'+(url if counts or not url.startswith("/demo/") else "/cabinet")+'"><small>'+label+'</small><strong>'+str(counts[key] if counts else "—")+'</strong><span class="air-arrow">↗</span></a>'
        b+='</div>'+air_section("Рабочий день","/demo/tasks" if demo(u) else "/cabinet","Все дела ↗")+'<div class="air-grid"><section class="air-tile air-taskpanel air-7"><h2>В работе</h2>'+tasklist(u,"pro","air")+'</section><section class="air-tile air-5"><h2>Инструменты</h2><div class="air-list">'+''.join(link(url,t,"air-list-link",ico) for ico,t,url in m.QUICK[role])+'</div></section></div>'
        b+=air_section("Связи")+'<div class="air-grid">'+air_tile("/structure/signal","Диалоги","Общение и заявки.","CHAT","air-4","air-blue")+air_tile("/bookings","Записи","Управление расписанием.","EVENT","air-4")+air_tile("/structure/club","Сообщество","Публикации и контакты.","CLUB","air-4","air-mint")+'</div>'
        return b
    @app.get("/air")
    def air_index():
        u=m.fetchuser()
        return redirect("/air/"+("care" if u and u["role"]=="buyer" else "pro" if u else "discover"))
    @app.get("/air/<shell>")
    def air_page(shell):
        if shell not in SHELLS:abort(404)
        u=m.fetchuser()
        tabs='<nav class="air-tabs" aria-label="Разделы Air">'+''.join('<a href="/air/'+k+'"'+(' aria-current="page"' if k==shell else '')+'>'+v+'</a>' for k,v in SHELLS.items())+'</nav>'
        b=AIR_CSS+'<div class="air-root" data-living="'+shell+'"><div class="air-bar"><a class="air-brand" href="/air"><i>✳</i>legreengo air.</a>'+tabs+'<a class="air-back" href="/living/'+shell+'">← Living</a></div>'+{"discover":air_discover,"care":air_care,"pro":air_pro}[shell](u)+'<footer class="air-foot"><span>LEGREENGO AIR / концепция 01</span><a href="/living/'+shell+'">Сравнить с Living ↗</a><a href="/demo-roles">Сменить роль ↗</a></footer></div>'
        return m.layout("Air · "+SHELLS[shell],b)

    @app.get("/living")
    def living_index():
        u=m.fetchuser()
        return redirect("/living/"+("care" if u and u["role"]=="buyer" else "pro" if u else "discover"))
    @app.get("/living/<shell>")
    def living_page(shell):
        if shell not in SHELLS:abort(404)
        u=m.fetchuser()
        body='<div class="lo-root lo-'+shell+'" data-living="'+shell+'">'+signature(shell)+{"discover":discover,"care":care,"pro":pro}[shell](u)+'<footer class="lo-foot">'+link("/air/"+shell,"Попробовать Air ↗")+link("/living/system","Визуальная система / 1.1")+link("/structure","Архив концепций")+link("/?classic=1","Классический сайт")+'</footer>'+mobile(shell)+'</div>'
        return m.layout("Living System · "+SHELLS[shell],body)
    @app.get("/living/system")
    def living_system():
        b='<div class="lo-root lo-discover" data-living="system">'+signature("discover")+'<small>LEGREENGO / DESIGN SYSTEM</small><h1>Единая ДНК.</h1><p>Принцип: действие, а не плитка. Одна визуальная система для трёх оболочек, всех семи ролей и нативных разделов. Архив концепций и рабочий холст 3D сохраняются отдельно.</p>'+heading("01 / Цвет","Роли цвета")+'<div class="lo-swatches"><div style="background:#F3EEE3;color:#203C32">Paper<br>#F3EEE3</div><div style="background:#203C32;color:#FFFFFF">Forest<br>#203C32</div><div style="background:#B83C2A;color:#FFFFFF">Tomato<br>#B83C2A</div></div>'+heading("02 / Ритм","Типографика и масштаб")+'<h1>Жизнь в лапках.</h1><h2>Пространство для жизни</h2><p>Основной текст · 15 px, line-height 1.5. Отступы 4 / 8 / 12 / 16 / 24 / 32.</p><small>Метаданные · 12 px</small>'+heading("03 / Компоненты","Формы по смыслу")+'<div class="lo-intents"><div class="lo-intentlist"><div class="lo-intent"><small>01</small><b>Intent row / намерение</b><span>↗</span></div><div class="lo-intent"><small>02</small><b>Identity strip / профиль</b><span>↗</span></div><div class="lo-intent"><small>03</small><b>Work queue / действие</b><span>↗</span></div></div><div class="lo-habitat">'+ART+'<small>Habitat diagram / условная схема</small></div></div>'+heading("04 / Движение","GSAP + Lenis + Hairline")+'<p>Появление секций без скачков; нативная прокрутка для Pro и при отключённых эффектах. Hairline используется в исходной иллюстрации Pet ID на классической главной; новые чертежи — отдельные SVG, без изменения 3D.</p>'+heading("05 / Оболочки","Три эталонных экрана")+'<div class="lo-prolinks">'+''.join(link("/living/"+k,v,"lo-wide") for k,v in SHELLS.items())+'</div></div>'
        return m.layout("Living System · Design system",b)
