"""
Model backend interfaces.

The benchmark harness uses this interface so different SLM backends can be swapped
without changing the measurement or control-plane logic.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class ModelBackend(ABC):
    """
    Abstract interface for text generation backends.
    """

    @abstractmethod
    def generate_sql(self, prompt: str) -> str:
        """
        Generate a SQL query from the given prompt.

        Args:
            prompt: Prompt containing schema and user question.

        Returns:
            SQL string (may be unsafe; will be validated by the control plane).
        """
        raise NotImplementedError
