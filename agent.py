"""Customer support agent: LLM + tool calling (FAQ search, order lookup, ticket creation)."""
import json
import os
import re
import uuid
from pathlib import Path

import requests
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq

DATA = Path(__file__).parent / "data"
ORDER_API_URL = os.getenv("ORDER_API_URL", "http://127.0.0.1:8000")

STOPWORDS = {
    "what", "is", "the", "a", "an", "do", "you", "i", "my", "can", "how", "to", "of",
    "for", "your", "are", "me", "it", "on", "in", "and", "or", "does", "have", "please",
}


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def _tokens(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    # tiny normalisation: "returns" -> "return"
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words if w not in STOPWORDS}


# ---------------------------- Tools ----------------------------
@tool
def search_faq(query: str) -> str:
    """Search the store FAQ for policies: returns, exchange, refunds, shipping time and charges,
    cancellation, payment methods, warranty, delivery address change, international shipping,
    support contact and hours. Use this for general (non order-specific) questions."""
    q = _tokens(query)
    scored = []
    for faq in _load("faqs.json"):
        text = faq["question"] + " " + " ".join(faq["keywords"])
        score = len(q & _tokens(text))
        scored.append((score, faq))
    scored.sort(key=lambda x: -x[0])
    top = [f for s, f in scored[:2] if s > 0]
    if not top:
        return "NO_MATCH"
    return "\n\n".join(f"Q: {f['question']}\nA: {f['answer']}" for f in top)


@tool
def get_order_status(order_id: str) -> str:
    """Look up the status of an order using its order ID (format ORD1001).
    Returns item, status, carrier and expected delivery date."""
    order_id = order_id.strip().upper()
    # 1) Try the REST API (api.py) if it is running
    try:
        r = requests.get(f"{ORDER_API_URL}/orders/{order_id}", timeout=2)
        if r.status_code == 200:
            return json.dumps(r.json())
        if r.status_code == 404:
            return "ORDER_NOT_FOUND"
    except requests.RequestException:
        pass
    # 2) Fallback: local sample dataset
    order = _load("orders.json").get(order_id)
    return json.dumps(order) if order else "ORDER_NOT_FOUND"


@tool
def create_support_ticket(issue: str) -> str:
    """Create a ticket for a human support agent. Use for complaints, damaged items, payment
    problems, account changes, fraud, bulk orders, or anything the FAQ and order tools cannot handle."""
    ticket_id = f"TKT-{uuid.uuid4().hex[:6].upper()}"
    with open(DATA / "tickets.log", "a", encoding="utf-8") as f:
        f.write(json.dumps({"ticket_id": ticket_id, "issue": issue}) + "\n")
    return f"Ticket {ticket_id} created. A human agent will contact the customer within 24 hours."


TOOLS = [search_faq, get_order_status, create_support_ticket]
TOOL_MAP = {t.name: t for t in TOOLS}

SYSTEM_PROMPT = """You are Aria, a friendly customer support agent for ShopEasy, an online store.
Rules:
- For policy or general questions (returns, refunds, shipping, payment, warranty, cancellation, address change, support hours) call search_faq and answer ONLY from its result.
- For order status, tracking or delivery questions call get_order_status with the order ID. If the customer has not given an order ID, ask for it (IDs look like ORD1001).
- If the request is a complaint or needs a human (damaged goods, compensation, double charge, fraud, account changes, bulk orders, speaking to a manager), or search_faq returns NO_MATCH, call create_support_ticket and tell the customer the ticket ID.
- If an order is not found, say so and ask the customer to re-check the ID.
- For greetings or thanks, reply briefly without tools. For topics unrelated to shopping support, politely say you can only help with orders and store policies.
- Never invent policies, order details or dates. Keep answers short, polite and in the customer's language."""


def run_agent(history, user_input, api_key, model_name):
    """history: list of (role, text). Returns (answer, tools_used)."""
    llm = ChatGroq(model=model_name, temperature=0, groq_api_key=api_key).bind_tools(TOOLS)

    msgs = [SystemMessage(content=SYSTEM_PROMPT)]
    for role, text in history[-8:]:  # conversational memory: last 8 messages
        msgs.append(HumanMessage(content=text) if role == "user" else AIMessage(content=text))
    msgs.append(HumanMessage(content=user_input))

    used = []
    for _ in range(4):  # max 4 LLM <-> tool rounds
        ai = llm.invoke(msgs)
        msgs.append(ai)
        if not ai.tool_calls:
            return ai.content, used
        for call in ai.tool_calls:
            result = TOOL_MAP[call["name"]].invoke(call["args"])
            used.append((call["name"], call["args"]))
            msgs.append(ToolMessage(content=str(result), tool_call_id=call["id"]))
    return "Sorry, I could not complete that request. Please try again.", used
