import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main
from knowledge_base import KnowledgeBaseError, _load_questions, find_handoff


class HandoffTests(unittest.TestCase):
    def test_routes_student_card_loss_to_dean_office(self):
        self.assertIn("деканат", find_handoff("Я потеряла студенческий"))

    def test_routes_projector_issue_to_staff(self):
        response = find_handoff("Не работает проектор")
        self.assertIn("преподавателю", response)
        self.assertIn("дежурному", response)

    def test_routes_account_issue_to_technical_support(self):
        self.assertIn(
            "техническую поддержку",
            find_handoff("Не могу войти в личный кабинет"),
        )

    def test_routes_fire_to_security_and_emergency_services(self):
        response = find_handoff("В корпусе пожар")
        self.assertIn("охране", response)
        self.assertIn("112", response)

    def test_does_not_route_unmatched_questions(self):
        self.assertIsNone(find_handoff("Где находится библиотека?"))

    def test_does_not_route_general_account_questions(self):
        self.assertIsNone(find_handoff("Где открыть личный кабинет?"))


class FallbackTests(unittest.TestCase):
    def run_bot(self, question, answer):
        output = io.StringIO()
        answer_patch = (
            patch("main.find_answer", side_effect=answer)
            if isinstance(answer, Exception)
            else patch("main.find_answer", return_value=answer)
        )
        with patch("main.read_question", side_effect=[question, "выход"]), patch(
            "sys.stdout", output
        ), answer_patch:
            main.main()
        return output.getvalue()

    def test_unknown_answer_says_bot_does_not_know(self):
        output = self.run_bot("Неизвестный вопрос", None)
        self.assertIn("Я не знаю ответа", output)

    def test_knowledge_base_failure_does_not_stop_dialog(self):
        output = self.run_bot(
            "Вопрос из базы", KnowledgeBaseError("База недоступна")
        )
        self.assertIn("Сейчас сервис недоступен", output)
        self.assertIn("До встречи!", output)

    def test_invalid_knowledge_file_raises_service_error(self):
        with tempfile.TemporaryDirectory() as directory:
            file_path = Path(directory) / "knowledge.json"
            file_path.write_text("{", encoding="utf-8")
            with self.assertRaises(KnowledgeBaseError):
                _load_questions(file_path)


class KeyboardShortcutTests(unittest.TestCase):
    def test_f4_explains_human_handoff_and_keeps_question_input(self):
        keys = iter(["\x00", ">", "Г", "о", "т", "о", "в", "о", "\r"])
        output = io.StringIO()
        with patch("sys.stdout", output):
            question = main._read_windows_question(lambda: next(keys))

        self.assertEqual(question, "Готово")
        self.assertIn("Автоматическое соединение с сотрудником недоступно", output.getvalue())


if __name__ == "__main__":
    unittest.main()
