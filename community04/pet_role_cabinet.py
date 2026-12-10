"""Role-specific cabinets. Existing operations stay on their original routes.
Content studio is a sandbox-only prototype; no video hosting or medical service.
"""
from flask import request, redirect, abort
from datetime import date
import time

# title, description, main action (icon, label, route), sections (title, tools)
# tools: icon, title, route, explanatory text
ROLE = {
 "buyer": ("Мой питомец","Забота, здоровье и комфорт питомцев",("VET","Найти ветеринарную помощь","/community-help"),[
 ("Забота каждый день",[("PET","Мои питомцы","/my-home?tab=pets","Карточки и Pet ID"),("CARE","Дневник ухода","/workspace?section=care","Вес, наблюдения, заметки"),("EVENT","Мои записи","/bookings","Приёмы и консультации"),("VET","Найти ветеринара","/catalog?role=doctor","Каталог специалистов")]),
 ("Моё пространство",[("SPACE","3D-пространство","/my-home","Обустройство жилища"),("SHOP","Список покупок","/my-home?tab=shopping","Необходимые изделия"),("SPACE","Мои проекты","/my-home?tab=projects","Сохранённые планировки")])]),
 "doctor": ("Кабинет ветеринара","Приёмы, консультации и экспертные материалы",("EVENT","Открыть записи пациентов","/bookings"),[
 ("Практика",[("EVENT","Расписание","/workspace?section=schedule","График приёма"),("PET","Записи пациентов","/bookings","Входящие и подтверждённые заявки"),("VET","Услуги и цены","/workspace?section=services","Управление предложениями"),("CHAT","Сообщения","/structure/signal","Диалоги сообщества")]),
 ("Экспертный контент",[("EDU","Мои статьи","/workspace?section=article","Рабочие материалы специалиста")])]),
 "clinic": ("Моя клиника","Команда, филиалы, приёмы и репутация",("EVENT","Посмотреть заявки","/bookings"),[
 ("Управление клиникой",[("CLUB","Специалисты","/workspace?section=doctor","Команда и графики"),("EVENT","Записи пациентов","/bookings","Заявки и приёмы"),("CLINIC","Филиалы","/workspace?section=branch","Подразделения"),("BIZ","Оснащение","/workspace?section=equipment","Учёт оборудования"),("VET","Услуги и цены","/workspace?section=services","Прайс и предложения")]),
 ("Связь с сообществом",[("CHAT","Сообщения","/structure/signal","Обращения и диалоги")])]),
 "breeder": ("Мой питомник","Животные, происхождение и будущие владельцы",("PET","Открыть карточки животных","/workspace?section=animal"),[
 ("Племенной учёт",[("PET","Мои животные","/workspace?section=animal","Карточки и сведения о происхождении"),("CARE","Помёты","/workspace?section=litter","Учёт помётов"),("BREED","Выпускники / Pet ID","/workspace?section=graduate","Карточки выпускников"),("EVENT","Заявки будущих владельцев","/bookings","Знакомство и запросы")]),
 ("Публикации питомника",[("CHAT","Диалоги","/structure/signal","Связь с участниками")])]),
 "ambassador": ("Кабинет автора","Контент, партнёрства и результаты",("CREATOR","Создать публикацию","/feed"),[
 ("Партнёрства",[("CREATOR","Кампании","/workspace?section=campaign","Брифы и сотрудничество"),("LAB","Тестирование и идеи","/workspace?section=idea","Отзывы о прототипах"),("EVENT","Заявки","/bookings","Предложения сотрудничества"),("SHOP","Партнёрские продажи","/workspace?section=sale","Учёт продаж, без реальных выплат")]),
 ("Контент и аудитория",[("CHAT","Сообщения","/structure/signal","Связь с партнёрами")])]),
 "store": ("Мой магазин","Ассортимент, запросы и продвижение",("SHOP","Открыть ассортимент","/workspace?section=product"),[
 ("Продажи и каталог",[("SHOP","Товары и остатки","/workspace?section=product","Карточки SKU"),("BIZ","Оптовые запросы","/workspace?section=b2b","Коммерческие предложения"),("EVENT","Заявки","/bookings","Запросы клиентов"),("CHAT","Сообщения","/structure/signal","Диалоги с партнёрами")]),
 ("Продвижение",[])]),
 "organizer": ("Мои мероприятия","Программа, заявки, партнёры и новости",("EVENT","Управлять мероприятиями","/workspace?section=event"),[
 ("Организация",[("EVENT","Мои мероприятия","/workspace?section=event","Программа и афиша"),("CARE","Заявки участников","/bookings","Регистрация и запросы"),("BIZ","Спонсоры","/workspace?section=sponsor","Партнёрские предложения"),("VET","Услуги и цены","/workspace?section=services","Условия участия"),("CHAT","Сообщения","/structure/signal","Связь с участниками")]),
 ("Новости и медиа",[])])
}
KINDS={"article":"Статья","video":"Видео / сценарий","photo":"Фото / идея","post":"Пост"}
SEEDS={
 "buyer":("post","История моего питомца","Демо: рассказать, как Персик освоил новое жилище."),
 "doctor":("article","Подготовка к ветеринарному приёму","Демо-черновик образовательной статьи: собрать историю содержания и наблюдения."),
 "clinic":("photo","Знакомство с клиникой","Демо: подготовить фотосерию о команде и помещениях."),
 "breeder":("article","История питомника","Демо: описать происхождение животных и подход к ответственному содержанию."),
 "ambassador":("video","Обзор деревянного домика","Демо: сценарий ролика, крупные планы изделия, размеры и условия партнёрства."),
 "store":("photo","Подборка новых изделий","Демо: план фотографий для карточек товаров."),
 "organizer":("post","Анонс клубной встречи","Демо: подготовить программу и описание мероприятия.")
}
def seed_studio(c,ids,stamp):
    c.execute("CREATE TABLE IF NOT EXISTS lg_drafts(id INTEGER PRIMARY KEY,uid INTEGER NOT NULL,kind TEXT NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL,due TEXT NOT NULL,created INTEGER NOT NULL)")
    for role,uid in ids.items():
        kind,title,body=SEEDS[role]
        c.execute("INSERT INTO lg_drafts(uid,kind,title,body,due,created) VALUES(?,?,?,?,?,?)",(uid,kind,title,body,date.today().isoformat(),stamp))

