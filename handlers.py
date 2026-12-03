"""Обработчики кнопок и сообщений.

Сценарий:
    главное меню
      ├── «Услуги и цены» → категория → список услуг → «Записаться»
      ├── «Записаться» → имя → телефон → услуга → дата/время → подтверждение
      ├── «Контакты»
      └── «Акции»

Callback-кнопки присылают событие MESSAGE_EVENT с payload.
Текстовые сообщения (имя, телефон, дата) приходят как обычные message_new.
"""

import logging
import random
import re

from vkbottle import GroupEventType, VKAPIError
from vkbottle.bot import Bot, Message, MessageEvent

import config
import keyboards
import texts
from price import CATALOG
from storage import save_request

logger = logging.getLogger(__name__)

# Состояния диалога в памяти: user_id -> данные записи.
# Для учебного проекта этого достаточно. После перезапуска бота
# незаконченные заявки забываются — это нормально для учебной версии.
user_states: dict[int, dict] = {}


# --- Вспомогательные функции ---------------------------------------------


def reset_state(user_id: int) -> None:
    """Убирает состояние диалога пользователя."""
    user_states.pop(user_id, None)


def start_booking(user_id: int, category: str | None = None) -> None:
    """Начинает оформление записи (можно сразу с выбранной категорией)."""
    if category not in CATALOG:
        category = None
    user_states[user_id] = {
        "step": "name",
        "name": "",
        "phone": "",
        "category": category,
        "service": "",
        "datetime": "",
    }


def submit_booking(user_id: int) -> dict | None:
    """Сохраняет заявку, если пользователь на шаге подтверждения."""
    state = user_states.get(user_id)
    if not state or state["step"] != "confirm":
        return None

    record = save_request(
        {
            "vk_user_id": user_id,
            "name": state["name"],
            "phone": state["phone"],
            "category": CATALOG[state["category"]]["title"],
            "service": state["service"],
            "datetime": state["datetime"],
        }
    )
    reset_state(user_id)
    logger.info("Новая заявка %s от vk.com/id%s", record["id"], user_id)
    return record


async def answer_event(event: MessageEvent) -> None:
    """Подтверждает нажатие кнопки, чтобы у клиента перестал крутиться индикатор.

    VK ждёт ответ на событие callback-кнопки. Даже если бот уже отправил
    сообщение, полезно явно ответить на событие пустым ответом.
    """
    try:
        await event.send_empty_answer()
    except VKAPIError:
        # Событие могло устареть — это не критично для работы сценария.
        logger.debug("Не удалось подтвердить событие кнопки", exc_info=True)


async def edit_screen(event: MessageEvent, text: str, keyboard) -> None:
    """Меняет текущее сообщение с кнопками (чтобы не засорять чат).

    Если VK не передал conversation_message_id (так бывает в некоторых
    сообщениях), редактирование невозможно — тогда отправляем новое сообщение.
    """
    keyboard_json = keyboard.get_json()
    if not event.conversation_message_id:
        await event.send_message(message=text, keyboard=keyboard_json)
    else:
        try:
            await event.edit_message(message=text, keyboard=keyboard_json)
        except VKAPIError:
            logger.warning(
                "Не удалось изменить сообщение, отправляю новое", exc_info=True
            )
            await event.send_message(message=text, keyboard=keyboard_json)
    await answer_event(event)


async def send_screen(event: MessageEvent, text: str, keyboard) -> None:
    """Отправляет новое сообщение с кнопками."""
    await event.send_message(message=text, keyboard=keyboard.get_json())
    await answer_event(event)


# --- Регистрация обработчиков --------------------------------------------


