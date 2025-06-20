"""
Internationalization module for the Marzahn Pride Bot.

This module contains dictionaries with translated messages and button labels
for all supported languages (English, German, Russian, and Ukrainian).

The module defines two main dictionaries:
- messages: Contains all text messages used in the bot
- buttons: Contains all button labels used in the bot

Each dictionary is structured with message keys as the top level,
and language codes as the second level.
"""

messages = {
    "language_chosen": {
        "en": "Language is set to English ✅",
        "de": "Sprache auf Deutsch eingestellt ✅",
        "ru": "Язык установлен на Русский ✅",
        "uk": "Мова встановлена на українську ✅"
    },
    "language_menu": {
        "en": "Please choose your language:",
        "de": "Bitte wählen Sie Ihre Sprache:",
        "ru": "Пожалуйста, выберите язык:",
        "uk": "Будь ласка, виберіть свою мову:"
    },
    "description": {
        "en": (
            "<b>This bot will help you stay informed about everything related to Marzahn Pride 2025:</b> the program, the route, safety information, and important updates.\n\n"
            "Marzahn Pride is a space of solidarity, acceptance, and dialogue. We march for the freedom to be ourselves and for a world where everyone belongs. Join us!\n\n"
            "By using the bot, you agree to our <a href=\"https://www.quarteera.de/de/datenschutz/\">privacy policy</a>."),
        "de": (
            "<b>Dieser Bot hilft dir, über alles rund um den Marzahn Pride 2025 auf dem Laufenden zu bleiben:</b> Programm, Route, Sicherheit und wichtige Updates.\n\n"
            "Der Pride in Marzahn ist ein Raum der Solidarität, Akzeptanz und des Dialogs. Wir gehen auf die Straße für die Freiheit, wir selbst zu sein, und für eine Welt, in der alle ihren Platz haben. Mach mit!\n\n"
            "Durch die Nutzung des Bots stimmen Sie unserer <a href=\"https://www.quarteera.de/de/datenschutz/\">Datenschutzerklärung</a> zu."),
        "ru": (
            "<b>Этот бот поможет тебе быть в курсе всего, что связано с Марцан Прайдом 2025:</b> программа, маршрут, безопасность и важные обновления.\n\n"
            "Прайд в Марцане — это пространство солидарности, принятия и диалога. Мы выходим на улицы ради свободы быть собой и ради мира, где есть место каждому. Присоединяйся!\n\n"
            "Используя бота, вы соглашаетесь с нашей <a href=\"https://www.quarteera.de/de/datenschutz/\">политикой конфиденциальности</a>."),
        "uk": (
            "<b>Цей бот допоможе тобі бути в курсі всього, що стосується Прайду в Марцані 2025:</b> програма, маршрут, безпека та важливі оновлення.\n\n"
            "Прайд у Марцані — це простір солідарності, прийняття та діалогу. Ми виходимо на вулиці за свободу бути собою та за світ, у якому є місце для кожного. Приєднуйся!\n\n"
            "Користуючись ботом, ви погоджуєтеся з нашою <a href=\"https://www.quarteera.de/de/datenschutz/\">політикою конфіденційності</a>.")
    },
    "route": {
        "de": (
            "<b>Route</b>\n\n"

            "<b>12:15 Uhr</b> – Wir treffen uns auf der <b><a href=\"https://maps.app.goo.gl/tnmB28o4wRPHxsYC8\">Allee der Kosmonauten</a></b>,"
            " etwa 100 Meter vom S-Bahnhof Springpfuhl entfernt (rechte Straßenseite in Fahrtrichtung Marzahn-Hellersdorf)."
            " Gemeinsame Eröffnung der 6. Marzahn Pride und Verlesung des Manifests.\n\n"

            "<b>13:00 Uhr</b> – Start des festlichen Umzugs mit Musik und Truck entlang der Allee der Kosmonauten in "
            "Richtung Victor-Klemperer-Platz.\n\n"

            "<b>15:00 Uhr</b> – Ankunft am Victor-Klemperer-Platz.\n\n"

            "<b>16:00 Uhr</b> – Offizielle Eröffnung des Straßenfests auf dem "
            "<b><a href=\"https://maps.app.goo.gl/12PfkDRWKR8yqouCA\">Victor-Klemperer-Platz</a></b>. Begrüßungsreden "
            "von Vertreter:innen des Bezirks Marzahn-Hellersdorf, des Queer-Beirats, politischer Parteien und engagierter Queer-Aktivist:innen.\n\n"

            "<b>16:00 – 19:30 Uhr</b> – Bühnenprogramm mit Live-Konzerten, DJs, Moderation & Community-Markt. Dazu wird leckeres Streetfood angeboten!\n\n"

            "<b>19:30 Uhr</b> – Gemeinsamer Abschluss auf der Bühne: Dank an alle Beteiligten, an die Spender:innen, Geschenkübergabe – und ein letztes großes Pride-Finale!\n\n"
        ),
        "en": (
            "<b>Route</b>\n\n"

            "<b>12:15</b> – Gather with other participants on <b><a href=\"https://maps.app.goo.gl/tnmB28o4wRPHxsYC8\">Allee der Kosmonauten</a></b>,"
            " 100 meters from the S-Bahn station Springpfuhl. The 6th Marzahn Pride kicks off with a manifesto reading.\n\n"

            "<b>13:00</b> – The Parade begins along the Allee der Kosmonauten towards Victor-Klemperer-Platz.\n\n"

            "<b>15:00</b> – The Parade ends at Victor-Klemperer-Platz.\n\n"

            "<b>16:00</b> – Official opening of the street festival at <b><a href=\"https://maps.app.goo.gl/12PfkDRWKR8yqouCA\">Victor-Klemperer-Platz</a></b>."
            " Speeches by representatives of the Marzahn-Hellersdorf district, the Advisory Board for LGBTQ+ Issues, "
            "representatives of political parties and activists of the LGBTQ+ community.\n\n"

            "<b>16:00 – 19:30</b> – Live performances by artists, DJs, and hosts. Market and street food.\n\n"

            "<b>19:30</b> – End of the concert program. Festival guests are invited on stage for closing remarks, thank-yous, and gift giving.\n\n"
        ),
        "ru": (
            "<b>Маршрут</b>\n\n"

            "<b>12:15</b> – Встречаем участни_ц парада на <b><a href=\"https://maps.app.goo.gl/tnmB28o4wRPHxsYC8\">Allee der Kosmonauten</a></b>,"
            " в 100 метрах от станции S-Bahn Springpfuhl. Открытие 6-го Марцан Прайда и чтение манифеста.\n\n"

            "<b>13:00</b> – Начало шествия по Allee der Kosmonauten в сторону Victor-Klemperer-Platz.\n\n"

            "<b>15:00</b> – Завершение парада на Victor-Klemperer-Platz.\n\n"

            "<b>16:00</b> – Официальное открытие уличного фестиваля на <b><a href=\"https://maps.app.goo.gl/12PfkDRWKR8yqouCA\">Victor-Klemperer-Platz</a></b>."
            " Выступления представитель_ниц округа Марцан-Хеллерсдорф, Консультативного совета по вопросам ЛГБТК+, "
            "представител_ниц политических партий и активист_ок ЛГБТК+ сообщества.\n\n"

            "<b>16:00 – 19:30</b> – Концерт с артист_ками, диджеями, ведущими. Работа рынка и стрит-фуда.\n\n"

            "<b>19:30</b> – Завершение концертной программы. Приглашение участни_ц фестиваля на сцену, со словами благодарности и вручением подарков.\n\n"
        ),
        "uk": (
            "<b>Маршрут</b>\n\n"

            "<b>12:15</b> – Зустрічаємо учасни_ць параду на <b><a href=\"https://maps.app.goo.gl/tnmB28o4wRPHxsYC8\">Allee der Kosmonauten</a></b>,"
            " за 100 метрів від станції S-Bahn Springpfuhl. Відкриття 6го Марцан Прайду і читання маніфесту.\n\n"

            "<b>13:00</b> – Початок ходи по Allee der Kosmonauten у напрямку Victor-Klemperer-Platz.\n\n"

            "<b>15:00</b> – Завершення параду на Victor-Klemperer-Platz.\n\n"

            "<b>16:00</b> – Офіційне відкриття вуличного фестивалю на <b><a href=\"https://maps.app.goo.gl/12PfkDRWKR8yqouCA\">Victor-Klemperer-Platz</a></b>."
            " Виступи представни_ць округу Марцан-Хеллерсдорф, Консультативної ради з питань ЛГБТК+, представни_ць політичних партій та активіст_ок ЛГБТК+ спільноти.\n\n"

            "<b>16:00 – 19:30</b> – Концерт за участі артист_ок, діджеїв та ведучих. Маркети та вулична їжа.\n\n"

            "<b>19:30</b> – Завершення концертної програми. Запрошення учасни_ць фестивалю на сцену з щирими подяками та врученням подарунків.\n\n"
        ),
    },
    "festival_program": {  # <a href=\"\"></a>
        "de": (
            "<b>🎤 Konzert</b>\n\n"
            "<b>15:00</b> – <a href=\"https://www.instagram.com/slaystans\">Slaystans</a>: <a href=\"https://www.instagram.com/bakai.x\">DJ BAKAI</a>, <a href=\"https://www.instagram.com/kanella36\">DJ P/KSTR</a>\n\n"
            "<b>16:00</b> – Vorstand Quarteera, Alfonso Pantisano – „Queer-Beauftragter“\n\n"
            "<b>16:25</b> – <a href=\"https://www.instagram.com/zavetmusic?igsh=enE1cDh3c3c3amps\">ZAVET</a>\n\n"
            "<b>16:55</b> – Gordon Lemm – Bezirksstadtrat für Jugend, Familie und Gesundheit\n\n"
            "<b>17:05</b> – Olga Aftenieva – Vorstandsmitglied des Ukrainischen Zentrums in Dresden (UKZ)\n\n"
            "<b>17:20</b> – Gruppe \"МАКОМ\" – <a href=\"https://www.instagram.com/kos.rakovskyi\">Kostiantyn Rakovskyi (Gesang)</a>,"
            " <a href=\"https://www.instagram.com/maria.shakula/\">Shakula Mariia (Gitarre)</a>\n\n"
            "<b>17:50</b> – Anastasia Sudzilovskaya – BVRE\n\n"
            "<b>18:05</b> – Aufführung\n\n"
            "<b>18:30</b> – <a href=\"https://www.instagram.com/_itsmoore_/\">Moore</a>\n\n"
            "<b>19:10</b> – Festivalabschluss"
        ),
        "en": (
            "<b>🎤 Concert</b>\n\n"
            "<b>15:00</b> – <a href=\"https://www.instagram.com/slaystans\">Slaystans</a>: <a href=\"https://www.instagram.com/bakai.x\">DJ BAKAI</a>, <a href=\"https://www.instagram.com/kanella36\">DJ P/KSTR</a>\n\n"
            "<b>16:00</b> – Quarteera board, Alfonso Pantisano – “Queer Commissioner”\n\n"
            "<b>16:25</b> – <a href=\"https://www.instagram.com/zavetmusic?igsh=enE1cDh3c3c3amps\">ZAVET</a>\n\n"
            "<b>16:55</b> – Gordon Lemm – District City Councillor for Youth, Family and Health\n\n"
            "<b>17:05</b> – Olga Aftenieva – Board Member of the Ukrainian Center in Dresden (UKZ)\n\n"
            "<b>17:20</b> – Band “MAKOM” – <a href=\"https://www.instagram.com/kos.rakovskyi\">Kostiantyn Rakovskyi (vocals)</a>,"
            " <a href=\"https://www.instagram.com/maria.shakula/\">Shakula Mariia (guitar)</a>\n\n"
            "<b>17:50</b> – Anastasia Sudzilovskaya – BVRE\n\n"
            "<b>18:05</b> – Performance\n\n"
            "<b>18:30</b> – <a href=\"https://www.instagram.com/_itsmoore_/\">Moore</a>\n\n"
            "<b>19:10</b> – Festival closing"
        ),

        "ru": (
            "<b>🎤 Концерт</b>\n\n"
            "<b>15:00</b> – <a href=\"https://www.instagram.com/slaystans\">Slaystans</a>: <a href=\"https://www.instagram.com/bakai.x\">DJ BAKAI</a>, <a href=\"https://www.instagram.com/kanella36\">DJ P/KSTR</a>\n\n"
            "<b>16:00</b> – Правление Quarteera, Alfonso Pantisano – «Уполномоченный по делам ЛГБТК+»\n\n"
            "<b>16:25</b> – <a href=\"https://www.instagram.com/zavetmusic?igsh=enE1cDh3c3c3amps\">ZAVET</a>\n\n"
            "<b>16:55</b> – Gordon Lemm – районный советник по вопросам молодёжи, семьи и здравоохранения\n\n"
            "<b>17:05</b> – Ольга Афтеньева – член правления Украинского центра в Дрездене (UKZ)\n\n"
            "<b>17:20</b> – Группа «МАКОМ» – <a href=\"https://www.instagram.com/kos.rakovskyi\">Костянтин Раковський (вокал)</a>,"
            " <a href=\"https://www.instagram.com/maria.shakula/\">Мария Шакула (гитара)</a>\n\n"
            "<b>17:50</b> – Анастасия Судзиловская – BVRE\n\n"
            "<b>18:05</b> – Перформанс\n\n"
            "<b>18:30</b> – <a href=\"https://www.instagram.com/_itsmoore_/\">Moore</a>\n\n"
            "<b>19:10</b> – Завершение фестиваля"
        ),

        "uk": (
            "<b>🎤 Концерт</b>\n\n"
            "<b>15:00</b> – <a href=\"https://www.instagram.com/slaystans\">Slaystans</a>: <a href=\"https://www.instagram.com/bakai.x\">DJ BAKAI</a>, <a href=\"https://www.instagram.com/kanella36\">DJ P/KSTR</a>\n\n"
            "<b>16:00</b> – Правління Quarteera, Alfonso Pantisano – «Квір-уповноважений»\n\n"
            "<b>16:25</b> – <a href=\"https://www.instagram.com/zavetmusic?igsh=enE1cDh3c3c3amps\">ZAVET</a>\n\n"
            "<b>16:55</b> – Gordon Lemm – Районний радник з питань молоді, сім’ї та охорони здоров’я\n\n"
            "<b>17:05</b> – Ольга Афтеньєва – член правління Українського центру в Дрездені (UKZ)\n\n"
            "<b>17:20</b> – Гурт «МАКОМ» – <a href=\"https://www.instagram.com/kos.rakovskyi\">Костянтин Раковський (вокал)</a>,"
            " <a href=\"https://www.instagram.com/maria.shakula/\">Марiя Шакула (гітара)</a>\n\n"
            "<b>17:50</b> – Анастасія Судзіловська – BVRE\n\n"
            "<b>18:05</b> – Перформанс\n\n"
            "<b>18:30</b> – <a href=\"https://www.instagram.com/_itsmoore_/\">Moore</a>\n\n"
            "<b>19:10</b> – Завершення фестивалю"
        )

    },
    "festival_map": {
        "en": "<b>Tent Map</b>\n\n<i>Here will be the tent map.</i>",
        "de": "<b>Zeltplan</b>\n\n<i>Hier finden Sie den Zeltplan.</i>",
        "ru": "<b>Карта палаток</b>\n\n<i>Здесь будет карта палаток.</i>",
        "uk": "<b>Карта наметів</b>\n\n<i>Тут буде карта наметів.</i>"
    },
    "help": {
        "en": ("<b>Info & Safety</b>\n\n"
               "🗺 The map shows toilets, shops, and pharmacies.\n\n"
               "📞 Emergency numbers in Germany:\n"
               "<b>112</b> — Fire department and ambulance\n"
               "<b>110</b> — Police\n\n"
               "🔸 If you need help, approach police or ordners in yellow vests.\n"
               "🔸 Check the weather: sunscreen, hat, or raincoat\n"
               "🔸 No weapons, alcohol, drugs, or fireworks allowed\n"
               "🔸 Stay hydrated! There’s a water fountain at the end\n"
               "🔸 There will be photo and video coverage — use masks or makeup to stay anonymous\n"
               "🔸 Don’t litter — use bins\n"
               "🔸 After the pride, stay in groups and use public transport\n"
               "🔸 Don’t respond to provocations — report them to police or ordners\n\n"
               "❤️‍🔥 Be yourself and take care of each other!"),
        "de": ("<b>Hilfe und Sicherheit</b>\n\n"
               "🗺 Auf der Karte findest du Toiletten, Geschäfte und Apotheken.\n\n"
               "📞 Notrufnummern in Deutschland:\n"
               "<b>112</b> — Feuerwehr und Rettungsdienst\n"
               "<b>110</b> — Polizei\n\n"
               "🔸 Wende dich bei Bedarf an Polizei oder Ordner*innen in gelben Westen.\n"
               "🔸 Achte auf das Wetter: Sonnencreme, Kopfbedeckung oder Regenjacke\n"
               "🔸 Keine Waffen, Alkohol, Drogen oder Pyrotechnik mitbringen\n"
               "🔸 Trinke ausreichend Wasser! Am Ende gibt es einen Trinkbrunnen\n"
               "🔸 Es wird Foto- und Videoaufnahmen geben — Maske oder Make-up helfen bei Anonymität\n"
               "🔸 Bitte keinen Müll hinterlassen — nutze die Mülleimer\n"
               "🔸 Nach dem Pride: bleibt in Gruppen und nutzt öffentliche Verkehrsmittel\n"
               "🔸 Reagiere nicht auf Provokationen — melde sie der Polizei oder den Ordner*innen\n\n"
               "❤️‍🔥 Sei du selbst und passt aufeinander auf!"),
        "ru": ("<b>Инфо & Безопасность</b>\n\n"
               "🗺 На карте — туалеты, магазины и аптеки.\n\n"
               "📞 Экстренные номера в Германии:\n"
               "<b>112</b> — Пожарная и скорая\n"
               "<b>110</b> — Полиция\n\n"
               "🔸 Обращайтесь к полиции или орднерам в жёлтых жилетах, если нужна помощь.\n"
               "🔸 Следите за погодой: крем от солнца, головной убор или дождевик️\n"
               "🔸 Не приносите оружие, алкоголь, наркотики, пиротехнику\n"
               "🔸 Пейте воду! Есть фонтанчик на финише\n"
               "🔸 Будут фото- и видеосъёмка — маски и макияж помогут сохранить анонимность\n"
               "🔸 Не мусорьте — используйте урны\n"
               "🔸 После прайда держитесь группой и пользуйтесь общественным транспортом\n"
               "🔸 Не реагируйте на провокации — сообщайте орднерам или в полицию\n\n"
               "❤️‍🔥 Будьте собой и заботьтесь друг о друге!"),
        "uk": ("<b>Інформація & Безпека</b>\n\n"
               "🗺 На мапі — туалети, магазини та аптеки.\n\n"
               "📞 Екстрені номери в Німеччині:\n"
               "<b>112</b> — Пожежна та швидка\n"
               "<b>110</b> — Поліція\n\n"
               "🔸 Якщо потрібна допомога — звертайтесь до поліції або орденерів у жовтих жилетах.\n"
               "🔸 Слідкуйте за погодою: сонцезахисний крем, капелюх або дощовик️\n"
               "🔸 Не приносьте зброю, алкоголь, наркотики чи піротехніку\n"
               "🔸 Пийте воду! В кінці маршруту є фонтанчик\n"
               "🔸 Вестиметься фото- та відеозйомка — маски й макіяж допоможуть залишитися анонімними\n"
               "🔸 Не смітіть — використовуйте смітники\n"
               "🔸 Після прайду тримайтеся групами та користуйтесь громадським транспортом\n"
               "🔸 Не реагуйте на провокації — повідомляйте поліцію або орденерів\n\n"
               "❤️‍🔥 Будьте собою та дбайте одне про одного!")
    },
    "frame_request": {
        "en": "Send a <b>single</b> picture (square) and I will make <b>a custom profile picture</b> out of it!",
        "de": "Senden Sie ein <b>einzelnes</b> Bild (quadratisch) und ich mache daraus ein <b>individuelles Profilbild</b>!",
        "ru": "Отправьте <b>одну</b> картинку (квадратную), и я сделаю из нее <b>индивидуальную аватарку</b>!",
        "uk": "Надішліть <b>єдине</b> зображення (квадратне), і я зроблю з нього <b>аватарку</b>!"
    },
    "frame_response": {
        "en": "Here is your custom profile picture!",
        "de": "Hier ist Ihr individuelles Profilbild!",
        "ru": "Вот ваша аватарка!",
        "uk": "Ось ваша аватарка!"
    },
    "frame_warning": {
        "en": "Sorry, your photo is of the wrong type. Try again.",
        "de": "Entschuldigung, Ihr Foto hat den falschen Typ. Versuchen Sie es erneut.",
        "ru": "Извините, ваше фото неправильного формата. Попробуйте еще раз.",
        "uk": "Вибачте, ваше фото неправильного формату. Спробуйте ще раз."
    },
    "frame_size_warning": {
        "en": "Sorry, your photo is of the wrong size. Try again.",
        "de": "Entschuldigung, Ihr Foto hat die falsche Größe. Versuchen Sie es erneut.",
        "ru": "Извините, ваше фото неправильного размера. Попробуйте еще раз.",
        "uk": "Вибачте ваше фото неправильного розміру. Спробуйте ще раз."
    },
    "frame_error": {
        "en": "Sorry, I couldn't process your photo. Please try again later.",
        "de": "Entschuldigung, ich konnte Ihr Foto nicht verarbeiten. Bitte versuchen Sie es später erneut.",
        "ru": "Извините, я не смог обработать ваше фото. Пожалуйста, попробуйте позже.",
        "uk": "Вибачте, я не зміг обробити ваше фото. Будь ласка, спробуйте пізніше."
    },
    "no_photo_expected": {
        "en": "Sorry, I wasn't expecting a photo.",
        "de": "Entschuldigung, ich habe kein Foto erwartet.",
        "ru": "Извините, я не ожидал фотографию.",
        "uk": "Вибачте, я не очікував фотографію."
    },
    "registering_admin": {
        "en": "Admin registration successful! Welcome!",
        "de": "Admin-Registrierung erfolgreich! Willkommen!",
        "ru": "Регистрация администратора успешна! Добро пожаловать!",
        "uk": "Реєстрація адміністратора успішна! Ласкаво просимо!"
    },
    "failed_admin": {
        "en": "Admin registration failed! Contact @eggcitedraccoon",
        "de": "Admin-Registrierung fehlgeschlagen! Kontaktieren Sie @eggcitedraccoon",
        "ru": "Ошибка регистрации администратора! Свяжитесь с @eggcitedraccoon",
        "uk": "Помилка реєстрації адміністратора! Зв'яжіться з @eggcitedraccoon"
    },
    "rate_limit": {
        "en": "You're making requests too quickly. Please wait {time} before trying again.",
        "de": "Sie senden zu viele Anfragen. Bitte warten Sie {time}, bevor Sie es erneut versuchen.",
        "ru": "Вы отправляете запросы слишком часто. Пожалуйста, подождите {time} перед следующей попыткой.",
        "uk": "Ви надсилаєте запити занадто швидко. Будь ласка, зачекайте {time} перед наступною спробою."
    },
    "single_photo_request": {
        "en": "Please send a <b>single photo</b> (not an album) for adding a frame. I can only process one photo at a time.",
        "de": "Bitte sende ein <b>einzelnes Foto</b> (kein Album) für die Rahmenanwendung. Ich kann nur ein Foto auf einmal verarbeiten.",
        "ru": "Пожалуйста, отправьте <b>одну фотографию</b> (не альбом) для добавления рамки. Я могу обработать только одну фотографию за раз.",
        "uk": "Будь ласка, надішліть <b>одне фото</b> (не альбом) для додавання рамки. Я можу обробити лише одне фото за раз."
    },
    "shutdown": {
        "en": "🚫 The bot is temporarily unavailable.",
        "de": "🚫 Der Bot ist vorübergehend nicht verfügbar.",
        "ru": "🚫 Бот временно недоступен.",
        "uk": "🚫 Бот тимчасово недоступний."
    },
    "no_such_command": {
        "en": "Sorry, I don't know this command.",
        "de": "Entschuldigung, ich kenne diesen Befehl nicht.",
        "ru": "Извините, я не знаю такой команды.",
        "uk": "Вибачте, я не знаю такої команди."
    },
    "minutes": {
        "en": "m",
        "de": "m",
        "ru": "м",
        "uk": "х"
    },
    "seconds": {
        "en": "s",
        "de": "s",
        "ru": "с",
        "uk": "с"
    }
}
buttons = {
    "route": {
        "en": "📍 Route",
        "de": "📍 Route",
        "ru": "📍 Маршрут",
        "uk": "📍 Маршрут"
    },
    "description": {
        "en": "ℹ️ About",
        "de": "ℹ️ Beschreibung",
        "ru": "ℹ️ Описание",
        "uk": "ℹ️ Опис"
    },
    "festival_program": {
        "en": "🎤 Concert",
        "de": "🎤 Konzert",
        "ru": "🎤 Концерт",
        "uk": "🎤 Концерт"
    },
    "festival_map": {
        "en": "🗺️ Tent Map",
        "de": "🗺️ Zeltplan",
        "ru": "🗺️ Карта палаток",
        "uk": "🗺️ Карта наметів"
    },
    "help": {
        "en": "🆘 Info & Safety",
        "de": "🆘 Info & Sicherheit",
        "ru": "🆘 Инфо & безопасность",
        "uk": "🆘 Інфо та безпека"
    },
    "donate": {
        "en": "❤️‍🔥 Donate",
        "de": "❤️‍🔥 Spenden",
        "ru": "❤️‍🔥 Поддержать",
        "uk": "❤️‍🔥 Підтримати"
    },
    "language_menu": {
        "en": "English 🇬🇧",
        "de": "Deutsch 🇩🇪",
        "ru": "Русский 🇷🇺",
        "uk": "Українська 🇺🇦"
    },
    "language": {
        "en": "🌍 Language",
        "de": "🌍 Sprache",
        "ru": "🌍 Язык",
        "uk": "🌍 Мова"
    },
    "frame": {
        "en": "🖼 Profile pic",
        "de": "🖼 Profilbild",
        "ru": "🖼 Аватарка на прайд",
        "uk": "🖼 Аватарка на прайд"
    },
    "back": {
        "en": "⬅️ Back to main menu",
        "de": "⬅️ Zurück zum Hauptmenü",
        "ru": "⬅️ Вернуться в главное меню",
        "uk": "⬅️ Повернутися до головного меню"
    }
}