def install(m,demo_path,demo_user,task_counts):
    app=m.app
    esc=m.s
    def tile(ico,label,url,desc):
        return '<a class="rc-tool" href="'+esc(url)+'"><span class="rc-icon">'+m.icon(ico)+'</span><span><b>'+esc(label)+'</b><small>'+esc(desc)+'</small></span><i aria-hidden="true">›</i></a>'
    def render(u):
        role=u["role"]
        title,desc,action,groups=ROLE[role]
        demo=bool(demo_path())
        ico,label,url=action
        if role=="ambassador" and demo:url="/demo/publications"
        b='<div class="rc-root" data-rc-role="'+esc(role)+'"><section class="rc-hero"><div><small>LEGREENGO · ЛИЧНЫЙ КАБИНЕТ</small><h1>'+esc(title)+'</h1><p>'+esc(desc)+'</p><p class="rc-name">'+esc(u["name"])+'</p><a class="rc-primary" href="'+esc(url)+'">'+m.icon(ico)+esc(label)+' →</a></div><img src="/community-editorial/art/'+("expert" if role=="doctor" else "story" if role in ("buyer","breeder") else "editorial-hero")+'" alt="" aria-hidden="true"></section>'
        if demo:
            n=task_counts(u["id"])
            b+='<p class="rc-demo">Демонстрационный кабинет · все сведения и услуги условны.</p><div class="rc-metrics">'+''.join('<a href="'+url+'"><strong>'+str(n[k])+'</strong><span>'+label+'</span></a>' for k,label,url in [("today","На сегодня","/demo/tasks?filter=today"),("open","Открытые дела","/demo/tasks"),("bookings","Записи и заявки","/bookings"),("posts","Публикации","/demo/publications")])+'</div>'
        if role=="buyer":
            b+='<section class="rc-help"><div>'+m.icon("VET")+'<div><h2>Нужна помощь питомцу?</h2><p>Если состояние срочное, обращайтесь непосредственно в ветеринарную клинику. Демо не оказывает медицинскую помощь.</p></div></div><a href="/community-help">Как найти помощь →</a></section>'
        b+='<section class="va-entry va-compact"><div class="va-entry-head"><span class="va-entry-mark">'+m.icon("VET")+'</span><div><small>LEGREENGO · VET AI</small><h2>'+("Помощь вашему питомцу" if role=="buyer" else "Научная библиотека и ветеринарная помощь")+'</h2></div></div><p>Научные сведения по грызунам и предварительный маршрут помощи.</p><div class="va-links"><a href="/vet-ai">Открыть Vet AI →</a><a href="/vet-ai/library">Научная библиотека</a></div></section>'
        for title,items in groups:
            if not items:continue
            b+='<section class="rc-section"><h2>'+esc(title)+'</h2><div class="rc-grid">'+''.join(tile(*t) for t in items)+'</div></section>'
        b+='<section class="rc-section"><h2>'+("Истории и публикации" if role=="buyer" else "Студия контента")+'</h2><p>Рассказывайте о питомцах, опыте, работе и проектах.</p><div class="rc-grid">'
        b+=tile("CLUB","Создать пост","/demo/publications" if demo else "/feed","Публикация в сообществе")
        if demo:
            b+=tile("EDU","Черновик статьи","/demo/studio?kind=article","Текст и план материала")+tile("CREATOR","Видео / сценарий","/demo/studio?kind=video","Подготовка видео, без загрузки файла")+tile("CREATOR","Фото / идея","/demo/studio?kind=photo","План фотоматериала")+tile("EVENT","Контент-план","/demo/studio","Черновики и даты")
        b+='</div></section><section class="rc-section"><h2>Мои инструменты</h2><div class="rc-grid">'+tile("USER","Данные профиля","/demo/profile?edit=1" if demo else "/id?edit=1","Редактировать профиль")+tile("GRID","Все инструменты","/cabinet?classic=1","Существующий рабочий кабинет")
        if demo:b+=tile("EVENT","Мои дела","/demo/tasks","Задачи и сроки")
        b+=tile("GRID","Настройки оформления","/community-hub/settings","Сообщество / Мой мир")+'</div></section></div>'
        return m.layout("Личный кабинет",b)
    @app.get("/community-help")
    def help_page():
        demo=bool(demo_path())
        body='<div class="rc-root"><section class="rc-help"><div>'+m.icon("VET")+'<div><h1>Ветеринарная помощь</h1><p>При резком ухудшении состояния, затруднённом дыхании, сильном кровотечении или потере сознания не ждите ответа в чате: свяжитесь с ближайшей ветеринарной клиникой, принимающей грызунов.</p></div></div></section><section class="rc-section"><h2>Найти специалиста</h2><p>'+("Каталог содержит вымышленные профили. Для реальной помощи используйте местную ветеринарную службу." if demo else "Уточняйте у клиники специализацию, часы работы и возможность срочного приёма. Доступность не подтверждается в реальном времени.")+'</p><div class="rc-grid">'+tile("VET","Каталог ветеринаров","/catalog?role=doctor","Найти специалиста")+tile("CLINIC","Каталог клиник","/catalog?role=clinic","Проверить контакты и услуги")+tile("EVENT","Мои записи","/bookings","Плановые консультации")+'</div></section></div>'
        return m.layout("Ветеринарная помощь",body)
    @app.route("/demo/studio",methods=["GET","POST"])
    def studio():
        u=demo_user()
        uid=u["id"]
        kind=request.args.get("kind","")
        if kind not in KINDS:kind=""
        if request.method=="POST":
            k=request.form.get("kind","")
            title=request.form.get("title","").strip()
            body=request.form.get("body","").strip()
            due=request.form.get("due","")
            if k not in KINDS or not title or len(title)>120 or not body or len(body)>3000:abort(400)
            try:due=date.fromisoformat(due).isoformat()
            except ValueError:abort(400)
            with m.db() as c:
                if c.execute("SELECT count(*) FROM lg_drafts WHERE uid=?",(uid,)).fetchone()[0]>=100:abort(409)
                c.execute("INSERT INTO lg_drafts(uid,kind,title,body,due,created) VALUES(?,?,?,?,?,?)",(uid,k,title,body,due,int(time.time())))
            return redirect("/demo/studio")
        with m.db() as c:
            rows=c.execute("SELECT * FROM lg_drafts WHERE uid=? ORDER BY due,id DESC",(uid,)).fetchall()
        b='<div class="rc-root"><section class="rc-section"><h1>Студия контента</h1><p>Демо · черновики видны только текущему профилю. Фото и видео здесь планируются, не загружаются. Статьи не публикуются автоматически.</p></section>'
        b+=m.panel("Новый черновик",m.form("/demo/studio",m.select("Тип материала","kind",KINDS.items(),kind or "post")+m.field("Заголовок","title","","text",'required maxlength="120"')+m.area("Текст / сценарий","body","")+m.field("Дата по плану","due",date.today().isoformat(),"date","required"),"Сохранить черновик"))
        b+='<section class="rc-section"><h2>Контент-план · '+str(len(rows))+'</h2><div class="rc-grid">'
        for r in rows:
            b+='<article class="rc-draft"><small>'+esc(KINDS.get(r["kind"],"Материал"))+' · '+esc(r["due"])+'</small><h3>'+esc(r["title"])+'</h3><p>'+esc(r["body"])+'</p>'+m.form("/demo/studio/"+str(r["id"])+"/delete",m.check("Подтверждаю удаление","confirm"),"Удалить черновик")+'</article>'
        b+='</div></section><a class="rc-primary" href="/demo/publications">Открыть публикации →</a></div>'
        return m.layout("Студия контента",b)
    @app.post("/demo/studio/<int:did>/delete")
    def delete_draft(did):
        u=demo_user()
        if request.form.get("confirm")!="1":abort(400)
        with m.db() as c:
            if c.execute("DELETE FROM lg_drafts WHERE id=? AND uid=?",(did,u["id"])).rowcount!=1:abort(404)
        return redirect("/demo/studio")
    # Keep the existing cabinet reachable, including its legacy forms and POST handlers.
    rule=next((r for r in app.url_map.iter_rules() if r.rule=="/cabinet" and "GET" in r.methods),None)
    if rule:
        original=app.view_functions[rule.endpoint]
        def cabinet(*args,**kwargs):
            u=m.fetchuser()
            if request.method=="GET" and u and u["role"] in ROLE and request.args.get("classic")!="1":
                return render(u)
            return original(*args,**kwargs)
        app.view_functions[rule.endpoint]=cabinet
    return render
