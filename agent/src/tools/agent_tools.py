"""What the model may ask for. Each returns None when code is answering."""

from collections.abc import Callable

from livekit.agents import function_tool
from livekit.agents.llm import Tool

from flow import ConversationFlow


def build_tools(flow: ConversationFlow, last_user_text: Callable[[], str]) -> list[Tool]:
    @function_tool
    async def read_document(text: str = "") -> str | None:
        """Read the loaded document aloud, from where it was left. The system speaks; add nothing.

        Args:
            text: Leave empty. Only if the user asked to hear words they said themselves, those
                words copied unchanged.
        """
        return flow.read(text, last_user_text())

    @function_tool
    async def explain_simply(text: str = "", language: str = "") -> str | None:
        """Explain the loaded document in simple words. The system speaks; add nothing.

        Args:
            text: Leave empty; the system already has the document.
            language: Only if the user asked for this explanation in a particular language, its
                name, such as "Tamil".
        """
        return flow.explain(language)

    @function_tool
    async def answer_question(question: str) -> str | None:
        """Answer a question about the loaded document. The system speaks; add nothing.

        Args:
            question: What the user wants to know, in their words.
        """
        return flow.answer(question)

    @function_tool
    async def check_scam(text: str = "") -> str | None:
        """Check whether a message may be a scam. The system speaks; add nothing.

        Args:
            text: Only if the user said the suspicious words themselves, copied unchanged.
                Empty to check the loaded document.
        """
        return flow.check_scam(text, last_user_text())

    @function_tool
    async def set_language(lang: str) -> str | None:
        """Change the language Drishti speaks, only when the user asks. The system speaks.

        Args:
            lang: The language name or code, such as "Tamil", "hi", "hinglish" or "en".
        """
        return flow.set_language(lang)

    @function_tool
    async def end_session() -> None:
        """Say goodbye and end the call. Only when the user says they are finished."""
        flow.finish()

    return [read_document, explain_simply, answer_question, check_scam, set_language, end_session]
