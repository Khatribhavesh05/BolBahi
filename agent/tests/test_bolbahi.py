import asyncio
import json
import pytest

from fakes import FakeCall
from tools.bolbahi_tools import build_bolbahi_tools


def test_add_items_correct_and_finalize_flow():
    async def _run():
        bill_state = {
            "items": [],
            "total": 0,
            "payment": None,
            "finalized": False,
        }

        async def mock_rpc(method, data):
            if method == "bolbahi.add_items":
                lines = data["lines"].split(";")
                for l in lines:
                    parts = [p.strip() for p in l.split("|")]
                    bill_state["items"].append({"name": parts[0], "qty": float(parts[1]), "unit": parts[2]})
                bill_state["total"] += 80
                return {
                    "ok": True,
                    "state_changed": True,
                    "state": bill_state,
                }
            if method == "bolbahi.set_quantity":
                for itm in bill_state["items"]:
                    if itm["name"].lower() == data["name"].lower():
                        itm["qty"] = data["qty"]
                bill_state["total"] = 120
                return {
                    "ok": True,
                    "state_changed": True,
                    "state": bill_state,
                }
            if method == "bolbahi.finalize_bill":
                bill_state["payment"] = data["payment"]
                bill_state["finalized"] = True
                return {
                    "ok": True,
                    "state_changed": True,
                    "total": bill_state["total"],
                    "speak": f"Ho gaya. Total {bill_state['total']} rupaye jama hue.",
                }
            return {"ok": True}

        call = FakeCall(rpc_handler=mock_rpc)
        tools = {t.info.name: t for t in build_bolbahi_tools(call.flow.execute_tool)}

        # 1. Add items
        res1 = json.loads(await tools["add_items"](lines="Aata | 2 | kg; Cheeni | 1 | kg"))
        assert res1["ok"] is True
        assert len(bill_state["items"]) == 2
        assert bill_state["finalized"] is False

        # 2. Correct quantity
        res2 = json.loads(await tools["set_quantity"](name="Aata", qty=3.0, unit="kg"))
        assert res2["ok"] is True
        assert bill_state["items"][0]["qty"] == 3.0
        assert bill_state["finalized"] is False

        # 3. Finalize
        res3 = json.loads(await tools["finalize_bill"](payment="cash"))
        assert res3["ok"] is True
        assert bill_state["finalized"] is True
        assert bill_state["payment"] == "cash"

    asyncio.run(_run())


def test_invalid_qty_and_amount_rejected():
    async def _run():
        call = FakeCall()
        tools = {t.info.name: t for t in build_bolbahi_tools(call.flow.execute_tool)}

        # Empty lines rejected
        res_empty = json.loads(await tools["add_items"](lines="   "))
        assert res_empty["ok"] is False

        # Negative or zero quantity in set_quantity rejected
        res_qty_zero = json.loads(await tools["set_quantity"](name="Cheeni", qty=0.0, unit="kg"))
        assert res_qty_zero["ok"] is False

        res_qty_neg = json.loads(await tools["set_quantity"](name="Cheeni", qty=-1.5, unit="kg"))
        assert res_qty_neg["ok"] is False

        # Negative, zero, or > 1,000,000 amount rejected in record_payment
        res_amt_zero = json.loads(await tools["record_payment"](customer="Ramesh", amount=0.0))
        assert res_amt_zero["ok"] is False

        res_amt_huge = json.loads(
            await tools["record_payment"](customer="Ramesh", amount=2_000_000.0)
        )
        assert res_amt_huge["ok"] is False

        # Invalid payment mode rejected
        res_pay = json.loads(await tools["finalize_bill"](payment="bitcoin"))
        assert res_pay["ok"] is False

    asyncio.run(_run())


def test_ambiguous_customer_and_item_return_candidates():
    async def _run():
        async def disambiguate_rpc(method, data):
            if method == "bolbahi.set_customer" and data["name"] == "Sharma":
                return {
                    "ok": False,
                    "ambiguous": True,
                    "candidates": ["Suresh Sharma", "Sharma ji (Teacher)"],
                    "speak": "Kaun sa Sharma, Sharma ji ya Suresh?",
                }
            if method == "bolbahi.add_items" and "dal" in data["lines"]:
                return {
                    "ok": False,
                    "ambiguous": True,
                    "candidates": ["Toor Dal", "Moong Dal"],
                    "speak": "Kaun si dal, Toor Dal ya Moong Dal?",
                }
            return {"ok": True}

        call = FakeCall(rpc_handler=disambiguate_rpc)
        tools = {t.info.name: t for t in build_bolbahi_tools(call.flow.execute_tool)}

        cust_res = json.loads(await tools["set_customer"](name="Sharma"))
        assert cust_res["ok"] is False
        assert cust_res["ambiguous"] is True
        assert len(cust_res["candidates"]) == 2
        assert "Kaun sa Sharma" in cust_res["speak"]

        item_res = json.loads(await tools["add_items"](lines="dal | 1 | kg"))
        assert item_res["ok"] is False
        assert item_res["ambiguous"] is True
        assert len(item_res["candidates"]) == 2
        assert "Kaun si dal" in item_res["speak"]

    asyncio.run(_run())


def test_set_rate_cannot_create_or_overwrite_units():
    async def _run():
        rates = {"Aata": {"price": 40, "unit": "kg"}}

        async def rate_rpc(method, data):
            if method == "bolbahi.set_rate":
                name = data["name"]
                if name not in rates:
                    return {"ok": False, "speak": f"{name} catalog mein nahi mila."}
                old_price = rates[name]["price"]
                rates[name]["price"] = data["price"]
                if data.get("unit"):
                    rates[name]["unit"] = data["unit"]
                return {
                    "ok": True,
                    "state_changed": True,
                    "old_price": old_price,
                    "new_price": data["price"],
                }
            return {"ok": True}

        call = FakeCall(rpc_handler=rate_rpc)
        tools = {t.info.name: t for t in build_bolbahi_tools(call.flow.execute_tool)}

        # 1. Unknown product returns error (cannot create via set_rate)
        res_unk = json.loads(await tools["set_rate"](name="Lassi", price=30.0))
        assert res_unk["ok"] is False

        # 2. Existing product updates price and returns old->new
        res_ok = json.loads(await tools["set_rate"](name="Aata", price=42.0))
        assert res_ok["ok"] is True
        assert res_ok["old_price"] == 40
        assert res_ok["new_price"] == 42.0
        assert rates["Aata"]["unit"] == "kg"  # Unit preserved

    asyncio.run(_run())


def test_undo_reverses_last_action():
    async def _run():
        ledger = ["sale_123"]

        async def undo_rpc(method, data):
            if method == "bolbahi.undo_last":
                if ledger:
                    popped = ledger.pop()
                    return {
                        "ok": True,
                        "state_changed": True,
                        "undone_id": popped,
                        "speak": "Aakhri entry undo ho gayi.",
                    }
                return {"ok": False, "speak": "Undo karne ke liye kuch nahi hai."}
            return {"ok": True}

        call = FakeCall(rpc_handler=undo_rpc)
        tools = {t.info.name: t for t in build_bolbahi_tools(call.flow.execute_tool)}

        res1 = json.loads(await tools["undo_last"]())
        assert res1["ok"] is True
        assert len(ledger) == 0

        res2 = json.loads(await tools["undo_last"]())
        assert res2["ok"] is False

    asyncio.run(_run())
