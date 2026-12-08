"""Structure Lab: three live, reversible home layouts. No change to HOME_UI."""
import json, time
from datetime import date
from flask import request, redirect, abort

MODES={"club":"Living Club","life":"Pet Universe","studio":"Community Studio"}
ROLE_NAMES={"buyer":"Владелец питомца","doctor":"Ветеринар / ратолог","clinic":"Ветеринарная клиника","breeder":"Питомник / заводчик","ambassador":"Амбассадор","store":"Магазин / производитель","organizer":"Организатор выставок"}
DRAWING='<svg class="sl-drawing" viewBox="0 0 300 180" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round" aria-label="Условная схема жилища"><path d="M28 105 145 45 274 107 157 166Z M28 105V41L145 1l129 62v44 M145 1v44 M157 166v-62l117-41 M28 41l129 63 M28 105v8l129 61 117-60v-7"/><path d="M57 99V65l43-22 41 20v33l-43 22Z M57 65l41 20 43-22 M98 85v33 M57 65l21-29 63 27-43 22Z M73 105V92q5-10 12 5v14"/><ellipse cx="207" cy="91" rx="25" ry="33" transform="rotate(-22 207 91)"/><ellipse cx="207" cy="91" rx="18" ry="25" transform="rotate(-22 207 91)"/><path d="M207 58v-11m0 77v14m-20 1h40M162 136l30-15 35 17-30 15z" /><circle cx="145" cy="45" r="3" fill="var(--sl-accent)"/></svg>'

