import os
import unittest
from unittest.mock import patch
import ai_agent
from web_app import process

class NewAITests(unittest.TestCase):
    def test_ollama_unavailable(self):
        from urllib.error import URLError
        with patch('ai_agent.urlopen', side_effect=URLError('offline')):
            with self.assertRaises(ai_agent.AIUnavailable):
                ai_agent.ask_ai('Привет')
    def test_ollama_response(self):
        import json
        from unittest.mock import MagicMock
        payload = {'message': {'content': json.dumps({'answer':'Ответ на вопрос', 'category':'Вопрос по базе','action':'Бот ответил'}, ensure_ascii=False)}}
        fake = MagicMock()
        fake.read.return_value = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        context = MagicMock()
        context.__enter__.return_value = fake
        with patch('ai_agent.urlopen', return_value=context):
            result = ai_agent.ask_ai('Где расписание?')
        self.assertEqual(result['answer'], 'Ответ на вопрос')
    def test_real_ai_result_mock(self):
        with patch('web_app.ask_ai', return_value={'answer':'Привет!','category':'Вне темы','action':'Бот ответил'}), patch('web_app.log_step'), patch('web_app.save_event'):
            result = process('Привет')
            self.assertEqual(result['answer'],'Привет!')
    def test_failure_F9(self):
        with patch('web_app.log_step'), patch('web_app.save_event') as event:
            result = process('Как дела?',force_failure=True)
            self.assertEqual(result['action'],'ИИ недоступен')
            event.assert_called_once_with('Ошибка','ИИ недоступен')
    def test_handoff(self):
        with patch('web_app.log_step'), patch('web_app.save_event'):
            result = process('Потерял студенческий')
            self.assertEqual(result['action'],'Передача человеку')

if __name__ == '__main__':
    unittest.main(verbosity=2)
