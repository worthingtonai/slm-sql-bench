"""
Deterministic stub model for early development and testing.

This backend returns known-good SQL for known questions. It is intentionally boring so the
benchmark harness and safety checks can be validated before plugging in a real SLM.
"""

from __future__ import annotations

from slm_sql_bench.models.base import ModelBackend


class StubBackend(ModelBackend):
    """
    Deterministic backend that returns SQL for known questions.

    If an unknown question is provided, it returns a safe fallback query.
    """

    @staticmethod
    def _extract_question(prompt: str) -> str:
        """
        Extract the question text from the prompt.

        Args:
            prompt: Prompt that includes a "Question:" block and ends with "SQL:".

        Returns:
            Extracted question text (may be empty if parsing fails).
        """
        marker = "Question:\n"
        if marker not in prompt:
            return ""
        tail = prompt.split(marker, maxsplit=1)[-1]
        return tail.split("\n\nSQL:", maxsplit=1)[0].strip()

    def generate_sql(self, prompt: str) -> str:
        """
        Generate SQL based on the parsed question segment in the prompt.

        Args:
            prompt: Prompt that includes a "Question:" block.

        Returns:
            A single SELECT SQL statement.
        """
        question = self._extract_question(prompt)
        normalized = question.lower()

        if "total orders by country" in normalized:
            # Chinook: Invoice has BillingCountry and Total.
            return (
                "SELECT "
                "BillingCountry AS country, "
                "COUNT(InvoiceId) AS invoice_count, "
                "ROUND(SUM(Total), 2) AS total_sales "
                "FROM Invoice "
                "GROUP BY BillingCountry "
                "ORDER BY total_sales DESC"
            )

        if "top customers by spending" in normalized:
            # Chinook: Customer joins to Invoice via CustomerId; Invoice.Total is per-invoice total.
            return (
                "SELECT "
                "c.FirstName || ' ' || c.LastName AS customer, "
                "ROUND(SUM(i.Total), 2) AS total_spent "
                "FROM Customer AS c "
                "JOIN Invoice AS i ON i.CustomerId = c.CustomerId "
                "GROUP BY c.CustomerId "
                "ORDER BY total_spent DESC "
                "LIMIT 5"
            )

        return "SELECT 1 AS ok"
    