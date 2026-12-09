"""White/Turquoise community: three actual compositions over existing services."""
from flask import request, redirect, abort, make_response
import time

MODES={"feed":"Лента","world":"Мой мир","journal":"Мозаика"}
FILTERS={"all":"Все","owners":"Владельцы","experts":"Специалисты","events":"События","saved":"Сохранённое"}

def install(m,demo_path,task_counts,enter):
    app=m.app
    esc=m.s
    def a(url,label,cls="",ico=None):
        return '<a class="'+cls+'" href="'+esc(url)+'">'+(m.icon(ico) if ico else '')+'<span>'+esc(label)+'</span></a>'
    def title(t,url="",label="Все →",ico=None):
        return '<div class="cw-title"><h2>'+(m.icon(ico) if ico else '')+esc(t)+'</h2>'+(a(url,label,"cw-text") if url else '')+'</div>'
    def demo(u):return bool(u and demo_path())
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
            return '<section class="cw-card cw-compose">'+m.form("/structure/publish",'<input type="hidden" name="return_layout" value="'+mode+'">'+m.area("Поделиться историей, вопросом или советом","body"),"Опубликовать")+'</section>'
        return '<section class="cw-card cw-compose"><span class="cw-avatar">'+m.icon("USER")+'</span><span>Поделиться историей, вопросом или советом…</span>'+a("/feed" if u else "/demo-roles","Создать запись","cw-btn")+'</section>'
    def pet(u):
        pets=[]
        if u:
            with m.db() as c:pets=c.execute("SELECT id,name,animal,birth FROM pets WHERE uid=? ORDER BY id",(u["id"],)).fetchall()
        p=pets[0] if pets else None
        return '<section class="cw-card cw-pet">'+title("Pet ID","/my-home?tab=pets","Открыть →","PET")+'<p>Паспорт вашего питомца в сообществе</p><div class="cw-pet-inner"><span class="cw-pet-avatar">'+m.icon("PET")+'</span><div><h3>'+esc(p["name"] if p else "Мой питомец")+'</h3><p>'+esc(p["animal"] if p else "Добавьте своего маленького друга")+'</p></div></div><div class="cw-pet-actions">'+a("/workspace?section=care","Дневник","cw-pill","CARE")+a("/bookings","Записи","cw-pill","EVENT")+'</div>'+a("/my-home?tab=pets","Открыть кабинет →","cw-outline")+'</section>'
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
    def world(u):
        b='<div class="cw-grid"><div class="cw-span8">'+hero(u,"world")+'</div><div class="cw-span4">'+pet(u)+'</div><section class="cw-card cw-span6">'+title("Лента клуба","/community-new/feed","Перейти в ленту →","CLUB")+'<p>Свежие записи участников сообщества</p><div class="cw-post-grid">'+posts(u,"world",2,compact=True)+'</div></section>'+card("Подобрать домик / 3D-пространство","Соберите пространство для питомца в интерактивном конструкторе.","/my-home","SPACE","cw-span6 cw-habitat",True,"Открыть 3D →")
        b+=card("Записи к ветеринару","Консультации и записи на приём.","/bookings","VET","cw-span3")+card("События недели","Встречи, эфиры и активности.","/?view=events","EVENT","cw-span3")+card("Полезные статьи","Журнал и материалы об уходе.","/structure/journal","EDU","cw-span3")+card("Товары для питомца","Домики, колёса и модули.","/?view=directory","SHOP","cw-span3",True)
        if demo(u) and u["role"]!="buyer":
            counts=task_counts(u["id"])
            b+='<section class="cw-card cw-span12">'+title("Рабочий кабинет","/cabinet","Открыть →","USER")+'<div class="cw-metrics">'+''.join(a("/demo/tasks" if k!="posts" else "/demo/publications",label+": "+str(counts[k]),"cw-pill") for label,k in [("Сегодня","today"),("Открытые дела","open"),("Публикации","posts")])+'</div></section>'
        return b+'</div>'
    def journal(u):
        b=hero(u,"journal")+topics("journal")+'<div class="cw-mosaic"><div class="cw-mosaic-col">'+card("Истории владельцев","Реальный опыт и будни с питомцами.","/structure/club?filter=owners","CLUB","cw-tall",True,"Читать истории →")+card("Мероприятия","Встречи, эфиры и активности.","/?view=events","EVENT")+'</div><div class="cw-mosaic-col">'+card("Рекомендации специалистов","Советы ветеринаров и материалы по уходу.","/structure/journal?edition=expert","VET","cw-expert",False,"Посмотреть советы →")+'<section class="cw-card">'+title("Клубные обсуждения","/community-new/feed","Все →","CHAT")+posts(u,"journal",3,compact=True)+'</section></div><div class="cw-mosaic-col"><section class="cw-card">'+title("Журнал","/structure/journal","Читать →","EDU")+'<p>Статьи, гиды и вдохновляющие идеи</p><div class="cw-linklist">'+a("/?view=academy","Академия и уход","cw-listlink","EDU")+a("/my-home","Обустройство жилища","cw-listlink","SPACE")+a("/structure/journal?edition=expert","Материалы экспертов","cw-listlink","VET")+'</div></section>'+card("Новинки LEGREENGO","Идеи для комфортной жизни питомца.","/?view=directory","SHOP","cw-market",True,"В каталог →")+'</div><div class="cw-mosaic-col">'+pet(u)+card("Найти единомышленников","Общайтесь и делитесь опытом.","/structure/signal","CHAT")+'</div></div>'
        return b
    def render(mode,remember=False):
        if mode not in MODES:abort(404)
        u=m.fetchuser()
        shell="care" if u and u["role"]=="buyer" else "pro" if u else "discover"
        switch='<nav class="cw-switch" aria-label="Структура главной">'+''.join('<a href="/community-new/'+k+'"'+(' aria-current="page"' if k==mode else '')+'>'+esc(v)+'</a>' for k,v in MODES.items())+'<a href="/community-new/legacy">Living</a><a href="/air">Air</a></nav>'
        nav='<nav class="cw-nav">'+''.join(a(url,t,"cw-navitem",ico) for t,url,ico in [("Сообщество","/community-new/feed","CLUB"),("Питомцы","/my-home?tab=pets","PET"),("Врачи","/catalog?role=doctor","VET"),("События","/?view=events","EVENT"),("Журнал","/structure/journal","EDU"),("Диалоги","/structure/signal","CHAT")])+'</nav>'
        search='<form class="cw-search" action="/structure/atlas" method="get"><input name="q" placeholder="Поиск по сообществу…" aria-label="Поиск по разделам"><button type="submit" aria-label="Найти">↗</button></form>'
        body='<div class="cw-root" data-living="'+shell+'" data-cw-mode="'+mode+'"><div class="cw-top"><a class="cw-brand" href="/community-new/feed">Legreengo<span> community</span></a>'+search+a("/id","Профиль","cw-profile","USER")+'</div>'+switch+nav+{"feed":feed,"world":world,"journal":journal}[mode](u)+'<footer class="cw-foot"><span>LEGREENGO COMMUNITY / WHITE</span>'+a("/demo-roles","Сменить роль →")+a("/appearance","Архив тем →")+'</footer></div>'
        html=m.layout("Legreengo Community · "+MODES[mode],body)
        if not remember:return html
        response=make_response(html)
        response.set_cookie("pet_community_layout",mode,max_age=31536000,samesite="Lax",secure=request.is_secure,path="/")
        return response
    @app.get("/community-new/<mode>")
    def white_page(mode):
        if mode=="legacy":
            response=redirect("/living")
            response.set_cookie("pet_community_layout","legacy",max_age=31536000,samesite="Lax",secure=request.is_secure,path="/")
            return response
        return render(mode,True)
    return render