def install(m,demo_path,task_counts,enter):
    app=m.app
    esc=m.s
    def a(url,label,cls="sl-link",ico=None):
        return '<a class="'+cls+'" href="'+esc(url)+'">'+(m.icon(ico) if ico else "")+esc(label)+'</a>'
    def tools(u):
        return m.QUICK[u["role"]] if u else m.QUICK["buyer"]
    def section(title,url=None,label="Все →"):
        return '<div class="sl-section"><h2>'+esc(title)+'</h2>'+(a(url,label) if url else '')+'</div>'
    def tabs(mode):
        return '<nav class="sl-tabs" aria-label="Структура главной">'+''.join('<a href="/structure/'+k+'"'+(' aria-current="page"' if k==mode else '')+'>'+v+'</a>' for k,v in MODES.items())+a("/","Классическая")+'</nav>'
    def nav(rows):
        return '<div class="sl-nav">'+''.join(a(url,title,"sl-navlink",ico) for ico,title,url in rows)+'</div>'
    def demo_entry(mode,role="buyer"):
        return m.form("/structure/enter",'<input type="hidden" name="role" value="'+role+'"><input type="hidden" name="mode" value="'+mode+'">',"Войти в демо без пароля")
    def demo_only():
        u=m.fetchuser()
        if not demo_path() or not u:abort(403)
        return u
    def dock(mode):
        p="/demo/publications" if demo_path() else "/feed"
        t="/demo/tasks" if demo_path() else "/cabinet"
        rows={
            "club":[("CLUB","Лента","/structure/club"),("GRID","Найти","/?view=directory"),("CREATOR","Создать",p),("CHAT","Чаты","/?view=chat"),("USER","Профиль","/id")],
            "life":[("PET","Мой мир","/structure/life"),("VET","Вет","/catalog?role=doctor"),("SPACE","Жилище","/my-home"),("CLUB","Клуб","/structure/club"),("USER","Профиль","/id")],
            "studio":[("GRID","Мой день","/structure/studio"),("EVENT","Дела",t),("CREATOR","Создать",p),("CHAT","Чаты","/?view=chat"),("CLUB","Клуб","/structure/club")]
        }
        return '<nav class="sl-dock" aria-label="Главные разделы">'+''.join(a(url,title,"sl-dock-item"+(" active" if i==0 else ""),ico) for i,(ico,title,url) in enumerate(rows[mode]))+'</nav>'
    @app.post("/structure/enter")
    def structure_enter():
        mode=request.form.get("mode","");role=request.form.get("role","")
        if mode not in MODES or role not in ROLE_NAMES:abort(400)
        enter(role)
        return redirect("/structure/"+mode)
    def demo_tables(c):
        c.execute("CREATE TABLE IF NOT EXISTS sl_reactions(uid INTEGER NOT NULL,post INTEGER NOT NULL,kind TEXT NOT NULL,PRIMARY KEY(uid,post,kind))")
        c.execute("CREATE TABLE IF NOT EXISTS sl_comments(id INTEGER PRIMARY KEY,uid INTEGER NOT NULL,post INTEGER NOT NULL,body TEXT NOT NULL,created INTEGER NOT NULL)")
    @app.post("/structure/post/<int:pid>/<kind>")
    def react(pid,kind):
        u=demo_only()
        if kind not in ("like","save","comment"):abort(400)
        with m.db() as c:
            demo_tables(c)
            if not c.execute("SELECT id FROM posts WHERE id=?",(pid,)).fetchone():abort(404)
            if kind=="comment":
                body=request.form.get("body","").strip()[:500]
                if not body:abort(400)
                if c.execute("SELECT count(*) FROM sl_comments WHERE uid=?",(u["id"],)).fetchone()[0]>=100:abort(409)
                c.execute("INSERT INTO sl_comments(uid,post,body,created) VALUES(?,?,?,?)",(u["id"],pid,body,int(time.time())))
            else:
                q=(u["id"],pid,kind)
                if c.execute("SELECT 1 FROM sl_reactions WHERE uid=? AND post=? AND kind=?",q).fetchone():
                    c.execute("DELETE FROM sl_reactions WHERE uid=? AND post=? AND kind=?",q)
                else:c.execute("INSERT INTO sl_reactions VALUES(?,?,?)",q)
        return redirect("/structure/club#post-"+str(pid))
    @app.post("/structure/publish")
    def publish():
        u=demo_only();body=request.form.get("body","").strip()[:1000]
        if not body:abort(400)
        with m.db() as c:
            if c.execute("SELECT count(*) FROM posts WHERE uid=?",(u["id"],)).fetchone()[0]>=100:abort(409)
            c.execute("INSERT INTO posts(uid,body,created) VALUES(?,?,?)",(u["id"],body,int(time.time())))
        return redirect("/structure/club")
    @app.post("/structure/task/<int:tid>")
    def task(tid):
        u=demo_only();mode=request.form.get("mode","");status=request.form.get("status","")
        if mode not in ("life","studio") or status not in ("done","open"):abort(400)
        with m.db() as c:
            if c.execute("UPDATE demo_tasks SET status=? WHERE id=? AND uid=?",(status,tid,u["id"])).rowcount!=1:abort(404)
        return redirect("/structure/"+mode)
    def task_rows(u):
        if not demo_path() or not u:return []
        with m.db() as c:
            return c.execute("SELECT * FROM demo_tasks WHERE uid=? ORDER BY CASE status WHEN 'done' THEN 1 ELSE 0 END,due,id LIMIT 6",(u["id"],)).fetchall()
    def task_list(rows,mode):
        if not rows:return '<p class="sl-muted">Откройте демонстрационный кабинет, чтобы увидеть дела и проверить их выполнение.</p>'
        b=''
        for t in rows:
            done=t["status"]=="done"
            form=m.form("/structure/task/"+str(t["id"]),'<input type="hidden" name="mode" value="'+mode+'"><input type="hidden" name="status" value="'+("open" if done else "done")+'">',"✓" if done else "○")
            b+='<div class="sl-task'+(" done" if done else "")+'">'+form+'<div><b>'+esc(t["title"])+'</b><small>'+esc(t["due"])+' · '+("Выполнено" if done else "В работе" if t["status"]=="progress" else "К выполнению")+'</small></div></div>'
        return b
    def posts(u,filter_key="all",limit=12):
        if not demo_path() or not u:
            return '<article class="sl-post"><div class="sl-postbody"><small>Предпросмотр структуры · не публикация пользователя</small><h3>Новый дом для Персика</h3><p>Здесь появятся истории владельцев, советы специалистов и обсуждения.</p></div><div class="sl-postphoto"><b>Маленький дом.<br>Большой мир.</b><img src="/editorial-photo" alt="Деревянное изделие LEGREENGO"></div></article>'
        b=''
        with m.db() as c:
            demo_tables(c)
            rows=c.execute("SELECT posts.id,posts.uid,posts.body,posts.created,users.role,profiles.name FROM posts JOIN users ON users.id=posts.uid LEFT JOIN profiles ON profiles.uid=users.id ORDER BY posts.id DESC LIMIT 100").fetchall()
            for p in rows:
                pid=p["id"];role=p["role"]
                if filter_key=="experts" and role not in ("doctor","clinic"):continue
                if filter_key=="owners" and role!="buyer":continue
                if filter_key=="events" and role!="organizer":continue
                if filter_key=="saved" and not c.execute("SELECT 1 FROM sl_reactions WHERE uid=? AND post=? AND kind='save'",(u["id"],pid)).fetchone():continue
                if limit<=0:break
                limit-=1
                like=c.execute("SELECT count(*) FROM sl_reactions WHERE post=? AND kind='like'",(pid,)).fetchone()[0]
                liked=c.execute("SELECT 1 FROM sl_reactions WHERE uid=? AND post=? AND kind='like'",(u["id"],pid)).fetchone()
                saved=c.execute("SELECT 1 FROM sl_reactions WHERE uid=? AND post=? AND kind='save'",(u["id"],pid)).fetchone()
                comments=c.execute("SELECT sl_comments.body,profiles.name FROM sl_comments LEFT JOIN profiles ON profiles.uid=sl_comments.uid WHERE post=? ORDER BY sl_comments.id LIMIT 30",(pid,)).fetchall()
                b+='<article class="sl-post" id="post-'+str(pid)+'"><div class="sl-posthead"><span class="sl-avatar">'+m.icon("USER")+'</span><div><b>'+esc(p["name"] or ROLE_NAMES.get(role,"Участник"))+'</b><small>'+esc(ROLE_NAMES.get(role,"Участник"))+' · '+time.strftime("%d.%m.%Y",time.localtime(p["created"]))+'</small></div></div><div class="sl-postbody"><p>'+esc(p["body"])+'</p></div>'
                if role=="buyer" and "Персик" in p["body"]:
                    b+='<div class="sl-postphoto"><b>Маленький дом.<br>Большой мир.</b><img src="/editorial-photo" alt="Иллюстрация · изделие LEGREENGO" loading="lazy"></div>'
                b+='<div class="sl-postactions">'+m.form("/structure/post/"+str(pid)+"/like","",("♥ " if liked else "♡ ")+str(like))+m.form("/structure/post/"+str(pid)+"/save","","Сохранено" if saved else "Сохранить")+'</div><details class="sl-comments"><summary>Обсуждение · '+str(len(comments))+'</summary>'+''.join('<p><b>'+esc(v["name"] or "Участник")+'</b><br>'+esc(v["body"])+'</p>' for v in comments)+m.form("/structure/post/"+str(pid)+"/comment",m.area("Комментарий","body"),"Отправить")+'</details></article>'
        return b or '<p class="sl-muted">В этой подборке пока нет публикаций.</p>'
    def club(u):
        f=request.args.get("filter","all")
        b='<div class="sl-feedgrid"><section><div class="sl-feedintro"><div><small>Сообщество / 01</small><h1>Маленькие лапки.<br><em>Большой мир.</em></h1><p>Истории, опыт и помощь людей, которые понимают твоего питомца.</p></div>'+a("/feed","Общая лента ↗","sl-ghost")+'</div>'
        if demo_path() and u:
            b+='<details class="sl-compose"><summary>＋ Новая публикация</summary>'+m.form("/structure/publish",m.area("История","body"),"Опубликовать")+'</details>'
        else:b+=demo_entry("club") if not u else a("/feed","Опубликовать в клубе","sl-primary")
        b+='<div class="sl-filters">'+''.join('<a href="/structure/club?filter='+k+'"'+(' aria-current="true"' if f==k else '')+'>'+v+'</a>' for k,v in (("all","Все"),("owners","Владельцы"),("experts","Эксперты"),("events","События"),("saved","Сохранённое")))+'</div>'+posts(u,f)+'</section><aside class="sl-feedside"><div class="sl-darkpanel"><small>Мой питомец</small><h2>Всё под лапкой.</h2><p>Карточки, дневник, уход и планы жилища.</p>'+a("/structure/life","Мир питомца ↗","sl-ghost")+'</div>'+section("Мои инструменты")+nav(tools(u))+section("Встречаемся")+'<p>Выставки и образовательные встречи.</p>'+a("/?view=events","Все события →")+section("Нужен специалист?")+a("/catalog?role=doctor","Найти врача ↗","sl-ghost")+'</aside></div>'
        return b
    def life(u):
        pets=[]
        if u:
            with m.db() as c:pets=c.execute("SELECT id,name,animal,birth FROM pets WHERE uid=? ORDER BY id",(u["id"],)).fetchall()
        chosen=request.args.get("pet","");pet=next((x for x in pets if str(x["id"])==chosen),pets[0] if pets else None)
        label=esc(pet["name"]) if pet else "Мой питомец"
        desc=esc(pet["animal"]) if pet else "Карточка, уход и история"
        b='<div class="sl-lifegrid"><section><div class="sl-pets">'+''.join('<a href="/structure/life?pet='+str(x["id"])+'"'+(' aria-current="true"' if pet and x["id"]==pet["id"] else '')+'>'+esc(x["name"])+'</a>' for x in pets)+a("/my-home?tab=pets","＋ Питомцы")+'</div><div class="sl-pethero"><div><small>Мой питомец / Pet ID</small><h1>'+label+'</h1><p>'+desc+'</p>'+a("/my-home?tab=pets","Открыть профиль ↗","sl-primary")+'</div><div class="sl-petart">'+m.icon("PET")+'</div></div>'
        if not u:b+=demo_entry("life")
        b+='<div class="sl-lifeactions">'+''.join(a(url,title,"sl-lifeaction",ico) for ico,title,url in [("VET","Записаться","/catalog?role=doctor"),("CARE","Дневник","/workspace?section=care" if u and u["role"]=="buyer" else "/my-home?tab=pets"),("SPACE","Жилище","/my-home"),("PET","Добавить","/my-home?tab=pets")])+'</div>'+section("Жизнь по дням","/demo/tasks" if demo_path() else "/cabinet")+'<div class="sl-timeline"><small>Общие дела вашего профиля</small>'+task_list(task_rows(u),"life")+'</div></section><aside class="sl-liferight"><div class="sl-panel"><small>Проект / условная схема</small><h2>Дом питомца</h2>'+DRAWING+a("/my-home","Открыть 3D ↗","sl-ghost")+'</div><div class="sl-panel">'+section("Записи","/bookings")+ '<p>Консультации и посещения.</p>'+a("/bookings","Мои записи ↗","sl-ghost")+'</div><div class="sl-panel"><h3>Для моего питомца</h3><p>Подборки из клуба и идеи обустройства.</p>'+a("/structure/club","Открыть клуб ↗","sl-ghost")+'</div></aside></div>'+section("Из сообщества","/structure/club","В клуб →")+posts(u,limit=1)
        return b
    def studio(u):
        role=u["role"] if u else "doctor";counts=task_counts(u["id"]) if u and demo_path() else None
        b='<div class="sl-workhead"><div><small>'+esc(ROLE_NAMES[role])+'</small><h1>Мой день.</h1></div>'+a("/id","Профиль ↗","sl-ghost")+'</div><div class="sl-worklayout"><div class="sl-focus"><small>Внимание сегодня</small><h2>Дела, которые ждут</h2><strong>'+ (str(counts["today"]) if counts else "—")+'</strong>'+a("/demo/tasks?filter=today" if counts else "/cabinet","Открыть дела ↗","sl-primary")+'</div><section>'+section("В работе")+task_list(task_rows(u),"studio")+'</section></div>'
        if not u:b+=demo_entry("studio","doctor")
        b+=section("Инструменты")+'<div class="sl-worktools">'+''.join(a(url,title,"sl-tool",ico) for ico,title,url in (tools(u) if u else m.QUICK["doctor"]))+'</div><div class="sl-workbottom"><div class="sl-panel"><small>Входящие</small><h2>Заявки и записи</h2><p>'+ (str(counts["bookings"])+" открытых записей" if counts else "Откройте рабочий кабинет")+'</p>'+a("/bookings","Перейти к записям →")+'</div><div class="sl-panel"><small>Сообщество</small><h2>Диалоги</h2>'+a("/?view=chat","Открыть чаты ↗","sl-ghost")+a("/structure/club","Читать ленту →")+'</div></div>'
        return b
    @app.get("/structure")
    def structure_index():
        b='<div class="sl-root sl-club"><small>Structure Lab / 0.9.1</small><h1>Три способа жить в Community.</h1><p>Структуры независимы от цветовых тем. Данные и аккаунты общие.</p><div class="sl-choice">'
        for key,title,desc in [("club","Living Club","Лента, публикации, общение"),("life","Pet Universe","Питомцы, события, жилище"),("studio","Community Studio","Дела, расписание, рабочие инструменты")]:
            b+='<a class="sl-choicecard sl-'+key+'" href="/structure/'+key+'"><small>'+key+'</small><h2>'+title+'</h2><p>'+desc+'</p><span>Открыть ↗</span></a>'
        return m.layout("Структура",b+'</div>'+a("/appearance","Цветовые темы →")+'</div>')
    @app.get("/structure/<mode>")
    def structure(mode):
        if mode not in MODES:abort(404)
        u=m.fetchuser()
        b='<div class="sl-root sl-'+mode+'" data-structure="'+mode+'">'+tabs(mode)+{"club":club,"life":life,"studio":studio}[mode](u)+dock(mode)+'</div>'
        return m.layout(MODES[mode],b)