def setup_handlers(bot: Bot) -> None:
    """Привязывает все обработчики к экземпляру бота."""

    async def notify_admin(record: dict, user_id: int) -> None:
        """Отправляет копию заявки администратору (если задан ADMIN_ID)."""
        if not config.ADMIN_ID:
            return
        notification = (
            "🆕 Новая заявка с бота\n\n"
            f"№{record['id']} · {record['created_at']}\n"
            f"👤 {record['name']}\n"
            f"📞 {record['phone']}\n"
            f"💇 {record['service']} ({record['category']})\n"
            f"🗓 {record['datetime']}\n"
            f"🔗 https://vk.com/id{user_id}"
        )
        try:
            await bot.api.messages.send(
                peer_id=config.ADMIN_ID,
                message=notification,
                random_id=random.randint(1, 2**31 - 1),
            )
        except Exception:
            # Ошибка уведомления не должна ломать оформление заявки.
            logger.exception("Не удалось отправить уведомление администратору")

    # ------------------------------------------------------------------
    # Нажатия на callback-кнопки
    # ------------------------------------------------------------------
    @bot.on.raw_event(GroupEventType.MESSAGE_EVENT, dataclass=MessageEvent)
    async def handle_callback(event: MessageEvent) -> None:
        payload = event.payload or {}
        command = str(payload.get("cmd", ""))
        user_id = event.user_id
        logger.debug(
            "Callback: cmd=%s, conversation_message_id=%s",
            command,
            event.conversation_message_id,
        )

        # Главное меню и информационные разделы
        if command == "main":
            reset_state(user_id)
            await edit_screen(event, texts.MAIN_MENU, keyboards.main_menu())
            return

        if command == "services":
            await edit_screen(event, texts.SERVICES_MENU, keyboards.services_categories())
            return

        if command == "cat":
            category = payload.get("key")
            if category not in CATALOG:
                await event.show_snackbar("Категория не найдена")
                return
            await edit_screen(
                event,
                texts.category_text(category),
                keyboards.category_actions(category),
            )
            return

        if command == "contacts":
            await edit_screen(event, texts.CONTACTS, keyboards.back_to_main())
            return

        if command == "promos":
            await edit_screen(event, texts.PROMOS, keyboards.back_to_main())
            return

        # Запись
        if command == "book":
            # Пользователь мог нажать «Записаться» на экране категории —
            # тогда payload содержит cat и категория подставится сразу.
            start_booking(user_id, payload.get("cat"))
            await send_screen(event, texts.ASK_NAME, keyboards.cancel_booking())
            return

        if command == "bookcat_menu":
            state = user_states.get(user_id)
            if not state:
                start_booking(user_id)
                await send_screen(event, texts.ASK_NAME, keyboards.cancel_booking())
                return
            state["step"] = "category"
            state["category"] = None
            await edit_screen(event, texts.ASK_CATEGORY, keyboards.booking_categories())
            return

        if command == "bookcat":
            category = payload.get("key")
            if category not in CATALOG:
                await event.show_snackbar("Категория не найдена")
                return
            state = user_states.get(user_id)
            if not state:
                # Состояние потерялось (например, бот перезапускался).
                start_booking(user_id, category)
                await send_screen(event, texts.ASK_NAME, keyboards.cancel_booking())
                return
            state["category"] = category
            state["step"] = "service"
            await edit_screen(
                event,
                texts.booking_services_text(category),
                keyboards.booking_service_actions(),
            )
            return

        if command == "confirm":
            record = submit_booking(user_id)
            if record is None:
                await event.show_snackbar("Заявка уже отправлена или устарела")
                return
            await edit_screen(event, texts.saved_text(record), keyboards.main_menu())
            await notify_admin(record, user_id)
            return

        if command == "restart_book":
            start_booking(user_id)
            await edit_screen(event, texts.ASK_NAME, keyboards.cancel_booking())
            return

        if command == "cancel":
            reset_state(user_id)
            await edit_screen(event, texts.CANCELLED, keyboards.main_menu())
            return

        # Устаревшая кнопка из старого сообщения
        await event.show_snackbar("Кнопка устарела. Откройте меню заново 🙂")

    # ------------------------------------------------------------------
    # Текстовые сообщения: /start, имя, телефон, номер услуги, дата
    # ------------------------------------------------------------------
    @bot.on.message()
    async def handle_message(message: Message) -> None:
        text = (message.text or "").strip()
        lowered = text.lower()
        user_id = message.from_id

        # Команда /start и кнопка «Начать» всегда возвращают в меню
        if lowered in {"/start", "start", "начать", "меню", "главное меню", "в меню"}:
            reset_state(user_id)
            await message.answer(
                texts.MAIN_MENU,
                keyboard=keyboards.main_menu().get_json(),
            )
            return

        state = user_states.get(user_id)
        if state is None:
            await message.answer(
                texts.UNKNOWN,
                keyboard=keyboards.main_menu().get_json(),
            )
            return

        step = state["step"]

        # Шаг 1. Имя
        if step == "name":
            if (
                len(text) < 2
                or len(text) > 60
                or not re.search(r"[A-Za-zА-Яа-яЁё]", text)
            ):
                await message.answer(
                    texts.INVALID_NAME,
                    keyboard=keyboards.cancel_booking().get_json(),
                )
                return
            state["name"] = text
            state["step"] = "phone"
            await message.answer(
                texts.ASK_PHONE,
                keyboard=keyboards.cancel_booking().get_json(),
            )
            return

        # Шаг 2. Телефон
        if step == "phone":
            digits = re.sub(r"\D", "", text)
            if not 10 <= len(digits) <= 15:
                await message.answer(
                    texts.INVALID_PHONE,
                    keyboard=keyboards.cancel_booking().get_json(),
                )
                return
            state["phone"] = text

            # Если категория уже выбрана (пришли из раздела услуг),
            # сразу показываем список услуг этой категории.
            if state["category"]:
                state["step"] = "service"
                await message.answer(
                    texts.booking_services_text(state["category"]),
                    keyboard=keyboards.booking_service_actions().get_json(),
                )
            else:
                state["step"] = "category"
                await message.answer(
                    texts.ASK_CATEGORY,
                    keyboard=keyboards.booking_categories().get_json(),
                )
            return

        # Шаг 3. Номер услуги из списка
        if step == "service":
            category = state.get("category")
            if category not in CATALOG:
                reset_state(user_id)
                await message.answer(
                    texts.UNKNOWN,
                    keyboard=keyboards.main_menu().get_json(),
                )
                return

            services = CATALOG[category]["services"]
            if not re.fullmatch(r"\d{1,2}", text) or not 1 <= int(text) <= len(services):
                await message.answer(
                    texts.invalid_service_text(len(services)),
                    keyboard=keyboards.booking_service_actions().get_json(),
                )
                return

            state["service"] = services[int(text) - 1]["name"]
            state["step"] = "datetime"
            await message.answer(
                texts.ASK_DATETIME,
                keyboard=keyboards.cancel_booking().get_json(),
            )
            return

        # Шаг 4. Дата и время
        if step == "datetime":
            if not text or len(text) > 100:
                await message.answer(
                    texts.INVALID_DATETIME,
                    keyboard=keyboards.cancel_booking().get_json(),
                )
                return
            state["datetime"] = text
            state["step"] = "confirm"
            await message.answer(
                texts.booking_summary(state),
                keyboard=keyboards.confirm_booking().get_json(),
            )
            return

        # Шаг 5. Подтверждение (можно ответить текстом «да»)
        if step == "confirm":
            if lowered in {"да", "подтвердить", "подтверждаю", "ок", "ok"}:
                record = submit_booking(user_id)
                if record is not None:
                    await message.answer(
                        texts.saved_text(record),
                        keyboard=keyboards.main_menu().get_json(),
                    )
                    await notify_admin(record, user_id)
                return
            await message.answer(
                texts.USE_BUTTONS_CONFIRM,
                keyboard=keyboards.confirm_booking().get_json(),
            )
            return

        # Ждём нажатия кнопки категории
        if step == "category":
            await message.answer(
                texts.USE_BUTTONS_CATEGORY,
                keyboard=keyboards.booking_categories().get_json(),
            )
            return

        # Неизвестное состояние — сбрасываем и показываем меню
        reset_state(user_id)
        await message.answer(
            texts.UNKNOWN,
            keyboard=keyboards.main_menu().get_json(),
        )
