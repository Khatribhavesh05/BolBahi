"""BolBahi Kirana Store Accountant Tools for Munim ji.

All tool schemas are strictly FLAT (strings, numbers, simple enums; no nested objects,
no unions) ensuring flawless tool execution with Google Gemini, Anthropic Claude, and OpenAI.
Act-first semantics: deterministic arithmetic is performed exclusively by the browser engine;
the LLM must NEVER do math or invent numbers.
"""

import json
import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

try:
    from livekit.agents import function_tool
    from livekit.agents.llm import Tool
except ImportError:
    def function_tool(fn: Any) -> Any:
        class _Info:
            name = fn.__name__
            description = getattr(fn, "__doc__", "")
        fn.info = _Info()
        return fn
    Tool = Any  # type: ignore

logger = logging.getLogger("agent.bolbahi_tools")

VALID_PAYMENTS = ("cash", "upi", "udhaar")
MAX_AMOUNT = 1_000_000.0


def build_bolbahi_tools(
    execute_rpc: Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]],
) -> list[Tool]:
    """Builds the flat, act-first tools for BolBahi's assistant Munim ji."""

    async def _call(name: str, args: dict[str, Any]) -> str:
        t0 = time.perf_counter()
        try:
            res = await execute_rpc(f"bolbahi.{name}", args)
        except Exception as e:
            res = {"ok": False, "error": str(e), "speak": "Ek second, dobara bolein"}
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        res_str = json.dumps(res, ensure_ascii=False)
        logger.info("TOOL %s args=%s -> %s (%dms)", name, json.dumps(args, ensure_ascii=False), res_str, elapsed_ms)
        return res_str

    @function_tool
    async def add_items(lines: str = "") -> str:
        """Add one or multiple items to the current bill. Auto-starts bill if none is open.

        Args:
            lines: Semicolon-separated items. Format: 'name | qty | unit | price(optional)'.
                   Example: 'aata | 2 | kg; cheeni | 3 | kg' or 'chai patti | 1 | kg | 400'.
                   Missing qty defaults to 1.
        """
        raw = lines.strip()
        if not raw:
            return json.dumps({"ok": False, "speak": "Saman ka naam bataiye."})
        return await _call("add_items", {"lines": raw})

    @function_tool
    async def remove_item(name: str = "") -> str:
        """Remove an item line from the current open bill (e.g. 'sugar hata do').

        Args:
            name: Name of the item to remove (e.g. 'cheeni', 'sugar').
        """
        raw = name.strip()
        if not raw:
            return json.dumps({"ok": False, "speak": "Kaun sa saman hatana hai?"})
        return await _call("remove_item", {"name": raw})

    @function_tool
    async def set_quantity(name: str = "", qty: float = 1.0, unit: str = "") -> str:
        """Change quantity of an existing line on the open bill (e.g. 'aata 3 kg kar do').

        Args:
            name: Item name to adjust.
            qty: New quantity. Must be greater than 0.
            unit: Optional unit ('kg', 'g', 'litre', 'packet', 'piece').
        """
        if not name.strip() or qty <= 0:
            return json.dumps({"ok": False, "speak": "Sahi saman aur quantity bataiye."})
        return await _call("set_quantity", {"name": name.strip(), "qty": float(qty), "unit": unit.strip()})

    @function_tool
    async def cancel_bill() -> str:
        """Cancel and clear the currently open bill."""
        return await _call("cancel_bill", {})

    @function_tool
    async def set_customer(name: str = "") -> str:
        """Set customer name on the open bill (e.g. 'Ramesh ji ka bill').

        Args:
            name: Customer name (e.g. 'Ramesh Kumar', 'Sharma ji').
        """
        raw = name.strip()
        if not raw:
            return json.dumps({"ok": False, "speak": "Grahak ka naam bataiye."})
        return await _call("set_customer", {"name": raw})

    @function_tool
    async def finalize_bill(payment: str = "cash") -> str:
        """Finalize the active bill with payment mode: cash, upi, or udhaar (credit).

        Args:
            payment: Payment mode ('cash', 'upi', or 'udhaar').
        """
        pay = payment.lower().strip()
        if pay not in VALID_PAYMENTS:
            return json.dumps({"ok": False, "speak": "Payment cash, UPI ya udhaar bataiye."})
        return await _call("finalize_bill", {"payment": pay})

    @function_tool
    async def set_customer_phone(phone: str = "") -> str:
        """Save customer's 10-digit mobile number before sending bill.

        Args:
            phone: The 10-digit phone number.
        """
        return await _call("set_customer_phone", {"phone": phone.strip()})

    @function_tool
    async def send_bill() -> str:
        """Send the finalized bill via WhatsApp."""
        return await _call("send_bill", {})

    @function_tool
    async def set_rate(name: str = "", price: float = 0.0, unit: str = "") -> str:
        """Update the selling price of an EXISTING catalog product (e.g. 'aata ka rate 42 kar do').

        Args:
            name: Existing product name.
            price: New price in rupees. Must be greater than 0 and up to 1,000,000.
            unit: Optional unit. If omitted, retains existing product unit.
        """
        if not name.strip() or price <= 0 or price > MAX_AMOUNT:
            return json.dumps({"ok": False, "speak": "Sahi saman aur bhaav bataiye."})
        return await _call("set_rate", {"name": name.strip(), "price": float(price), "unit": unit.strip()})

    @function_tool
    async def record_payment(customer: str = "", amount: float = 0.0) -> str:
        """Record credit payment received from a customer (e.g. 'Ramesh ne 200 diye').

        Args:
            customer: Customer name.
            amount: Rupee amount paid. Must be greater than 0 and up to 1,000,000.
        """
        if not customer.strip() or amount <= 0 or amount > MAX_AMOUNT:
            return json.dumps({"ok": False, "speak": "Customer aur sahi amount bataiye."})
        return await _call("record_payment", {"customer": customer.strip(), "amount": float(amount)})

    @function_tool
    async def add_stock(name: str = "", qty: float = 0.0, unit: str = "kg") -> str:
        """Add inventory stock for a product (e.g. '50 kg aata aaya').

        Args:
            name: Product name.
            qty: Quantity added. Must be greater than 0.
            unit: Unit ('kg', 'litre', 'packet', 'piece', etc.).
        """
        if not name.strip() or qty <= 0:
            return json.dumps({"ok": False, "speak": "Saman aur quantity bataiye."})
        return await _call("add_stock", {"name": name.strip(), "qty": float(qty), "unit": unit.strip()})

    @function_tool
    async def check_balance(customer: str = "") -> str:
        """Check pending credit balance (udhaar) for a customer (e.g. 'Ramesh ka kitna baaki?').

        Args:
            customer: Customer name.
        """
        if not customer.strip():
            return json.dumps({"ok": False, "speak": "Kiska baaki check karna hai?"})
        return await _call("check_balance", {"customer": customer.strip()})

    @function_tool
    async def list_pending(limit: int = 5) -> str:
        """List customers with highest pending credit balance (e.g. 'sabse zyada udhaar kiska hai?').

        Args:
            limit: Number of customers to list (default 5).
        """
        return await _call("list_pending", {"limit": int(limit)})

    @function_tool
    async def check_stock(name: str = "") -> str:
        """Check current available stock for an item (e.g. 'chawal kitna bacha?').

        Args:
            name: Product name.
        """
        if not name.strip():
            return json.dumps({"ok": False, "speak": "Kaun se saman ka stock dekhna hai?"})
        return await _call("check_stock", {"name": name.strip()})

    @function_tool
    async def low_stock() -> str:
        """List items that are low on stock and need reordering (e.g. 'kya khatam ho raha hai?')."""
        return await _call("low_stock", {})

    @function_tool
    async def daily_summary() -> str:
        """Get today's total sales and shop summary (e.g. 'aaj ka hisaab')."""
        return await _call("daily_summary", {})

    @function_tool
    async def undo_last() -> str:
        """Undo the last finalized transaction (e.g. 'galti ho gayi / undo karo')."""
        return await _call("undo_last", {})

    return [
        add_items,
        remove_item,
        set_quantity,
        cancel_bill,
        set_customer,
        finalize_bill,
        set_customer_phone,
        send_bill,
        set_rate,
        record_payment,
        add_stock,
        check_balance,
        list_pending,
        check_stock,
        low_stock,
        daily_summary,
        undo_last,
    ]
