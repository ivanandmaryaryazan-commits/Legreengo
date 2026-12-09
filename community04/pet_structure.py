"""Structure Lab: nine live, reversible home layouts. No change to HOME_UI."""
import json, time
from datetime import date
from flask import request, redirect, abort

MODES={"club":"Living Club","life":"Pet Universe","studio":"Community Studio","journal":"Field Notes","signal":"Signal","orbit":"Orbit","atlas":"Atlas","dispatch":"Dispatch","workshop":"Workshop"}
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
        return '<nav class="sl-tabs" aria-label="Структура главной">'+''.join('<a href="/structure/'+k+'"'+(' aria-current="page"' if k==mode else '')+'>'+v+'</a>' for k,v in MODES.items())+a("/?classic=1","Классическая")+'</nav>'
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
            "studio":[("GRID","Мой день","/structure/studio"),("EVENT","Дела",t),("CREATOR","Создать",p),("CHAT","Чаты","/?view=chat"),("CLUB","Клуб","/structure/club")],
            "journal":[("EDU","Журнал","/structure/journal"),("CLUB","Клуб","/structure/club"),("CREATOR","Создать",p),("EVENT","События","/?view=events"),("USER","Профиль","/id")],
            "signal":[("CHAT","Диалоги","/structure/signal"),("EVENT","Записи","/bookings"),("GRID","Сервисы","/structure/orbit"),("CLUB","Клуб","/structure/club"),("USER","ID","/id")],
            "orbit":[("GRID","Карта","/structure/orbit"),("PET","Питомцы","/my-home?tab=pets"),("VET","Вет","/catalog?role=doctor"),("CLUB","Клуб","/structure/club"),("USER","ID","/id")]
        }
        return '<nav class="sl-dock" aria-label="Главные разделы">'+''.join(a(url,title,"sl-dock-item"+(" active" if i==0 else ""),ico) for i,(ico,title,url) in enumerate(rows.get(mode,[("GRID","Обзор","/structure/"+mode),("CLUB","Клуб","/structure/club"),("PET","Питомцы","/structure/life"),("CHAT","Диалоги","/structure/signal"),("USER","ID","/id")])) )+'</nav>'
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
        mode=request.form.get("return_layout","")
        if mode in ("feed","world","journal"):return redirect("/community-new/"+mode+"#post-"+str(pid))
        return redirect("/structure/club#post-"+str(pid))
    @app.post("/structure/publish")
    def publish():
        u=demo_only();body=request.form.get("body","").strip()[:1000]
        if not body:abort(400)
        with m.db() as c:
            if c.execute("SELECT count(*) FROM posts WHERE uid=?",(u["id"],)).fetchone()[0]>=100:abort(409)
            c.execute("INSERT INTO posts(uid,body,created) VALUES(?,?,?)",(u["id"],body,int(time.time())))
        mode=request.form.get("return_layout","")
        if mode in ("feed","world","journal"):return redirect("/community-new/"+mode)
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

    # FIELD NOTES: a magazine cover and editorial index, not another social feed.
    def journal(u):
        group=request.args.get("edition","all")
        groups={"all":"Все материалы","expert":"Эксперты","home":"Жизнь питомца","event":"События"}
        if group not in groups:group="all"
        b='<div class="sl-journalmast"><span>LEGREENGO / FIELD NOTES</span><span>Выпуск '+date.today().strftime("%m / %Y")+'</span></div><div class="sl-journalcover"><div class="sl-covercopy"><small>ЖУРНАЛ МАЛЕНЬКИХ ОТКРЫТИЙ</small><h1>Жить.<br><i>Заботиться.</i><br>Узнавать.</h1><p>Истории людей и маленьких питомцев. Опыт, идеи и новые взгляды на привычное.</p>'+a("/structure/club","Присоединиться к обсуждениям ↗","sl-ghost")+'</div><figure><img src="/editorial-photo" alt="Деревянное изделие LEGREENGO"><figcaption>01 / Пространство для жизни</figcaption></figure></div><nav class="sl-journalindex" aria-label="Рубрики">'+''.join('<a href="/structure/journal?edition='+k+'"'+(' aria-current="true"' if k==group else '')+'>'+v+'</a>' for k,v in groups.items())+'</nav>'
        b+='<div class="sl-journalheading"><h2>Читать сегодня.</h2>'+a("/structure/club","Вся лента ↗")+'</div><div class="sl-articles">'
        rows=[]
        if demo_path() and u:
            with m.db() as c:
                rows=c.execute("SELECT posts.id,posts.body,posts.created,users.role,profiles.name FROM posts JOIN users ON users.id=posts.uid LEFT JOIN profiles ON profiles.uid=users.id ORDER BY posts.id DESC LIMIT 100").fetchall()
            roles={"expert":("doctor","clinic"),"home":("buyer","breeder","store","ambassador"),"event":("organizer",)}
            if group!="all":rows=[r for r in rows if r["role"] in roles[group]]
        for i,r in enumerate(rows[:9],1):
            body=r["body"];title=body.split(". ",1)[0].strip()[:110]
            if len(body.split(". ",1)[0])>110:title+="…"
            b+='<article class="sl-article"><div class="sl-articlelabel"><span>'+str(i).zfill(2)+'</span><span>'+esc(ROLE_NAMES.get(r["role"],"Участник"))+'</span></div><h3>'+esc(title)+'</h3><small>'+esc(r["name"] or "Участник")+' · '+time.strftime("%d.%m.%Y",time.localtime(r["created"]))+'</small><details><summary>Читать материал ↗</summary><p>'+esc(body)+'</p>'+a("/structure/club","Обсудить в клубе →")+'</details></article>'
        if not rows:
            b+='<div class="sl-article sl-articleempty"><h3>Откройте редакционную подборку</h3><p>'+("В этой рубрике пока нет материалов." if demo_path() and u else "В демо доступны публикации владельцев, специалистов и организаторов.")+'</p>'
            if not u:b+=demo_entry("journal")
            else:b+=a("/feed","Перейти к публикациям")
            b+='</div>'
        b+='</div><div class="sl-journalfoot"><div><small>ПРАКТИКА / 02</small><h2>Знания, которые остаются.</h2>'+a("/?view=academy","Открыть академию ↗","sl-ghost")+'</div><div><small>СОБЫТИЯ / 03</small><h2>Увидимся вживую.</h2>'+a("/?view=events","Афиша ↗","sl-ghost")+'</div></div>'
        return b

    # SIGNAL: isolated real demo messages. A separate conversation store, not legacy chat.
    def signal_table(c):
        c.execute("CREATE TABLE IF NOT EXISTS sl_messages(id INTEGER PRIMARY KEY,sender INTEGER NOT NULL,recipient INTEGER NOT NULL,body TEXT NOT NULL,created INTEGER NOT NULL)")
        c.execute("CREATE INDEX IF NOT EXISTS sl_messages_pair ON sl_messages(sender,recipient,id)")
    def signal_people(c,uid):
        return c.execute("SELECT users.id,users.role,profiles.name FROM users JOIN profiles ON profiles.uid=users.id WHERE users.id<>? AND users.login='demo_'||users.role ORDER BY users.id",(uid,)).fetchall()
    @app.post("/structure/signal/send")
    def signal_send():
        u=demo_only();peer=request.form.get("peer","",type=int);body=request.form.get("body","").strip()[:800]
        if not isinstance(peer,int) or peer==u["id"] or not body:abort(400)
        with m.db() as c:
            signal_table(c)
            if not any(x["id"]==peer for x in signal_people(c,u["id"])):abort(404)
            if c.execute("SELECT count(*) FROM sl_messages WHERE sender=?",(u["id"],)).fetchone()[0]>=300:abort(409)
            c.execute("INSERT INTO sl_messages(sender,recipient,body,created) VALUES(?,?,?,?)",(u["id"],peer,body,int(time.time())))
        return redirect("/structure/signal?peer="+str(peer)+"#conversation")
    def signal(u):
        b='<div class="sl-signalhead"><div><small>COMMUNITY / SIGNAL</small><h1>На связи<span>.</span></h1><p>Личные диалоги между демонстрационными ролями.</p></div>'+a("/bookings","Заявки и записи ↗","sl-ghost")+'</div>'
        if not u or not demo_path():
            b+='<div class="sl-signalempty"><h2>Ваши собеседники</h2><p>Проверьте личную переписку между семью ролями в отдельной тестовой базе. Сообщения не отправляются реальным людям.</p>'
            b+=demo_entry("signal") if not u else a("/demo-roles","Выбрать демо-профиль","sl-primary")
            return b+'</div>'
        uid=u["id"];selected=request.args.get("peer",type=int);q=request.args.get("q","").strip()[:80].casefold()
        with m.db() as c:
            signal_table(c)
            people=signal_people(c,uid)
            peer=next((x for x in people if x["id"]==selected),people[0] if people else None)
            msgs=[]
            if peer:
                msgs=c.execute("SELECT * FROM (SELECT * FROM sl_messages WHERE (sender=? AND recipient=?) OR (sender=? AND recipient=?) ORDER BY id DESC LIMIT 100) ORDER BY id",(uid,peer["id"],peer["id"],uid)).fetchall()
            b+='<div class="sl-signalgrid"><aside class="sl-inbox"><div class="sl-inboxlabel"><b>Диалоги</b><small>'+str(len(people))+' собеседников</small></div><form class="sl-search" method="get" action="/structure/signal"><input name="q" maxlength="80" placeholder="Найти собеседника" aria-label="Найти собеседника" value="'+esc(q)+'"><button type="submit">Найти</button></form>'
            for person in people:
                name=person["name"] or ROLE_NAMES[person["role"]]
                if q and q not in (name+" "+ROLE_NAMES[person["role"]]).casefold():continue
                last=c.execute("SELECT body FROM sl_messages WHERE (sender=? AND recipient=?) OR (sender=? AND recipient=?) ORDER BY id DESC LIMIT 1",(uid,person["id"],person["id"],uid)).fetchone()
                b+='<a class="sl-thread'+(' current' if peer and peer["id"]==person["id"] else '')+'" href="/structure/signal?peer='+str(person["id"])+'#conversation"><span class="sl-threadavatar">'+m.icon(m.ROLEICON[person["role"]])+'</span><span><b>'+esc(name)+'</b><small>'+esc(last[0][:70] if last else ROLE_NAMES[person["role"]])+'</small></span><i>↗</i></a>'
            b+='</aside><section class="sl-conversation" id="conversation">'
            if peer:
                b+='<div class="sl-convhead"><span class="sl-threadavatar">'+m.icon(m.ROLEICON[peer["role"]])+'</span><div><b>'+esc(peer["name"] or ROLE_NAMES[peer["role"]])+'</b><small>'+esc(ROLE_NAMES[peer["role"]])+' · Демо</small></div></div><div class="sl-messages"><small class="sl-chatnotice">Изолированная переписка · не связана с архивными чатами</small>'
                if not msgs:b+='<div class="sl-chatstart"><h3>Начните разговор</h3><p>Отправьте тестовое сообщение. Затем смените роль, чтобы прочитать его с другой стороны.</p></div>'
                for msg in msgs:
                    b+='<div class="sl-bubble'+(' mine' if msg["sender"]==uid else '')+'"><p>'+esc(msg["body"])+'</p><small>'+time.strftime("%H:%M",time.localtime(msg["created"]))+'</small></div>'
                b+='</div><div class="sl-send">'+m.form("/structure/signal/send",'<input type="hidden" name="peer" value="'+str(peer["id"])+'">'+m.area("Сообщение","body"),"Отправить →")+'</div>'
            else:b+='<p>Нет доступных собеседников.</p>'
        return b+'</section></div><div class="sl-signalfoot">'+a("/demo-roles","Сменить роль ↗","sl-ghost")+a("/?view=chat","Архивные чаты →")+'</div>'

    # ORBIT: a navigable ecosystem diagram. All nodes lead to existing services.
    ZONES={
      "health":("VET","Здоровье","Врачи и клиники",[("VET","Найти специалиста","/catalog?role=doctor"),("CLINIC","Клиники","/catalog?role=clinic"),("EVENT","Мои записи","/bookings")]),
      "habitat":("SPACE","Пространство","Жилище и проекты",[("SPACE","3D-планировщик","/my-home"),("PET","Карточки питомцев","/my-home?tab=pets"),("SHOP","Список покупок","/my-home?tab=shopping")]),
      "community":("CLUB","Сообщество","Лента и разговоры",[("CLUB","Клуб","/structure/club"),("CHAT","Диалоги","/structure/signal"),("EDU","Журнал","/structure/journal")]),
      "market":("SHOP","Маркет","Товары и партнёры",[("SHOP","Каталог","/?view=directory"),("BIZ","Бизнес","/?view=business"),("CREATOR","Амбассадоры","/?view=creator")]),
      "learn":("EDU","Развитие","Учёба и идеи",[("EDU","Академия","/?view=academy"),("LAB","Лаборатория","/?view=lab"),("EVENT","События","/?view=events")]),
      "work":("GRID","Мой день","Личные инструменты",[("GRID","Рабочее пространство","/structure/studio"),("USER","Мой ID","/id"),("PET","Мой питомец","/structure/life")])
    }
    def orbit(u):
        zone=request.args.get("zone","habitat")
        if zone not in ZONES:zone="habitat"
        ico,title,desc,rows=ZONES[zone]
        if zone=="work" and u:rows=tools(u)
        b='<div class="sl-orbithead"><small>LEGREENGO / ЭКОСИСТЕМА</small><h1>Всё связано.</h1><p>Выберите направление на карте сервисов. Это схема возможностей, не географическая карта.</p></div><div class="sl-orbitlayout"><div class="sl-orbitmap"><svg class="sl-orbitlines" viewBox="0 0 400 400" preserveAspectRatio="none" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width=".8"><circle cx="200" cy="200" r="127"/><circle cx="200" cy="200" r="83" stroke-dasharray="3 5"/><path d="M200 200V42 M200 200 348 115 M200 200 348 285 M200 200V358 M200 200 52 285 M200 200 52 115"/></g></svg><a class="sl-orbitcenter" href="/structure/life">'+m.icon("PET")+'<b>Pet ID</b><small>Мой мир</small></a>'
        for i,(k,(ic,t,d,links)) in enumerate(ZONES.items()):
            b+='<a class="sl-node sl-node-'+str(i)+(' selected' if k==zone else '')+'" href="/structure/orbit?zone='+k+'"'+(' aria-current="true"' if k==zone else '')+'>'+m.icon(ic)+'<b>'+t+'</b><small>'+d+'</small></a>'
        b+='</div><div class="sl-orbitdetail"><div class="sl-orbitnumber">0'+str(list(ZONES).index(zone)+1)+' / 06</div>'+m.icon(ico)+'<h2>'+title+'</h2><p>'+desc+'</p>'+nav(rows)+'</div></div><div class="sl-orbitbottom"><span>Нужный сервис — в один переход.</span>'+a("/structure","Другие структуры ↗")+'</div>'
        return b

    def atlas(u):
        q=request.args.get("q","").strip()[:80].casefold()
        b='<div class="sl-atlashead"><small>ATLAS / УКАЗАТЕЛЬ</small><h1>Найти своё.</h1><form method="get" action="/structure/atlas"><input name="q" aria-label="Поиск сервиса" placeholder="Например, врач или жилище" value="'+esc(q)+'"><button>Найти</button></form></div><div class="sl-atlasindex">'
        count=0
        for i,(key,(ico,title,desc,links)) in enumerate(ZONES.items(),1):
            matches=[(ic,t,url) for ic,t,url in links if not q or q in (title+" "+desc+" "+t).casefold()]
            if not matches:continue
            count+=len(matches)
            b+='<section><span class="sl-atlasnum">'+str(i).zfill(2)+'</span><div><h2>'+esc(title)+'</h2><small>'+esc(desc)+'</small></div><div>'+nav(matches)+'</div></section>'
        return b+('</div><p>Найдено переходов: '+str(count)+'</p>')
    def dispatch(u):
        b='<div class="sl-dispatchhead"><small>DISPATCH / '+date.today().strftime("%d.%m.%Y")+'</small><h1>Что нового?</h1><p>Единая хронология публикаций и личных дел.</p></div>'
        if not u:return b+demo_entry("dispatch")
        events=[]
        if demo_path():
            with m.db() as c:
                for r in c.execute("SELECT posts.body,posts.created,profiles.name FROM posts LEFT JOIN profiles ON profiles.uid=posts.uid ORDER BY posts.id DESC LIMIT 20").fetchall():
                    events.append((time.strftime("%Y-%m-%d",time.localtime(r["created"])),"Клуб",r["name"] or "Участник",r["body"],"/structure/club"))
            for t in task_rows(u):
                events.append((str(t["due"]),"Дело",t["title"],"Выполнено" if t["status"]=="done" else "Открыто","/demo/tasks"))
        kind=request.args.get("kind","all")
        b+='<nav class="sl-dispatchfilters">'+''.join(a("/structure/dispatch?kind="+k,t,"sl-ghost") for k,t in [("all","Всё"),("post","Клуб"),("task","Дела")])+'</nav><div class="sl-dispatchstream">'
        for day,typ,title,body,url in sorted(events,key=lambda e:e[0],reverse=True):
            if kind=="post" and typ!="Клуб" or kind=="task" and typ!="Дело":continue
            b+='<article><time>'+esc(day)+'</time><span class="sl-dispatchdot"></span><div><small>'+esc(typ)+'</small><h3>'+esc(title)+'</h3><p>'+esc(body)+'</p>'+a(url,"Открыть →")+'</div></article>'
        return b+'</div>'
    def workshop(u):
        b='<div class="sl-workshophead"><small>WORKSHOP / МАСТЕРСКАЯ</small><h1>Собери свой мир.</h1><p>От идеи до готового жилища — три последовательных шага.</p></div><div class="sl-workshopsteps">'
        steps=[("01","Изучить","Найти идеи и опыт других владельцев","/structure/journal","Читать журнал"),("02","Спроектировать","Открыть существующий планировщик жилища","/my-home","Открыть 3D"),("03","Обсудить","Поделиться результатом с сообществом","/structure/club","Перейти в клуб")]
        for n,t,d,url,label in steps:
            b+='<section><div class="sl-workshopnumber">'+n+'</div><div><h2>'+t+'</h2><p>'+d+'</p>'+a(url,label+" ↗","sl-ghost")+'</div>'+ (DRAWING if n=="02" else '<div class="sl-workshopmark">'+m.icon("EDU" if n=="01" else "CLUB")+'</div>')+'</section>'
        return b+'</div><div class="sl-workshopfoot">'+a("/my-home?tab=pets","Карточки питомцев")+a("/my-home?tab=shopping","Список покупок")+'</div>'

    @app.get("/structure")
    def structure_index():
        b='<div class="sl-root sl-club"><small>Structure Lab / 0.9.3</small><h1>Девять способов жить в Community.</h1><p><a class="sl-primary" href="/living">Living System 1.0 · новая единая система ↗</a></p><p>Структуры независимы от цветовых тем. Данные и аккаунты общие.</p><div class="sl-choice">'
        for key,title,desc in [("club","Living Club","Лента, публикации, общение"),("life","Pet Universe","Питомцы, события, жилище"),("studio","Community Studio","Дела, расписание, рабочие инструменты"),("journal","Field Notes","Журнал, рубрики, редакционные материалы"),("signal","Signal","Личные диалоги, поиск собеседников"),("orbit","Orbit","Карта экосистемы и направлений"),("atlas","Atlas","Поисковый указатель сервисов"),("dispatch","Dispatch","Хронология событий"),("workshop","Workshop","Маршрут создания жилища")]:
            b+='<a class="sl-choicecard sl-'+key+'" href="/structure/'+key+'"><small>'+key+'</small><h2>'+title+'</h2><p>'+desc+'</p><span>Открыть ↗</span></a>'
        return m.layout("Структура",b+'</div>'+a("/appearance","Цветовые темы →")+'</div>')
    @app.get("/structure/<mode>")
    def structure(mode):
        if mode not in MODES:abort(404)
        u=m.fetchuser()
        b='<div class="sl-root sl-'+mode+'" data-structure="'+mode+'">'+tabs(mode)+{"club":club,"life":life,"studio":studio,"journal":journal,"signal":signal,"orbit":orbit,"atlas":atlas,"dispatch":dispatch,"workshop":workshop}[mode](u)+dock(mode)+'</div>'
        return m.layout(MODES[mode],b)
