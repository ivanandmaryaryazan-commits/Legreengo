"""Pet Community 1.1.0: isolated, passwordless demo role switcher."""
import os, re, time, sqlite3, secrets, tempfile, shutil, threading, json, hmac
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
from flask import request, session, redirect, abort, has_request_context, send_from_directory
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

# All fixtures are fictional and scoped to each browser's disposable demo database.
PROFILE_DATA = {
 "buyer": ("Анна · владелец Персика и Луны", "Рязань", "Забочусь о двух маленьких питомцах. Веду дневник ухода, обустраиваю витрину и делюсь идеями с клубом.", [("Питомцы","2 · сирийский хомяк и декоративная крыса"),("Интересы","Уход, обустройство жилища, выставки"),("Цель","Обновить пространство Персика"),("Участие","Клуб владельцев")]),
 "doctor": ("Мария · ветеринарный специалист", "Рязань", "Тестовый профиль врача по мелким млекопитающим. Демонстрирует расписание, заявки, консультации и образовательные материалы.", [("Направление","Мелкие млекопитающие"),("Форматы","Очный приём и онлайн-консультации"),("Расписание","Пн, Ср, Сб · 10:00–15:00"),("Команда","Лесная клиника (вымышленная)")]),
 "clinic": ("Лесная клиника · тестовая команда", "Рязань", "Вымышленная клиника с филиалами, специалистами и перечнем услуг. Ведёт записи пациентов и планирует оснащение.", [("Филиалы","2 тестовых подразделения"),("Направления","Мелкие млекопитающие, диагностика"),("График","Пн–Сб · 09:00–19:00"),("Управление","Расписание, заявки, оборудование")]),
 "breeder": ("Маленькие друзья · питомник", "Тула", "Демонстрационный питомник декоративных крыс. Ведёт карточки животных, помётов и заявки будущих владельцев.", [("Вид животных","Декоративные крысы"),("Племенная работа","Учёт животных и происхождения"),("Выпускники","Pet ID и информационные карточки"),("Связь","Тестовые заявки через Community")]),
 "ambassador": ("Мир маленьких лап · автор", "Москва", "Демонстрационный автор контента о маленьких питомцах. Участвует в тестировании изделий и партнёрских кампаниях.", [("Площадки","Клуб Community, условные соцсети"),("Форматы","Обзоры, фото, короткие видео"),("Тематика","Жилища, уход, жизнь питомцев"),("Сотрудничество","Образцы изделий и тестовые кампании")]),
 "store": ("Зоомаркет · тестовый поставщик", "Москва", "Демонстрационный поставщик товаров для мелких животных. Ведёт ассортимент, запросы КП и партнёрские предложения.", [("Категории","Деревянные домики, колёса, модули"),("Каналы","Розница и оптовые заявки"),("Доставка","Условная логистика по России"),("Сотрудничество","Запрос КП и образцы")]),
 "organizer": ("День питомцев · команда выставки", "Москва", "Вымышленный организатор выставок маленьких животных. Готовит программу, заявки участников и предложения спонсорам.", [("Формат","Выставка и образовательные встречи"),("Аудитория","Владельцы, заводчики, врачи, бренды"),("Площадка","Условный выставочный зал"),("Организация","Регистрация, программа, партнёры")])
}
# title, details, offset in days, priority, status, existing route
TASK_DATA = {
 "buyer":[("Проверить список покупок","Сверить недостающие изделия в проекте Персика.",0,"high","open","/my-home?tab=shopping"),("Подготовиться к приёму","Собрать вопросы и сведения о питомце.",1,"high","progress","/bookings"),("Обновить дневник ухода","Внести наблюдения за Персиком и Луной.",0,"normal","open","/workspace?section=care"),("Посмотреть новую планировку","Открыть сохранённый проект и сравнить варианты.",2,"normal","open","/my-home?tab=projects"),("Опубликовать фото жилища","Поделиться идеей с клубом.",-1,"normal","done","/demo/publications"),("Выбрать мероприятие","Посмотреть тестовые выставки.",3,"low","open","/?view=events")],
 "doctor":[("Принять заявку на консультацию","Проверить входящие записи владельца.",0,"high","open","/bookings"),("Подготовить расписание","Обновить доступные интервалы на неделю.",0,"high","progress","/workspace?section=schedule"),("Подготовить чек-лист приёма","Дополнить черновик образовательного материала.",1,"normal","open","/workspace?section=article"),("Проверить перечень услуг","Сверить названия и условные цены.",-1,"normal","done","/workspace?section=services"),("Ответить на вопросы клуба","Подготовить информационную публикацию без индивидуальных назначений.",2,"normal","open","/demo/publications"),("Посмотреть кабинет врача","Проверить демонстрационные инструменты.",3,"low","open","/?view=vetpro")],
 "clinic":[("Обработать заявки пациентов","Проверить новые и подтверждённые записи.",0,"high","open","/bookings"),("Согласовать график специалистов","Сверить карточки команды.",0,"high","progress","/workspace?section=doctor"),("Проверить оснащение кабинета","Заполнить тестовую инвентарную ведомость.",1,"normal","open","/workspace?section=equipment"),("Обновить карточку филиала","Проверить описание второго подразделения.",2,"normal","open","/workspace?section=branch"),("Проверить прайс услуг","Согласовать условные цены.",-1,"normal","done","/workspace?section=services"),("Подготовить новость клиники","Сообщить о тестовом образовательном дне.",3,"low","open","/demo/publications")],
 "breeder":[("Рассмотреть заявки будущих владельцев","Проверить демонстрационные запросы на знакомство.",0,"high","open","/bookings"),("Обновить учёт помёта А","Сверить карточки и даты в племенном учёте.",0,"high","progress","/workspace?section=litter"),("Подготовить карточку выпускника","Проверить данные условного Pet ID.",1,"normal","open","/workspace?section=graduate"),("Обновить карточку Луны","Проверить сведения о животном.",-1,"normal","done","/workspace?section=animal"),("Подготовить публикацию о питомнике","Рассказать о принципах ответственного содержания.",2,"normal","open","/demo/publications"),("Проверить инструменты питомника","Просмотреть демо-процесс заявок.",3,"low","open","/?view=breeder")],
 "ambassador":[("Подготовить обзор домика","Составить сценарий тестового обзора.",0,"high","progress","/workspace?section=campaign"),("Проверить отчёт по продажам","Сверить тестовые начисления без реальных выплат.",0,"high","open","/workspace?section=sale"),("Отправить отзыв о прототипе","Заполнить заметки для лаборатории.",1,"normal","open","/workspace?section=idea"),("Проверить промокод","Посмотреть партнёрскую демо-кампанию.",-1,"normal","done","/?view=creator"),("Опубликовать идею для клуба","Подготовить пост о процессе тестирования.",2,"normal","open","/demo/publications"),("Обработать заявку на обзор","Проверить входящие запросы.",3,"low","open","/bookings")],
 "store":[("Подготовить коммерческое предложение","Сверить условную заявку на 20 изделий.",0,"high","progress","/workspace?section=b2b"),("Проверить остатки","Проверить карточки товаров и условное наличие.",0,"high","open","/workspace?section=product"),("Ответить на входящую заявку","Посмотреть запрос владельца.",1,"normal","open","/bookings"),("Подобрать партнёра","Открыть демонстрационный бизнес-каталог.",2,"normal","open","/?view=business"),("Обновить ассортимент","Добавить пример карточки колеса.",-1,"normal","done","/workspace?section=product"),("Подготовить новость о товарах","Опубликовать тестовый анонс.",3,"low","open","/demo/publications")],
 "organizer":[("Согласовать программу выставки","Проверить расписание демонстрационных событий.",0,"high","progress","/workspace?section=event"),("Обработать заявки участников","Сверить входящие регистрации.",0,"high","open","/bookings"),("Подготовить предложение спонсору","Проверить условия тестового партнёрства.",1,"normal","open","/workspace?section=sponsor"),("Посмотреть список участников","Открыть инструменты выставок.",2,"normal","open","/?view=events"),("Обновить форматы участия","Сверить условные услуги и цены.",-1,"normal","done","/workspace?section=services"),("Опубликовать анонс","Подготовить новость о программе.",3,"low","open","/demo/publications")]
}
PUBLICATIONS = {
 "buyer":["Персик исследует новый домик. Собрала идеи для безопасного и удобного пространства — обсуждаем в клубе.","На выходных планирую обновить жилище Луны. Сравниваю варианты полок и укрытий в 3D."],
 "doctor":["Готовлю образовательный материал: какие сведения о питомце полезно записать перед ветеринарным приёмом.","Приглашаю предложить темы для следующей встречи клуба. Индивидуальные назначения в комментариях не даю."],
 "clinic":["Знакомим с демонстрационной командой Лесной клиники. В кабинете можно посмотреть перечень услуг и расписание.","Планируем учебную встречу о подготовке к визиту с маленькими питомцами. Это пример новости клиники."],
 "breeder":["Знакомьтесь: условный помёт А. В демонстрационной карточке ведём даты, происхождение и сведения о выпускниках.","Рассказываем, какие вопросы будущий владелец может обсудить с заводчиком перед знакомством."],
 "ambassador":["Начинаю тестовый обзор арочного домика LEGREENGO. Покажу детали конструкции и варианты размещения.","В лаборатории собираем идеи новых изделий. Делюсь заметками о том, как удобнее представить обзор."],
 "store":["В тестовом ассортименте появились арочные домики трёх размеров и колёса. Все цены и остатки демонстрационные.","Подготовили пример оптового предложения для партнёров. Запросить его можно через рабочий кабинет."],
 "organizer":["Готовим демонстрационную выставку «День маленьких питомцев»: знакомство с заводчиками, изделиями и экспертами.","Формируем пример программы и партнёрских пакетов. Открыта тестовая регистрация участников."]
}
MORE_RECORDS = {
 "buyer":[("care","Еженедельное наблюдение","Персик · тестовая запись о рационе и активности."),("care","Дневник Луны","Запланировано обновление заметок об условиях содержания."),("habitat","Обновление витрины","Проект Дом Персика · сравнение расположения укрытий.")],
 "doctor":[("schedule","Онлайн-окно консультаций","Среда · 12:00–14:00, условные интервалы."),("article","Темы для Академии","Подготовка к ветеринарному приёму · черновик."),("schedule","Очный приём","Понедельник · 10:00–13:00, демонстрационный график.")],
 "clinic":[("branch","Второй филиал","Тула · вымышленное подразделение."),("doctor","Мария · ветеринарный специалист","Мелкие млекопитающие · тестовый профиль врача."),("equipment","Склад расходных материалов","Контроль условных остатков · пример учёта.")],
 "breeder":[("animal","Племенная карточка · Марс","Вымышленная крыса · условная родословная."),("litter","Помёт Б","Плановая карточка · без фактических животных."),("graduate","Выпускник · Облако","Тестовая передача информационной карточки будущему владельцу.")],
 "ambassador":[("campaign","Обзор колеса","Черновик партнёрской кампании · тестовый формат видео."),("sale","Тестовая продажа № 002","Сумма 2 490 ₽ · без реального начисления."),("idea","Пожелания к модулю","Обратная связь по визуализации и сборке.")],
 "store":[("product","Колесо Ø 250 мм","DEMO-WHEEL-250 · условный остаток 8 шт."),("product","Тоннель 240 мм","DEMO-TUBE-240 · условный остаток 16 шт."),("b2b","Запрос от условного питомника","10 домиков и 5 колёс · черновик КП.")],
 "organizer":[("event","Образовательная встреча","Демо-программа · знакомство с экспертами."),("event","Выставочная зона","Условный план размещения участников."),("sponsor","Пакет партнёра","Демо-предложение · информационное участие, без оплаты.")]
}
TASK_STATUS={"open":"К выполнению","progress":"В работе","done":"Выполнено"}
TASK_PRIORITY={"high":"Высокий","normal":"Обычный","low":"Низкий"}


