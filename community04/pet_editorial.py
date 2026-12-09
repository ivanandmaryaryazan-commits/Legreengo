"""Editorial home: shared content, working links and role-specific tools."""
from flask import abort, request, Response
from datetime import date, timedelta
from pet_editorial_media import MEDIA

ROLES = [
    ("buyer","Владелец","PET"),("doctor","Ветеринар","VET"),
    ("clinic","Клиника","CLINIC"),("breeder","Заводчик","BREED"),
    ("ambassador","Амбассадор","CREATOR"),("store","Магазин","SHOP"),
    ("organizer","Организатор","EVENT"),
]
ARTICLES = [
    ("wheel","Как выбрать колесо для хомяка","Гид · 5 мин","При выборе колеса учитывают вид и размер животного, устойчивость основания и поверхность для бега. Сравните размеры изделий в каталоге и доступное место в жилище. Для индивидуальных вопросов содержания обратитесь к специалисту."),
    ("food","Рацион грызуна: основы и частые ошибки","Статья · 7 мин","Потребности хомяков, крыс и других грызунов различаются. В дневнике удобно записывать название корма, его состав и наблюдения за питомцем. Вопросы о подходящем рационе и изменениях аппетита обсудите с ветеринарным специалистом."),
    ("house","Уютный домик своими руками: 3 простые идеи","DIY · 9 мин","Начните с плана жилища: обозначьте укрытие, свободный проход и место для оборудования. Сравните несколько компоновок в 3D-конструкторе. Для проекта подбирайте подходящие виду животного материалы и размеры, а не только внешний вид."),
]
EVENTS = [
    ("live","Онлайн-эфир","Здоровый грызун: чек-лист от ветеринара",5,"19:00","Демонстрационная образовательная встреча: подготовка вопросов к ветеринарному приёму и организация дневника наблюдений. Индивидуальные назначения не предусмотрены."),
    ("photo","Конкурс фото","Мой уютный домик",12,"12:00","Демонстрационный конкурс фотографий обустройства жилищ. Участники могут обсуждать свои проекты в клубе. Это тестовое мероприятие, без реального конкурса или призов."),
]
DISCUSSIONS = [
    "Как приучить хомяка к рукам?",
    "Делимся фото своих домиков ❤️",
    "Нормальный вес для сирийского хомяка?",
]
ROLE_LABELS = {
    "doctor":("Мой кабинет","Расписание, консультации и статьи"),
    "clinic":("Моя клиника","Пациенты, специалисты и филиалы"),
    "breeder":("Мой питомник","Животные, помёты и выпускники"),
    "ambassador":("Мой кабинет автора","Кампании, обзоры и партнёрство"),
    "store":("Мой магазин","Ассортимент, запросы и партнёры"),
    "organizer":("Мои мероприятия","Программа, заявки и спонсоры"),
}
def seed_editorial(c,ids,stamp):
    for slug,t,meta,body in ARTICLES:
        c.execute("INSERT INTO records(uid,kind,title,body,created) VALUES(?,?,?,?,?)",(ids["doctor"],"article",t,meta+" · Демо\n"+body,stamp))
    for slug,t,sub,offset,slot,body in EVENTS:
        day=(date.today()+timedelta(days=offset)).isoformat()
        c.execute("INSERT INTO records(uid,kind,title,body,created) VALUES(?,?,?,?,?)",(ids["organizer"],"event",t+" · "+sub,day+" "+slot+" · Демо\n"+body,stamp))
    for i,body in enumerate(DISCUSSIONS):
        c.execute("INSERT INTO posts(uid,body,created) VALUES(?,?,?)",(ids["buyer"],body,stamp-60*i))

