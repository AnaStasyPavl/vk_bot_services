"""Тексты сообщений бота.

Все фразы собраны в одном месте, чтобы их было легко редактировать.
Функции используются там, где текст зависит от данных пользователя.
"""

from config import ADDRESS, MAP_URL, PHONE, SALON_NAME, WORK_HOURS
from price import CATALOG

# --- Главное меню и общие экраны -----------------------------------------

MAIN_MENU = (
    f"💖 Добро пожаловать в {SALON_NAME}!\n\n"
    "Я помогу узнать услуги и цены, записаться на процедуру "
    "или найти наши контакты.\n\n"
    "Выберите пункт меню 👇"
)

SERVICES_MENU = "💅 Услуги и цены\n\nВыберите категорию — покажу список услуг и цены."

CONTACTS = (
    f"📍 {SALON_NAME}\n\n"
    f"Адрес: {ADDRESS}\n"
    f"Телефон: {PHONE}\n"
    f"Часы работы: {WORK_HOURS}\n\n"
    f"🗺 Открыть на карте: {MAP_URL}"
)

PROMOS = (
    "🎁 Акции салона\n\n"
    "1. Первый визит — скидка 15% на любую услугу.\n"
    "2. Маникюр + педикюр в один день — скидка 10%.\n"
    "3. Приведи подругу — скидка 10% вам обеим.\n\n"
    "Акции не суммируются. Уточнить условия можно у администратора."
)

UNKNOWN = (
    "🤔 Я пока не понял ваше сообщение.\n\n"
    "Пожалуйста, выберите пункт меню ниже 👇"
)

CANCELLED = "Запись отменена. Возвращаемся в главное меню 👇"

# --- Запись --------------------------------------------------------------

ASK_NAME = (
    "📝 Оформляем запись.\n\n"
    "Как к вам обращаться? Напишите имя одним сообщением."
)

INVALID_NAME = "Пожалуйста, напишите имя (минимум 2 буквы)."

ASK_PHONE = (
    "📞 Укажите номер телефона для связи.\n\n"
    "Например: +7 900 123-45-67"
)

INVALID_PHONE = (
    "Не похоже на номер телефона 🤔\n"
    "Напишите номер из 10–15 цифр, например: +7 900 123-45-67"
)

ASK_CATEGORY = "💅 Выберите категорию услуги:"

ASK_DATETIME = (
    "🗓 Напишите удобную дату и время.\n\n"
    "Например: 15 декабря, 14:00"
)

INVALID_DATETIME = "Пожалуйста, напишите дату и время текстом (до 100 символов)."

USE_BUTTONS_CATEGORY = "Выберите категорию кнопкой ниже 👇"

USE_BUTTONS_CONFIRM = (
    "Нажмите «✅ Подтвердить», чтобы отправить заявку, "
    "или «❌ Отмена», чтобы выйти в меню."
)

# --- Функции, собирающие текст из данных --------------------------------


def category_text(category_key: str) -> str:
    """Экран «Услуги и цены» для одной категории."""
    category = CATALOG[category_key]
    lines = [category["title"], ""]
    for index, service in enumerate(category["services"], start=1):
        lines.append(
            f"{index}. {service['name']} — {service['price']} · {service['duration']}"
        )
        lines.append(f"   {service['description']}")
    lines.append("")
    lines.append("Нажмите «📅 Записаться», чтобы оставить заявку.")
    return "\n".join(lines)


def booking_services_text(category_key: str) -> str:
    """Список услуг категории для выбора по номеру во время записи."""
    category = CATALOG[category_key]
    lines = [category["title"], "", "Выберите услугу и напишите её номер:"]
    for index, service in enumerate(category["services"], start=1):
        lines.append(
            f"{index}. {service['name']} — {service['price']} · {service['duration']}"
        )
    lines.append("")
    lines.append("Например, отправьте цифру 1.")
    return "\n".join(lines)


def invalid_service_text(services_count: int) -> str:
    """Подсказка, если номер услуги введён неверно."""
    return (
        f"Такой услуги нет в списке. Напишите номер от 1 до {services_count} "
        "или выберите другую категорию кнопкой ниже."
    )


def booking_summary(state: dict) -> str:
    """Итоговый экран перед подтверждением заявки."""
    category_title = CATALOG[state["category"]]["title"]
    return (
        "Проверьте данные заявки:\n\n"
        f"👤 Имя: {state['name']}\n"
        f"📞 Телефон: {state['phone']}\n"
        f"💇 Услуга: {state['service']}\n"
        f"🗂 Категория: {category_title}\n"
        f"🗓 Дата и время: {state['datetime']}\n\n"
        "Всё верно? Нажмите «✅ Подтвердить»."
    )


def saved_text(record: dict) -> str:
    """Сообщение после успешного сохранения заявки."""
    return (
        f"✅ Спасибо, {record['name']}! Заявка №{record['id']} принята.\n\n"
        f"Мы свяжемся с вами по номеру {record['phone']}, "
        "чтобы подтвердить запись.\n\n"
        f"Ждём вас в {SALON_NAME}! 💖"
    )
