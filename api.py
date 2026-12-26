"""Optional mock Order REST API.  Run:  uvicorn api:app --port 8000
agent.py calls this API first and falls back to data/orders.json if it is not running."""
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException

app = FastAPI(title="Order API")
ORDERS = json.loads((Path(__file__).parent / "data" / "orders.json").read_text(encoding="utf-8"))


@app.get("/orders/{order_id}")
def get_order(order_id: str):
    order = ORDERS.get(order_id.upper())
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order
