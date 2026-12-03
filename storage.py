"""Сохранение заявок в файл requests.json.

Для учебного проекта файла достаточно: он открывается блокнотом,
и преподавателю легко показать результат работы бота.
В реальном проекте заявки лучше хранить в SQLite или отправлять в CRM.
"""

import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4

BASE_DIR = Path(__file__).resolve().parent
REQUESTS_FILE = BASE_DIR / "requests.json"


def _load_requests() -> list[dict]:
    """Читает список заявок из файла. Если файла нет — возвращает []."""
    if not REQUESTS_FILE.exists():
        return []
    try:
        with REQUESTS_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        # Повреждённый файл не должен ронять бота.
        return []


def save_request(data: dict) -> dict:
    """Добавляет заявку в requests.json и возвращает сохранённую запись.

    Поля id и created_at добавляются автоматически.
    """
    record = {
        "id": uuid4().hex[:8],  # короткий номер заявки, например a1b2c3d4
        "created_at": datetime.now().isoformat(timespec="seconds"),
        **data,
    }
    requests = _load_requests()
    requests.append(record)
    with REQUESTS_FILE.open("w", encoding="utf-8") as file:
        json.dump(requests, file, ensure_ascii=False, indent=2)
    return record
