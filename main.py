"""Точка входа: запуск VK-бота.

Запуск:
    python main.py

Остановка:
    Ctrl + C в терминале.
"""

import logging

from vkbottle import Bot

import config
from handlers import setup_handlers


def main() -> None:
    """Создаёт бота, подключает обработчики и запускает Long Poll."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    if not config.VK_BOT_TOKEN:
        raise SystemExit(
            "Не найден токен бота.\n"
            "Создайте файл .env рядом с main.py и добавьте строку:\n"
            "VK_BOT_TOKEN=ваш_токен"
        )

    bot = Bot(token=config.VK_BOT_TOKEN)
    setup_handlers(bot)

    logging.getLogger(__name__).info(
        "Бот запущен. Напишите сообществу ВКонтакте, чтобы проверить."
    )
    # run_forever запускает Long Poll и работает до Ctrl + C.
    try:
        bot.run_forever()
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("Бот остановлен пользователем.")
    except Exception:
        # Самая частая ошибка при первом запуске — у токена не хватает прав.
        logging.getLogger(__name__).exception(
            "Бот остановлен из-за ошибки. Если выше есть 'Access denied' "
            "или 'scopes' — создайте новый токен с правами "
            "«Управление сообществом» и «Сообщения сообщества», "
            "а также включите Long Poll API в настройках сообщества."
        )
        raise SystemExit(1)


if __name__ == "__main__":
    main()
