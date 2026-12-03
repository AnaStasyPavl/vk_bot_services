"""Клавиатуры с callback-кнопками для каждого шага сценария.

Callback-кнопка не отправляет текст в чат, а присылает боту событие
с payload — словарём вида {"cmd": "services"}. Обработчик в handlers.py
читает этот payload и понимает, что нажали.
"""

from vkbottle import Callback, Keyboard, KeyboardButtonColor

# Кнопки категорий: ключ в CATALOG -> подпись на кнопке.
CATEGORY_BUTTONS = [
    ("hair", "✂️ Парикмахерские"),
    ("nails", "💅 Маникюр/педикюр"),
    ("cosmetology", "✨ Косметология"),
    ("brows", "👁 Брови/ресницы"),
    ("massage", "💆 Массаж/депиляция"),
]


def main_menu() -> Keyboard:
    """Главное меню: 4 кнопки в две строки."""
    keyboard = Keyboard(one_time=False)
    keyboard.add(
        Callback("💅 Услуги и цены", {"cmd": "services"}),
        color=KeyboardButtonColor.PRIMARY,
    )
    keyboard.add(
        Callback("📅 Записаться", {"cmd": "book"}),
        color=KeyboardButtonColor.POSITIVE,
    )
    keyboard.row()
    keyboard.add(
        Callback("📍 Контакты", {"cmd": "contacts"}),
        color=KeyboardButtonColor.SECONDARY,
    )
    keyboard.add(
        Callback("🎁 Акции", {"cmd": "promos"}),
        color=KeyboardButtonColor.SECONDARY,
    )
    return keyboard


def _category_grid(command: str) -> Keyboard:
    """Сетка категорий по 2 кнопки в строке + кнопка «В меню»."""
    keyboard = Keyboard()
    for index, (key, label) in enumerate(CATEGORY_BUTTONS):
        keyboard.add(
            Callback(label, {"cmd": command, "key": key}),
            color=KeyboardButtonColor.PRIMARY,
        )
        if index % 2 == 1:
            keyboard.row()
    if len(CATEGORY_BUTTONS) % 2 == 1:
        keyboard.row()
    keyboard.add(
        Callback("🏠 В главное меню", {"cmd": "main"}),
        color=KeyboardButtonColor.SECONDARY,
    )
    return keyboard


def services_categories() -> Keyboard:
    """Выбор категории в разделе «Услуги и цены»."""
    return _category_grid("cat")


def booking_categories() -> Keyboard:
    """Выбор категории во время оформления записи."""
    return _category_grid("bookcat")


def category_actions(category_key: str) -> Keyboard:
    """Кнопки под списком услуг категории."""
    keyboard = Keyboard()
    keyboard.add(
        Callback("📅 Записаться", {"cmd": "book", "cat": category_key}),
        color=KeyboardButtonColor.POSITIVE,
    )
    keyboard.add(
        Callback("🏠 В меню", {"cmd": "main"}),
        color=KeyboardButtonColor.SECONDARY,
    )
    return keyboard


def booking_service_actions() -> Keyboard:
    """Кнопки под списком услуг при записи (выбор — цифрой в сообщении)."""
    keyboard = Keyboard()
    keyboard.add(
        Callback("◀ Другая категория", {"cmd": "bookcat_menu"}),
        color=KeyboardButtonColor.SECONDARY,
    )
    keyboard.add(
        Callback("❌ Отменить", {"cmd": "cancel"}),
        color=KeyboardButtonColor.NEGATIVE,
    )
    return keyboard


def cancel_booking() -> Keyboard:
    """Кнопка отмены на шагах ввода имени, телефона и даты."""
    keyboard = Keyboard()
    keyboard.add(
        Callback("❌ Отменить запись", {"cmd": "cancel"}),
        color=KeyboardButtonColor.NEGATIVE,
    )
    return keyboard


def confirm_booking() -> Keyboard:
    """Кнопки на экране подтверждения заявки."""
    keyboard = Keyboard()
    keyboard.add(
        Callback("✅ Подтвердить", {"cmd": "confirm"}),
        color=KeyboardButtonColor.POSITIVE,
    )
    keyboard.row()
    keyboard.add(
        Callback("✏️ Заполнить заново", {"cmd": "restart_book"}),
        color=KeyboardButtonColor.SECONDARY,
    )
    keyboard.add(
        Callback("❌ Отмена", {"cmd": "cancel"}),
        color=KeyboardButtonColor.NEGATIVE,
    )
    return keyboard


def back_to_main() -> Keyboard:
    """Одна кнопка «В главное меню» для экранов контактов и акций."""
    keyboard = Keyboard()
    keyboard.add(
        Callback("🏠 В главное меню", {"cmd": "main"}),
        color=KeyboardButtonColor.SECONDARY,
    )
    return keyboard
