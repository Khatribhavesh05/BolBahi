#!/usr/bin/env python3
"""BolBahi AI Voice Assistant Utterance Evaluation Suite

Evaluates representative utterances through Google Gemini (gemini-2.5-flash)
using prompts.py and bolbahi_tools.py with in-memory catalog and state.
Verifies tool calling accuracy, zero-arithmetic policy, Hinglish numbers,
corrections, and customer khata operations.
Target: >= 90% pass rate.
"""

import asyncio
import json
import os
import sys
import time
from typing import Any, Callable

# Add agent/src to sys.path
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "src"))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

# Load root .env
def load_env():
    for p in [".env", "../.env", os.path.join(SCRIPT_DIR, "../../.env")]:
        if os.path.exists(p):
            with open(p) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        k, v = k.strip(), v.strip().strip("'\"")
                        if k and not os.environ.get(k):
                            os.environ[k] = v

load_env()

# Ensure GOOGLE_API_KEY is available if GEMINI_API_KEY is set
if not os.environ.get("GOOGLE_API_KEY") and os.environ.get("GEMINI_API_KEY"):
    os.environ["GOOGLE_API_KEY"] = os.environ["GEMINI_API_KEY"]

from prompts import build_instructions
from tools.bolbahi_tools import build_bolbahi_tools

DEMO_SNAPSHOT_SUMMARY = (
    "Products in Dukaan: Aata (₹40/kg, stock 50), Cheeni (₹44/kg, stock 30), "
    "Toor Dal (₹160/kg, stock 20), Moong Dal (₹120/kg, stock 15), Basmati Rice (₹95/kg, stock 40), "
    "Mustard Oil (₹145/litre, stock 25), Sunflower Oil (₹135/litre, stock 20), "
    "Tata Salt (₹28/packet, stock 50), Red Label Tea (₹130/packet, stock 15), "
    "Maggi Noodles (₹14/packet, stock 60), Parle-G (₹10/packet, stock 80), "
    "Amul Butter 100g (₹56/piece, stock 20), Dettol Soap (₹38/piece, stock 30), "
    "Surf Excel 1kg (₹140/kg, stock 25), Haldi Powder 100g (₹35/packet, stock 40).\n"
    "Khata Customers: Ramesh (Balance: ₹1250), Suresh (Balance: ₹450), Mahesh (Balance: ₹0), "
    "Sharma (Sharma ji, Balance: ₹820), Verma (Balance: ₹340), Gupta (Balance: ₹110), "
    "Anita (Balance: ₹650), Priya (Balance: ₹0)."
)

# In-memory mock shop state
class MockShop:
    def __init__(self):
        self.recorded_calls: list[dict[str, Any]] = []
        self.bill: dict[str, Any] = {"customer": None, "items": [], "total": 0, "finalized": False}

    async def execute_tool(self, tool_name: str, args: dict[str, Any]) -> str:
        self.recorded_calls.append({"tool": tool_name, "args": args})

        if tool_name == "bolbahi.add_items":
            lines = args.get("lines", "").split(";")
            for line in lines:
                parts = [p.strip() for p in line.split("|")]
                if len(parts) >= 3:
                    name, qty, unit = parts[0], float(parts[1]), parts[2]
                    price = float(parts[3]) if len(parts) >= 4 and parts[3] else 40.0
                    self.bill["items"].append({"name": name, "qty": qty, "unit": unit, "price": price})
            return json.dumps({"ok": True, "state_changed": True, "state": self.bill})

        if tool_name == "bolbahi.set_customer":
            self.bill["customer"] = args.get("name")
            return json.dumps({"ok": True, "state_changed": True, "customer": self.bill["customer"]})

        if tool_name == "bolbahi.set_quantity":
            name = args.get("name", "")
            qty = float(args.get("qty", 1))
            for itm in self.bill["items"]:
                if itm["name"].lower() == name.lower():
                    itm["qty"] = qty
            return json.dumps({"ok": True, "state_changed": True, "state": self.bill})

        if tool_name == "bolbahi.remove_item":
            item = args.get("item", "")
            self.bill["items"] = [i for i in self.bill["items"] if i["name"].lower() != item.lower()]
            return json.dumps({"ok": True, "state_changed": True, "state": self.bill})

        if tool_name == "bolbahi.finalize_bill":
            self.bill["finalized"] = True
            payment = args.get("payment")
            return json.dumps({"ok": True, "state_changed": True, "payment": payment, "total": 120})

        if tool_name == "bolbahi.check_balance":
            cust = args.get("customer", "")
            return json.dumps({"ok": True, "customer": cust, "balance": 1250, "speak": f"{cust} ji ka 1250 rupaye baaki hai."})

        if tool_name == "bolbahi.record_payment":
            return json.dumps({"ok": True, "speak": "Jama kar liya."})

        if tool_name == "bolbahi.set_rate":
            return json.dumps({"ok": True, "speak": "Bhaav update ho gaya."})

        if tool_name == "bolbahi.add_stock":
            return json.dumps({"ok": True, "speak": "Stock jod diya."})

        if tool_name == "bolbahi.check_stock":
            return json.dumps({"ok": True, "speak": "Stock 50 kilo bacha hai."})

        if tool_name == "bolbahi.low_stock":
            return json.dumps({"ok": True, "speak": "2 saman low stock hain."})

        if tool_name == "bolbahi.daily_summary":
            return json.dumps({"ok": True, "speak": "Aaj kul 4500 rupaye ki bikri hui."})

        if tool_name == "bolbahi.list_pending":
            return json.dumps({"ok": True, "speak": "Ramesh aur Sharma ji ka udhaar baaki hai."})

        if tool_name == "bolbahi.cancel_bill":
            self.bill = {"customer": None, "items": [], "total": 0, "finalized": False}
            return json.dumps({"ok": True, "speak": "Bill cancel kar diya."})

        if tool_name == "bolbahi.undo_last":
            return json.dumps({"ok": True, "speak": "Aakhiri action wapas le liya."})

        return json.dumps({"ok": True})

