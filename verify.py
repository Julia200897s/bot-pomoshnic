
# Проверка журнала бота

import json
import hashlib

# Для первой записи используем 64 нуля
prev_hash = "0" * 64

# Открываем журнал
with open("events.jsonl", "r", encoding="utf-8") as file:
    lines = file.readlines()

# Проверяем записи по одной
for line in lines:

    # Получаем данные записи
    event = json.loads(line)

    # Проверяем предыдущий хэш
    if event["prev_hash"] != prev_hash:
        print("Ошибка! Связь записей нарушена.")
        break

    # Сохраняем настоящий хэш из файла
    old_hash = event["hash"]

    # Убираем хэш из записи
    del event["hash"]

    # Превращаем запись в текст
    text = json.dumps(event, ensure_ascii=False, sort_keys=True)

    # Считаем хэш заново
    new_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()

    # Сравниваем два хэша
    if old_hash != new_hash:
        print("Ошибка! Запись была изменена.")
        break

    # Запоминаем хэш для следующей записи
    prev_hash = old_hash

# Если ошибок не было
else:
    print("Всё хорошо! Журнал не изменён.")
