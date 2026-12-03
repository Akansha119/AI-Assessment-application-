"""Deterministic offline provider used for development and tests."""
import re
from typing import List, Optional

from app.ai.base import LLMProvider
from app.services.embedding_service import tokens

_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


class MockProvider(LLMProvider):
    name = "mock"
    model = "mock-deterministic"

    def _facts(self, context: str) -> List[str]:
        facts: List[str] = []
        for line in context.splitlines():
            if line.strip().startswith("[Source:"):
                continue
            for sentence in _SENTENCE_RE.split(line):
                cleaned = " ".join(sentence.split()).strip()
                if len(cleaned) >= 25 and cleaned not in facts:
                    facts.append(cleaned)
        return facts

    def generate_questions(
        self,
        *,
        context: str,
        count: int,
        difficulty: str,
        instructions: Optional[str] = None,
    ) -> List[dict]:
        facts = self._facts(context)
        if not facts:
            facts = ["The source material describes the requested syllabus topic."]
        questions = []
        for index in range(count):
            fact = facts[index % len(facts)]
            keywords = " ".join(tokens(fact)[:8]) or "the topic"
            correct = fact[:220]
            questions.append(
                {
                    "question_text": (
                        f"Based on the source, which statement about {keywords} "
                        f"is correct? ({index + 1})"
                    ),
                    "explanation": f"Source excerpt: {correct}",
                    "difficulty": difficulty,
                    "options": [
                        {"option_id": "A", "option_text": correct, "is_correct": True},
                        {
                            "option_id": "B",
                            "option_text": "The source does not discuss this topic.",
                            "is_correct": False,
                        },
                        {
                            "option_id": "C",
                            "option_text": "The source states the opposite of this fact.",
                            "is_correct": False,
                        },
                        {
                            "option_id": "D",
                            "option_text": "None of the statements is supported by the source.",
                            "is_correct": False,
                        },
                    ],
                }
            )
        return questions

    def answer(self, *, system_prompt: str, user_message: str, context: str) -> str:
        if not context.strip():
            return (
                "I do not have enough indexed source material or recorded results "
                "to answer that safely. Try asking about a topic covered by an "
                "approved source, or take a test so I can use your results."
            )
        excerpt = context.strip()[:1200]
        return (
            "Using only your recorded results and the indexed sources:\n\n"
            f"{excerpt}\n\n"
            "I have not invented any marks, answers, or sources. "
            f"Your question was: {user_message}"
        )
