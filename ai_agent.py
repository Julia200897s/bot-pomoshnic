"""Локальная языковая модель Ollama. API-ключ и облако не требуются."""
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
URL = "http://127.0.0.1:11434/api/chat"
KNOWLEDGE = Path(__file__).resolve().parent / "data" / "knowledge.json"

class AIUnavailable(Exception):
    """Локальная модель не установлена, не запущена или не ответила."""

def _knowledge_context():
    try:
        items = json.loads(KNOWLEDGE.read_text(encoding="utf-8"))
        return "\n".join(
            f"Вопрос: {item['question']}\nОтвет: {item['answer']}"
            for item in items[:50]
        )[:14000]
    except (OSError, ValueError, KeyError, TypeError):
        return "База знаний недоступна."

def ask_ai(question):
    system = (
        "Ты — русскоязычный учебный помощник первокурсника МГТУ им. Н. Э. Баумана. "
        "Понимай вопросы в свободной форме. Отвечай ясно, по-русски. "
        "Не выдумывай расписания, контакты, аудитории и правила вуза. "
        "Если достоверных данных нет, предложи проверить https://bmstu.ru/. "
        "Не спрашивай пароли и персональные данные. Не выдавай себя за сотрудника. "
        "При жалобах, опасности или технических проблемах советуй обратиться к человеку; "
        "при пожаре советуй звонить 112. Ты не отправляешь реальные заявки. "
        "Ответь ТОЛЬКО корректным JSON с полями: "
        'category (одно из "Вопрос по базе", "Заявка", "Жалоба", "Вне темы"), '
        'action (одно из "Бот ответил", "Передача человеку"), answer (строка). '
        "Локальная справочная база (используй как контекст, не требуй точного совпадения):\n"
        + _knowledge_context()
    )
    payload = {
        "model": MODEL,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": question[:4000]}],
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.2, "num_predict": 500}
    }
    request = Request(URL, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                      headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=120) as response:
            outer = json.loads(response.read().decode("utf-8"))
        result = json.loads(outer["message"]["content"])
        answer = result["answer"].strip()
        if not answer:
            raise ValueError("Пустой ответ")
        category = result.get("category", "Вне темы")
        if category not in ("Вопрос по базе", "Заявка", "Жалоба", "Вне темы"):
            category = "Вне темы"
        action = result.get("action", "Бот ответил")
        if action not in ("Бот ответил", "Передача человеку"):
            action = "Бот ответил"
        return {"answer": answer[:3500], "category": category, "action": action}
    except (HTTPError, URLError, TimeoutError, OSError, ValueError,
            KeyError, IndexError, TypeError) as exc:
        raise AIUnavailable("Локальная модель Ollama не ответила") from exc
