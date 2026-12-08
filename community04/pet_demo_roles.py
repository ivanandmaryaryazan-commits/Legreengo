"""Pet Community 0.8.1: isolated, passwordless demo role switcher."""
import os, re, time, sqlite3, secrets, tempfile, shutil, threading, json, hmac
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
from flask import request, session, redirect, abort, has_request_context
from werkzeug.security import generate_password_hash

DEMO_PASSWORD = "PetDemo2026!"
NAMES = {
    "buyer": ("Демо · Анна и питомцы", "Владелец питомца"),
    "doctor": ("Демо · Врач Мария", "Ветеринар / ратолог"),
    "clinic": ("Демо · Лесная клиника", "Ветеринарная клиника"),
    "breeder": ("Демо · Маленькие друзья", "Питомник / заводчик"),
    "ambassador": ("Демо · Мир маленьких лап", "Амбассадор"),
    "store": ("Демо · Зоомаркет", "Магазин / производитель"),
    "organizer": ("Демо · День питомцев", "Организатор выставок")
}
SEED_RECORDS = {
    "buyer": [("care", "Взвешивание питомца", "Суббота · проверить вес и записать результат.")],
    "doctor": [("schedule", "Приём в субботу", "10:00–15:00 · демонстрационное расписание."), ("article", "Чек-лист подготовки к приёму", "Демонстрационная статья: сведения о рационе, условиях содержания и изменениях поведения.")],
    "clinic": [("branch", "Основной филиал", "Рязань · тестовый адрес без реального местоположения."), ("doctor", "Специалист по мелким млекопитающим", "Демонстрационный сотрудник."), ("equipment", "Диагностический кабинет", "Инвентарная запись для проверки интерфейса.")],
    "breeder": [("animal", "Племенная карточка · Луна", "Вымышленная декоративная крыса."), ("litter", "Помёт А", "4 тестовые карточки; дата рождения условная."), ("graduate", "Выпускник · Персик", "Демонстрационная карточка Pet ID; без фактической передачи.")],
    "ambassador": [("campaign", "Знакомство с LEGREENGO", "Демо-кампания · создание обзора."), ("sale", "Тестовая продажа № 001", "Сумма 1 490 ₽ · без реального начисления."), ("idea", "Тестирование домика", "Заявка на тестирование · ожидает проверки.")],
    "store": [("product", "Домик арочный M", "Артикул DEMO-HOUSE-M · условный остаток 12 шт."), ("b2b", "Запрос ассортимента", "Тестовое КП · 20 изделий, без обязательств.")],
    "organizer": [("event", "День маленьких питомцев", "Вымышленная выставка · пример программы."), ("sponsor", "Партнёр выставки", "Демонстрационный запрос на спонсорство.")]
}
def install(m):
    if getattr(m, "_pet_demo_installed", False):
        return
    m._pet_demo_installed = True
    app = m.app
    # The base module runs its Flask test client during import. Gunicorn has not
    # started serving requests yet, so reopen configuration only during startup.
    app._got_first_request = False
    real_db = m.db
    root = Path(tempfile.mkdtemp(prefix="pet-demo-"))
    lock = threading.RLock()
    key_pattern = re.compile(r"[a-f0-9]{32}\Z")
    original_layout = m.layout
    original_navigation = m.navigation
    original_login = app.view_functions["login"]
    original_demo = app.view_functions["demo"]
    original_register = app.view_functions["register"]
    original_otp = app.view_functions["otp"]
    original_logout = app.view_functions["logout"]
    original_identity = app.view_functions["identity"]
    original_home = app.view_functions["home"]
    original_required = m.required
    reserved = {"demo_" + r for r in NAMES}
    demo_hash = generate_password_hash(DEMO_PASSWORD)
    def is_staff_path():
        return request.path == m.STAFF or request.path.startswith(m.STAFF + "/")
    def demo_path():
        if not has_request_context() or is_staff_path():
            return None
        key = session.get("demo_key")
        if not isinstance(key, str) or not key_pattern.fullmatch(key):
            return None
        p = root / (key + ".sqlite3")
        return p if p.is_file() else None
    @contextmanager
    def demo_aware_db():
        p = demo_path()
        if p is None:
            with real_db() as c:
                yield c
            return
        c = sqlite3.connect(str(p), timeout=15)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        try:
            yield c
            c.commit()
        except:
            c.rollback()
            raise
        finally:
            c.close()
    m.db = demo_aware_db
    def seed():
        # Copy schema only. No ordinary accounts, staff sessions, documents or user data.
        key = secrets.token_hex(16)
        p = root / (key + ".sqlite3")
        with lock:
            # Drop expired inactive sandboxes; never touch the main database.
            cutoff = time.time() - 86400
            for old in root.glob("*.sqlite3"):
                if old.stat().st_mtime < cutoff:
                    try:
                        old.unlink()
                        for ext in ("-wal", "-shm"):
                            Path(str(old) + ext).unlink(missing_ok=True)
                    except OSError:
                        pass
            if len(list(root.glob("*.sqlite3"))) >= 100:
                abort(429)
            with real_db() as c:
                schema = [x[0] for x in c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL AND name NOT LIKE 'sqlite_%'")]
                indices = [x[0] for x in c.execute("SELECT sql FROM sqlite_master WHERE type='index' AND sql IS NOT NULL")]
                # Only approved configuration (not project/user records) is copied.
                config = c.execute("SELECT data FROM habitat_config WHERE id=1").fetchone()
            c = sqlite3.connect(str(p))
            try:
                c.execute("PRAGMA foreign_keys=ON")
                for sql in schema + indices:
                    c.execute(sql)
                if config:
                    c.execute("INSERT INTO habitat_config VALUES(1,?)", (config[0],))
                ids = {}
                stamp = int(time.time())
                for role, (name, title) in NAMES.items():
                    uid = c.execute("INSERT INTO users(login,password,role,created) VALUES(?,?,?,?)", ("demo_"+role,demo_hash,role,stamp)).lastrowid
                    ids[role] = uid
                    legal = {"clinic":"company","doctor":"ip","store":"company","breeder":"private","ambassador":"private","organizer":"ip"}.get(role,"")
                    c.execute("INSERT INTO profiles(uid,name,form,city,description,identifier,status,changed) VALUES(?,?,?,?,?,?,?,?)", (uid,name,legal,"Рязань","Вымышленный тестовый профиль. "+title,"","active",stamp))
                    for kind, title1, description in SEED_RECORDS.get(role,[]):
                        if kind in dict(m.WORK[role]):
                            c.execute("INSERT INTO records(uid,kind,title,body,created) VALUES(?,?,?,?,?)",(uid,kind,title1,description,stamp))
                sv = []
                for role, title, price, fmt in [
                    ("doctor","Первичная консультация (демо)",1500,"Онлайн"),
                    ("doctor","Повторный приём (демо)",900,"В клинике"),
                    ("clinic","Профилактический осмотр (демо)",1800,"В клинике"),
                    ("breeder","Знакомство с питомником (демо)",0,"Другое"),
                    ("ambassador","Обзор изделия (демо)",0,"Другое"),
                    ("store","Подбор ассортимента (демо)",0,"Другое"),
                    ("organizer","Участие в выставке (демо)",0,"Другое")]:
                    sid=c.execute("INSERT INTO services(uid,title,price,format) VALUES(?,?,?,?)",(ids[role],title,price,fmt)).lastrowid
                    sv.append((role,sid))
                for i,(role,sid) in enumerate(sv):
                    if i==1:
                        continue
                    c.execute("INSERT INTO bookings(buyer,provider,service,date,slot,status,created) VALUES(?,?,?,?,?,?,?)",(ids["buyer"],ids[role],sid,(date.today()+timedelta(days=i+1)).isoformat(),"11:00","new" if i%2==0 else "accepted",stamp))
                petid=c.execute("INSERT INTO pets(uid,name,animal,birth) VALUES(?,?,?,?)",(ids["buyer"],"Персик","Сирийский хомяк",(date.today()-timedelta(days=180)).isoformat())).lastrowid
                c.execute("INSERT INTO pets(uid,name,animal,birth) VALUES(?,?,?,?)",(ids["buyer"],"Луна","Крыса",(date.today()-timedelta(days=120)).isoformat()))
                cfg=json.loads(config[0]) if config else m.default_config()
                models={x["id"]:x for x in cfg["catalog"] if x.get("active")}
                items=[]
                for sku,xpos,zpos in [("house-M",-180,0),("wheel-350",200,0)]:
                    a=models.get(sku)
                    if a:
                        items.append(dict(kind=a["kind"],sku=sku,owned=False,measured=False,x=xpos,z=zpos,level=0,r=0,**{k:a[k] for k in ("w","d","h","diam","entry")}))
                project=dict(type="glass",pet="Сирийский хомяк",known=True,w=1000,d=500,h=500,levels=1,inventory={k:"unknown" for k in m.TYPES},items=items,title="Демо · Дом Персика",pet_id=petid)
                c.execute("INSERT INTO habitat_projects(uid,data,changed) VALUES(?,?,?)",(ids["buyer"],json.dumps(project,ensure_ascii=False),stamp))
                for role,body in [("buyer","Показываем, как можно обустроить дом Персика. Это тестовая публикация."),("doctor","Собираем вопросы для демонстрационной статьи об уходе."),("organizer","Готовим пример выставки для владельцев маленьких питомцев.")]:
                    c.execute("INSERT INTO posts(uid,body,created) VALUES(?,?,?)",(ids[role],body,stamp))
                c.commit()
            except Exception:
                c.close()
                p.unlink(missing_ok=True)
                raise
            finally:
                c.close()
        return key
    @app.before_request
    def expired_demo():
        if not is_staff_path() and session.get("demo_key") and not demo_path() and request.path not in ("/health","/editorial-photo"):
            session.clear()
            return redirect("/demo-roles")
    # Run expiry handling before the existing CSRF guard to prevent an expired
    # sandbox uid from ever resolving against the ordinary account database.
    handlers = app.before_request_funcs[None]
    handlers.remove(expired_demo)
    handlers.insert(0, expired_demo)
    def enter(role):
        if role not in NAMES:
            abort(400)
        p = demo_path()
        if p:
            key = session["demo_key"]
        else:
            # Existing real account is not deleted or modified. Only current session changes.
            m.throttle("demo-sandbox:"+str(request.remote_addr or "local"),12)
            key = seed()
        session.clear()
        session["demo_key"] = key
        with m.db() as c:
            uid = c.execute("SELECT id FROM users WHERE login=? AND role=?",("demo_"+role,role)).fetchone()
            if uid is None:
                abort(403)
            session["uid"] = uid[0]
        return redirect("/")
    # All public passwordless actions use existing server-side CSRF validation.
    @app.route("/demo-roles",methods=["GET","POST"])
    def demo_roles():
        if request.method=="POST":
            return enter(request.form.get("role",""))
        u=m.fetchuser()
        current=u["role"] if demo_path() and u else ""
        b='<div class="hero"><small>DEMO · 0.8.1</small><h1>Выберите роль</h1><p>Все данные вымышлены. Переключайтесь между кабинетами без пароля и проверяйте работу сервисов.</p></div>'
        b+='<div class="demo-role-grid">'
        for role,(name,title) in NAMES.items():
            b+='<section class="demo-role-card'+(' selected' if role==current else '')+'"><div class="demo-role-head"><span class="service-icon" style="background:'+m.COLORS.get(m.ROLEICON[role],"#e1e9dc")+'">'+m.icon(m.ROLEICON[role])+'</span><div><h2>'+m.s(title)+'</h2><small>'+m.s(name)+'</small></div></div><div class="demo-login">Логин: <code>demo_'+role+'</code><br>Пароль: <code>'+DEMO_PASSWORD+'</code></div>'+m.form("/demo-roles",'<input type="hidden" name="role" value="'+role+'">',"Выбран" if role==current else "Войти без пароля")+'</section>'
        b+='</div>'+m.note("Ваши изменения сохраняются при переключении ролей в этом браузере. При выходе или перезапуске бесплатного сервера тестовые данные могут быть сброшены.")
        if demo_path():
            b+=m.form("/demo-reset",m.check("Подтверждаю сброс только моей демонстрационной базы","confirm"),"Сбросить демо-данные")+m.form("/logout","","Выйти из демо")
        else:
            b+=m.link("Обычный вход","/id")
        return m.layout("Демо-профили",b)
    @app.post("/demo-reset")
    def demo_reset():
        p=demo_path()
        if not p or request.form.get("confirm")!="1":
            abort(403)
        # Discard old sandbox by clearing its session. Cleanup is deferred by expiry.
        session.clear()
        return redirect("/demo-roles")
    def login():
        if request.method=="POST":
            login=request.form.get("login","").strip().lower()
            if login in reserved:
                role=login[5:]
                m.throttle("demo-password:"+str(request.remote_addr or "local"),20)
                if request.form.get("role")!=role or not hmac.compare_digest(request.form.get("password","").encode("utf-8"),DEMO_PASSWORD.encode("utf-8")):
                    return m.layout("Демо-вход",m.note("Неверная роль или пароль демонстрационного профиля.")+m.link("Все демо-профили","/demo-roles")),401
                return enter(role)
            if demo_path():
                # No ordinary credentials are accepted against a sandbox database.
                return m.layout("Вход",m.note("Сначала выйдите из демонстрационного режима.")+m.form("/logout","","Выйти из демо")),403
        return original_login()
    def register():
        if request.method=="POST" and request.form.get("login","").strip().lower() in reserved:
            return m.layout("Регистрация",m.note("Это имя зарезервировано для демонстрации.")+m.link("Выбрать демо-профиль","/demo-roles")),409
        if demo_path():
            return redirect("/demo-roles")
        return original_register()
    def otp():
        if demo_path():
            return redirect("/demo-roles")
        return original_otp()
    def old_demo():
        # Legacy demo buttons now offer the default owner role in an isolated sandbox.
        return enter("buyer")
    app.view_functions["login"]=login
    app.view_functions["register"]=register
    app.view_functions["otp"]=otp
    app.view_functions["demo"]=old_demo
    # Ordinary staff cookie and staff database remain separate. Demo cannot grant staff access.
    # Avoid adding links to unimplemented routes: use real server workspace routes or labeled legacy screens.
    m.QUICK.update({
        "buyer":[("PET","Мои питомцы","/my-home?tab=pets"),("SPACE","Моё пространство","/my-home"),("EVENT","Мои записи","/bookings"),("VET","Найти врача","/catalog?role=doctor"),("SHOP","Список покупок","/my-home?tab=shopping")],
        "doctor":[("EVENT","Расписание","/workspace?section=schedule"),("PET","Записи пациентов","/bookings"),("VET","Услуги и цены","/workspace?section=services"),("EDU","Мои статьи","/workspace?section=article"),("VET","Инструменты врача (демо)","/?view=vetpro")],
        "clinic":[("CLUB","Специалисты","/workspace?section=doctor"),("EVENT","Записи пациентов","/bookings"),("CLINIC","Филиалы","/workspace?section=branch"),("BIZ","Оснащение","/workspace?section=equipment"),("VET","Услуги и цены","/workspace?section=services")],
        "breeder":[("PET","Мои животные","/workspace?section=animal"),("CARE","Помёты","/workspace?section=litter"),("BREED","Выпускники / Pet ID","/workspace?section=graduate"),("EVENT","Заявки","/bookings"),("BREED","Инструменты питомника (демо)","/?view=breeder")],
        "ambassador":[("CREATOR","Кампании","/workspace?section=campaign"),("SHOP","Продажи","/workspace?section=sale"),("LAB","Тестирование и идеи","/workspace?section=idea"),("BIZ","Предложения и промокоды (демо)","/?view=creator"),("EVENT","Заявки","/bookings")],
        "store":[("SHOP","Ассортимент","/workspace?section=product"),("BIZ","Запросы КП","/workspace?section=b2b"),("CLUB","Партнёры (демо)","/?view=business"),("CREATOR","Продвижение (демо)","/?view=creator"),("EVENT","Заявки","/bookings")],
        "organizer":[("EVENT","Мои мероприятия","/workspace?section=event"),("CLUB","Участники (демо)","/?view=events"),("BIZ","Спонсоры","/workspace?section=sponsor"),("CARE","Заявки","/bookings"),("VET","Услуги и цены","/workspace?section=services")]
    })
    styles="""<style>.demotop{display:inline-flex;align-items:center;gap:5px;font-size:12px;font-weight:650;padding:7px 10px;border:1px solid #d5e0d1;background:#e8eee1;border-radius:10px;white-space:nowrap}.demo-role-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px}.demo-role-card{background:white;border:1px solid #dce5d8;border-radius:16px;padding:14px;min-width:0}.demo-role-card.selected{border:2px solid #007c83;background:#edf5ee}.demo-role-head{display:flex;align-items:center;gap:9px}.demo-role-head h2{font-size:16px;margin:0 0 3px}.demo-login{font-size:12px;margin:12px 0;color:#526459;overflow-wrap:anywhere}.demo-role-card button{width:100%;margin:0}.demo-strip{background:#e8eee1;padding:8px 12px;font-size:12px;display:flex;align-items:center;justify-content:space-between;gap:10px;border-radius:12px;margin-bottom:12px}.demo-strip a{font-weight:750;color:#007c83}.quickgrid{grid-template-columns:repeat(auto-fit,minmax(135px,1fr))}@media(max-width:760px){.demo-role-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}.demo-role-card{padding:10px}.demo-role-head{align-items:flex-start;flex-direction:column;gap:5px}.demo-role-head h2{font-size:13px}.demo-login{font-size:10px}.demo-role-card button{font-size:11px;padding:9px 5px}.demotop{font-size:11px;padding:6px}.demo-strip{font-size:11px}.quickgrid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:330px){.demo-role-grid{grid-template-columns:1fr}}</style>"""
    def layout(title,body,office=False,legacy=False):
        if office:
            return original_layout(title,body,office,legacy)
        u=m.fetchuser()
        current=bool(demo_path() and u)
        if current:
            body='<div class="demo-strip"><span>Демо · '+m.s(NAMES.get(u["role"],("",""))[1])+'</span><a href="/demo-roles">Сменить роль →</a></div>'+body
        html=original_layout(title,body,office,legacy)
        html=html.replace("</head>",styles+"</head>",1).replace("COMMUNITY · 0.8</small>","COMMUNITY · 0.8.1</small>",1)
        html=html.replace('<a class="idtop" href="/id"', '<a class="demotop" href="/demo-roles">'+("Сменить роль" if current else "Демо")+'</a><a class="idtop" href="/id"',1)
        return html
    m.layout=layout
    def navigation(u,office):
        html=original_navigation(u,office)
        if not office:
            # Separate link in all roles without duplicate paths.
            html=html.replace("</aside>",m.navitem("USER","Демо · Сменить роль" if demo_path() else "Демо-профили","/demo-roles")+"</aside>",1)
        return html
    m.navigation=navigation
    def identity():
        html=original_identity()
        if isinstance(html,str):
            html=html.replace('<div class="idcenter">','<div class="idcenter"><div class="demo-strip"><span>Посмотрите все типы кабинетов</span><a href="/demo-roles">Открыть демо →</a></div>',1)
        return html
    app.view_functions["identity"]=identity
    def home():
        html=original_home()
        if isinstance(html,str) and not request.args.get("view") and not m.fetchuser():
            html=html.replace('<div class="home-actions">','<div class="home-actions">'+m.link("Все демо-профили","/demo-roles",""),1)
        return html
    app.view_functions["home"]=home
    # Verify both the existing app and the extension before accepting traffic.
    def test():
        import tempfile
        old=m.DB
        try:
            with tempfile.TemporaryDirectory() as td:
                target=td+"/real-test.sqlite3"
                a=sqlite3.connect(old);b=sqlite3.connect(target)
                for sql, in a.execute("SELECT sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL AND name NOT LIKE 'sqlite_%'"):b.execute(sql)
                for sql, in a.execute("SELECT sql FROM sqlite_master WHERE type='index' AND sql IS NOT NULL"):b.execute(sql)
                b.commit();b.close();a.close();m.DB=target
                cl=app.test_client()
                def token(path):
                    r=cl.get(path,base_url=m.ORIGIN)
                    assert r.status_code==200,(path,r.status_code)
                    t=re.search(r'name="csrf" value="([^"]+)"',r.get_data(as_text=True))
                    assert t,path
                    return t.group(1)
                def switch(role):
                    t=token("/demo-roles")
                    r=cl.post("/demo-roles",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"role":role,"csrf":t})
                    assert r.status_code==302,(role,r.status_code)
                    r=cl.get("/",base_url=m.ORIGIN)
                    h=r.get_data(as_text=True)
                    assert r.status_code==200 and "Сменить роль" in h and m.ROLEBRAND[role] in h
                    for _,_,url in m.QUICK[role]:
                        assert cl.get(url,base_url=m.ORIGIN).status_code in (200,302),(role,url)
                for role in NAMES:
                    switch(role)
                switch("buyer")
                assert "Персик" in cl.get("/my-home?tab=pets",base_url=m.ORIGIN).get_data(as_text=True)
                assert "Дом Персика" in cl.get("/my-home?tab=projects",base_url=m.ORIGIN).get_data(as_text=True)
                assert "Первичная консультация" in cl.get("/catalog?role=doctor",base_url=m.ORIGIN).get_data(as_text=True)
                assert cl.get(m.STAFF+"/habitat",base_url=m.ORIGIN).status_code==403
                other=app.test_client()
                assert "Первичная консультация" not in other.get("/catalog?role=doctor",base_url=m.ORIGIN).get_data(as_text=True)
                assert other.post("/demo-roles",base_url=m.ORIGIN,data={"role":"doctor"}).status_code==403
                with real_db() as c:
                    assert c.execute("SELECT count(*) FROM users").fetchone()[0]==0
                t=token("/login?role=doctor")
                assert cl.post("/login",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"role":"doctor","login":"demo_doctor","password":DEMO_PASSWORD,"csrf":t}).status_code==302
                print("PET DEMO SELFTEST PASS 0.8.1: seven passwordless roles, role menus, seeded pets and projects, reserved credentials, sandbox isolation, staff denied, CSRF protected",flush=True)
        finally:
            m.DB=old
    test()
