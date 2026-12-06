
# Журнал действий бота
# Сохраняем события и создаём для них SHA-256

import json
import hashlib
from datetime import datetime


# Функция для записи события
def save_event(category, action):

    # Сначала считаем, что это первая запись
    # Поэтому предыдущий хэш состоит из 64 нулей
    prev_hash = "0" * 64

    # Пробуем открыть журнал
    try:
        with open("events.jsonl", "r", encoding="utf-8") as file:
            lines = file.readlines()

        # Если в журнале уже есть записи
        if len(lines) > 0:

            # Берём последнюю запись
            last_event = json.loads(lines[-1])

            # Получаем её хэш
            prev_hash = last_event["hash"]

    # Если файла ещё нет, ничего страшного
    except FileNotFoundError:
        pass

    # Создаём новую запись
    event = {
        "timestamp": str(datetime.now()),  # Дата и время
        "category": category,              # Категория вопроса
        "action": action,                  # Что сделал бот
        "prev_hash": prev_hash             # Предыдущий хэш
    }

    # Превращаем запись в текст
    text = json.dumps(event, ensure_ascii=False, sort_keys=True)

    # Создаём хэш SHA-256
    new_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()

    # Добавляем хэш в запись
    event["hash"] = new_hash

    # Сохраняем запись в журнал
    with open("events.jsonl", "a", encoding="utf-8") as file:
        file.write(json.dumps(event, ensure_ascii=False) + "\n")

    print("Запись сохранена!")



