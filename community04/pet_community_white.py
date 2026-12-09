"""White/Turquoise community: three actual compositions over existing services."""
from flask import request, redirect, abort, make_response, Response
from pet_white_media import MEDIA
from datetime import date
import time

MODES={"editorial":"Сообщество 3.0","feed":"Лента","world":"Мой мир","journal":"Мозаика"}
FILTERS={"all":"Все","owners":"Владельцы","experts":"Специалисты","events":"События","saved":"Сохранённое"}

def install(m,demo_path,task_counts,enter):
    app=m.app
    esc=m.s
    @app.get("/community-art/<name>")
    def community_art(name):
        if name not in MEDIA:abort(404)
        return Response(MEDIA[name],mimetype="image/webp",headers={"Cache-Control":"public, max-age=86400"})
    def a(url,label,cls="",ico=None):
        return '<a class="'+cls+'" href="'+esc(url)+'">'+(m.icon(ico) if ico else '')+'<span>'+esc(label)+'</span></a>'
    def title(t,url="",label="Все →",ico=None):
        return '<div class="cw-title"><h2>'+(m.icon(ico) if ico else '')+esc(t)+'</h2>'+(a(url,label,"cw-text") if url else '')+'</div>'
    def demo(u):return bool(u and demo_path())
    def notification_bell():
        return '<a class="cw-topicon cw-notifications" href="/community-notifications" aria-label="Уведомления" title="Уведомления"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/></svg><span>Уведомления</span></a>'
    @app.get("/community-notifications")
    def community_notifications():
        u=m.fetchuser()
        b='<section class="hero"><h1>Уведомления</h1><p>Актуальные дела, записи и переход к сообщениям.</p></section>'
        if not u:
            b+=m.panel("Войдите в профиль",'<p>Личные события доступны после входа.</p>'+a("/id","Войти →","cw-text")+a("/demo-roles","Демо-профили →","cw-text"))
        else:
            if demo(u):
                n=task_counts(u["id"])
                b+=m.panel("Дела на сегодня и просроченные",'<p>'+str(n["today"])+'</p>'+a("/demo/tasks?filter=today","Открыть дела →","cw-text"))
                bookings=n["bookings"]
            else:
                with m.db() as c:
                    bookings=c.execute("SELECT count(*) FROM bookings WHERE (buyer=? OR provider=?) AND status IN ('new','accepted')",(u["id"],u["id"])).fetchone()[0]
            b+=m.panel("Активные записи и заявки",'<p>'+str(bookings)+'</p>'+a("/bookings","Открыть записи →","cw-text"))
            b+=m.panel("Сообщения",'<p>Проверьте свои диалоги.</p>'+a("/structure/signal","Открыть сообщения →","cw-text"))
            b+=m.panel("О центре уведомлений",'<p>Показаны текущие сведения вашего профиля. История уведомлений, отметки о прочтении и push-уведомления пока не подключены.</p>')
        return m.layout("Уведомления",b)
    def card(t,desc,url,ico,cls="",picture=False,label="Открыть →"):
        return '<section class="cw-card cw-feature '+cls+'"><div><span class="cw-icon">'+m.icon(ico)+'</span><h2>'+esc(t)+'</h2><p>'+esc(desc)+'</p>'+a(url,label,"cw-text")+'</div>'+('<img src="/editorial-photo" alt="Иллюстрация LEGREENGO" loading="lazy">' if picture else '')+'</section>'
    def hero(u,mode):
        heading={"feed":"Добро пожаловать<br>в сообщество<br>заботливых хозяев!","world":"Мой мир<br>питомцев","journal":"Сообщество для тех,<br>кто любит маленькие лапки"}[mode]
        return '<section class="cw-hero"><div class="cw-hero-copy"><small>СООБЩЕСТВО LEGREENGO</small><h1>'+heading+'</h1><p>Делитесь опытом, находите друзей и идеи для комфортной жизни маленьких питомцев.</p><div class="cw-actions">'+a("/structure/club" if u else "/demo-roles","Присоединиться к обсуждениям →" if mode!="world" else "Создать запись →","cw-btn")+ (a("/my-home?tab=pets","Мои питомцы","cw-pill","PET") if mode=="world" else '')+'</div></div><img src="/editorial-photo" alt="Деревянное изделие LEGREENGO"></section>'
    def posts(u,mode,limit=4,filter_key="all",compact=False):
        if not demo(u):
            return '<div class="cw-empty"><h3>Истории начинаются здесь.</h3><p>Откройте ленту или войдите в демонстрационный профиль, чтобы увидеть публикации и попробовать общение.</p>'+a("/feed","Открыть общую ленту →","cw-text")+a("/demo-roles","Демо-профили →","cw-text")+'</div>'
        b=''
        with m.db() as c:
            c.execute("CREATE TABLE IF NOT EXISTS sl_reactions(uid INTEGER NOT NULL,post INTEGER NOT NULL,kind TEXT NOT NULL,PRIMARY KEY(uid,post,kind))")
            c.execute("CREATE TABLE IF NOT EXISTS sl_comments(id INTEGER PRIMARY KEY,uid INTEGER NOT NULL,post INTEGER NOT NULL,body TEXT NOT NULL,created INTEGER NOT NULL)")
            rows=c.execute("SELECT posts.id,posts.body,posts.created,users.role,profiles.name FROM posts JOIN users ON users.id=posts.uid LEFT JOIN profiles ON profiles.uid=users.id ORDER BY posts.id DESC LIMIT 100").fetchall()
            for p in rows:
                pid=p["id"];role=p["role"]
                if filter_key=="owners" and role!="buyer":continue
                if filter_key=="experts" and role not in ("doctor","clinic"):continue
                if filter_key=="events" and role!="organizer":continue
                saved=bool(c.execute("SELECT 1 FROM sl_reactions WHERE uid=? AND post=? AND kind='save'",(u["id"],pid)).fetchone())
                if filter_key=="saved" and not saved:continue
                if limit<=0:break
                limit-=1
                name=p["name"] or "Участник";body=p["body"] or ""
                liked=bool(c.execute("SELECT 1 FROM sl_reactions WHERE uid=? AND post=? AND kind='like'",(u["id"],pid)).fetchone())
                likes=c.execute("SELECT count(*) FROM sl_reactions WHERE post=? AND kind='like'",(pid,)).fetchone()[0]
                comments=c.execute("SELECT count(*) FROM sl_comments WHERE post=?",(pid,)).fetchone()[0]
                hidden='<input type="hidden" name="return_layout" value="'+mode+'">'
                b+='<article class="cw-post" id="post-'+str(pid)+'"><div class="cw-author"><span class="cw-avatar">'+esc(name[:1])+'</span><div><b>'+esc(name)+'</b><small>'+time.strftime("%d.%m.%Y",time.localtime(p["created"]))+'</small></div></div><p>'+esc(body[:230] if compact else body)+("…" if compact and len(body)>230 else "")+'</p><div class="cw-postactions">'+m.form("/structure/post/"+str(pid)+"/like",hidden,("♥ " if liked else "♡ ")+str(likes))+a("/structure/club#post-"+str(pid),"Обсуждение "+str(comments),"cw-text","CHAT")+m.form("/structure/post/"+str(pid)+"/save",hidden,"Сохранено" if saved else "Сохранить")+'</div></article>'
        return b or '<p class="cw-empty">В этой подборке пока нет публикаций.</p>'
    def composer(u,mode):
        if demo(u):
            return '<section class="cw-card cw-compose" id="cw-compose">'+m.form("/structure/publish",'<input type="hidden" name="return_layout" value="'+mode+'">'+m.area("Поделиться историей, вопросом или советом","body"),"Опубликовать")+'</section>'
        return '<section class="cw-card cw-compose" id="cw-compose"><span class="cw-avatar">'+m.icon("USER")+'</span><span>Поделиться историей, вопросом или советом…</span>'+a("/feed" if u else "/demo-roles","Создать запись","cw-btn")+'</section>'
    def pet(u):
        pets=[]
        if u:
            with m.db() as c:pets=c.execute("SELECT id,name,animal,birth FROM pets WHERE uid=? ORDER BY id",(u["id"],)).fetchall()
        p=pets[0] if pets else None
        age=""
        if p and p["birth"]:
            try:
                days=max(0,(date.today()-date.fromisoformat(p["birth"])).days)
                age=" · "+str(days//30)+" мес." if days>=30 else " · "+str(days)+" дн."
            except (TypeError,ValueError):pass
        return '<section class="cw-card cw-pet">'+title("Pet ID","/my-home?tab=pets","→")+'<p>Паспорт вашего питомца в сообществе</p><div class="cw-pet-inner"><span class="cw-pet-avatar">'+m.icon("PET")+'</span><div><h3>'+esc(p["name"] if p else "Мой питомец")+'</h3><p>'+esc(p["animal"]+age if p else "Добавьте своего маленького друга")+'</p></div></div><div class="cw-pet-actions">'+a("/workspace?section=care","Дневник","cw-pill","CARE")+a("/bookings","Записи","cw-pill","EVENT")+'</div>'+a("/my-home?tab=pets","Открыть кабинет →","cw-outline")+'</section>'
    def topics(mode):
        return '<div class="cw-topics"><b>Разделы:</b>'+''.join(a(url,t,"cw-pill",ico) for t,url,ico in [("Уход","/living/care","CARE"),("Обустройство","/my-home","SPACE"),("Питание","/?view=academy","EDU"),("Здоровье","/catalog?role=doctor","VET"),("Общение","/structure/club","CHAT"),("События","/?view=events","EVENT")])+'</div>'
    def side():
        return '<aside class="cw-side">'+card("Ближайшие события","Встречи, выставки и онлайн-эфиры.","/?view=events","EVENT",label="Все события →")+ '<section class="cw-card">'+title("Популярные разделы","/structure/club","Клуб →","CLUB")+'<div class="cw-chips">'+a("/structure/club?filter=owners","Владельцы","cw-pill")+a("/structure/club?filter=experts","Эксперты","cw-pill")+a("/my-home","Обустройство","cw-pill")+a("/?view=academy","Уход","cw-pill")+'</div></section>'+card("Эксперты рядом","Найдите ветеринара или ратолога.","/catalog?role=doctor","VET",label="Все специалисты →")+card("Маркет LEGREENGO","Домики, колёса и модули для вашего питомца.","/?view=directory","SHOP","cw-market",True,"В маркет →")+'</aside>'
    def feed(u):
        f=request.args.get("filter","all")
        if f not in FILTERS:f="all"
        b='<div class="cw-feed-layout"><div class="cw-feed-main">'+hero(u,"feed")+composer(u,"feed")
        b+='<section class="cw-card cw-highlight"><img src="/editorial-photo" alt="Иллюстрация LEGREENGO"><div><small>ПРОСТРАНСТВО ДЛЯ ЖИЗНИ</small><h2>Как создать уютный дом питомца</h2><p>Идеи обустройства и опыт сообщества.</p>'+a("/structure/journal","Открыть журнал →","cw-text")+'</div></section><div class="cw-filter">'+''.join('<a href="/community-new/feed?filter='+k+'" class="cw-pill"'+(' aria-current="true"' if k==f else '')+'>'+v+'</a>' for k,v in FILTERS.items())+'</div>'+posts(u,"feed",8,f)+'</div>'+side()+'</div>'
        return b
    ROLE_HOME={
        "doctor":("Кабинет специалиста","Приём и консультации","Мои записи","/bookings","VET"),
        "clinic":("Кабинет клиники","Пациенты и команда","Записи на приём","/bookings","CLINIC"),
        "breeder":("Мой питомник","Питомцы и родословные","Мои питомцы","/my-home?tab=pets","PET"),
        "ambassador":("Кабинет автора","Истории и кампании","Мои публикации","/feed","CREATOR"),
        "store":("Кабинет партнёра","Ассортимент и клиенты","Мой каталог","/?view=directory","SHOP"),
        "organizer":("Кабинет организатора","События и участники","Мероприятия","/?view=events","EVENT"),
    }
    def role_label(u):
        return ROLE_HOME.get(u["role"]) if u else None
    def profile_card(u):
        role=role_label(u)
        if not role:return pet(u)
        heading,desc,action,url,ico=role
        counts=task_counts(u["id"]) if demo(u) else None
        name=u["name"] if "name" in u.keys() else heading
        b='<section class="cw-card cw-pet cw-role-card">'+title(heading,"/cabinet","→",ico)+'<p>'+esc(desc)+'</p><div class="cw-pet-inner"><span class="cw-pet-avatar">'+m.icon(ico)+'</span><div><h3>'+esc(name)+'</h3><p>'+esc(desc)+'</p></div></div>'
        if counts:
            b+='<div class="cw-role-counts">'+a("/demo/tasks?filter=today","Сегодня: "+str(counts["today"]),"cw-pill")+a("/demo/tasks","Дела: "+str(counts["open"]),"cw-pill")+'</div>'
        return b+a("/cabinet","Открыть кабинет →","cw-outline")+'</section>'
    def world_hero(u):
        role=role_label(u)
        heading=role[0] if role else "Мой мир<br> питомцев"
        desc=role[1]+". Общайтесь с сообществом, управляйте своей работой и делитесь опытом." if role else "Сообщество заботливых хозяев. Делитесь историями, получайте советы, участвуйте в событиях и находите вдохновение."
        publish="/community-new/feed#cw-compose" if demo(u) else "/feed" if u else "/demo-roles"
        actions=a(publish,"Создать запись","cw-btn","CREATOR")
        actions+=a(role[3],role[2],"cw-quick","USER") if role else a("/my-home?tab=pets","Мой питомец","cw-quick","PET")
        actions+=a("/?view=events","События","cw-quick","EVENT")+a("/structure/signal","Найти друзей","cw-quick","CLUB")
        return '<section class="cw-hero cw-world-hero"><div class="cw-hero-copy"><h1>'+heading+'</h1><p>'+esc(desc)+'</p></div><img class="cw-hero-photo" src="/community-art/hero" alt="Иллюстрация LEGREENGO: хомяк в деревянном домике"><div class="cw-world-actions">'+actions+'</div></section>'
    def world_linklist(items):
        return '<div class="cw-world-list">'+''.join(a(url,label,"cw-world-listitem",ico) for url,label,ico in items)+'</div>'
    def small_module(t,desc,ico,content,cls=""):
        return '<section class="cw-card cw-span3 cw-small '+cls+'"><div class="cw-module-heading"><span class="cw-icon">'+m.icon(ico)+'</span><div><h2>'+esc(t)+'</h2><p>'+esc(desc)+'</p></div></div>'+content+'</section>'
    def world(u):
        role=role_label(u)
        booking_items=[];event_items=[];article_items=[]
        if demo(u):
            with m.db() as c:
                booking_rows=c.execute("SELECT b.date,b.slot,s.title FROM bookings b JOIN services s ON s.id=b.service WHERE (b.buyer=? OR b.provider=?) AND b.status IN ('new','accepted') AND b.date>=? ORDER BY b.date,b.slot LIMIT 2",(u["id"],u["id"],date.today().isoformat())).fetchall()
                events=c.execute("SELECT r.title FROM records r JOIN users u ON u.id=r.uid WHERE u.role='organizer' AND r.kind='event' ORDER BY r.id DESC LIMIT 2").fetchall()
                articles=c.execute("SELECT r.title FROM records r JOIN users u ON u.id=r.uid WHERE u.role='doctor' AND r.kind='article' ORDER BY r.id DESC LIMIT 2").fetchall()
            booking_items=[("/bookings",str(x["date"])[8:10]+"."+str(x["date"])[5:7]+" · "+x["slot"]+" · "+x["title"],"EVENT") for x in booking_rows]
            event_items=[("/?view=events",x["title"],"EVENT") for x in events]
            article_items=[("/structure/journal?edition=expert",x["title"],"EDU") for x in articles]
        b='<div class="cw-grid cw-world-grid"><div class="cw-span8">'+world_hero(u)+'</div><div class="cw-span4">'+profile_card(u)+'</div>'
        b+='<section class="cw-card cw-span6 cw-world-feed">'+title("Лента клуба","/community-new/feed","Перейти в ленту →")+'<p>Свежие записи от участников сообщества</p><div class="cw-post-grid">'+posts(u,"world",2,compact=True)+'</div></section>'
        b+='<section class="cw-card cw-span6 cw-world-habitat"><div><h2>Подобрать домик /<br>3D-пространство</h2><p>Соберите пространство для питомца в интерактивном 3D-конструкторе.</p>'+a("/my-home","Открыть 3D →","cw-btn")+'</div><div class="cw-habitat-art"><img src="/community-art/habitat" alt="Иллюстрация комплекса с колесом и домиком"><span class="cw-habitat-caption">3D-конструктор</span></div></section>'
        if role:
            heading,desc,action,url,ico=role
            b+=small_module(action,"Ваши рабочие инструменты.",ico,world_linklist(booking_items if url=="/bookings" and booking_items else [(url,action,ico),("/cabinet","Рабочий кабинет","USER")]))
        else:
            b+=small_module("Записи к ветеринару","Онлайн-запись и консультации.","VET",world_linklist(booking_items or [("/bookings","Мои записи","EVENT"),("/catalog?role=doctor","Найти специалиста","VET")]))
        b+=small_module("События недели","Встречи, эфиры и активности.","EVENT",world_linklist(event_items or [("/?view=events","Календарь мероприятий","EVENT"),("/structure/club?filter=events","Обсуждения событий","CHAT")]))
        b+=small_module("Полезные статьи","Советы по уходу и обустройству.","EDU",world_linklist(article_items or [("/?view=academy","Академия","EDU"),("/structure/journal?edition=expert","Советы специалистов","VET")]))
        b+=small_module("Товары для вашего питомца","Домики, колёса, модули.","SHOP",'<div class="cw-market-art"><img src="/editorial-photo" alt="Изделие LEGREENGO" loading="lazy">'+a("/?view=directory","В каталог →","cw-btn")+'</div>',"cw-small-market")
        if role:
            b+='<section class="cw-card cw-span12 cw-role-tools">'+title("Ваши инструменты","/cabinet","Все инструменты →")+'<div class="cw-role-grid">'+''.join(a(url,t,"cw-tool",ico) for ico,t,url in m.QUICK[u["role"]])+'</div></section>'
        return b+'</div>'
    def journal(u):
        b=hero(u,"journal")+topics("journal")+'<div class="cw-mosaic"><div class="cw-mosaic-col">'+card("Истории владельцев","Реальный опыт и будни с питомцами.","/structure/club?filter=owners","CLUB","cw-tall",True,"Читать истории →")+card("Мероприятия","Встречи, эфиры и активности.","/?view=events","EVENT")+'</div><div class="cw-mosaic-col">'+card("Рекомендации специалистов","Советы ветеринаров и материалы по уходу.","/structure/journal?edition=expert","VET","cw-expert",False,"Посмотреть советы →")+'<section class="cw-card">'+title("Клубные обсуждения","/community-new/feed","Все →","CHAT")+posts(u,"journal",3,compact=True)+'</section></div><div class="cw-mosaic-col"><section class="cw-card">'+title("Журнал","/structure/journal","Читать →","EDU")+'<p>Статьи, гиды и вдохновляющие идеи</p><div class="cw-linklist">'+a("/?view=academy","Академия и уход","cw-listlink","EDU")+a("/my-home","Обустройство жилища","cw-listlink","SPACE")+a("/structure/journal?edition=expert","Материалы экспертов","cw-listlink","VET")+'</div></section>'+card("Новинки LEGREENGO","Идеи для комфортной жизни питомца.","/?view=directory","SHOP","cw-market",True,"В каталог →")+'</div><div class="cw-mosaic-col">'+pet(u)+card("Найти единомышленников","Общайтесь и делитесь опытом.","/structure/signal","CHAT")+'</div></div>'
        return b
    from pet_editorial import install as install_editorial
    editorial=install_editorial(m,demo_path,task_counts,a)
    def render(mode,remember=False):
        if mode not in MODES:abort(404)
        u=m.fetchuser()
        shell="care" if u and u["role"]=="buyer" else "pro" if u else "discover"
        switch='<nav class="cw-switch" aria-label="Структура главной">'+''.join('<a href="/community-new/'+k+'"'+(' aria-current="page"' if k==mode else '')+'>'+esc(v)+'</a>' for k,v in MODES.items())+'<a href="/community-new/legacy">Living</a><a href="/air">Air</a></nav>'
        comparison='<div class="cw-compare"><span class="cw-compare-label">Оформление</span><nav aria-label="Переключение дизайна">'+''.join('<a href="/community-new/'+key+'"'+(' aria-current="page"' if mode==key else '')+'>'+label+'</a>' for key,label in (("editorial","Сообщество"),("world","Мой мир")))+'</nav></div>' if mode in ("editorial","world") else ''
        nav='<nav class="cw-nav" aria-label="Основная навигация">'+''.join(a(url,t,"cw-navitem"+(" cw-nav-current" if k==mode else ""),ico) for k,t,url,ico in [("world","Сообщество","/","GRID"),("feed","Лента","/community-new/feed","CLUB"),("pet","Питомцы","/my-home?tab=pets","PET"),("events","События","/?view=events","EVENT"),("journal","Статьи","/community-new/journal","EDU")])+'</nav>'
        if mode=="editorial":
            personal_url="/my-home?tab=pets" if not u or u["role"]=="buyer" else "/cabinet"
            nav='<nav class="cw-nav" aria-label="Основная навигация">'+''.join(a(url,t,"cw-navitem"+(" cw-nav-current" if k=="editorial" else ""),ico) for k,t,url,ico in [("editorial","Сообщество","/","CLUB"),("journal","Журнал","/structure/journal","EDU"),("experts","Советы специалистов","/structure/journal?edition=expert","VET"),("events","Мероприятия","/?view=events","EVENT"),("new","Новинки","/?view=directory","CREATOR"),("personal","Мой питомец" if not u or u["role"]=="buyer" else "Мой кабинет",personal_url,"PET" if not u or u["role"]=="buyer" else "USER")])+'</nav>'
        search='<form class="cw-search" action="/structure/atlas" method="get"><input name="q" placeholder="Поиск по сообществу…" aria-label="Поиск по разделам"><button type="submit" aria-label="Найти"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></svg></button></form>'
        menu_items=[("USER","Мой профиль","/id"),("CLUB","Лента","/community-new/feed"),("PET","Мои питомцы","/my-home?tab=pets"),("VET","Найти врача","/catalog?role=doctor"),("SPACE","3D-планировщик","/my-home"),("SHOP","Маркет","/?view=directory"),("EVENT","События","/?view=events"),("CHAT","Диалоги","/structure/signal"),("GRID","Демо · Сменить роль","/demo-roles")]
        if u:menu_items+=list(m.QUICK[u["role"]])
        menu_items+= [("GRID","Сервисы","/community-hub/services"),("CLUB","Клуб","/community-hub/club"),("GRID","Настройки оформления","/community-hub/settings"),("GRID","Архив оформлений","/appearance")]
        # Keep each destination only once; the archives remain reachable from one entry.
        seen=set()
        menu_items=[item for item in menu_items if not (item[2] in seen or seen.add(item[2]))]
        menu='<details class="cw-menu"><summary aria-label="Все разделы">☰</summary><nav class="cw-menu-panel" aria-label="Все разделы">'+''.join(a(url,t,"",ico) for ico,t,url in menu_items)+'</nav></details>'
        body='<div class="cw-root" data-living="'+shell+'" data-cw-mode="'+mode+'"><div class="cw-top"><a class="cw-brand" href="/">Legreengo</a>'+nav+search+a("/bookings","Записи","cw-topicon","EVENT")+a("/structure/signal","Сообщения","cw-topicon","CHAT")+a("/id","Профиль","cw-topicon","USER")+notification_bell()+menu+'</div>'+comparison+{"editorial":editorial,"feed":feed,"world":world,"journal":journal}[mode](u)+'<footer class="cw-foot"><div><span>LEGREENGO COMMUNITY</span>'+a("/demo-roles","Сменить роль →")+a("/appearance","Архив тем →")+'</div>'+switch+'</footer></div>'
        if mode in ("feed","journal"):
            # Inner sections use the shared resource header and navigation, not a second homepage shell.
            body='<div class="cw-root" data-living="'+shell+'" data-cw-mode="'+mode+'">'+{"feed":feed,"journal":journal}[mode](u)+'</div>'
        html=m.layout("Legreengo Community · "+MODES[mode],body)
        if not remember:return html
        response=make_response(html)
        response.set_cookie("pet_community_layout_v3",mode,max_age=31536000,samesite="Lax",secure=request.is_secure,path="/")
        return response
    @app.get("/community-new/<mode>")
    def white_page(mode):
        if mode=="legacy":
            response=redirect("/living")
            response.set_cookie("pet_community_layout_v3","legacy",max_age=31536000,samesite="Lax",secure=request.is_secure,path="/")
            return response
        return render(mode,mode in ("editorial","world"))
    return render