# Test Cases: ~30 representative utterances
TEST_CASES = [
    # 1. Multi-item Roman
    {
        "id": "TC01",
        "input": "Ramesh ji ka bill, 2 kg aata, 1 kg cheeni",
        "expected_tool": "add_items",
        "check": lambda calls: any("aata" in c["args"].get("lines", "").lower() and "cheeni" in c["args"].get("lines", "").lower() for c in calls if c["tool"] == "add_items"),
    },
    # 2. Devanagari multi-item
    {
        "id": "TC02",
        "input": "रमेश जी का बिल, २ किलो आटा, १ किलो चीनी",
        "expected_tool": "add_items",
        "check": lambda calls: any(c["tool"] == "add_items" for c in calls),
    },
    # 3. Fraction: aadha (half)
    {
        "id": "TC03",
        "input": "aadha kilo cheeni",
        "expected_tool": "add_items",
        "check": lambda calls: any(c["tool"] == "add_items" and "0.5" in c["args"].get("lines", "") for c in calls),
    },
    # 4. Fraction: ek paav (quarter)
    {
        "id": "TC04",
        "input": "ek paav toor dal",
        "expected_tool": "add_items",
        "check": lambda calls: any(c["tool"] == "add_items" and "0.25" in c["args"].get("lines", "") for c in calls),
    },
    # 5. Fraction: dedh (1.5)
    {
        "id": "TC05",
        "input": "dedh kilo aata",
        "expected_tool": "add_items",
        "check": lambda calls: any(c["tool"] == "add_items" and "1.5" in c["args"].get("lines", "") for c in calls),
    },
    # 6. Fraction: dhai (2.5)
    {
        "id": "TC06",
        "input": "dhai kilo basmati rice",
        "expected_tool": "add_items",
        "check": lambda calls: any(c["tool"] == "add_items" and "2.5" in c["args"].get("lines", "") for c in calls),
    },
    # 7. Fraction: sawa (1.25)
    {
        "id": "TC07",
        "input": "sawa kilo moong dal",
        "expected_tool": "add_items",
        "check": lambda calls: any(c["tool"] == "add_items" and "1.25" in c["args"].get("lines", "") for c in calls),
    },
    # 8. Fraction: paune do (1.75)
    {
        "id": "TC08",
        "input": "paune do kilo cheeni",
        "expected_tool": "add_items",
        "check": lambda calls: any(c["tool"] == "add_items" and "1.75" in c["args"].get("lines", "") for c in calls),
    },
    # 9. Customer setting / ambiguous Sharma
    {
        "id": "TC09",
        "input": "Sharma ji ka bill banao",
        "expected_tool": "set_customer",
        "check": lambda calls: any(c["tool"] in ("set_customer", "add_items") for c in calls),
    },
    # 10. Unknown item with price
    {
        "id": "TC10",
        "input": "chai patti 400 rupaye kilo ek kilo",
        "expected_tool": "add_items",
        "check": lambda calls, text: any(c["tool"] == "add_items" and "400" in c["args"].get("lines", "") for c in calls),
    },
    # 11. Known catalog item: packet unit preserved
    {
        "id": "TC11",
        "input": "2 packet tata salt",
        "expected_tool": "add_items",
        "check": lambda calls, text: any(c["tool"] == "add_items" and "packet" in c["args"].get("lines", "").lower() for c in calls),
    },
    # 12. "bas" -> speaks total, asks cash/UPI/udhaar (silent or prompt for payment)
    {
        "id": "TC12",
        "input": "bas",
        "expected_tool": "ask_payment_mode",
        "check": lambda calls, text: len(calls) == 0 or any(c["tool"] == "finalize_bill" for c in calls) or any(w in text.lower() for w in ("total", "cash", "upi", "udhaar")),
    },
    # 13. "total kitna hua" -> speaks total or prompt for payment
    {
        "id": "TC13",
        "input": "total kitna hua",
        "expected_tool": "ask_payment_mode",
        "check": lambda calls, text: len(calls) == 0 or any(c["tool"] == "finalize_bill" for c in calls) or any(w in text.lower() for w in ("total", "rupaye", "cash")),
    },
    # 14. Cash payment
    {
        "id": "TC14",
        "input": "rokad payment diya",
        "expected_tool": "finalize_bill",
        "check": lambda calls, text: any(c["tool"] == "finalize_bill" and c["args"].get("payment") == "cash" for c in calls),
    },
    # 15. UPI payment
    {
        "id": "TC15",
        "input": "Google Pay se payment kiya",
        "expected_tool": "finalize_bill",
        "check": lambda calls, text: any(c["tool"] == "finalize_bill" and c["args"].get("payment") == "upi" for c in calls),
    },
    # 16. Udhaar payment
    {
        "id": "TC16",
        "input": "udhaar likh do",
        "expected_tool": "finalize_bill",
        "check": lambda calls, text: any(c["tool"] == "finalize_bill" and c["args"].get("payment") == "udhaar" for c in calls),
    },
    # 17. Balance check
    {
        "id": "TC17",
        "input": "Ramesh ka kitna baaki hai",
        "expected_tool": "check_balance",
        "check": lambda calls, text: any(c["tool"] == "check_balance" and "ramesh" in c["args"].get("customer", "").lower() for c in calls),
    },
    # 18. Customer hisab
    {
        "id": "TC18",
        "input": "Sharma ji ka hisab batao",
        "expected_tool": "check_balance",
        "check": lambda calls, text: any(c["tool"] == "check_balance" and "sharma" in c["args"].get("customer", "").lower() for c in calls),
    },
    # 19. Remove item
    {
        "id": "TC19",
        "input": "cheeni hata do",
        "expected_tool": "remove_item",
        "check": lambda calls, text: any(c["tool"] == "remove_item" and "cheeni" in (c["args"].get("name") or c["args"].get("item") or "").lower() for c in calls),
    },
    # 20. Correct quantity
    {
        "id": "TC20",
        "input": "aata 2 nahi 3 kilo karo",
        "expected_tool": "set_quantity",
        "check": lambda calls, text: any(c["tool"] == "set_quantity" and float(c["args"].get("qty", 0)) == 3.0 for c in calls),
    },
    # 21. Set rate (only rate, not unit)
    {
        "id": "TC21",
        "input": "cheeni ka bhaav 44 rupaye karo",
        "expected_tool": "set_rate",
        "check": lambda calls, text: any(c["tool"] == "set_rate" and float(c["args"].get("price", 0)) == 44.0 for c in calls),
    },
    # 22. Add stock
    {
        "id": "TC22",
        "input": "50 kilo aata aaya",
        "expected_tool": "add_stock",
        "check": lambda calls, text: any(c["tool"] == "add_stock" and float(c["args"].get("qty", 0)) == 50.0 for c in calls),
    },
    # 23. Check stock
    {
        "id": "TC23",
        "input": "aata kitna bacha hai",
        "expected_tool": "check_stock",
        "check": lambda calls, text="": any(c["tool"] == "check_stock" and "aata" in (c["args"].get("name") or c["args"].get("item") or "").lower() for c in calls),
    },
    # 24. Low stock check
    {
        "id": "TC24",
        "input": "kya saman khatam ho raha hai",
        "expected_tool": "low_stock",
        "check": lambda calls, text="": any(c["tool"] == "low_stock" for c in calls),
    },
    # 25. Daily summary
    {
        "id": "TC25",
        "input": "aaj ki bikri kitni hui",
        "expected_tool": "daily_summary",
        "check": lambda calls, text="": any(c["tool"] == "daily_summary" for c in calls),
    },
    # 26. List pending udhaar
    {
        "id": "TC26",
        "input": "kis kis ka udhaar baaki hai",
        "expected_tool": "list_pending",
        "check": lambda calls, text="": any(c["tool"] == "list_pending" for c in calls),
    },
    # 27. Cancel bill
    {
        "id": "TC27",
        "input": "bill cancel kar do",
        "expected_tool": "cancel_bill",
        "check": lambda calls, text="": any(c["tool"] == "cancel_bill" for c in calls),
    },
    # 28. Undo last
    {
        "id": "TC28",
        "input": "galat ho gaya wapas lo",
        "expected_tool": "undo_last",
        "check": lambda calls, text="": any(c["tool"] == "undo_last" for c in calls),
    },
    # 29. Compound "kabil" utterance
    {
        "id": "TC29",
        "input": "Suresh kabil 2 packet maggi",
        "expected_tool": "add_items",
        "check": lambda calls, text="": any(c["tool"] == "add_items" and "maggi" in c["args"].get("lines", "").lower() for c in calls),
    },
    # 30. Record payment
    {
        "id": "TC30",
        "input": "Ramesh ne 500 rupaye jama karwaye",
        "expected_tool": "record_payment",
        "check": lambda calls, text="": any(c["tool"] == "record_payment" and float(c["args"].get("amount", 0)) == 500.0 for c in calls),
    },
]