def install(m,demo_path,task_counts,a):
    app=m.app
    esc=m.s
    def demo(u):return bool(u and demo_path())
    def img(name,alt="",cls=""):
        return '<img class="'+cls+'" src="/community-editorial/art/'+name+'" alt="'+esc(alt)+'" loading="lazy">'
    @app.get("/community-editorial/art/<name>")
    def editorial_art(name):
        if name not in MEDIA:abort(404)
        return Response(MEDIA[name],mimetype="image/webp",headers={"Cache-Control":"public, max-age=86400"})
    def article_body(u,article):
        slug,t,meta,body=article
        if demo(u):
            with m.db() as c:
                row=c.execute("SELECT r.body FROM records r JOIN users u ON u.id=r.uid WHERE u.role='doctor' AND r.kind='article' AND r.title=? ORDER BY r.id DESC LIMIT 1",(t,)).fetchone()
            if row:body=row["body"]
        return body
    @app.get("/community-editorial/article/<slug>")
    def editorial_article(slug):
        item=next((x for x in ARTICLES if x[0]==slug),None)
        if not item:abort(404)
        u=m.fetchuser()
        _,t,meta,_=item
        b='<div class="ed-reading"><div class="hero"><small>ЖУРНАЛ · ДЕМОНСТРАЦИОННЫЙ МАТЕРИАЛ</small><h1>'+esc(t)+'</h1><p>'+esc(meta)+'</p></div><section class="card"><p class="pre">'+esc(article_body(u,item))+'</p>'+a("/structure/club","Обсудить в клубе →","cw-text")+a("/my-home","Открыть 3D-планировщик →","cw-text")+'</section>'+a("/community-new/editorial","← К сообществу","cw-text")+'</div>'
        return m.layout(t,b)
    def event_data(u,item):
        slug,t,sub,offset,slot,body=item
        day=(date.today()+timedelta(days=offset)).isoformat()
        if demo(u):
            with m.db() as c:
                row=c.execute("SELECT r.body FROM records r JOIN users u ON u.id=r.uid WHERE u.role='organizer' AND r.kind='event' AND r.title=? ORDER BY r.id DESC LIMIT 1",(t+" · "+sub,)).fetchone()
            if row:
                head,_,rest=row["body"].partition("\n")
                try:day=date.fromisoformat(head[:10]).isoformat();slot=head[11:16]
                except ValueError:pass
                if rest:body=rest
        return day,slot,body
    @app.get("/community-editorial/event/<slug>")
    def editorial_event(slug):
        item=next((x for x in EVENTS if x[0]==slug),None)
        if not item:abort(404)
        u=m.fetchuser()
        _,t,sub,_,_,_=item
        day,slot,body=event_data(u,item)
        b='<div class="hero"><small>МЕРОПРИЯТИЯ · ДЕМО</small><h1>'+esc(sub)+'</h1><p>'+esc(t+" · "+day+" · "+slot)+'</p></div><section class="card"><p>'+esc(body)+'</p>'+a("/catalog?role=organizer","Организаторы и заявки →","cw-text")+a("/?view=events","Афиша →","cw-text")+'</section>'+a("/community-new/editorial","← К сообществу","cw-text")
        return m.layout(sub,b)
    def heading(t,ico=None):
        return '<h2>'+(m.icon(ico) if ico else "")+'<span>'+esc(t)+'</span></h2>'
    def tile(t,desc,cls,ico,inner,link_url,link_label,button=False):
        return '<section class="cw-card ed-tile '+cls+'">'+heading(t,ico)+'<p class="ed-desc">'+esc(desc)+'</p>'+inner+a(link_url,link_label,"cw-btn" if button else "cw-text")+'</section>'
    def role_switch(u):
        # Passwordless switch is a real CSRF-protected POST. Never show it as
        # an ordinary account switcher outside the test environment.
        if u and not demo(u):return ""
        active=u["role"] if demo(u) else ""
        return '<div class="ed-roles-wrap"><div class="ed-roles-caption"><b>Демо-профили</b><span>'+("Активен: "+esc(dict((k,t) for k,t,_ in ROLES).get(active,"")) if active else "Войдите без пароля")+'</span></div><div class="ed-roles" aria-label="Переключение тестовых ролей">'+''.join('<div class="ed-role'+(" ed-role-active" if role==active else "")+'">'+m.form("/demo-roles",'<input type="hidden" name="role" value="'+role+'">',label)+'</div>' for role,label,_ in ROLES)+'</div></div>'
    def hero(u):
        slide=request.args.get("slide","1")
        if slide not in ("1","2","3"):slide="1"
        slides={
            "1":("Сообщество для тех,<br>кто любит маленькие<br>лапки <em>♡</em>","Делимся опытом, знаниями и вдохновением: уход, содержание, идеи обустройства, истории питомцев и многое другое.","/structure/club" if u else "/demo-roles","В сообщество →" if u else "Присоединиться к сообществу →","/community-editorial/art/editorial-hero"),
            "2":("Маленькие питомцы.<br>Большие открытия <em>♡</em>","Советы специалистов, материалы об уходе и вдохновение для каждого дня.","/structure/journal?edition=expert","Читать советы →","/community-editorial/art/expert"),
            "3":("Уют начинается<br>с маленьких деталей <em>♡</em>","Домики, колёса, модули и 3D-планировщик для вашего питомца.","/my-home","Открыть 3D →","/community-art/habitat"),
        }
        h,p,url,label,src=slides[slide]
        caption="Люди, которые любят питомцев"
        if demo(u):
            with m.db() as c:n=c.execute("SELECT count(*) FROM users WHERE login LIKE 'demo_%'").fetchone()[0]
            caption=str(n)+" тестовых профилей"
        count='<span class="ed-community-social"><img src="/community-editorial/art/community-avatars" width="87" height="34" alt="" aria-hidden="true"><span class="ed-community-count">'+esc(caption)+'</span></span>'
        b='<section class="ed-hero ed-slide-'+slide+'"><div class="ed-hero-copy"><small>СООБЩЕСТВО LEGREENGO</small><h1>'+h+'</h1><p>'+esc(p)+'</p><div class="ed-hero-actions">'+a(url,label,"cw-btn")+count+'</div></div><img class="ed-hero-img" src="'+src+'" alt="Иллюстрация LEGREENGO"><nav class="ed-dots" aria-label="Слайды баннера">'+''.join('<a aria-label="Слайд '+s+'" href="/community-new/editorial?slide='+s+'"'+(' aria-current="true"' if s==slide else '')+'></a>' for s in ("1","2","3"))+'</nav></section>'
        return b
    def topics():
        return '<div class="ed-topics"><b>Популярные темы:</b><nav aria-label="Популярные темы">'+''.join(a(url,label,"cw-pill",ico) for label,url,ico in [("Уход и содержание","/structure/life","CARE"),("Обустройство","/my-home","SPACE"),("Питание","/community-editorial/article/food","EDU"),("Здоровье","/catalog?role=doctor","VET"),("Воспитание","/structure/club?filter=owners","PET"),("Фото и видео","/structure/club?filter=owners","CREATOR"),("Творчество и DIY","/community-editorial/article/house","LAB"),("Конкурсы","/community-editorial/event/photo","EVENT")])+'</nav></div>'
    def personal(u):
        if u and u["role"]!="buyer":
            role=u["role"]
            label,desc=ROLE_LABELS.get(role,("Мой кабинет","Ваши инструменты"))
            name=u["name"] if "name" in u.keys() else label
            meta=""
            if demo(u):
                n=task_counts(u["id"])
                meta='<div class="ed-role-metrics">'+a("/demo/tasks?filter=today",str(n["today"])+" сегодня","cw-pill")+a("/demo/tasks",str(n["open"])+" дел","cw-pill")+a("/bookings",str(n["bookings"])+" заявок","cw-pill")+'</div>'
            tools='<div class="ed-personal-tools">'+''.join(a(url,t,"ed-tool",ico) for ico,t,url in m.QUICK[role][:4])+'</div>'
            return '<section class="cw-card ed-tile ed-personal cw-role-card" data-ed-role="'+esc(role)+'">'+heading(label,m.ROLEICON[role])+'<p class="ed-desc">'+esc(desc)+'</p><a class="ed-person-row" href="/id"><span class="ed-person-icon">'+m.icon(m.ROLEICON[role])+'</span><span><b>'+esc(name)+'</b><small>'+esc(desc)+'</small></span><i>›</i></a>'+meta+tools+a("/cabinet","Открыть кабинет →","cw-outline")+'</section>'
        p=None
        if u:
            with m.db() as c:p=c.execute("SELECT id,name,animal,birth FROM pets WHERE uid=? ORDER BY id LIMIT 1",(u["id"],)).fetchone()
        petname=p["name"] if p else "Добавить питомца"
        petdesc=p["animal"] if p else "Создайте личный Pet ID"
        visual=img("avatar","Иллюстрация хомяка","ed-person-avatar") if demo(u) and p else '<span class="ed-person-icon">'+m.icon("PET")+'</span>'
        tools=[("CARE","Уход","/workspace?section=care"),("VET","Здоровье","/bookings"),("PET","Вес","/workspace?section=care"),("EDU","Заметки","/workspace?section=care")]
        if not u:tools=[(i,t,"/demo-roles") for i,t,_ in tools]
        return '<section class="cw-card ed-tile ed-personal" data-ed-role="'+("buyer" if u else "guest")+'">'+heading("Мой питомец","PET")+'<p class="ed-desc">Удобный кабинет для заботы о вашем маленьком друге</p><a class="ed-person-row" href="'+("/my-home?tab=pets" if u else "/demo-roles")+'">'+visual+'<span><b>'+esc(petname)+'</b><small>'+esc(petdesc)+'</small></span><i>›</i></a><div class="ed-personal-tools">'+''.join(a(url,t,"ed-tool",ico) for ico,t,url in tools)+'</div>'+a("/my-home?tab=pets" if u else "/demo-roles","Открыть кабинет →","cw-outline")+'</section>'
    def article_list(u):
        b='<div class="ed-list ed-articles">'
        for slug,t,meta,body in ARTICLES:
            b+='<a class="ed-list-row" href="/community-editorial/article/'+slug+'">'+img(slug,"","ed-thumb")+'<span><b>'+esc(t)+'</b><small>'+esc(meta)+'</small></span><i>›</i></a>'
        return b+'</div>'
    def event_list(u):
        b='<div class="ed-list ed-events-list">'
        months=("янв","фев","мар","апр","май","июн","июл","авг","сен","окт","ноя","дек")
        for item in EVENTS:
            slug,t,sub,_,_,_=item
            day,slot,body=event_data(u,item)
            dt=date.fromisoformat(day)
            b+='<a class="ed-list-row" href="/community-editorial/event/'+slug+'"><span class="ed-date"><b>'+str(dt.day)+'</b><small>'+months[dt.month-1]+'</small></span><span><b>'+esc(t)+'</b><small>'+esc(sub)+'</small></span><i>→</i></a>'
        return b+'</div>'
    def discussion_list(u):
        rows=[]
        if demo(u):
            with m.db() as c:
                rows=c.execute("SELECT posts.id,posts.body,(SELECT count(*) FROM sl_comments WHERE sl_comments.post=posts.id) AS comments FROM posts JOIN users ON users.id=posts.uid WHERE users.role='buyer' ORDER BY posts.id DESC LIMIT 3").fetchall()
        b='<div class="ed-list ed-discussions-list">'
        for row in rows:
            text=row["body"]
            if len(text)>90:text=text[:87]+"…"
            b+='<a class="ed-list-row" href="/structure/club?filter=owners#post-'+str(row["id"])+'">'+m.icon("CHAT")+'<span>'+esc(text)+'</span><small>'+m.icon("CHAT")+str(row["comments"])+'</small></a>'
        if not rows:
            for t in DISCUSSIONS:
                b+='<a class="ed-list-row" href="/structure/club?filter=owners">'+m.icon("CHAT")+'<span>'+esc(t)+'</span><small>Демо</small></a>'
        return b+'</div>'
    def editorial(u):
        b=hero(u)+role_switch(u)+topics()+'<div class="ed-grid">'
        b+='<section class="cw-card ed-tile ed-story">'+heading("Истории владельцев")+'<p class="ed-desc">Реальный опыт, трогательные истории и будни с питомцами.</p>'+a("/structure/club?filter=owners","Читать истории →","cw-text")+img("story","Иллюстрация: маленький хомяк","ed-story-img")+'</section>'
        b+='<section class="cw-card ed-tile ed-expert"><div>'+heading("Рекомендации специалистов","EDU")+'<p class="ed-desc">Советы ветеринаров и материалы по содержанию грызунов.</p>'+a("/structure/journal?edition=expert","Посмотреть советы →","cw-btn")+'</div>'+img("expert","Иллюстрация: специалист с хомяком","ed-expert-img")+'</section>'
        b+=tile("Журнал","Статьи, гиды, подборки и вдохновляющие идеи","ed-journal","EDU",article_list(u),"/structure/journal","Перейти в журнал →")
        b+=personal(u)
        b+=tile("Мероприятия","Встречи, онлайн-эфиры, конкурсы и активности для участников","ed-events","EVENT",event_list(u),"/?view=events","Все мероприятия →")
        b+=tile("Клубные обсуждения","Задавайте вопросы, делитесь опытом и находите единомышленников","ed-discussions","CHAT",discussion_list(u),"/structure/club","К обсуждениям →")
        b+='<section class="cw-card ed-tile ed-new"><div>'+heading("Новинки LEGREENGO","CREATOR")+'<p class="ed-desc">Свежие решения для комфортной и естественной жизни питомцев.</p>'+a("/?view=directory","Смотреть новинки →","cw-btn")+'</div><img src="/community-art/habitat" alt="Иллюстрация комплекса LEGREENGO" loading="lazy"></section>'
        b+='</div>'
        if u:
            b+='<section class="cw-card ed-work"><div class="cw-title">'+heading("Ваши инструменты","GRID")+a("/cabinet","Все инструменты →","cw-text")+'</div><div class="cw-role-grid">'+''.join(a(url,t,"cw-tool",ico) for ico,t,url in m.QUICK[u["role"]])+a("/my-home","3D-пространство","cw-tool","SPACE")+a("/structure/signal","Диалоги","cw-tool","CHAT")+(a("/demo/tasks","Мои дела","cw-tool","EVENT")+a("/demo/publications","Мои публикации","cw-tool","CLUB") if demo(u) else "")+'</div></section>'
        return b
    return editorial
