# Здесь хранятся функции для работы с базой вопросов и ответов.
import json
from pathlib import Path


class KnowledgeBaseError(Exception):
    """Raised when the knowledge base cannot be read or has an invalid format."""


def find_handoff(question):
    question = question.strip().lower()

    if any(word in question for word in ("пожар", "горит", "дым", "возгора")):
        return "Немедленно обратись к охране и позвони 112."

    if "студенческ" in question and any(
        word in question for word in ("потер", "утер", "пропал")
    ):
        return "Обратись в деканат и уточни порядок восстановления студенческого."

    account_problem = any(
        word in question
        for word in (
            "не могу",
            "не получается",
            "не удается",
            "не удаётся",
            "проблем",
            "ошиб",
            "не работает",
            "забыл",
            "забыла",
        )
    )
    if "личн" in question and "кабинет" in question and account_problem:
        return "Обратись в техническую поддержку личного кабинета. Не сообщай пароль боту."

    equipment_issue = any(
        word in question
        for word in ("не работает", "слом", "неисправ", "не включ", "не показывает")
    )
    if equipment_issue and any(
        word in question for word in ("проектор", "оборудован")
    ):
        return "Обратись к преподавателю или дежурному корпуса."

    return None


def _load_questions(file_path):
    try:
        with open(file_path, encoding="utf-8") as file:
            questions = json.load(file)
    except OSError as error:
        raise KnowledgeBaseError("Не удалось открыть базу знаний.") from error
    except (json.JSONDecodeError, UnicodeError) as error:
        raise KnowledgeBaseError("Не удалось прочитать базу знаний.") from error

    if not isinstance(questions, list) or any(
        not isinstance(item, dict)
        or not isinstance(item.get("question"), str)
        or not isinstance(item.get("answer"), str)
        for item in questions
    ):
        raise KnowledgeBaseError("У базы знаний неверный формат.")

    return questions


def find_answer(question):
    file_path = Path(__file__).parent / "data" / "knowledge.json"
    questions = _load_questions(file_path)

    question = question.strip().lower().rstrip("?!. ")
    for item in questions:
        saved = item["question"].strip().lower().rstrip("?!. ")
        if question == saved:
            return item["answer"]
    return None