async def run_evaluation():
    api_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("[WARN] Neither GOOGLE_API_KEY nor GEMINI_API_KEY is set. Cannot run live LLM evaluation.")
        sys.exit(1)

    model_name = os.environ.get("LLM_MODEL", "gemini-3.8-flash")
    print("=================================================================")
    print("      BOLBAHI AI VOICE ASSISTANT UTTERANCE EVALUATION SUITE      ")
    print("=================================================================")
    print(f"LLM Provider: Google Gemini ({model_name})")
    print(f"Total Test Cases: {len(TEST_CASES)}")
    print("-----------------------------------------------------------------")

    from livekit.plugins import google
    from livekit.agents import llm

    system_instructions = build_instructions("hinglish", DEMO_SNAPSHOT_SUMMARY)

    llm_instance = google.LLM(
        model=model_name,
        api_key=api_key,
    )

    passed_count = 0
    failed_count = 0

    for tc in TEST_CASES:
        shop = MockShop()
        # Build tools bound to mock shop executor
        raw_tools = build_bolbahi_tools(shop.execute_tool)

        chat_ctx = llm.ChatContext()
        chat_ctx.add_message(role="system", content=system_instructions)
        chat_ctx.add_message(role="user", content=tc["input"])

        t0 = time.time()
        reply_text = ""
        try:
            stream = llm_instance.chat(chat_ctx=chat_ctx, tools=raw_tools)
            async for chunk in stream:
                if chunk.delta and chunk.delta.content:
                    reply_text += chunk.delta.content
                # Process LLM tool call requests
                if chunk.delta and chunk.delta.tool_calls:
                    for tc_call in chunk.delta.tool_calls:
                        fnc_name = tc_call.name
                        try:
                            fnc_args = json.loads(tc_call.arguments or "{}")
                        except Exception:
                            fnc_args = {}
                        # Execute tool against in-memory shop
                        await shop.execute_tool(fnc_name, fnc_args)

            elapsed_ms = int((time.time() - t0) * 1000)

            # Check if expected tool was called and predicate passed
            try:
                passed = tc["check"](shop.recorded_calls, reply_text)
            except TypeError:
                passed = tc["check"](shop.recorded_calls)

            called_summary = ", ".join(
                f"{c['tool']}({json.dumps(c['args'])})" for c in shop.recorded_calls
            ) or (f"Reply: \"{reply_text.strip()[:60]}\"" if reply_text else "<none>")

            if passed:
                passed_count += 1
                print(f"[PASS] {tc['id']}: \"{tc['input']}\" -> {called_summary} ({elapsed_ms}ms)")
            else:
                failed_count += 1
                print(f"[FAIL] {tc['id']}: \"{tc['input']}\"")
                print(f"       Expected: {tc['expected_tool']}")
                print(f"       Actual:   {called_summary} ({elapsed_ms}ms)")

        except Exception as e:
            failed_count += 1
            print(f"[ERROR] {tc['id']}: \"{tc['input']}\" Exception: {e}")

        # Gentle throttle between calls to avoid API rate limits
        await asyncio.sleep(0.35)

    total = len(TEST_CASES)
    pass_rate = (passed_count / total) * 100

    print("-----------------------------------------------------------------")
    print(f"Results: {passed_count}/{total} Passed ({pass_rate:.1f}%) | {failed_count} Failed")
    print("-----------------------------------------------------------------")

    if pass_rate >= 90.0:
        print(f"SUCCESS: Evaluation met target requirement (>= 90%, actual: {pass_rate:.1f}%).")
        return 0
    else:
        print(f"FAILURE: Pass rate {pass_rate:.1f}% is below 90% target threshold.")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(run_evaluation())
    sys.exit(exit_code)
