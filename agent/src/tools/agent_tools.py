"""What the model may ask for. Each returns None when code has already answered."""

from collections.abc import Callable

from livekit.agents import function_tool
from livekit.agents.llm import Tool

from flow import ConversationFlow


def build_tools(flow: ConversationFlow, last_user_text: Callable[[], str]) -> list[Tool]:
    @function_tool
    async def read_latest_message(contact: str) -> str | None:
        """Read out the newest message from a contact. The system speaks it; add nothing.

        Args:
            contact: The contact the user named, such as "Beti" or "Rahul".
        """
        return flow.read_latest(contact)

    @function_tool
    async def start_reply(contact: str, text: str = "") -> str | None:
        """Begin a reply to a contact. The system speaks the next line; add nothing.

        Args:
            contact: The contact the user named.
            text: Only if the user already said the exact words to send, those words copied
                unchanged. Otherwise leave empty.
        """
        return flow.start_reply(contact, text, last_user_text())

    @function_tool
    async def start_payment(payee: str = "", amount: float = 0) -> str | None:
        """Begin a practice payment. The system reads it back and speaks the next line; add nothing.

        Args:
            payee: Who the user wants to pay, as they said it. Empty if they did not say.
            amount: Whole rupees the user said. 0 if they did not say. Never choose it yourself.
        """
        return flow.start_payment(payee, amount, last_user_text())

    @function_tool
    async def identify_banknote() -> None:
        """Turn on the camera and check which rupee note the user is holding. The system speaks
        the next lines; add nothing."""
        flow.identify_note()

    @function_tool
    async def end_session() -> None:
        """Say goodbye and end the call. Only when the user says they are finished."""
        flow.finish()

    return [read_latest_message, start_reply, start_payment, identify_banknote, end_session]
