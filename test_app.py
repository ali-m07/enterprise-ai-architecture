import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def ask(q):
    return client.post("/ask", json={"question": q}).json()


@patch.dict("os.environ", {"OLLAMA_MODEL": ""})
class Routing(unittest.TestCase):
    def test_excerpt(self):
        self.assertEqual(ask("How do I submit travel expense receipts?")["sources"][0]["id"], "FIN-01")

    def test_review(self):
        for question in ["What is the salary?", "Request access", "VPN access salary bonus holiday"]:
            self.assertEqual(ask(question)["status"], "review")

    def test_generation(self):
        with patch.dict("os.environ", {"OLLAMA_MODEL": "test"}), patch("app.generate") as model:
            model.return_value = {"answer": "Tomorrow", "quote": "within one day"}
            self.assertEqual(ask("travel expense")["status"], "review")
            model.return_value = {"answer": "14 days", "quote": "within 14 days"}
            self.assertEqual(ask("travel expense")["status"], "draft")
            model.side_effect = ValueError()
            self.assertEqual(ask("travel expense")["status"], "review")

    def test_size_limit(self):
        self.assertEqual(client.post("/ask", json={"question": "x"*501}).status_code, 422)
