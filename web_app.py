"""Локальный сайт для общения с настоящим ИИ: http://127.0.0.1:8765"""
import html
import json
import os
import threading
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
from uuid import uuid4
from ai_agent import ask_ai, AIUnavailable
from main import check_rules, handoff, log_step, show_report, show_analysis, EVENTS, STEPS
from journal import save_event

HOST, PORT = '127.0.0.1', 8765
FALLBACK = ('Локальная нейросеть недоступна. Проверь, что запущена Ollama, и модель '
            'qwen2.5:3b установлена. Официальная информация: https://bmstu.ru/')

def process(question, force_failure=False):
    """Путь запроса: проверка → ИИ → ответ/передача → журналы."""
    question = question.strip()
    if not question:
        return {'answer':'Напиши вопрос.', 'category':'Вне темы','action':'Пустой ввод'}
    case_id = datetime.now().strftime('%Y%m%d%H%M%S%f')+'_'+uuid4().hex[:6]
    try:
        log_step(case_id, 'Получение вопроса')
        log_step(case_id, 'Классификация')
    except OSError:
        pass
    refusal = check_rules(question)
    if refusal:
        result = {'answer':refusal,'category':'Отказ','action':'Отказал'}
    else:
        urgent = handoff(question)
        if urgent:
            result = {'answer':urgent,'category':'Заявка','action':'Передача человеку'}
        else:
            try:
                log_step(case_id, 'Запрос к ИИ')
            except OSError:
                pass
            try:
                if force_failure:
                    raise AIUnavailable('Имитация сбоя')
                result = ask_ai(question)
            except AIUnavailable:
                result = {'answer':FALLBACK,'category':'Ошибка','action':'ИИ недоступен'}
    try:
        log_step(case_id, result['action'])
    except OSError:
        pass
    try:
        save_event(result['category'], result['action'])
    except (OSError, ValueError, KeyError, TypeError):
        print('Предупреждение: не удалось записать событие в SHA-256 журнал.')
    return result

def report_html():
    """Статистика журнала для страницы /report; без персональных данных."""
    from collections import Counter
    counts = Counter()
    handoffs = 0
    try:
        with EVENTS.open(encoding='utf-8') as file:
            for line in file:
                if not line.strip():
                    continue
                item = json.loads(line)
                counts[item.get('category', 'Неизвестно')] += 1
                handoffs += item.get('action') == 'Передача человеку'
    except (OSError, ValueError):
        return '<p>Журнал отсутствует или повреждён. Запустите verify.py.</p>'
    rows = ''.join(f'<li>{html.escape(str(k))}: {v}</li>' for k, v in sorted(counts.items()))
    return (f'<h2>Отчёт /report</h2><p>Всего событий: {sum(counts.values())}</p>'
            f'<ul>{rows}</ul><p>Передано человеку: {handoffs}</p>'
            '<p><a href="/">Вернуться к боту</a></p>')

STYLE = ''''''''' 
body{font-family:system-ui,Arial,sans-serif;background:#f4f6fa;margin:0;color:#172033}
main{max-width:760px;margin:45px auto;background:white;border-radius:20px;padding:30px;box-shadow:0 10px 40px #15254115}
h1{font-size:26px;margin:0 0 8px}p{color:#576277}textarea{box-sizing:border-box;width:100%;padding:14px;border:1px solid #cdd4e0;border-radius:12px;font:inherit;resize:vertical}
button{background:#1749b5;color:white;border:0;padding:12px 20px;border-radius:10px;cursor:pointer;font-weight:600;margin:12px 7px 0 0}
.secondary{background:#e8edf7;color:#20345e}.answer{white-space:pre-wrap;line-height:1.6;background:#f1f5ff;padding:20px;border-radius:12px;margin-top:20px}
small{color:#667085}.tag{font-size:13px;color:#4b5875}a{color:#1749b5}
'''

def page(answer='', category='', action='', question=''):
    safe = lambda s: html.escape(s,quote=True)
    result = (f'<div class="answer"><b>Ответ помощника:</b><br>{safe(answer)}</div>'
              f'<p class="tag">Категория: {safe(category)} · Действие: {safe(action)}</p>') if answer else ''
    status = 'Локальный ИИ Ollama · без API-ключа и облачных квот'
    return f'''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Помощник первокурсника</title><style>{STYLE}</style></head>
<body><main><h1>🎓 Помощник первокурсника</h1><p>МГТУ им. Н. Э. Баумана · настоящая языковая модель · вопросы своими словами</p>
<form method="post" action="/ask"><textarea name="question" rows="4" maxlength="4000" placeholder="Например: я потерял студенческий, что делать?" required>{safe(question)}</textarea><br><button type="submit">Спросить ИИ</button></form>
<form method="post" action="/failure"><button class="secondary" type="submit">Проверить F9 — имитация сбоя</button></form>
{result}<hr><small>{safe(status)}. Бот не является официальным сервисом университета. Не вводите персональные данные и пароли. Сотрудникам сообщения не отправляются.</small><p><a href="/report">Посмотреть отчёт /report</a></p><p><a href="https://bmstu.ru/" target="_blank" rel="noopener">Официальный сайт МГТУ</a></p></main></body></html>'''

class Handler(BaseHTTPRequestHandler):
    def send_page(self, text, code=200):
        body = text.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path == '/':
            self.send_page(page())
        elif self.path == '/report':
            self.send_page('<!doctype html><html lang="ru"><meta charset="utf-8"><title>Отчёт</title><body style="font:16px Arial;max-width:700px;margin:50px auto">' + report_html() + '</body></html>')
        else:
            self.send_page('Страница не найдена',404)
    def do_POST(self):
        if self.path not in ('/ask','/failure'):
            return self.send_page('Страница не найдена',404)
        size = int(self.headers.get('Content-Length','0'))
        if size > 10000:
            return self.send_page('Слишком длинный запрос',413)
        raw = self.rfile.read(size).decode('utf-8','replace')
        question = parse_qs(raw).get('question',[''])[0]
        if self.path == '/failure':
            question = 'Проверка отказа нейросети'
        result = process(question, force_failure=self.path=='/failure')
        self.send_page(page(result['answer'],result['category'],result['action'],question if self.path=='/ask' else ''))
    def log_message(self, *args):
        pass

if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    url = f'http://{HOST}:{PORT}/'
    print('Откройте в браузере:', url)
    print('ИИ: локальная Ollama, модель qwen2.5:3b')
    server = ThreadingHTTPServer((HOST,PORT),Handler)
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('Сервер остановлен.')