# Fictional, role-specific demo fixtures. Keep them inside the disposable sandbox.
DEMO_EXTRA = {
 "buyer": {
 "records":[("care","Контроль веса · Персик","Тестовая запись: 142 г; наблюдение за активностью, без медицинских выводов."),("care","Дневник · Луна","Тестовая запись: 310 г; отметка о привычках и обустройстве."),("care","Уборка жилища","Условный график: проверка поилки и обновление наполнителя."),("habitat","План витрины Луны","Демо: сравнение двух расположений укрытий и полок.")],
 "posts":["Персик сегодня изучил тоннель. Делюсь наблюдением в дневнике: особенно интересуют новые укрытия.","Обустраиваем жилище Луны: сравниваю варианты расположения полок. Как вы организуете пространство?","Сохранила список вопросов к ветеринару и план встречи клуба. Все записи демонстрационные."],
 "services":[],
 "tasks":[("Проверить дневник веса","Открыть условные измерения двух питомцев.","/workspace?section=care"),("Сравнить два проекта жилища","Посмотреть сохранённые планировки.","/my-home?tab=projects")]},
 "doctor": {
 "records":[("schedule","Вторник · приём","Демо: 10:00, 11:30, 14:00; условные окна."),("schedule","Четверг · консультации","Демо: 12:00–16:00; по предварительной записи."),("article","Дневник наблюдений","Черновик статьи о том, какие наблюдения можно обсудить на приёме."),("article","Вопросы перед консультацией","Учебный материал: история содержания, рацион, изменения поведения.")],
 "posts":["В Академии готовим материал о том, как организовать записи наблюдений за питомцем.","В демонстрационном расписании добавлены новые интервалы для записи.","Спасибо участникам за вопросы о подготовке к приёму. Собираю их для образовательной встречи."],
 "services":[("Обсуждение условий содержания",1200,"Онлайн"),("Плановая консультация",1700,"В клинике"),("Разбор дневника наблюдений",1100,"Онлайн")],
 "tasks":[("Проверить заявки на неделю","Посмотреть тестовые записи.","/bookings"),("Опубликовать материал Академии","Проверить черновики статей.","/workspace?section=article")]},
 "clinic": {
 "records":[("branch","Демо-филиал · Северный","Условное подразделение, график 10:00–18:00; не реальный адрес."),("doctor","Алексей · специалист","Вымышленный сотрудник: консультации по мелким млекопитающим."),("doctor","Ирина · специалист","Вымышленный сотрудник: плановые осмотры."),("equipment","Весы и переноски","Учебная инвентарная карточка: 2 комплекта."),("equipment","Комплект диагностического оснащения","Демонстрационная ведомость; без медицинского применения.")],
 "posts":["Демонстрируем карточку нового филиала и график приёма.","Обновили тестовый перечень специалистов и услуг клиники.","Собираем предложения для образовательной встречи с владельцами питомцев."],
 "services":[("Консультация специалиста",1900,"В клинике"),("Повторная консультация",1300,"В клинике"),("Информационная консультация",1000,"Онлайн")],
 "tasks":[("Сверить график филиалов","Просмотреть карточки подразделений.","/workspace?section=branch"),("Проверить услуги клиники","Сверить демонстрационный прайс.","/workspace?section=services")]},
 "breeder": {
 "records":[("animal","Племенная карточка · Ирис","Вымышленная крыса, условные сведения о происхождении."),("animal","Племенная карточка · Облако","Вымышленный питомец, тестовая карточка."),("litter","Помёт В","Демонстрационный учёт: 5 карточек; условный план."),("graduate","Выпускник · Туман","Условный Pet ID, тестовая отметка о знакомстве с владельцем.")],
 "posts":["В учебном племенном учёте добавили две карточки животных.","Подготовили демонстрационный список вопросов для будущих владельцев.","Показываем, как может выглядеть карточка выпускника в Pet ID."],
 "services":[("Консультация будущего владельца",0,"Онлайн"),("Знакомство с выпускником",0,"Другое"),("Обсуждение Pet ID",0,"Онлайн")],
 "tasks":[("Проверить карточки животных","Просмотреть условное происхождение.","/workspace?section=animal"),("Подготовить сведения о выпускниках","Обновить демонстрационные карточки.","/workspace?section=graduate")]},
 "ambassador": {
 "records":[("campaign","Фотоистория о жилище","Демо-кампания: 3 фото, согласование сценария."),("campaign","Обзор модульного комплекта","Учебный бриф: сравнить компоновки."),("sale","Тестовая продажа № 003","2 990 ₽, условная комиссия; никаких выплат."),("sale","Тестовая продажа № 004","1 590 ₽, условная отмена заказа."),("idea","Идея серии обзоров","Тестовая заявка: рассказать о разных размерах домиков.")],
 "posts":["Готовлю серию демонстрационных фотографий изделий в жилище питомца.","Проверяю сценарий обзора колеса и способы показать его размеры.","Предложила новый формат обратной связи для лаборатории изделий."],
 "services":[("Фотообзор изделия",0,"Другое"),("Короткий видеообзор",0,"Другое"),("Партнёрское обсуждение",0,"Онлайн")],
 "tasks":[("Сверить бриф кампании","Проверить демонстрационные условия.","/workspace?section=campaign"),("Просмотреть отчёт по продажам","Все суммы условны.","/workspace?section=sale")]},
 "store": {
 "records":[("product","Домик арочный S","DEMO-HOUSE-S · 1 190 ₽ · условно 24 шт."),("product","Домик арочный L","DEMO-HOUSE-L · 2 190 ₽ · условно 9 шт."),("product","Модуль-полка","DEMO-MODULE · 890 ₽ · условно 18 шт."),("b2b","Запрос демонстрационной сети","Условно 40 домиков и 20 колёс; стадия согласования."),("b2b","Запрос тестового магазина","Условно 12 модулей; проект КП.")],
 "posts":["В демонстрационном каталоге расширен выбор размеров домиков.","Подготовили условную подборку товаров для владельцев крыс и хомяков.","В рабочем кабинете появились новые примеры оптовых запросов."],
 "services":[("Подбор пробной партии",0,"Онлайн"),("Обсуждение оптового КП",0,"Онлайн"),("Подбор комплекта изделий",0,"Другое")],
 "tasks":[("Сверить карточки SKU","Проверить тестовые цены и остатки.","/workspace?section=product"),("Обработать оптовый запрос","Подготовить условное КП.","/workspace?section=b2b")]},
 "organizer": {
 "records":[("event","Клубная встреча владельцев","Учебное событие: обмен опытом; условная площадка."),("event","День открытых дверей","Демо-программа: знакомство с экспертами и изделиями."),("event","Конкурс фото жилищ","Тестовое событие: правила и сроки условны."),("sponsor","Демо-пакет · информационный","Условное размещение партнёра; без денежных обязательств."),("sponsor","Демо-пакет · выставочный","Условный стенд и материалы; без реального бронирования.")],
 "posts":["В демонстрационной афише появилась клубная встреча владельцев.","Подготовили условный план выставочных зон и регистрации.","Тестируем публикацию программы мероприятия и предложения партнёрам."],
 "services":[("Регистрация участника",0,"Другое"),("Обсуждение партнёрства",0,"Онлайн"),("Заявка на демонстрационный стенд",0,"Другое")],
 "tasks":[("Проверить программу встречи","Открыть условную афишу.","/workspace?section=event"),("Согласовать партнёрские пакеты","Просмотреть демонстрационные предложения.","/workspace?section=sponsor")]}
}
def fill_demo_extra(c,m,ids,stamp):
    # Called once for a fresh sandbox, never against production records.
    for role,uid in ids.items():
        data=DEMO_EXTRA[role]
        kinds=dict(m.WORK[role])
        for kind,title,body in data["records"]:
            if kind in kinds:
                c.execute("INSERT INTO records(uid,kind,title,body,created) VALUES(?,?,?,?,?)",(uid,kind,title,body,stamp))
        # Every implemented workspace record category gets a real seed row if otherwise empty.
        for kind,label in kinds.items():
            if kind=="services":continue
            if not c.execute("SELECT 1 FROM records WHERE uid=? AND kind=?",(uid,kind)).fetchone():
                c.execute("INSERT INTO records(uid,kind,title,body,created) VALUES(?,?,?,?,?)",(uid,kind,"Демо · "+str(label),"Учебная запись для просмотра и редактирования раздела. Все сведения условны.",stamp))
        for idx,(title,body,url) in enumerate(data["tasks"]):
            c.execute("INSERT INTO demo_tasks(uid,title,body,due,priority,status,route,created) VALUES(?,?,?,?,?,?,?,?)",(uid,title,body,(date.today()+timedelta(days=idx+2)).isoformat(),"normal","open",url,stamp))
        for idx,body in enumerate(data["posts"]):
            c.execute("INSERT INTO posts(uid,body,created) VALUES(?,?,?)",(uid,body,stamp-(idx+1)*1800))
        for idx,(title,price,fmt) in enumerate(data["services"]):
            sid=c.execute("INSERT INTO services(uid,title,price,format) VALUES(?,?,?,?)",(uid,title+" (демо)",price,fmt)).lastrowid
            c.execute("INSERT INTO bookings(buyer,provider,service,date,slot,status,created) VALUES(?,?,?,?,?,?,?)",(ids["buyer"],uid,sid,(date.today()+timedelta(days=idx+8)).isoformat(),("10:00","12:30","15:00")[idx],"accepted" if idx==0 else "new",stamp))
    c.execute("CREATE TABLE IF NOT EXISTS sl_reactions(uid INTEGER NOT NULL,post INTEGER NOT NULL,kind TEXT NOT NULL,PRIMARY KEY(uid,post,kind))")
    c.execute("CREATE TABLE IF NOT EXISTS sl_comments(id INTEGER PRIMARY KEY,uid INTEGER NOT NULL,post INTEGER NOT NULL,body TEXT NOT NULL,created INTEGER NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS sl_messages(id INTEGER PRIMARY KEY,sender INTEGER NOT NULL,recipient INTEGER NOT NULL,body TEXT NOT NULL,created INTEGER NOT NULL)")
    c.execute("CREATE INDEX IF NOT EXISTS sl_messages_pair ON sl_messages(sender,recipient,id)")
    peers=list(ids.values())
    for i,uid in enumerate(peers):
        for j,peer in enumerate(peers[i+1:],i+1):
            c.execute("INSERT INTO sl_messages(sender,recipient,body,created) VALUES(?,?,?,?)",(uid,peer,"Здравствуйте! Хочу обсудить возможности сотрудничества в тестовом сообществе.",stamp-7200-i*60-j))
            c.execute("INSERT INTO sl_messages(sender,recipient,body,created) VALUES(?,?,?,?)",(peer,uid,"Добрый день! Посмотрим карточки и предложения в наших демонстрационных кабинетах.",stamp-3600-i*60-j))
    from pet_editorial import seed_editorial
    seed_editorial(c,ids,stamp)
    for pid,uid in c.execute("SELECT id,uid FROM posts ORDER BY id").fetchall():
        others=[x for x in peers if x!=uid]
        for j,peer in enumerate(others[:2+(pid%3)]):
            c.execute("INSERT INTO sl_reactions VALUES(?,?,?)",(peer,pid,"like"))
        c.execute("INSERT INTO sl_reactions VALUES(?,?,?)",(others[pid%len(others)],pid,"save"))
        c.execute("INSERT INTO sl_comments(uid,post,body,created) VALUES(?,?,?,?)",(others[0],pid,"Спасибо за публикацию! Интересно посмотреть подробнее в демонстрационном разделе.",stamp-900))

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
            if has_request_context() and not is_staff_path() and session.get("demo_key"):
                abort(403)
            with real_db() as c:
                yield c
            return
        try:
            c = sqlite3.connect(p.as_uri()+"?mode=rw", uri=True, timeout=15)
        except sqlite3.OperationalError:
            abort(403)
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
                c.execute("CREATE TABLE demo_tasks(id INTEGER PRIMARY KEY,uid INTEGER NOT NULL REFERENCES users(id),title TEXT NOT NULL,body TEXT NOT NULL,due TEXT NOT NULL,priority TEXT NOT NULL,status TEXT NOT NULL,route TEXT NOT NULL DEFAULT '',created INTEGER NOT NULL)")
                if config:
                    c.execute("INSERT INTO habitat_config VALUES(1,?)", (config[0],))
                ids = {}
                stamp = int(time.time())
                for role, (name, title) in NAMES.items():
                    uid = c.execute("INSERT INTO users(login,password,role,created) VALUES(?,?,?,?)", ("demo_"+role,demo_hash,role,stamp)).lastrowid
                    ids[role] = uid
                    legal = {"clinic":"company","doctor":"ip","store":"company","breeder":"private","ambassador":"private","organizer":"ip"}.get(role,"")
                    label,city,bio,details=PROFILE_DATA[role]
                    c.execute("INSERT INTO profiles(uid,name,form,city,description,identifier,status,changed) VALUES(?,?,?,?,?,?,?,?)", (uid,name,legal,city,bio,"DEMO-"+role.upper(),"active",stamp))
                    for task,body,offset,priority,status,route in TASK_DATA[role]:
                        c.execute("INSERT INTO demo_tasks(uid,title,body,due,priority,status,route,created) VALUES(?,?,?,?,?,?,?,?)",(uid,task,body,(date.today()+timedelta(days=offset)).isoformat(),priority,status,route,stamp))
                    for kind, title1, description in SEED_RECORDS.get(role,[])+MORE_RECORDS.get(role,[]):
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
                luna=c.execute("SELECT id FROM pets WHERE uid=? AND name=?", (ids["buyer"],"Луна")).fetchone()[0]
                second=dict(project,title="Демо · Витрина Луны",pet="Крыса",pet_id=luna,w=1000,d=600,h=800,items=[])
                c.execute("INSERT INTO habitat_projects(uid,data,changed) VALUES(?,?,?)",(ids["buyer"],json.dumps(second,ensure_ascii=False),stamp))
                for role,body in [("buyer","Показываем, как можно обустроить дом Персика. Это тестовая публикация."),("doctor","Собираем вопросы для демонстрационной статьи об уходе."),("organizer","Готовим пример выставки для владельцев маленьких питомцев.")]:
                    c.execute("INSERT INTO posts(uid,body,created) VALUES(?,?,?)",(ids[role],body,stamp))
                for role,bodies in PUBLICATIONS.items():
                    for idx,body in enumerate(bodies):
                        c.execute("INSERT INTO posts(uid,body,created) VALUES(?,?,?)",(ids[role],body,stamp-(idx+1)*3600))
                fill_demo_extra(c,m,ids,stamp)
                from pet_role_cabinet import seed_studio
                seed_studio(c,ids,stamp)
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
        if not is_staff_path() and session.get("demo_key") and not demo_path():
            # Asset requests must not consume a stale session or redirect images to HTML.
            if request.path in ("/health","/editorial-photo") or request.path.startswith(("/motion/","/community-art/","/community-editorial/art/","/static/")):
                return None
            if request.path=="/demo-roles" and request.method=="POST":
                # Preserve the signed session's CSRF token for the existing guard;
                # remove the expired identity before ANY lookup in the real database.
                session.pop("uid",None)
                session.pop("demo_key",None)
                return None
            session.clear()
            if request.path=="/demo-roles" and request.method=="GET":
                return None
            return redirect("/demo-roles",code=303)
    @app.after_request
    def demo_uncached(response):
        if request.path in ("/health","/editorial-photo") or request.path.startswith(("/motion/","/community-art/","/community-editorial/art/","/static/")):
            return response
        if response.mimetype=="text/html" or response.status_code in (301,302,303,307,308):
            response.headers["Cache-Control"]="private, no-store, max-age=0, must-revalidate"
            response.headers["Pragma"]="no-cache"
            response.headers["Expires"]="0"
            response.vary.add("Cookie")
        return response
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
        response=redirect("/")
        # Keep the selected comparison design across role switches; archived layouts
        # and shared feed still fall back to the role-aware editorial dashboard.
        selected=request.cookies.get("pet_community_layout_v3","")
        response.set_cookie("pet_community_layout_v3",selected if selected in ("world","editorial") else "editorial",max_age=31536000,samesite="Lax",secure=request.is_secure,path="/")
        return response
    # All public passwordless actions use existing server-side CSRF validation.
    @app.route("/demo-roles",methods=["GET","POST"])
    def demo_roles():
        if request.method=="POST":
            return enter(request.form.get("role",""))
        u=m.fetchuser()
        current=u["role"] if demo_path() and u else ""
        b='<div class="hero"><small>DEMO · 3.2</small><h1>Выберите роль</h1><p>Все данные вымышлены. Переключайтесь между кабинетами без пароля и проверяйте работу сервисов.</p></div>'
        if current:
            b+='<div class="demo-strip"><strong>Сейчас активен: '+m.s(NAMES[current][1])+'</strong><a href="/">Открыть кабинет →</a></div>'
        b+='<div class="demo-role-grid">'
        for role,(name,title) in NAMES.items():
            b+='<section class="demo-role-card'+(' selected' if role==current else '')+'"><div class="demo-role-head"><span class="service-icon" style="background:'+m.COLORS.get(m.ROLEICON[role],"#e1e9dc")+'">'+m.icon(m.ROLEICON[role])+'</span><div><h2>'+m.s(title)+'</h2><small>'+m.s(name)+'</small></div></div><div class="demo-login">Логин: <code>demo_'+role+'</code><br>Пароль: <code>'+DEMO_PASSWORD+'</code></div>'+m.form("/demo-roles",'<input type="hidden" name="role" value="'+role+'">',"Открыть текущий кабинет" if role==current else "Переключиться" if current else "Войти без пароля")+'</section>'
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

    # Demo-only work area. No task or post mutations are allowed in the ordinary DB.
    def demo_user():
        if not demo_path():
            abort(403)
        u=m.fetchuser()
        if not u or u["role"] not in NAMES:
            abort(403)
        return u
    def date_label(v):
        try:return date.fromisoformat(v).strftime("%d.%m.%Y")
        except ValueError:return v
    def task_counts(uid):
        with m.db() as c:
            tasks=c.execute("SELECT status,due FROM demo_tasks WHERE uid=?",(uid,)).fetchall()
            posts=c.execute("SELECT count(*) FROM posts WHERE uid=?",(uid,)).fetchone()[0]
            bookings=c.execute("SELECT count(*) FROM bookings WHERE (buyer=? OR provider=?) AND status IN ('new','accepted')",(uid,uid)).fetchone()[0]
        today=date.today().isoformat()
        return dict(open=sum(t["status"]!="done" for t in tasks),today=sum(t["due"]<=today and t["status"]!="done" for t in tasks),done=sum(t["status"]=="done" for t in tasks),posts=posts,bookings=bookings)
    def demo_dashboard(u):
        n=task_counts(u["id"])
        return '<section class="card demo-dashboard"><div class="sectionhead"><h2>Мой день</h2><a class="morelink" href="/demo/tasks">Все дела →</a></div><div class="demo-metrics">'+''.join('<a href="'+url+'"><small>'+title+'</small><strong>'+str(value)+'</strong></a>' for title,value,url in [("На сегодня",n["today"],"/demo/tasks?filter=today"),("Открытые дела",n["open"],"/demo/tasks"),("Заявки",n["bookings"],"/bookings"),("Публикации",n["posts"],"/demo/publications")])+'</div><div class="home-actions">'+m.link("Мои дела","/demo/tasks","")+m.link("Мои публикации","/demo/publications")+m.link("Мой профиль","/demo/profile")+'</div></section>'
    def task_form(action,t=None):
        d=dict(t) if t else {}
        return m.form(action,m.field("Название дела","title",d.get("title",""),"text",'required maxlength="100"')+m.area("Описание","body",d.get("body",""))+m.field("Срок","due",d.get("due",date.today().isoformat()),"date","required")+m.select("Приоритет","priority",TASK_PRIORITY.items(),d.get("priority","normal"))+m.select("Статус","status",TASK_STATUS.items(),d.get("status","open")),"Сохранить дело" if t else "Добавить дело")
    @app.get("/demo/tasks")
    def demo_tasks():
        u=demo_user();uid=u["id"];f=request.args.get("filter","all");today=date.today().isoformat()
        if f not in ("all","today","open","progress","done"):f="all"
        with m.db() as c:
            a=c.execute("SELECT * FROM demo_tasks WHERE uid=? ORDER BY CASE status WHEN 'done' THEN 1 ELSE 0 END,due,CASE priority WHEN 'high' THEN 0 WHEN 'normal' THEN 1 ELSE 2 END,id",(uid,)).fetchall()
        counts=task_counts(uid)
        b='<div class="hero"><small>МОИ ИНСТРУМЕНТЫ</small><h1>Мои дела</h1><p>'+m.s(NAMES[u["role"]][1])+' · '+str(counts["open"])+' открытых, '+str(counts["done"])+' выполнено</p></div>'
        b+='<div class="spacebar">'+''.join('<a class="'+('on' if f==k else '')+'" href="/demo/tasks?filter='+k+'">'+t+'</a>' for k,t in [("all","Все"),("today","Сегодня / просрочено"),("open","К выполнению"),("progress","В работе"),("done","Выполнено")])+'</div>'
        visible=[t for t in a if f=="all" or (f=="today" and t["due"]<=today and t["status"]!="done") or t["status"]==f]
        b+='<div class="lg-content-grid lg-task-grid">'
        for t in visible:
            tid=str(t["id"]);over=t["due"]<today and t["status"]!="done"
            b+='<article class="card demo-task"><div class="demo-task-head"><span class="task-priority '+m.s(t["priority"])+'">'+m.s(TASK_PRIORITY[t["priority"]])+'</span>'+m.tag(TASK_STATUS[t["status"]])+'<small>'+("Просрочено · " if over else "Срок · ")+date_label(t["due"])+'</small></div><h2>'+m.s(t["title"])+'</h2><p>'+m.s(t["body"])+'</p><div class="demo-task-actions">'
            if t["status"]!="done":
                if t["status"]=="open":b+=m.form("/demo/tasks/"+tid+"/status",'<input type="hidden" name="status" value="progress">',"В работу")
                b+=m.form("/demo/tasks/"+tid+"/status",'<input type="hidden" name="status" value="done">',"Выполнено")
            else:b+=m.form("/demo/tasks/"+tid+"/status",'<input type="hidden" name="status" value="open">',"Возобновить")
            if t["route"] in task_routes:b+=m.link("Открыть раздел",t["route"])
            b+=m.link("Изменить","/demo/tasks/"+tid+"/edit")+'</div></article>'
        if not visible:b+=m.note("В этом списке пока нет дел.")
        b+='</div>'+m.panel("Новое дело",task_form("/demo/tasks/new"))
        return m.layout("Мои дела",b)
    task_routes={t[-1] for items in TASK_DATA.values() for t in items}|{t[-1] for data in DEMO_EXTRA.values() for t in data["tasks"]}
    def task_values():
        title=request.form.get("title","").strip()[:100];body=request.form.get("body","").strip()[:1000]
        due=request.form.get("due","");priority=request.form.get("priority","normal");status=request.form.get("status","open")
        try:date.fromisoformat(due)
        except ValueError:abort(400)
        if not title or priority not in TASK_PRIORITY or status not in TASK_STATUS:abort(400)
        return title,body,due,priority,status
    @app.post("/demo/tasks/new")
    def task_new():
        u=demo_user();v=task_values()
        with m.db() as c:
            if c.execute("SELECT count(*) FROM demo_tasks WHERE uid=?",(u["id"],)).fetchone()[0]>=100:abort(409)
            c.execute("INSERT INTO demo_tasks(uid,title,body,due,priority,status,created) VALUES(?,?,?,?,?,?,?)",(u["id"],*v,int(time.time())))
        return redirect("/demo/tasks")
    @app.route("/demo/tasks/<int:tid>/edit",methods=["GET","POST"])
    def task_edit(tid):
        u=demo_user()
        with m.db() as c:
            t=c.execute("SELECT * FROM demo_tasks WHERE id=? AND uid=?",(tid,u["id"])).fetchone()
            if not t:abort(404)
            if request.method=="POST":
                c.execute("UPDATE demo_tasks SET title=?,body=?,due=?,priority=?,status=? WHERE id=? AND uid=?",(*task_values(),tid,u["id"]))
                return redirect("/demo/tasks")
        b=m.panel("Редактировать дело",task_form("/demo/tasks/"+str(tid)+"/edit",t))+m.form("/demo/tasks/"+str(tid)+"/delete",m.check("Подтверждаю удаление этого дела","confirm"),"Удалить")+m.link("Назад","/demo/tasks")
        return m.layout("Изменить дело",b)
    @app.post("/demo/tasks/<int:tid>/status")
    def task_status(tid):
        u=demo_user();st=request.form.get("status")
        if st not in TASK_STATUS:abort(400)
        with m.db() as c:
            if c.execute("UPDATE demo_tasks SET status=? WHERE id=? AND uid=?",(st,tid,u["id"])).rowcount!=1:abort(404)
        return redirect("/demo/tasks")
    @app.post("/demo/tasks/<int:tid>/delete")
    def task_delete(tid):
        u=demo_user()
        if request.form.get("confirm")!="1":abort(400)
        with m.db() as c:
            if c.execute("DELETE FROM demo_tasks WHERE id=? AND uid=?",(tid,u["id"])).rowcount!=1:abort(404)
        return redirect("/demo/tasks")
    @app.route("/demo/publications",methods=["GET","POST"])
    def demo_publications():
        u=demo_user();uid=u["id"]
        if request.method=="POST":
            body=request.form.get("body","").strip()[:1000]
            if not body:abort(400)
            with m.db() as c:
                if c.execute("SELECT count(*) FROM posts WHERE uid=?",(uid,)).fetchone()[0]>=100:abort(409)
                c.execute("INSERT INTO posts(uid,body,created) VALUES(?,?,?)",(uid,body,int(time.time())))
            return redirect("/demo/publications")
        with m.db() as c:
            posts=c.execute("SELECT * FROM posts WHERE uid=? ORDER BY id DESC",(uid,)).fetchall()
        b='<div class="hero"><small>КЛУБ</small><h1>Мои публикации</h1><p>Посты от вашего демонстрационного профиля. Они доступны другим ролям в этой же тестовой базе.</p></div>'+m.panel("Новая публикация",m.form("/demo/publications",m.area("Текст","body"),"Опубликовать"))+m.link("Открыть общую ленту","/feed")
        b+='<div class="lg-content-grid lg-pub-grid">'
        for p in posts:
            b+=m.panel(time.strftime("%d.%m.%Y",time.localtime(p["created"])),'<p class="pre">'+m.s(p["body"])+'</p>'+m.form("/demo/publications/"+str(p["id"])+"/delete",m.check("Подтверждаю удаление","confirm"),"Удалить"))
        return m.layout("Мои публикации",b+'</div>')
    @app.post("/demo/publications/<int:pid>/delete")
    def demo_post_delete(pid):
        u=demo_user()
        if request.form.get("confirm")!="1":abort(400)
        with m.db() as c:
            if c.execute("DELETE FROM posts WHERE id=? AND uid=?",(pid,u["id"])).rowcount!=1:abort(404)
        return redirect("/demo/publications")
    @app.route("/demo/profile",methods=["GET","POST"])
    def demo_profile():
        u=demo_user();role=u["role"]
        if request.method=="POST":
            name=request.form.get("name","").strip()[:100];city=request.form.get("city","").strip()[:60];bio=request.form.get("description","").strip()[:1000]
            if not name or not city or not bio:abort(400)
            # Do not permit a public-facing demo to masquerade as an ordinary profile.
            if not name.startswith("Демо · "):name=("Демо · "+name)[:100]
            with m.db() as c:c.execute("UPDATE profiles SET name=?,city=?,description=?,changed=? WHERE uid=?",(name,city,bio,int(time.time()),u["id"]))
            return redirect("/demo/profile?edit=1")
        if request.args.get("edit")!="1":
            return render_role_cabinet(u)
        label,city,bio,details=PROFILE_DATA[role]
        b='<div class="hero"><small>LEGREENGO ID · ДЕМО</small><h1>'+m.s(u["name"])+'</h1><p>'+m.s(label)+' · '+m.s(u["city"])+'</p>'+m.tag("Тестовый профиль")+'</div>'
        b+=m.link("← Назад в кабинет","/cabinet")+'<div class="lg-content-grid lg-profile-grid"><div>'+m.panel("О профиле",'<p>'+m.s(u["description"])+'</p>'+''.join(m.row(k,v) for k,v in details)+m.row("Логин","demo_"+role)+m.row("Контакт","demo_"+role+"@example.invalid"))
        b+='</div><div>'+demo_dashboard(u)+'</div><div class="lg-profile-form">'+m.panel("Изменить тестовые сведения",m.form("/demo/profile",m.field("Имя / название","name",u["name"],"text",'required maxlength="100"')+m.field("Город","city",u["city"],"text",'required maxlength="60"')+m.area("О себе","description",u["description"])))+m.link("Рабочий кабинет","/cabinet")
        return m.layout("Демо-профиль",b+'</div></div>')
    # Locally vendored, pinned GSAP assets; no third-party runtime requests.
    motion_assets=Path(__file__).with_name("motion")
    motion_files={"gsap.min.js","ScrollTrigger.min.js","pet-motion.js","pet-themes.js","pet-themes.css","lenis.min.js","lenis.css","pet-hairline.js","pet-structure.css","pet-living.css","pet-living-global.css","pet-community-white.css","pet-community-unified.css"}
    hairline_files={"hairline-kernel.js":"kernel.js","hairline-riffle.js":"examples/riffle.js"}
    @app.get("/motion/<name>")
    def motion_asset(name):
        if name in hairline_files:
            source=Path(__file__).resolve().parent.parent/".agents"/"skills"/"hairline-create"
            return send_from_directory(source,hairline_files[name],mimetype="application/javascript")
        if name not in motion_files:
            abort(404)
        return send_from_directory(motion_assets,name,mimetype="text/css" if name.endswith(".css") else "application/javascript")
    # Reversible design studies: stored only in the visitor's browser.
    FLAGSHIP_KEYS={"tomato","olive","jade","lime","polar","storm"}
    THEMES=[
        ("tomato","Oat Forest · Tomato","#F2E9D8","#1D4A35","#F2462E","#1D4A35","#FFF8EB","#F2462E","#18251F","#1D4A35","Овсяное молоко, лесной зелёный, томатный. Тёплая природная идентичность с выразительным акцентом."),
        ("olive","Desert Olive · Signal","#E9DEC5","#5B5E3C","#FFD21F","#5B5E3C","#FFF8EB","#FFD21F","#302F20","#5B5E3C","Песочный, оливковый и сигнальный жёлтый. Природная редакционная композиция."),
        ("jade","Ecru Mulberry · Jade","#F1E8DA","#421D35","#00C46E","#F1E8DA","#421D35","#00C46E","#152A20","#F1E8DA","Экрю, чернила шелковицы, нефрит. Бутиковая тема для сообщества и экспертного контента."),
        ("lime","Almond Aubergine · Lime","#F1E7D7","#40182F","#C8FF1A","#40182F","#FFF8EB","#C8FF1A","#292E18","#40182F","Миндальное молоко, баклажановый, лайм. Самый смелый редакционный вариант."),
        ("polar","Polar Glacier · Racing","#F6F8F9","#244D62","#E4002B","#D4E6F0","#244D62","#E4002B","#FFFFFF","#D4E6F0","Полярный белый, ледниковый голубой, гоночный красный. Чистота и контраст."),
        ("storm","Storm Matte · Safety","#E5E7E8","#25292C","#FF5F00","#25292C","#F4F5F5","#FF5F00","#201D19","#25292C","Штормовой серый, матовый чёрный, сигнальный оранжевый. Техническая индустриальная эстетика."),
        ("drench","Drench Editorial","#F3E8D9","#14283B","#A79D90","#F3E8D9","#14283B","#14283B","#FFF8EE","#F3E8D9","Архитектурная сетка, тонкие линии, тёплая бумага и типографика. Вдохновлено присланным референсом Drench."),
        ("bento","Forest Bento Box","#173C32","#C5F700","#F3F4EF","#173C32","#FFFFFF","#C5F700","#173C32","#A7CD61","Асимметричная сетка, природные фотографии, крупные карточки дел и лаймовый акцент."),
        ("natural","Natural Editorial","#E1E9DC","#273E34","#007C83","#273E34","#FFFFFF","#273E34","#FFFFFF","#C5D8BE","Текущий природный стиль. Спокойный и мягкий."),
        ("forest","Forest Volt","#173C32","#C5F700","#FAFBF5","#173C32","#FFFFFF","#C5F700","#173C32","#9CC45B","Лесной зелёный, лайм и молочный. Природа с современной энергией."),
        ("ocean","Ocean Ember","#0A1430","#0297DE","#FC734D","#0A1430","#FFFFFF","#FC734D","#0A1430","#0297DE","Глубокий синий, электрический голубой и коралл. Технологичный характер."),
        ("sapphire","Sapphire Jade","#0042AC","#00D3FB","#83FD80","#0042AC","#FFFFFF","#83FD80","#143527","#00D3FB","Сапфир, морская волна и неоновый нефрит. Самый смелый цифровой образ."),
        ("lagoon","Lagoon Coral","#007C83","#FDFDFE","#F36B50","#D7F1EE","#143F43","#F36B50","#153332","#FFFFFF","Фирменная бирюза, светлая основа и тёплый коралл. Баланс бренда и удобства.")
    ]
    @app.get("/appearance")
    def appearance():
        b='<div class="hero"><small>LEGREENGO · COLOR LAB</small><h1>13 вариантов оформления</h1><p>Выберите палитру и откройте настоящую главную страницу. Выбор сохраняется только в этом браузере; функции и данные остаются прежними.</p></div>'
        b+='<section class="card"><h2>Living System · 5 новых палитр</h2><p>Та же структура страниц, только другие цвета. Переключение доступно и на самих страницах.</p><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px">'+''.join('<article style="padding:10px;border:1px solid #DADDE1;border-radius:6px;background:#fff;color:#242830"><b>'+m.s(v[0])+'</b><div style="display:flex;gap:3px;margin:8px 0">'+''.join('<span style="display:block;flex:1;height:24px;border:1px solid #ddd;background:'+color+'"></span>' for color in v[1:6])+'</div><a href="/living/palette/'+key+'">Применить →</a></article>' for key,v in LIVING_PALETTES.items())+'</div><p><a href="/living/palette/original">Вернуть исходную Living</a></p></section>'
        b+='<div class="pet-theme-current">Текущий вариант: <b data-pet-theme-current>Oat Forest · Tomato</b></div><div class="pet-theme-grid">'
        for key,name,c1,c2,c3,bg,fg,btn,btext,glow,desc in THEMES:
            ratio=key in FLAGSHIP_KEYS
            b+='<article class="pet-theme-card" data-study="'+key+'"><div class="pet-theme-sample" style="background:'+bg+';color:'+fg+';--sample-glow:'+glow+'"><small>LEGREENGO.</small><strong>Большое счастье в маленьких лапках.</strong><i style="background:'+btn+';color:'+btext+'">Открыть мой мир →</i></div><h2>'+m.s(name)+'</h2><p>'+m.s(desc)+'</p><div class="'+("flag-palette" if ratio else "pet-theme-swatch")+'" aria-label="'+("Цветовая пропорция 60/30/10" if ratio else "Цветовая палитра")+'">'+''.join('<span style="background:'+c+'" title="'+c+'"></span>' for c in (c1,c2,c3))+'</div><a class="pet-theme-open" data-pet-theme-choice="'+key+'" href="/?theme='+key+'">Посмотреть на сайте →</a></article>'
        b+='</div>'+m.note("Оформление является визуальным экспериментом. Административная панель, 3D-планировщик и встроенные архивные демо-разделы не меняются.")+m.link("Вернуть Natural Editorial","/?theme=natural")
        return m.layout("Оформление · Color Lab",m.link("Девять структур · Structure Lab","/structure")+b)
    # Functional routes and current data only; the illustrative graphics are not product specifications.
    flag_drawings={
        "pet":'<path d="M22 33 91 5 139 31 70 60Z M22 33v35l48 27 69-28V31 M70 60v35 M32 47l28 15 M32 57l28 15 M32 67l20 12"/><path d="M91 20l22 12-29 12-22-12Z"/>',
        "vet":'<circle cx="80" cy="50" r="36"/><circle cx="80" cy="50" r="23"/><path d="M80 3v94 M33 50h94 M74 32h12v12h12v12H86v12H74V56H62V44h12Z"/>',
        "space":'<path d="M12 52 74 21 146 55 84 89Z M12 52V19L74 0l72 33v22 M74 0v21 M84 89V55l62-22 M12 19l72 36 M39 65V42l33-18 25 12v23L65 77 M39 42l26 13 32-19 M65 55v22"/><circle cx="116" cy="37" r="16"/><path d="M116 21v32 M100 37h32"/>',
        "club":'<circle cx="42" cy="34" r="17"/><circle cx="105" cy="34" r="17"/><path d="M11 83c0-25 16-37 31-37s31 12 31 37 M74 83c0-25 16-37 31-37s31 12 31 37"/>',
        "market":'<path d="M17 51 60 17 106 51v38H17Z M60 17l30-7 45 34v35l-29 10 M106 51l29-7 M44 89V68a16 16 0 0 1 32 0v21"/><circle cx="118" cy="22" r="17"/>'
    }
    def flagship_board(u):
        petlabel="Карточки, история и документы"
        if u and u["role"]=="buyer":
            with m.db() as c:
                count=c.execute("SELECT count(*) FROM pets WHERE uid=?",(u["id"],)).fetchone()[0]
            petlabel="Питомцы в вашем профиле: "+str(count)
        items=[
          ("pet","PET","Pet ID",petlabel,"/my-home?tab=pets"),
          ("vet","VET","Вет рядом","Врачи, клиники и запись на приём","/catalog?role=doctor"),
          ("space","SPACE","Моё пространство 3D","Проектируйте жилище питомца","/my-home"),
          ("club","CLUB","Клуб","Публикации и общение","/feed"),
          ("market","SHOP","Маркет","Каталог товаров и партнёров","/?view=directory")
        ]
        b='<section class="flagship-board" aria-label="Главные сервисы"><div class="flagship-heading"><h2>Ваш мир питомцев</h2><small>Пять основных сервисов</small></div>'
        for i,(key,ico,title,desc,url) in enumerate(items,1):
            b+='<a class="flag-card flag-'+key+'" href="'+url+'"><span class="flag-icon">'+m.icon(ico)+'</span><span class="flag-index">0'+str(i)+'</span><h3>'+m.s(title)+'</h3><p>'+m.s(desc)+'</p><span class="flag-arrow" aria-hidden="true">↗</span><svg class="flag-diagram" viewBox="0 0 160 100" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round" aria-hidden="true">'+flag_drawings[key]+'</svg></a>'
        b+='<article class="flag-feature"><div class="flag-feature-copy"><small>Моё пространство / 01</small><h3>Дом начинается с деталей.</h3><p>Подберите домики, колёса и модули для вашего проекта. Проверьте размеры в 3D-планировщике.</p><a href="/my-home">Открыть планировщик ↗</a></div><div class="flag-feature-art"><img src="/editorial-photo" loading="lazy" alt="Деревянное изделие LEGREENGO"></div></article>'
        b+='<details class="flag-hairline"><summary>Как устроен Pet ID · интерактивная схема</summary><div class="flag-hairline-body"><div class="flag-hairline-stage" data-pet-hairline aria-label="Иллюстрация картотеки Pet ID"><svg viewBox="0 0 160 100" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true">'+flag_drawings["pet"]+'</svg></div><div class="flag-hairline-copy"><h3>Профили в одной картотеке</h3><p>Демонстрационная изометрическая иллюстрация Hairline. Наведите указатель, чтобы раскрыть карточки. Она не показывает реальные личные данные.</p><a href="/my-home?tab=pets">Перейти к питомцам ↗</a></div></div></details></section>'
        return b
    def motion_page(legacy=False):
        return not legacy and not request.args.get("view") and request.path not in ("/my-home","/my-home/quick","/space") and not request.path.startswith("/my-home/")
    def add_motion(html):
        # Keep the original vanilla parallax as a fallback, but do not run two
        # animation engines on the same transform properties.
        start=html.find("const hero=document.querySelector('#hero'),layers=")
        if start>=0:
            end=html.find("</script>",start)
            if end>=0:
                html=html[:start]+"window.PET_NATIVE_HERO=function(){"+html[start:end]+"};"+html[end:]
        scripts='<script src="/motion/gsap.min.js"></script><script src="/motion/ScrollTrigger.min.js"></script><script src="/motion/lenis.min.js"></script><script src="/motion/pet-motion.js"></script><script>if(!window.PET_MOTION_READY){if(window.PET_NATIVE_HERO)window.PET_NATIVE_HERO();document.querySelectorAll("[data-pet-motion-toggle]").forEach(b=>b.hidden=true);}</script>'
        if "data-pet-hairline" in html:
            scripts+='<script src="/motion/pet-hairline.js" defer></script>'
        return html.replace("</body>",scripts+"</body>",1)
    styles="""<style>.pet-motion-toggle{display:block;width:100%;margin:12px 0 2px;background:#fff;color:#273e34;border:1px solid #d5e0d1;font-size:12px}.pet-motion-toggle[hidden]{display:none}.demotop{display:inline-flex;align-items:center;gap:5px;font-size:12px;font-weight:650;padding:7px 10px;border:1px solid #d5e0d1;background:#e8eee1;border-radius:10px;white-space:nowrap}.demo-role-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px}.demo-role-card{background:white;border:1px solid #dce5d8;border-radius:16px;padding:14px;min-width:0}.demo-role-card.selected{border:2px solid #007c83;background:#edf5ee}.demo-role-head{display:flex;align-items:center;gap:9px}.demo-role-head h2{font-size:16px;margin:0 0 3px}.demo-login{font-size:12px;margin:12px 0;color:#526459;overflow-wrap:anywhere}.demo-role-card button{width:100%;margin:0}.demo-strip{background:#e8eee1;padding:8px 12px;font-size:12px;display:flex;align-items:center;justify-content:space-between;gap:10px;border-radius:12px;margin-bottom:12px}.demo-strip a{font-weight:750;color:#007c83}.quickgrid{grid-template-columns:repeat(auto-fit,minmax(135px,1fr))}.demo-dashboard .sectionhead{margin:0 0 10px}.demo-metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:7px}.demo-metrics a{background:#e8eee1;border:1px solid #dce5d8;border-radius:12px;padding:12px;min-width:0}.demo-metrics a:nth-child(2){background:#e8efeb}.demo-metrics a:nth-child(3){background:#f0e7d7}.demo-metrics a:nth-child(4){background:#dceceb}.demo-metrics strong{display:block;font-size:25px;margin-top:3px}.demo-task-head,.demo-task-actions{display:flex;align-items:center;gap:6px;flex-wrap:wrap}.demo-task-head{margin-bottom:10px}.demo-task-actions form{margin:0}.demo-task h2{margin-bottom:5px}.demo-task p{font-size:13px;color:#526459}.task-priority{border-radius:8px;padding:4px 8px;font-size:11px;background:#edf0e9}.task-priority.high{background:#f2dfd9;color:#7c4038}.task-priority.low{background:#e6ecef;color:#455f70}@media(max-width:760px){.demo-metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.demo-metrics a{padding:9px}.demo-task-actions .btn,.demo-task-actions button{font-size:11px;padding:8px}}@media(max-width:760px){.demo-role-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}.demo-role-card{padding:10px}.demo-role-head{align-items:flex-start;flex-direction:column;gap:5px}.demo-role-head h2{font-size:13px}.demo-login{font-size:10px}.demo-role-card button{font-size:11px;padding:9px 5px}.demotop{font-size:11px;padding:6px}.demo-strip{font-size:11px}.quickgrid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:330px){.demo-role-grid{grid-template-columns:1fr}}</style>"""
    # Living is the public product default. Explicit classic/theme URLs remain an archive.
    # Living palettes: independent of the archived layouts and role permissions.
    # paper, soft, decorative, accent, ink, readable accent, muted, line
    LIVING_PALETTES={
        "nordic":("Nordic","#F7F8F9","#E4EAF0","#9EB8CE","#537B9A","#253746","#456B89","#526879","#CFD9E2"),
        "soft-modern":("Soft Modern","#FAF9F7","#EBE8F0","#B8B4D3","#777AA5","#303340","#62658F","#686879","#DCD8E5"),
        "fresh-organic":("Fresh Organic","#F8FAF7","#E5EEE7","#A6CBB7","#478C77","#203D35","#347661","#4F6A5D","#D0DED5"),
        "milk-ink":("Milk & Ink","#FCFBF8","#EAE7E1","#B9C9DD","#46678D","#242830","#46678D","#5D6673","#DADDE1"),
        "social":("Contemporary Social","#F8F9FC","#E8EDF8","#A7BAF1","#5C78D1","#272E42","#4964B8","#59647F","#D5DFF0"),
    }
    def living_palette_key():
        from flask import has_request_context
        key=request.cookies.get("pet_living_palette","original") if has_request_context() else "original"
        return key if key in LIVING_PALETTES else "original"
    @app.get("/living/palette/<key>")
    def living_palette_choose(key):
        if key!="original" and key not in LIVING_PALETTES:abort(404)
        response=redirect("/living")
        response.set_cookie("pet_living_palette",key,max_age=31536000,samesite="Lax",secure=request.is_secure,path="/")
        return response
    def living_palette_picker():
        selected=living_palette_key()
        options=[("original","Living · исходная")]+[(k,v[0]) for k,v in LIVING_PALETTES.items()]
        return '<div class="lp-picker"><label for="lp-select">Цветовая тема</label><select id="lp-select" aria-label="Цветовая тема">'+''.join('<option value="'+k+'"'+(' selected' if selected==k else '')+'>'+m.s(name)+'</option>' for k,name in options)+'</select><span class="lp-dots" aria-hidden="true"><i></i><i></i><i></i></span><a href="/appearance">Все варианты ↗</a></div>'
    def living_palette_assets():
        css="""
.lp-picker{display:flex;align-items:center;gap:8px 12px;flex-wrap:wrap;margin:0 0 14px;padding:8px 10px;border:1px solid var(--ls-line);background:var(--ls-surface);color:var(--ls-ink);border-radius:6px;font-size:12px}
.lp-picker label{font-weight:650;white-space:nowrap}.lp-picker select{flex:1;min-width:120px;max-width:230px;min-height:40px;padding:6px 10px;border:1px solid var(--ls-line);border-radius:4px;background:var(--ls-surface);color:var(--ls-ink);font:inherit;font-size:16px}.lp-picker a{color:var(--ls-accent);white-space:nowrap}.lp-dots{display:flex;gap:4px}.lp-dots i{width:12px;height:12px;border-radius:50%;background:var(--ls-soft);border:1px solid var(--ls-line)}.lp-dots i:nth-child(2){background:var(--lp-decor,var(--ls-accent))}.lp-dots i:nth-child(3){background:var(--ls-ink)}
@media(max-width:480px){.lp-picker{gap:6px;margin-bottom:10px;padding:6px 8px}.lp-picker select{max-width:none;min-width:0}.lp-picker .lp-dots{display:none}.lp-picker a{font-size:11px}}
"""
        for key,(name,paper,soft,decor,accent,ink,readable,muted,line) in LIVING_PALETTES.items():
            scope='html[data-living-system][data-living-palette="'+key+'"]'
            css+=scope+'{--ls-paper:'+paper+';--ls-ink:'+ink+';--ls-accent:'+readable+';--ls-muted:'+muted+';--ls-line:'+line+';--ls-surface:#FFFFFF;--ls-soft:'+soft+';--ls-on:#FFFFFF;--lp-decor:'+decor+';--lp-accent:'+accent+';--ink:var(--ls-ink);--paper:var(--ls-paper);--line:var(--ls-line);--sage:var(--ls-soft);--accent:var(--ls-accent);--muted:var(--ls-muted)}'
            css+=scope+' .lo-root{--lo-paper:var(--ls-paper);--lo-ink:var(--ls-ink);--lo-accent:var(--ls-accent);--lo-muted:var(--ls-muted);--lo-line:var(--ls-line);--lo-surface:var(--ls-surface);--lo-soft:var(--ls-soft);--lo-on:var(--ls-on)}'
            css+=scope+' .lo-identity h1 em{color:var(--lp-decor)}'+scope+' .lo-identity small,'+scope+' .lo-identity p,'+scope+' .lo-path small,'+scope+' .lo-path p,'+scope+' .lo-petfigure svg{color:var(--ls-soft)}'
            css+=scope+' .lo-scene-art{background:var(--ls-soft)}'+scope+' .lo-swatches div:first-child{background:var(--ls-paper)!important;color:var(--ls-ink)!important}'+scope+' .lo-swatches div:nth-child(2){background:var(--ls-ink)!important;color:var(--ls-on)!important}'+scope+' .lo-swatches div:nth-child(3){background:var(--ls-accent)!important;color:var(--ls-on)!important}'
        script="""<script>document.addEventListener("DOMContentLoaded",function(){var s=document.getElementById("lp-select");if(!s)return;s.addEventListener("change",function(){var k=s.value;document.cookie="pet_living_palette="+encodeURIComponent(k)+"; Path=/; Max-Age=31536000; SameSite=Lax"+(location.protocol==="https:"?"; Secure":"");document.documentElement.dataset.livingPalette=k;if(document.documentElement.dataset.livingSystem==="legacy")location.reload();});});</script>"""
        return '<style id="living-palette-css">'+css+'</style>'+script
    def living_archive():
        return request.path=="/appearance" or request.path.startswith("/structure") or (request.path=="/" and ("classic" in request.args or "theme" in request.args))
    def living_planner():
        return request.path=="/space" or request.path=="/my-home" or request.path.startswith("/my-home/")
    def habitat_section():
        # Only known non-canvas tabs get the complete section stylesheet.
        if request.path!="/my-home":return ""
        tab=request.args.get("tab","")
        return tab if tab in ("pets","shopping","projects") else "space"
    def living_context(u):
        urls=[("discover","Открытие"),("care","Забота"),("pro","Работа")]
        b='<div class="ls-context" aria-label="Living System"><a class="ls-home" href="/">legreengo.</a><div class="ls-contextlinks">'
        for key,label in urls:
            b+='<a href="/living/'+key+'">'+label+'</a>'
        b+='<a href="/structure/club">Клуб</a><a href="/structure/signal">Диалоги</a></div><a class="ls-system-link" href="/living/system">Living 1.1</a></div>'
        return b
    def living_legacy_style(html,white=False,design="editorial"):
        # srcdoc is already isolated by the original iframe sandbox. Add only a
        # constant stylesheet, preserving every attribute, script and sandbox flag.
        import html as html_lib
        css="/* Styling of the isolated original demo document; no script or storage changes. */\n:root{--ink:#203C32;--paper:#F3EEE3;--line:#C9CBBE;--sage:#E1E5D7;--accent:#B83C2A;--muted:#53685C;--bg:#F3EEE3;--surface:#FCF8F0;color-scheme:light}\nbody{background:#F3EEE3!important;color:#203C32;font-family:system-ui,-apple-system,\"Segoe UI\",sans-serif}\nh1,h2,h3{letter-spacing:-.025em;font-weight:600}h1{line-height:1.1}\n.card,.panel,.service,.tile,.box-card,.post,.profile-card,.dialog-card{background:#FCF8F0!important;border-color:#C9CBBE!important;border-radius:6px!important;box-shadow:none!important;color:#203C32}\ninput:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=color]),textarea,select{background:#FCF8F0;border-color:#C9CBBE;border-radius:4px;color:#203C32}\nbutton.primary,.btn.primary,.btn:not(.out):not(.secondary),button[type=submit]{background:#203C32;color:#FFF8EE;border-color:#203C32;border-radius:4px}\n.tag,.chip{background:#E1E5D7;color:#203C32;border-radius:3px}\n:focus-visible{outline:2px solid #B83C2A;outline-offset:3px}\n"
        if white:
            for old,new in (("#F3EEE3","#FFFFFF"),("#203C32","#20262D"),("#C9CBBE","#E8EDEF"),("#E1E5D7","#E5F7F7"),("#B83C2A","#00858C"),("#53685C","#657078"),("#FCF8F0","#FFFFFF"),("#FFF8EE","#FFFFFF")):
                css=css.replace(old,new)
        elif living_palette_key() in LIVING_PALETTES:
            _,paper,soft,decor,accent,ink,readable,muted,line=LIVING_PALETTES[living_palette_key()]
            for old,new in (("#F3EEE3",paper),("#203C32",ink),("#C9CBBE",line),("#E1E5D7",soft),("#B83C2A",readable),("#53685C",muted),("#FCF8F0","#FFFFFF"),("#FFF8EE","#FFFFFF")):
                css=css.replace(old,new)
        if white:
            radius="16px" if design=="world" else "20px"
            pad="14px" if design=="world" else "19px"
            css+="\nbody{background:"+("#fafcfc" if design=="world" else "#fff")+"!important}.card,.panel,.service,.tile,.box-card,.post,.profile-card,.dialog-card{border:1px solid #e9eef0!important;border-radius:"+radius+"!important;padding:"+pad+";box-shadow:0 3px 12px #25394305!important}button.primary,.btn.primary,.btn:not(.out):not(.secondary),button[type=submit]{background:#00858c!important;color:white!important;border-color:#00858c!important;border-radius:"+("12px" if design=="world" else "100px")+"}a{overflow-wrap:anywhere}input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=color]),textarea,select{max-width:100%;border-radius:12px;box-sizing:border-box}.tag,.chip{border-radius:100px;color:#007a81}img{max-width:100%;height:auto}@media(max-width:700px){.card,.panel,.post,.profile-card,.dialog-card{padding:12px!important}h1{font-size:clamp(25px,7vw,35px)!important}.tabs,.filters{display:flex;flex-wrap:wrap;gap:6px}}"
        def update(match):
            doc=html_lib.unescape(match.group(3))
            if "</head>" not in doc.lower() or 'id="living-legacy-style"' in doc:return match.group(0)
            end=doc.lower().index("</head>")
            doc=doc[:end]+'<style id="living-legacy-style">'+css+'</style>'+doc[end:]
            return match.group(1)+match.group(2)+html_lib.escape(doc,quote=True)+match.group(2)
        return re.sub(r'''(\bsrcdoc\s*=\s*)(["'])(.*?)\2''',update,html,flags=re.S|re.I)
    # One presentation preference for all public sections; data and sessions stay unchanged.
    def community_design():
        return "world" if request.cookies.get("pet_community_layout_v3","")=="world" else "editorial"
    @app.get("/community-design/<design>")
    def choose_community_design(design):
        from urllib.parse import urlsplit,unquote
        if design not in ("editorial","world"):abort(404)
        target=request.args.get("next","/")
        try:
            parts=urlsplit(target)
            decoded=unquote(parts.path)
            if (not target.startswith("/") or target.startswith("//") or parts.scheme or parts.netloc or
                not decoded.startswith("/") or decoded.startswith("//") or "\\" in decoded or
                any(ord(x)<32 or ord(x)==127 for x in target+decoded) or
                decoded.startswith(("/community-design/","/motion/","/static/",m.STAFF))):
                target="/"
        except ValueError:target="/"
        if target.split("?",1)[0] in ("/community-new/editorial","/community-new/world"):target="/"
        response=redirect(target,code=303)
        response.set_cookie("pet_community_layout_v3",design,max_age=31536000,samesite="Lax",secure=request.is_secure,path="/")
        return response
    # Navigation 3.3: the same five destinations on desktop and mobile.
    def community_home_route():
        return (request.path=="/" and not any(k in request.args for k in ("view","classic","theme"))) or request.path in ("/community-new/editorial","/community-new/world")
    def community_nav_enabled():
        return request.cookies.get("pet_community_layout_v3","")!="legacy" and not (request.path in ("/appearance","/structure") or request.path.startswith(("/living","/air")) or (request.path=="/" and ("classic" in request.args or "theme" in request.args)))
    def nav_primary():
        return [("home","GRID","Главная","/"),("services","GRID","Сервисы","/community-hub/services"),("club","CLUB","Клуб","/community-hub/club"),("chats","CHAT","Чаты","/structure/signal"),("profile","USER","Профиль","/community-hub/profile")]
    def nav_area():
        p=request.path;v=request.args.get("view","")
        if community_home_route():return "home"
        if p in ("/community-hub/club","/feed","/community-new/feed","/community-new/journal") or p.startswith(("/structure/club","/structure/journal","/community-editorial/article/","/community-editorial/event/")) or (p=="/" and v in ("events","academy")):return "club"
        if p.startswith("/structure/signal") or (p=="/" and v=="chat"):return "chats"
        if p.startswith(("/demo/","/demo-roles","/community-notifications","/community-help","/cabinet","/workspace","/id","/login","/register","/community-hub/profile","/community-hub/settings","/bookings")):return "profile"
        if p=="/my-home" and request.args.get("tab") in ("pets","shopping","projects"):return "profile"
        return "services"
    def nav_tools(u):
        if not u:return []
        rows=[("USER","Рабочий кабинет","/cabinet")]+list(m.QUICK.get(u["role"],[]))
        if demo_path():rows += [("EVENT","Мои дела","/demo/tasks"),("CLUB","Мои публикации","/demo/publications"),("CREATOR","Студия контента","/demo/studio")]
        seen=set();out=[]
        for ico,label,url in rows:
            if url in seen or ("(демо)" in label and not demo_path()):continue
            seen.add(url);out.append((ico,label,url))
        return out
    def nav_exact(url):
        from urllib.parse import urlsplit,parse_qs
        parts=urlsplit(url)
        if request.path!=parts.path:return False
        q=parse_qs(parts.query)
        if q:return all(request.args.getlist(k)==v for k,v in q.items())
        return not any(k in request.args for k in ("view","section","tab")) or parts.path in ("/demo/tasks","/demo/publications")
    def nav_link(ico,label,url,active=False,cls="lg-nav-link"):
        return '<a class="'+cls+(' lg-active' if active else '')+'" href="'+m.s(url)+'"'+(' aria-current="page"' if active else '')+'>'+m.icon(ico)+'<span>'+m.s(label)+'</span></a>'
    def nav_sidebar(u):
        area=nav_area()
        tools=nav_tools(u)
        selected=next((url for ico,label,url in tools if nav_exact(url)),None)
        settings=request.path=="/community-hub/settings"
        demo_selected=request.path=="/demo-roles"
        role_label=m.ROLEBRAND.get(u["role"],"Личный кабинет") if u else "Гость"
        b='<div class="lg-side"><div class="lg-side-identity">'+m.icon("USER")+'<div><b>'+m.s(role_label)+'</b><small>'+("Тестовый профиль" if u and demo_path() else "Личный кабинет" if u else "Сообщество LEGREENGO")+'</small></div></div><div class="lg-side-caption">Основное</div><nav class="lg-primary-nav" aria-label="Основное меню">'
        b+=''.join(primary_link(key,label,url,area==key and not selected and not settings and not demo_selected,"lg-nav-link") for key,ico,label,url in nav_primary())+'</nav>'
        if tools:
            b+='<div class="lg-side-caption">Мои инструменты</div><nav class="lg-role-nav" aria-label="Инструменты профиля">'+''.join(nav_link(ico,label,url,selected==url) for ico,label,url in tools)+'</nav>'
        b+='<div class="lg-side-caption">Управление</div><nav class="lg-settings-nav" aria-label="Управление">'+nav_link("GRID","Настройки оформления","/community-hub/settings",settings)
        if not u or demo_path():b+=nav_link("USER","Сменить роль" if u else "Демо-профили","/demo-roles",demo_selected)
        return b+'</nav></div>'
    # Shared five outline glyphs for desktop and mobile primary navigation.
    def primary_icon(key):
        shapes={
            "home":'<path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-8H9v8H4a1 1 0 0 1-1-1z"/>',
            "services":'<rect x="3" y="3" width="7" height="7" rx="1.2"/><rect x="14" y="3" width="7" height="7" rx="1.2"/><rect x="3" y="14" width="7" height="7" rx="1.2"/><rect x="14" y="14" width="7" height="7" rx="1.2"/>',
            "club":'<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.2a4 4 0 0 1 0 7.6"/>',
            "chats":'<path d="M21 11.5a9.5 9.5 0 0 1-9.5 9.5 9.7 9.7 0 0 1-4.1-.9L3 21l.9-4.4A9.5 9.5 0 1 1 21 11.5Z"/>',
            "profile":'<circle cx="12" cy="8" r="4"/><path d="M4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2"/>',
        }
        return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+shapes[key]+'</svg>'
    def primary_link(key,label,url,active,cls):
        return '<a class="'+cls+(' lg-active' if active else '')+'" data-lg-tab="'+key+'" href="'+m.s(url)+'"'+(' aria-current="page"' if active else '')+'>'+primary_icon(key)+'<span>'+m.s(label)+'</span></a>'
    def nav_mobile():
        area=nav_area()
        return '<nav class="lg-mobile-nav" aria-label="Основное меню">'+''.join(primary_link(key,"ID" if key=="profile" else label,url,area==key,"lg-mobile-item") for key,ico,label,url in nav_primary())+'</nav>'
    def demo_banner(u):
        return '<div class="demo-strip"><span>Демо · '+m.s(NAMES.get(u["role"],("",""))[1])+'</span><a href="/demo-roles">Сменить роль →</a></div>'
    def inner_header(u,current):
        # The existing desktop sidebar remains; the mobile menu exposes the same routes.
        # Native details works without the legacy menu script.
        items=[(ico,label,url) for key,ico,label,url in nav_primary()]
        items+=nav_tools(u)+[("VET","Vet AI","/vet-ai"),("GRID","Настройки оформления","/community-hub/settings")]
        if not current and not u:items.append(("USER","Демо-профили","/demo-roles"))
        seen=set();links=[]
        for ico,label,url in items:
            if url in seen:continue
            seen.add(url)
            links.append('<a href="'+m.s(url)+'">'+m.icon(ico)+'<span>'+m.s(label)+'</span></a>')
        bell='<a class="lg-header-bell" href="/community-notifications" aria-label="Уведомления" title="Уведомления"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/></svg></a>'
        menu='<details class="lg-header-menu"><summary aria-label="Все разделы"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M3 5h18M3 12h18M3 19h18"/></svg></summary><nav aria-label="Все разделы">'+''.join(links)+'</nav></details>'
        return '<div class="lg-shared-header">'+(demo_banner(u) if current else "")+'<div class="lg-header-row"><a class="lg-header-brand" href="/">Legreengo</a>'+bell+menu+'</div></div>'
    def community_sectionbar(title,u,design,planner=False):
        from urllib.parse import urlencode
        target=request.full_path.rstrip("?")
        toggles=''.join('<a href="/community-design/'+key+'?'+m.s(urlencode({"next":target}))+'"'+(' aria-current="true"' if key==design else '')+'>'+label+'</a>' for key,label in (("editorial","Сообщество"),("world","Мой мир")))
        search='' if planner else '<form class="lg-top-search" action="/structure/atlas" method="get"><input name="q" placeholder="Поиск по разделам…" aria-label="Поиск по разделам"><button type="submit" aria-label="Найти"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></svg></button></form>'
        return '<div class="lg-sectionbar"><div class="lg-crumb"><a href="/">'+primary_icon("home")+'Главная</a><span aria-hidden="true">/</span><span>'+m.s(title)+'</span></div>'+search+'<nav class="lg-switch" aria-label="Оформление ресурса">'+toggles+'</nav></div>'
    @app.get("/community-hub/<section>")
    def community_hub(section):
        u=m.fetchuser()
        if section=="profile" and u and u["role"] in NAMES:
            return render_role_cabinet(u)
        groups={
            "services":("Сервисы","Все возможности в одном месте",[("VET","Vet AI · Помощь питомцу","/vet-ai"),("EDU","Научная библиотека","/vet-ai/library"),("VET","Ветеринары","/catalog?role=doctor"),("CLINIC","Клиники","/catalog?role=clinic"),("BREED","Заводчики","/catalog?role=breeder"),("SPACE","3D-пространство","/my-home"),("SHOP","Маркет","/?view=directory"),("EDU","Академия","/?view=academy"),("LAB","Лаборатория","/structure/workshop"),("GRID","Карта сервисов","/structure/orbit")]),
            "club":("Клуб","Общение, знания и события",[("CLUB","Лента сообщества","/community-new/feed"),("CLUB","Обсуждения","/structure/club"),("EDU","Журнал","/structure/journal"),("VET","Советы специалистов","/structure/journal?edition=expert"),("EVENT","Мероприятия","/?view=events"),("CARE","Истории питомцев","/structure/club?filter=owners")]),
            "profile":("Профиль","Ваши сведения и рабочие инструменты",[("USER","Мой профиль","/demo/profile" if u and demo_path() else "/id")]+nav_tools(u)+[("GRID","Настройки оформления","/community-hub/settings")]),
            "settings":("Настройки оформления","Два дизайна, одна учётная запись",[("GRID","Сообщество","/community-design/editorial?next=/community-hub/settings"),("GRID","Мой мир","/community-design/world?next=/community-hub/settings"),("USER","Мой профиль","/id")]),
        }
        if section not in groups:abort(404)
        title,desc,rows=groups[section]
        if section=="profile" and (not u or demo_path()):rows.append(("USER","Сменить роль" if u else "Демо-профили","/demo-roles"))
        body='<section class="lg-hub"><h1>'+m.s(title)+'</h1><p>'+m.s(desc)+'</p><div class="lg-hub-grid">'+''.join(nav_link(ico,label,url,False,"lg-hub-card") for ico,label,url in rows)+'</div></section>'
        return m.layout(title,body)
    def layout(title,body,office=False,legacy=False):
        if office:
            return original_layout(title,body,office,legacy)
        u=m.fetchuser()
        current=bool(demo_path() and u)
        archive=living_archive()
        planner=living_planner()
        habitat=habitat_section()
        habitat_panel=habitat in ("pets","shopping","projects")
        living_body='data-living="' in body
        cw_body='class="cw-root"' in body
        explicit_archive=request.path in ("/appearance","/structure") or request.path.startswith(("/living","/air")) or (request.path=="/" and ("classic" in request.args or "theme" in request.args))
        unified=cw_body or (request.cookies.get("pet_community_layout_v3","")!="legacy" and not explicit_archive)
        design=community_design()
        if cw_body:
            match=re.search(r'data-cw-mode="(editorial|world)"',body)
            if match:design=match.group(1)
        new_white=unified and (not planner or habitat_panel)
        inner_nav=unified and not community_home_route()
        public_kind="planner" if planner else "legacy" if legacy or request.args.get("view") else "native"
        if unified and habitat=="pets":
            body='<section class="va-entry va-compact"><h2>Vet AI · Здоровье питомца</h2><p>Помощь по описанию состояния и научная библиотека.</p><a href="/vet-ai">Открыть помощника →</a></section>'+body
        if unified and (not cw_body or 'data-cw-mode="feed"' in body or 'data-cw-mode="journal"' in body):
            body=community_sectionbar(title,u,design,planner and not habitat_panel)+body
        elif not unified and not archive and not planner and not living_body:
            body=living_context(u)+body
        if not archive and not planner and not unified:
            body=living_palette_picker()+body
        if current:
            if request.path=="/" and not request.args.get("view") and archive:
                body=demo_dashboard(u)+body
            if not inner_nav:body=demo_banner(u)+body
        if request.path=="/" and not request.args.get("view") and archive and (not u or u["role"]=="buyer"):
            body=body.replace('<div class="bento">',flagship_board(u)+'<div class="bento">',1)
        html=original_layout(title,body,office,legacy)
        if request.path.startswith("/structure"):
            html=html.replace("</head>",'<link rel="stylesheet" href="/motion/pet-structure.css"></head>',1)
        if living_body or request.path.startswith("/living"):
            html=html.replace("</head>",'<link rel="stylesheet" href="/motion/pet-living.css"></head>',1)
        if not archive:
            role_style="pro" if u and u["role"]!="buyer" else "care" if u else "public"
            work=public_kind!="native" or role_style=="pro" or request.path.startswith(("/demo/","/cabinet","/workspace","/bookings","/id","/login"))
            attrs=' data-living-system="'+public_kind+'" data-living-role="'+role_style+'" data-living-scroll="'+("native" if work else "flow")+'"'
            attrs+=' data-living-palette="'+living_palette_key()+'"'
            html=html.replace("<html","<html"+attrs,1)
            html=html.replace("</head>",'<link rel="stylesheet" href="/motion/pet-living-global.css"></head>',1)
            if public_kind=="legacy":
                html=living_legacy_style(html,white=new_white,design=design)
            if not planner:
                html=html.replace("</head>",living_palette_assets()+"</head>",1)
        html=html.replace("</head>",styles+"</head>",1).replace("COMMUNITY · 0.8</small>","COMMUNITY · 1.1.0</small>",1)
        if not unified:
            html=html.replace('<a class="idtop" href="/id"', '<a class="demotop" href="/demo-roles">'+("Сменить роль" if current else "Демо")+'</a><a class="idtop" href="/id"',1)
        if motion_page(legacy):
            html=add_motion(html)
            html=html.replace("</head>",'<link rel="stylesheet" href="/motion/lenis.css">'+('<link rel="stylesheet" href="/motion/pet-themes.css"><script src="/motion/pet-themes.js"></script>' if archive and not unified else "")+"</head>",1)
            if archive and not unified:
                html=html.replace('<a class="idtop" href="/id"','<a class="pet-theme-link" href="/appearance" aria-label="Оформление"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M12 3a9 9 0 1 0 0 18h1a2 2 0 0 0 1.5-3.3c-.8-.9-.2-2.7 1.3-2.7H18a3 3 0 0 0 3-3c0-5-4-9-9-9Z"/><circle cx="7.5" cy="10" r="1"/><circle cx="11" cy="6.8" r="1"/><circle cx="16" cy="8" r="1"/></svg><span>Цвет</span></a><a class="idtop" href="/id"',1)
        if new_white:
            html=html.replace("<html",'<html data-community-brand="white"',1)
            html=html.replace("</head>",'<link rel="stylesheet" href="/motion/pet-community-white.css?v=3.4.5"></head>',1)
        if unified:
            scope="planner" if planner and not habitat_panel else "home" if cw_body and not inner_nav else "section"
            html=html.replace("<html",'<html data-community-design="'+design+'" data-community-scope="'+scope+'"'+(' data-lg-habitat="'+habitat+'"' if habitat else ""),1)
            html=html.replace("</head>",'<link rel="stylesheet" href="/motion/pet-community-unified.css?v=3.5"></head>',1)
            if inner_nav:
                html=html.replace("<html",'<html data-lg-navigation="inner"',1)
                # Retain native elements for existing JS hooks, but remove their visual
                # and keyboard-accessible duplicate controls from the new public shell.
                def header_update(match):
                    return match.group(1)+inner_header(u,current)+'<div class="lg-native-header" hidden inert aria-hidden="true">'+match.group(2)+'</div>'+match.group(3)
                html,n=re.subn(r"(<header\b[^>]*>)(.*?)(</header>)",header_update,html,count=1,flags=re.S|re.I)
                if n:html=html.replace("<html",'<html data-lg-header="shared"',1)
            html=html.replace("<html",'<html data-lg-dock="unified"',1)
            html=html.replace("</body>",nav_mobile()+"</body>",1)
        return html
    m.layout=layout
    def navigation(u,office):
        html=original_navigation(u,office)
        if not office:
            if community_nav_enabled() and not community_home_route():
                replacement,n=re.subn(r"(<aside\b[^>]*>).*?(</aside>)",lambda match:match.group(1)+nav_sidebar(u)+match.group(2),html,count=1,flags=re.S|re.I)
                if n:return replacement
            # Archived layouts retain their original navigation.
            if demo_path() and u:
                personal=m.navitem("USER","Мой профиль","/demo/profile")+m.navitem("EVENT","Мои дела","/demo/tasks")+m.navitem("CLUB","Мои публикации","/demo/publications")
                html=html.replace('<div class="navcaption">',personal+'<div class="navcaption">',1)
            html=html.replace("</aside>",m.navitem("USER","Демо · Сменить роль" if demo_path() else "Демо-профили","/demo-roles")+(m.navitem("GRID","Новое оформление · White","/community-new/feed")+m.navitem("PET","Living System · 1.0","/living")+m.navitem("GRID","Структура · Structure Lab","/structure")+m.navitem("GRID","Оформление · Color Lab","/appearance") if motion_page() else "")+('<button type="button" class="pet-motion-toggle out" data-pet-motion-toggle aria-pressed="true">Эффекты: вкл.</button>' if motion_page() else "")+"</aside>",1)
        return html
    m.navigation=navigation
    def identity():
        u=m.fetchuser()
        if u and u["role"] in NAMES:
            if request.method=="GET" and not request.args:
                return render_role_cabinet(u)
            if demo_path():
                return redirect("/demo/profile?edit=1" if request.args.get("edit")=="1" else "/demo/profile")
        elif demo_path() and u:
            return redirect("/demo/profile")
        html=original_identity()
        if isinstance(html,str):
            html=html.replace('<div class="idcenter">','<div class="idcenter"><div class="demo-strip"><span>Посмотрите все типы кабинетов</span><a href="/demo-roles">Открыть демо →</a></div>',1)
        return html
    app.view_functions["identity"]=identity
    def home():
        if not request.args.get("view") and not living_archive():
            u=m.fetchuser()
            shell="care" if u and u["role"]=="buyer" else "pro" if u else "discover"
            selected=request.cookies.get("pet_community_layout_v3","")
            if selected in ("editorial","feed","world","journal"):
                return white_render(selected)
            if selected!="legacy":
                return white_render("editorial")
            return app.view_functions["living_page"](shell)
        html=original_home()
        if isinstance(html,str) and not request.args.get("view") and not m.fetchuser():
            html=html.replace('<div class="home-actions">','<div class="home-actions">'+m.link("Все демо-профили","/demo-roles",""),1)
        return html
    app.view_functions["home"]=home
    from pet_structure import install as install_structure
    install_structure(m,demo_path,task_counts,enter)
    from pet_living import install as install_living
    install_living(m,demo_path,task_counts,enter)
    from pet_community_white import install as install_white
    white_render=install_white(m,demo_path,task_counts,enter)
    from pet_role_cabinet import install as install_role_cabinet
    render_role_cabinet=install_role_cabinet(m,demo_path,demo_user,task_counts)
    from pet_vet_ai import install as install_vet_ai
    m.vet_ai_card=install_vet_ai(m)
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
                    cl.get("/community-design/editorial",base_url=m.ORIGIN)
                    t=token("/demo-roles")
                    r=cl.post("/demo-roles",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"role":role,"csrf":t})
                    assert r.status_code==302,(role,r.status_code)
                    r=cl.get("/",base_url=m.ORIGIN)
                    h=r.get_data(as_text=True)
                    assert r.status_code==200 and "Сменить роль" in h and m.ROLEBRAND[role] in h
                    profile_page=cl.get("/demo/publications",base_url=m.ORIGIN).get_data(as_text=True)
                    assert DEMO_EXTRA[role]["posts"][0] in profile_page,role
                    task_page=cl.get("/demo/tasks",base_url=m.ORIGIN).get_data(as_text=True)
                    assert DEMO_EXTRA[role]["tasks"][0][0] in task_page,role
                    assert ('data-living="care"' if role=="buyer" else 'data-living="pro"') in h
                    assert 'data-cw-mode="editorial"' in h and 'class="cw-menu"' in h,role
                    assert 'data-ed-role="'+role+'"' in h and "Ваши инструменты" in h and "3D-пространство" in h,role
                    for block in ("Истории владельцев","Рекомендации специалистов","Журнал","Мероприятия","Клубные обсуждения","Новинки LEGREENGO"):
                        assert block in h,(role,block)
                    assert "Как выбрать колесо для хомяка" in h and "Нормальный вес для сирийского хомяка?" in h,role
                    if role!="buyer":assert "cw-role-card" in h,role
                    assert "/motion/pet-living-global.css" in h
                    for _,_,url in m.QUICK[role]:
                        assert cl.get(url,base_url=m.ORIGIN).status_code in (200,302),(role,url)
                # Browser form opened before a worker restart: valid signed CSRF,
                # expired sandbox id, explicit selected role must survive the POST.
                expired_client=app.test_client()
                before=expired_client.get("/demo-roles",base_url=m.ORIGIN)
                expired_csrf=re.search(r'name="csrf" value="([^"]+)"',before.get_data(as_text=True)).group(1)
                with expired_client.session_transaction(base_url=m.ORIGIN) as old_session:
                    old_session["demo_key"]="0"*32
                    old_session["uid"]=1
                bad=expired_client.post("/demo-roles",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"role":"doctor","csrf":"invalid"})
                assert bad.status_code==403,bad.status_code
                before=expired_client.get("/demo-roles",base_url=m.ORIGIN)
                expired_csrf=re.search(r'name="csrf" value="([^"]+)"',before.get_data(as_text=True)).group(1)
                with expired_client.session_transaction(base_url=m.ORIGIN) as old_session:
                    old_session["demo_key"]="0"*32
                    old_session["uid"]=1
                switched=expired_client.post("/demo-roles",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"role":"doctor","csrf":expired_csrf})
                assert switched.status_code==302,switched.status_code
                assert "no-store" in switched.headers.get("Cache-Control","")
                expired_home=expired_client.get("/",base_url=m.ORIGIN)
                assert m.ROLEBRAND["doctor"] in expired_home.get_data(as_text=True)
                assert "no-store" in expired_home.headers.get("Cache-Control","")
                for role in NAMES:
                    switch(role)
                    page=cl.get("/demo/tasks",base_url=m.ORIGIN)
                    assert page.status_code==200 and TASK_DATA[role][0][0] in page.get_data(as_text=True)
                    assert 'data-living-system="native"' in page.get_data(as_text=True)
                    page=cl.get("/demo/publications",base_url=m.ORIGIN)
                    assert page.status_code==200 and PUBLICATIONS[role][0] in page.get_data(as_text=True)
                    page=cl.get("/demo/profile?edit=1",base_url=m.ORIGIN)
                    assert page.status_code==200 and PROFILE_DATA[role][0] in page.get_data(as_text=True)
                    assert 'data-living-system="native"' in page.get_data(as_text=True)
                with cl.session_transaction(base_url=m.ORIGIN) as demo_session:
                    test_key=demo_session["demo_key"]
                with sqlite3.connect(str(root/(test_key+".sqlite3"))) as fixture_db:
                    for table,expected in (("users",7),("demo_tasks",56),("posts",41),("services",25),("bookings",24),("sl_messages",42),("sl_comments",41),("habitat_projects",2)):
                        actual=fixture_db.execute("SELECT count(*) FROM "+table).fetchone()[0]
                        assert actual==expected,(table,actual,expected)
                    for role in NAMES:
                        uid=fixture_db.execute("SELECT id FROM users WHERE role=?",(role,)).fetchone()[0]
                        for kind in dict(m.WORK[role]):
                            if kind!="services":assert fixture_db.execute("SELECT 1 FROM records WHERE uid=? AND kind=?",(uid,kind)).fetchone(),(role,kind)
                switch("buyer")
                t=token("/demo/tasks")
                assert cl.post("/demo/tasks/1/status",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"csrf":t,"status":"done"}).status_code==302
                assert TASK_DATA["buyer"][0][0] in cl.get("/demo/tasks?filter=done",base_url=m.ORIGIN).get_data(as_text=True)
                assert cl.post("/demo/tasks/new",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"csrf":t,"title":"Новое тестовое дело","body":"Проверка","due":date.today().isoformat(),"priority":"normal","status":"open"}).status_code==302
                switch("doctor")
                t=token("/demo/tasks")
                assert cl.post("/demo/tasks/1/status",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"csrf":t,"status":"open"}).status_code==404
                switch("buyer")
                assert "Новое тестовое дело" in cl.get("/demo/tasks",base_url=m.ORIGIN).get_data(as_text=True)
                t=token("/demo/publications")
                assert cl.post("/demo/publications",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"csrf":t,"body":"Проверочная публикация 082"}).status_code==302
                switch("clinic")
                assert "Проверочная публикация 082" in cl.get("/feed",base_url=m.ORIGIN).get_data(as_text=True)
                assert "Проверочная публикация 082" not in cl.get("/demo/publications",base_url=m.ORIGIN).get_data(as_text=True)
                switch("buyer")
                assert "Персик" in cl.get("/my-home?tab=pets",base_url=m.ORIGIN).get_data(as_text=True)
                assert "Дом Персика" in cl.get("/my-home?tab=projects",base_url=m.ORIGIN).get_data(as_text=True)
                assert "Первичная консультация" in cl.get("/catalog?role=doctor",base_url=m.ORIGIN).get_data(as_text=True)
                assert cl.get(m.STAFF+"/habitat",base_url=m.ORIGIN).status_code==403
                other=app.test_client()
                for name,marker in [("gsap.min.js",b"GSAP 3.15.1"),("ScrollTrigger.min.js",b"ScrollTrigger 3.15.1"),("pet-motion.js",b"PET_MOTION_READY")]:
                    asset=other.get("/motion/"+name,base_url=m.ORIGIN)
                    assert asset.status_code==200 and marker in asset.data,(name,asset.status_code)
                default_page=other.get("/",base_url=m.ORIGIN).get_data(as_text=True)
                assert 'data-living="discover"' in default_page and 'data-living-system="native"' in default_page
                assert 'data-cw-mode="editorial"' in default_page and 'data-community-brand="white"' in default_page
                page=other.get("/?classic=1",base_url=m.ORIGIN).get_data(as_text=True)
                assert "/motion/gsap.min.js" in page and "window.PET_NATIVE_HERO=function()" in page
                assert "/motion/pet-motion.js" not in other.get("/my-home",base_url=m.ORIGIN).get_data(as_text=True)
                assert "/motion/lenis.min.js" in page and "/motion/lenis.css" in page
                assert other.get("/motion/lenis.min.js",base_url=m.ORIGIN).status_code==200
                assert b"Lenis" in other.get("/motion/lenis.min.js",base_url=m.ORIGIN).data
                assert other.get("/motion/lenis.css",base_url=m.ORIGIN).mimetype=="text/css"
                assert "/motion/lenis.min.js" not in other.get("/my-home",base_url=m.ORIGIN).get_data(as_text=True)
                assert other.get("/motion/not-allowed.js",base_url=m.ORIGIN).status_code==404
                lab=other.get("/appearance",base_url=m.ORIGIN)
                assert lab.status_code==200 and all(name in lab.get_data(as_text=True) for name in ("Natural Editorial","Forest Volt","Ocean Ember","Sapphire Jade","Lagoon Coral","Forest Bento Box","Drench Editorial"))
                assert other.get("/motion/pet-themes.css",base_url=m.ORIGIN).mimetype=="text/css"
                assert other.get("/motion/pet-themes.js",base_url=m.ORIGIN).status_code==200
                assert "/motion/pet-themes.js" in other.get("/?theme=forest",base_url=m.ORIGIN).get_data(as_text=True)
                assert "/motion/pet-themes.js" in other.get("/?theme=bento",base_url=m.ORIGIN).get_data(as_text=True)
                assert b'data-pet-theme="bento"' in other.get("/motion/pet-themes.css",base_url=m.ORIGIN).data
                assert b'data-pet-theme="drench"' in other.get("/motion/pet-themes.css",base_url=m.ORIGIN).data
                assert b'drench:"Drench Editorial"' in other.get("/motion/pet-themes.js",base_url=m.ORIGIN).data
                assert other.get("/?theme=drench",base_url=m.ORIGIN).status_code==200
                assert 'href="/?theme=drench"' in lab.get_data(as_text=True)
                for key in FLAGSHIP_KEYS:
                    assert 'href="/?theme='+key+'"' in lab.get_data(as_text=True)
                    assert other.get("/?theme="+key,base_url=m.ORIGIN).status_code==200
                assert "flagship-board" in page and "data-pet-hairline" in page
                for asset in ("hairline-kernel.js","hairline-riffle.js","pet-hairline.js"):
                    assert other.get("/motion/"+asset,base_url=m.ORIGIN).status_code==200
                planner_html=other.get("/my-home",base_url=m.ORIGIN).get_data(as_text=True)
                assert "/motion/pet-themes.js" not in planner_html
                assert 'data-living-system="planner"' in planner_html
                assert "/motion/pet-living-global.css" in planner_html
                assert other.get("/motion/pet-living-global.css",base_url=m.ORIGIN).mimetype=="text/css"
                for url in ("/id","/feed","/catalog?role=doctor","/demo-roles"):
                    native=other.get(url,base_url=m.ORIGIN)
                    assert native.status_code in (200,302),(url,native.status_code)
                    if native.status_code==200:
                        assert 'data-living-system="native"' in native.get_data(as_text=True),url
                        assert 'data-community-brand="white"' in native.get_data(as_text=True),url
                # Synthetic iframe check: keep sandbox flags and exact script contents.
                test_iframe='<iframe sandbox="allow-scripts" srcdoc="&lt;html&gt;&lt;head&gt;&lt;/head&gt;&lt;body&gt;&lt;script&gt;var x=1;&lt;/script&gt;&lt;/body&gt;&lt;/html&gt;"></iframe>'
                styled=living_legacy_style(test_iframe)
                assert 'sandbox="allow-scripts"' in styled and "living-legacy-style" in styled and "var x=1;" in styled
                assert "Первичная консультация" not in other.get("/catalog?role=doctor",base_url=m.ORIGIN).get_data(as_text=True)
                assert other.post("/demo-roles",base_url=m.ORIGIN,data={"role":"doctor"}).status_code==403
                assert other.get("/demo/tasks",base_url=m.ORIGIN).status_code==403
                for mode in ("club","life","studio","journal","signal","orbit","atlas","dispatch","workshop"):
                    assert other.get("/structure/"+mode,base_url=m.ORIGIN).status_code==200
                assert other.get("/structure",base_url=m.ORIGIN).status_code==200
                white_client=app.test_client()
                for mode in ("editorial","feed","world","journal"):
                    white_page=white_client.get("/community-new/"+mode,base_url=m.ORIGIN)
                    assert white_page.status_code==200 and 'data-cw-mode="'+mode+'"' in white_page.get_data(as_text=True),mode
                    assert '/motion/pet-community-white.css' in white_page.get_data(as_text=True)
                # The feed and journal are sections; visiting them must not replace the global design.
                assert 'data-cw-mode="world"' in white_client.get("/",base_url=m.ORIGIN).get_data(as_text=True)
                assert white_client.get("/motion/pet-community-white.css",base_url=m.ORIGIN).mimetype=="text/css"
                assert white_client.get("/motion/pet-community-unified.css",base_url=m.ORIGIN).mimetype=="text/css"
                assert white_client.get("/community-design/invalid",base_url=m.ORIGIN).status_code==404
                for target in ("https://example.invalid","//example.invalid","/%2fexample.invalid","/\\example.invalid"):
                    bad=white_client.get("/community-design/world",query_string={"next":target},base_url=m.ORIGIN)
                    assert bad.status_code==303 and bad.headers["Location"]=="/",target
                for design in ("world","editorial"):
                    page=white_client.get("/community-design/"+design,query_string={"next":"/catalog?role=doctor"},base_url=m.ORIGIN)
                    assert page.status_code==303 and page.headers["Location"]=="/catalog?role=doctor"
                    for url in ("/catalog?role=doctor","/feed","/community-new/feed","/community-new/journal","/structure/club","/structure/life","/structure/studio","/structure/journal","/structure/signal","/structure/orbit","/structure/atlas?q=3D","/structure/dispatch","/structure/workshop","/?view=directory","/?view=events","/?view=academy","/?view=chat","/community-editorial/article/wheel","/community-editorial/event/live","/demo-roles"):
                        page=white_client.get(url,base_url=m.ORIGIN)
                        assert page.status_code==200,(design,url,page.status_code)
                        h=page.get_data(as_text=True)
                        assert 'data-community-design="'+design+'"' in h and 'class="lg-sectionbar"' in h and "pet-community-unified.css?v=3.5" in h,(design,url)
                        assert 'class="lg-sectionnav"' not in h and 'class="lg-mobile-nav"' in h,(design,url)
                        assert 'class="lg-primary-nav"' in h,(design,url)
                        assert 'data-lg-header="shared"' in h and h.count('class="lg-shared-header"')==1,(design,url)
                        assert 'class="lg-native-header" hidden inert aria-hidden="true"' in h,(design,url)
                        assert 'class="lg-header-bell"' in h and 'class="demotop"' not in h,(design,url)
                    h=white_client.get("/my-home",base_url=m.ORIGIN).get_data(as_text=True)
                    assert 'data-community-scope="planner"' in h and 'data-community-design="'+design+'"' in h
                    assert "/motion/pet-community-white.css" not in h and "/motion/pet-motion.js" not in h
                    assert 'data-cw-mode="'+design+'"' in white_client.get("/",base_url=m.ORIGIN).get_data(as_text=True)
                    for section in ("services","club","profile","settings"):
                        h=white_client.get("/community-hub/"+section,base_url=m.ORIGIN).get_data(as_text=True)
                        assert 'class="lg-hub-grid"' in h and 'class="lg-primary-nav"' in h,section
                    assert 'class="lg-sectionbar"' not in white_client.get("/",base_url=m.ORIGIN).get_data(as_text=True)
                assert 'data-community-design=' not in white_client.get("/appearance",base_url=m.ORIGIN).get_data(as_text=True)
                for name in ("hero","habitat"):
                    art=white_client.get("/community-art/"+name,base_url=m.ORIGIN)
                    assert art.status_code==200 and art.mimetype=="image/webp" and art.data[:4]==b"RIFF" and art.data[8:12]==b"WEBP",name
                assert white_client.get("/community-art/not-allowed",base_url=m.ORIGIN).status_code==404
                for name in ("editorial-hero","story","expert","wheel","food","house","avatar","community-avatars"):
                    art=white_client.get("/community-editorial/art/"+name,base_url=m.ORIGIN)
                    assert art.status_code==200 and art.mimetype=="image/webp" and art.data[:4]==b"RIFF" and art.data[8:12]==b"WEBP",name
                for slide in ("1","2","3"):
                    page=white_client.get("/community-new/editorial?slide="+slide,base_url=m.ORIGIN)
                    assert page.status_code==200 and 'ed-slide-'+slide in page.get_data(as_text=True),slide
                for slug in ("wheel","food","house"):
                    assert white_client.get("/community-editorial/article/"+slug,base_url=m.ORIGIN).status_code==200,slug
                for slug in ("live","photo"):
                    assert white_client.get("/community-editorial/event/"+slug,base_url=m.ORIGIN).status_code==200,slug
                assert white_client.get("/community-new/legacy",base_url=m.ORIGIN).status_code==302
                assert 'class="lo-root' in white_client.get("/",base_url=m.ORIGIN).get_data(as_text=True)
                for shell in ("discover","care","pro","system"):
                    assert other.get("/living/"+shell,base_url=m.ORIGIN).status_code==200
                for shell in ("discover","care","pro"):
                    air=other.get("/air/"+shell,base_url=m.ORIGIN)
                    assert air.status_code==200 and 'class="air-root"' in air.get_data(as_text=True),shell
                assert other.get("/motion/pet-living.css",base_url=m.ORIGIN).mimetype=="text/css"
                assert "Найти врача" in other.get("/living/discover?intent=help",base_url=m.ORIGIN).get_data(as_text=True)
                assert other.post("/living/task/1",base_url=m.ORIGIN,data={"shell":"care","status":"done"}).status_code==403
                assert other.get("/motion/pet-structure.css",base_url=m.ORIGIN).mimetype=="text/css"
                assert other.post("/structure/publish",base_url=m.ORIGIN,data={"body":"not allowed"}).status_code==403
                switch("buyer")
                assert "Персик" in cl.get("/structure/life",base_url=m.ORIGIN).get_data(as_text=True)
                assert "Персик" in cl.get("/living/care",base_url=m.ORIGIN).get_data(as_text=True)
                assert "Персик" in cl.get("/air/care",base_url=m.ORIGIN).get_data(as_text=True)
                assert "Персик" in cl.get("/",base_url=m.ORIGIN).get_data(as_text=True)
                t=token("/living/care")
                assert cl.post("/living/task/1",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"csrf":t,"shell":"care","status":"done"}).status_code==302
                assert "Проверочная публикация 082" in cl.get("/structure/club",base_url=m.ORIGIN).get_data(as_text=True)
                assert cl.get("/structure/studio",base_url=m.ORIGIN).status_code==200
                t=token("/structure/studio")
                assert cl.post("/structure/task/1",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"csrf":t,"mode":"studio","status":"done"}).status_code==302
                switch("doctor")
                t=token("/structure/studio")
                assert cl.post("/structure/task/1",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"csrf":t,"mode":"studio","status":"open"}).status_code==404
                assert "Найдено переходов:" in cl.get("/structure/atlas?q=3D",base_url=m.ORIGIN).get_data(as_text=True)
                assert cl.get("/structure/dispatch",base_url=m.ORIGIN).status_code==200
                assert "Открыть 3D" in cl.get("/structure/workshop",base_url=m.ORIGIN).get_data(as_text=True)
                assert "Расписание" in cl.get("/structure/studio",base_url=m.ORIGIN).get_data(as_text=True)
                assert "Расписание" in cl.get("/living/pro",base_url=m.ORIGIN).get_data(as_text=True)
                assert "Расписание" in cl.get("/air/pro",base_url=m.ORIGIN).get_data(as_text=True)
                t=token("/living/pro")
                assert cl.post("/living/task/1",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"csrf":t,"shell":"pro","status":"open"}).status_code==404
                assert cl.get("/structure/journal?edition=expert",base_url=m.ORIGIN).status_code==200
                assert "3D-планировщик" in cl.get("/structure/orbit?zone=habitat",base_url=m.ORIGIN).get_data(as_text=True)
                assert cl.get("/structure/signal",base_url=m.ORIGIN).status_code==200
                # The test client holds the sandbox cookie; query identifiers through HTML.
                import re as _re
                signal_page=cl.get("/structure/signal",base_url=m.ORIGIN).get_data(as_text=True)
                peer=_re.search(r'name="peer" value="(\d+)"',signal_page)
                assert peer
                t=token("/structure/signal")
                assert cl.post("/structure/signal/send",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"csrf":t,"peer":peer.group(1),"body":"Проверка диалога 092"}).status_code==302
                assert "Проверка диалога 092" in cl.get("/structure/signal?peer="+peer.group(1),base_url=m.ORIGIN).get_data(as_text=True)
                assert other.post("/structure/signal/send",base_url=m.ORIGIN,data={"peer":"1","body":"blocked"}).status_code==403
                with real_db() as c:
                    assert c.execute("SELECT count(*) FROM users").fetchone()[0]==0
                t=token("/login?role=doctor")
                assert cl.post("/login",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"role":"doctor","login":"demo_doctor","password":DEMO_PASSWORD,"csrf":t}).status_code==302
                # Comparison must preserve the identity, sandbox and selected layout across all roles.
                for role in NAMES:
                    world_page=cl.get("/community-new/world",base_url=m.ORIGIN)
                    assert world_page.status_code==200 and 'class="cw-compare"' in world_page.get_data(as_text=True)
                    t=token("/demo-roles")
                    assert cl.post("/demo-roles",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"role":role,"csrf":t}).status_code==302
                    world_home=cl.get("/",base_url=m.ORIGIN).get_data(as_text=True)
                    assert 'data-cw-mode="world"' in world_home and m.ROLEBRAND[role] in world_home,role
                    for url in ("/demo/profile","/demo/tasks","/demo/publications","/bookings"):
                        page=cl.get(url,base_url=m.ORIGIN)
                        assert page.status_code==200 and 'data-community-design="world"' in page.get_data(as_text=True), (role,url,page.status_code)
                    for url in ("/demo/profile?edit=1","/demo/tasks","/demo/publications"):
                        assert 'class="lg-content-grid' in cl.get(url,base_url=m.ORIGIN).get_data(as_text=True),(role,url)
                    with cl.session_transaction(base_url=m.ORIGIN) as sess:
                        before=(sess["demo_key"],sess["uid"])
                    editorial_page=cl.get("/community-new/editorial",base_url=m.ORIGIN)
                    eh=editorial_page.get_data(as_text=True)
                    assert editorial_page.status_code==200 and 'class="cw-compare"' in eh and 'data-ed-role="'+role+'"' in eh and '/community-editorial/art/community-avatars' in eh,role
                    with cl.session_transaction(base_url=m.ORIGIN) as sess:
                        assert (sess["demo_key"],sess["uid"])==before,role
                    assert 'data-cw-mode="editorial"' in cl.get("/",base_url=m.ORIGIN).get_data(as_text=True)
                    for url in ("/demo/profile","/demo/tasks","/demo/publications","/bookings"):
                        page=cl.get(url,base_url=m.ORIGIN)
                        assert page.status_code==200 and 'data-community-design="editorial"' in page.get_data(as_text=True), (role,url,page.status_code)
                for role in NAMES:
                    switch(role)
                    for url in ("/demo/profile","/demo/tasks","/demo/publications","/community-hub/profile"):
                        h=cl.get(url,base_url=m.ORIGIN).get_data(as_text=True)
                        assert 'class="lg-primary-nav"' in h and 'class="lg-mobile-nav"' in h,(role,url)
                        assert h.count('class="lg-nav-link lg-active"')==1,(role,url)
                        assert 'class="lg-sectionnav"' not in h,(role,url)
                        for _,_,tool in m.QUICK[role]:assert m.s(tool) in h,(role,url,tool)
                # Each of the personal habitat tabs must inherit both designs, without
                # loading animation engines or changing the planner route or its state.
                switch("buyer")
                for design in ("editorial","world"):
                    cl.get("/community-design/"+design,query_string={"next":"/my-home?tab=pets"},base_url=m.ORIGIN)
                    for tab in ("pets","shopping","projects"):
                        page=cl.get("/my-home?tab="+tab,base_url=m.ORIGIN)
                        h=page.get_data(as_text=True)
                        assert page.status_code==200 and 'data-lg-habitat="'+tab+'"' in h,(design,tab)
                        assert 'data-community-scope="section"' in h and 'data-community-design="'+design+'"' in h,(design,tab)
                        assert "/motion/pet-community-white.css?v=3.4.5" in h and "/motion/pet-community-unified.css?v=3.5" in h
                        assert "/motion/pet-motion.js" not in h and "/motion/lenis.min.js" not in h,(design,tab)
                        assert 'class="lg-primary-nav"' in h and 'class="lg-mobile-nav"' in h
                    h=cl.get("/my-home",base_url=m.ORIGIN).get_data(as_text=True)
                    assert 'data-lg-habitat="space"' in h and 'data-community-scope="planner"' in h
                    assert 'data-community-design="'+design+'"' in h and "/motion/pet-community-white.css" not in h and "/motion/pet-motion.js" not in h
                    assert "Персик" in cl.get("/my-home?tab=pets",base_url=m.ORIGIN).get_data(as_text=True)
                    assert "Дом Персика" in cl.get("/my-home?tab=projects",base_url=m.ORIGIN).get_data(as_text=True)
                cl.get("/community-new/editorial",base_url=m.ORIGIN)
                for role in NAMES:
                    switch(role)
                    for design in ("editorial","world"):
                        cl.get("/community-design/"+design,query_string={"next":"/cabinet"},base_url=m.ORIGIN)
                        for url in ("/cabinet","/community-hub/profile","/id","/demo/profile"):
                            page=cl.get(url,base_url=m.ORIGIN)
                            h=page.get_data(as_text=True)
                            assert page.status_code==200 and 'data-rc-role="'+role+'"' in h,(role,design,url)
                            assert 'data-community-design="'+design+'"' in h and "Студия контента" in h,(role,design,url)
                            assert "Открыть персональный кабинет" not in h and "/demo/profile?edit=1" in h,(role,design,url)
                        for url in ("/cabinet","/demo/profile?edit=1","/demo/tasks","/demo/publications","/demo/studio","/bookings","/community-notifications","/community-hub/settings"):
                            page=cl.get(url,base_url=m.ORIGIN)
                            h=page.get_data(as_text=True)
                            assert page.status_code==200 and h.count('class="lg-shared-header"')==1,(role,design,url)
                            assert 'data-lg-header="shared"' in h and 'class="demotop"' not in h,(role,design,url)
                            assert 'class="lg-header-bell"' in h and h.count('class="lg-mobile-nav"')==1,(role,design,url)
                        edit=cl.get("/demo/profile?edit=1",base_url=m.ORIGIN)
                        assert edit.status_code==200 and "Изменить тестовые сведения" in edit.get_data(as_text=True),(role,design)
                    cl.get("/community-new/editorial",base_url=m.ORIGIN)
                switch("ambassador")
                t=token("/demo/studio")
                data={"csrf":t,"kind":"video","title":"Проверка черновика 340","body":"Сценарий","due":date.today().isoformat()}
                assert cl.post("/demo/studio",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data=data).status_code==302
                h=cl.get("/demo/studio",base_url=m.ORIGIN).get_data(as_text=True)
                assert "Проверка черновика 340" in h
                did=re.findall(r'/demo/studio/(\d+)/delete',h)[0]
                switch("breeder")
                assert "Проверка черновика 340" not in cl.get("/demo/studio",base_url=m.ORIGIN).get_data(as_text=True)
                t=token("/demo/studio")
                assert cl.post("/demo/studio/"+did+"/delete",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"csrf":t,"confirm":"1"}).status_code==404
                assert app.test_client().get("/demo/studio",base_url=m.ORIGIN).status_code==403
                assert app.test_client().get("/community-help",base_url=m.ORIGIN).status_code==200
                for role in NAMES:
                    switch(role)
                    for design in ("editorial","world"):
                        page=cl.get("/community-new/"+design,base_url=m.ORIGIN)
                        h=page.get_data(as_text=True)
                        assert page.status_code==200 and 'class="cw-topicon cw-notifications"' in h,(role,design)
                        assert 'class="cw-menu"' in h,(role,design)
                        top=h.split('<div class="cw-top">',1)[1].split('</details>',1)[0].split('<details class="cw-menu">',1)[0]
                        assert top.count('class="cw-topicon')==1,(role,design)
                        for duplicate in ('href="/bookings"','href="/structure/signal"','href="/id"'):
                            assert duplicate not in top,(role,design,duplicate)
                        assert 'href="/community-notifications"' in top,(role,design)
                        alerts=cl.get("/community-notifications",base_url=m.ORIGIN)
                        assert alerts.status_code==200 and "Активные записи и заявки" in alerts.get_data(as_text=True),(role,design)
                guest_alerts=app.test_client().get("/community-notifications",base_url=m.ORIGIN)
                assert guest_alerts.status_code==200 and "Войдите в профиль" in guest_alerts.get_data(as_text=True)
                for role in NAMES:
                    switch(role)
                    for design in ("editorial","world"):
                        for url in ("/community-new/"+design,"/community-hub/services","/community-hub/club","/structure/signal","/id"):
                            page=cl.get(url,base_url=m.ORIGIN)
                            h=page.get_data(as_text=True)
                            assert page.status_code==200 and h.count('class="lg-mobile-nav"')==1,(role,design,url)
                            dock=h.split('class="lg-mobile-nav"',1)[1].split('</nav>',1)[0]
                            assert dock.count('data-lg-tab=')==5 and dock.count('aria-current="page"')==1,(role,design,url)
                            assert '<span>ID</span>' in dock and dock.count('stroke-width="1.7"')==5
                            assert 'data-lg-tab="home"' in dock and 'data-lg-tab="services"' in dock
                            assert 'data-lg-tab="home" href="/"' in dock and 'data-lg-tab="services" href="/community-hub/services"' in dock
                            assert 'data-lg-tab="profile" href="/community-hub/profile"' in dock
                            assert 'm3 10 9-7 9 7' in dock and '<rect x="3" y="3"' in dock
                            assert 'data-lg-dock="unified"' in h
                            if not url.startswith("/community-new/"):
                                assert 'class="lg-sectionnav"' not in h
                                strip=h.split('class="demo-strip"',1)[1].split('</div>',1)[0]
                                assert strip.count('Сменить роль')==1
                                assert 'data-lg-header="shared"' in h
                                assert h.count('class="lg-shared-header"')==1
                                assert h.count('class="lg-header-bell"')==1 and h.count('class="lg-header-menu"')==1
                                assert 'class="demotop"' not in h
                from pet_vet_ai import totals,route_help
                assert totals()==(8161,3)
                assert route_help("rat","задыхается",set(),False,False)[0]=="urgent"
                assert route_help("guinea_pig","не ест",set(),True,False)[0]=="urgent"
                assert route_help("rat","",set(),True,False)[0]=="unknown"
                for role in NAMES:
                    switch(role)
                    for design in ("editorial","world"):
                        h=cl.get("/community-new/"+design,base_url=m.ORIGIN).get_data(as_text=True)
                        assert 'class="va-entry"' in h and 'action="/vet-ai"' in h,(role,design)
                        assert 'href="/vet-ai"' in cl.get("/cabinet",base_url=m.ORIGIN).get_data(as_text=True)
                        for url in ("/vet-ai","/vet-ai/library","/vet-ai/library?tax=degu","/community-hub/services")+(("/my-home?tab=pets",) if role=="buyer" else ()):
                            page=cl.get(url,base_url=m.ORIGIN)
                            assert page.status_code==200,(role,design,url)
                        t=token("/vet-ai")
                        page=cl.post("/vet-ai",base_url=m.ORIGIN,headers={"Origin":m.ORIGIN},data={"csrf":t,"stage":"assess","species":"rat","description":"задыхается"})
                        assert page.status_code==200 and "Свяжитесь с ветеринарной клиникой сейчас" in page.get_data(as_text=True)
                print("PET DEMO SELFTEST PASS 3.5: Vet AI research integration, shared inner header, simplified homepage header, unified outline mobile dock, notification bell and activity overview, direct ID and profile cabinets, role cabinets, content drafts and ownership, habitat tabs themed, planner isolated, unified five-destination navigation, unified section designs, avatar cluster, persistent two-layout comparison, editorial bento, all seven roles, 56 tasks, 41 posts, per-role task ownership, publications and cross-role feed, preserved pets and projects, sandbox isolation, staff denied, CSRF protected, local GSAP 3.15.1 assets and native fallback, planner excluded, 13 reversible themes, nine structure layouts, Living System default for seven roles, native and legacy shared shell, planner protected, archived studies, ownership-checked demo task actions and working Hairline assets, local Lenis 1.3.15 assets",flush=True)
        finally:
            m.DB=old
    test()
