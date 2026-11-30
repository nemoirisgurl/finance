import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch

from helpers import helpers
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda


class AITransactionContextTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "finance.db")
        self.db_path_patcher = patch.object(helpers, "DB_PATH", self.db_path)
        self.db_path_patcher.start()

        with closing(sqlite3.connect(self.db_path)) as con:
            con.execute(
                """
                CREATE TABLE transactions (
                    id INTEGER PRIMARY KEY,
                    transaction_name TEXT,
                    transaction_type TEXT,
                    amount REAL,
                    transaction_date TEXT
                )
                """
            )
            for transaction_id in range(1, 206):
                month = ((transaction_id - 1) % 12) + 1
                year = 2024 + (transaction_id - 1) // 12
                transaction_type = (
                    "income" if transaction_id % 2 == 0 else "expense"
                )
                con.execute(
                    """
                    INSERT INTO transactions
                        (id, transaction_name, transaction_type, amount, transaction_date)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        transaction_id,
                        f"Transaction {transaction_id}",
                        transaction_type,
                        transaction_id,
                        f"{year:04d}-{month:02d}-15",
                    ),
                )
            con.commit()

    def tearDown(self):
        self.db_path_patcher.stop()
        self.temp_dir.cleanup()

    def test_context_includes_all_time_and_monthly_summaries(self):
        context = helpers._get_ai_transaction_context()

        self.assertEqual(context["all_time_summary"]["transaction_count"], 205)
        self.assertEqual(context["all_time_summary"]["income_total"], 10506)
        self.assertEqual(context["all_time_summary"]["expense_total"], 10609)
        self.assertEqual(context["all_time_summary"]["net_balance"], -103)
        self.assertEqual(len(context["monthly_summary"]), 12)

    def test_context_includes_only_200_most_recent_transactions(self):
        context = helpers._get_ai_transaction_context()
        transactions = context["recent_transactions"]

        self.assertEqual(len(transactions), 200)
        self.assertEqual(transactions[0]["id"], 205)
        self.assertEqual(transactions[-1]["id"], 6)

    def test_ai_response_includes_transaction_context(self):
        captured_prompt = {}

        def capture_prompt(prompt_value):
            captured_prompt["value"] = prompt_value.to_string()
            return AIMessage(content="Mock response")

        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}),
            patch.object(
                helpers,
                "ChatOpenAI",
                return_value=RunnableLambda(capture_prompt),
            ),
        ):
            response = helpers.get_ai_response("How much did I earn?")

        self.assertEqual(response, "Mock response")
        self.assertIn("How much did I earn?", captured_prompt["value"])
        self.assertIn('"transaction_count": 205', captured_prompt["value"])
        self.assertIn('"id": 205', captured_prompt["value"])


if __name__ == "__main__":
    unittest.main()
