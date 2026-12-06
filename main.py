# Главная программа: общение со студентом.
import os
import sys

from journal import save_event
from knowledge_base import KnowledgeBaseError, find_answer, find_handoff

UNKNOWN_ANSWER = (
    "Я не знаю ответа на этот вопрос и не хочу предполагать. "
    "Попробуй уточнить вопрос или проверь информацию на официальном сайте МГТУ."
)
SERVICE_UNAVAILABLE = (
    "Сейчас сервис недоступен. Попробуй позже или проверь информацию "
    "на официальном сайте МГТУ."
)


def _read_windows_question(get_character):
    question = []
    sys.stdout.write("\nТы: ")
    sys.stdout.flush()

    while True:
        character = get_character()
        if character in ("\x00", "\xe0"):
            key_code = get_character()
            if character == "\x00" and key_code == ">":
                sys.stdout.write(
                    "\nБот: Автоматическое соединение с сотрудником недоступно. "
                    "Опиши проблему текстом, и я подскажу, куда обратиться.\nТы: "
                )
                sys.stdout.flush()
            continue

        if character == "\r":
            sys.stdout.write("\n")
            return "".join(question).strip()
        if character == "\x03":
            raise KeyboardInterrupt
        if character == "\b":
            if question:
                question.pop()
                sys.stdout.write("\b \b")
                sys.stdout.flush()
            continue

        question.append(character)
        sys.stdout.write(character)
        sys.stdout.flush()


def read_question():
    if os.name == "nt" and sys.stdin.isatty():
        import msvcrt

        return _read_windows_question(msvcrt.getwch)
    return input("\nТы: ").strip()


def main():
    print("Привет! Я помощник первокурсника Бауманки.")
    print("Задай вопрос из базы знаний. Для завершения напиши: выход")

    while True:
        question = read_question()
        if question.lower() == "выход":
            print("Бот: До встречи!")
            break
        if not question:
            print("Бот: Напиши, пожалуйста, вопрос.")
            continue

         # Проверяем, нужно ли передать вопрос человеку
        handoff = find_handoff(question)

        if handoff is not None:
            print("Бот:", handoff)

            # Записываем передачу человеку
            save_event("Помощь", "Передача человеку")
            continue

        # Пробуем найти ответ в базе знаний
        try:
            answer = find_answer(question)

        # Если база знаний не работает
        except KnowledgeBaseError:
            print("Бот:", SERVICE_UNAVAILABLE)

            # Записываем ошибку базы знаний
            save_event("Ошибка", "База знаний недоступна")
            continue

        # Если бот не знает ответа
        if answer is None:
            print("Бот:", UNKNOWN_ANSWER)

            # Записываем неизвестный вопрос
            save_event("Неизвестный вопрос", "Запасной ответ")

        # Если бот нашёл ответ
        else:
            print("Бот:", answer)

            # Записываем успешный ответ
            save_event("База знаний", "Бот ответил")


if __name__ == "__main__":
    main()
