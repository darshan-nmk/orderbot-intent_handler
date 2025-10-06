# main.py
# Author: Refactored by ChatGPT—handles dynamic per-agent databases and context-driven order reconstruction
import logging
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import generic_helper
import db_helper

# Configure logger
logger = logging.getLogger("uvicorn.error")

app = FastAPI()

# Temporary in-memory store for sessions (consider moving to DB/Redis for production)
inprogress_orders = {}
@app.post("/test")
async def test():
    return JSONResponse(content="Hello")

@app.post("/")
async def handle_request(request: Request):
    payload = await request.json()

    # Extract project/agent id from session path
    session_path = payload.get('session', '')
    project_id = generic_helper.extract_project_id_from_session(session_path)
    logger.info(f"Payload session path: {session_path}")
    logger.info(f"Extracted project_id: {project_id}")

    if not project_id:
        raise HTTPException(status_code=400, detail="Missing or invalid project_id in session path")

    # Connect to agent-specific database
    try:
        db = db_helper.Connection(project_id)
    except ValueError as e:
        logger.error(f"DB connection error for project_id '{project_id}': {e}")
        raise HTTPException(status_code=400, detail=str(e))

    # Extract intent info
    query = payload['queryResult']
    intent = query['intent']['displayName']
    parameters = query.get('parameters', {})
    contexts = query.get('outputContexts', [])
    session_id = generic_helper.extract_session_id(contexts[0]['name']) if contexts else ''

    handlers = {
        'Default Welcome Intent': handle_welcome,
        'Default Fallback Intent': handle_fallback,
        'order.add': add_to_order,
        'order.remove': remove_from_order,
        'order.user': complete_order,
        'track.order.fulfillment': track_order,
        'new.order': get_menu,
        'order.complete': request_customer
    }

    if intent not in handlers:
        logger.warning(f"Unhandled intent '{intent}' for project_id '{project_id}'")
        raise HTTPException(status_code=400, detail=f"Unhandled intent: {intent}")

    logger.info(f"Handling intent '{intent}' for project_id '{project_id}', session_id '{session_id}'")
    return await handlers[intent](db, parameters, session_id, contexts)

# --- Intent Handlers ---
async def save_to_db(db, order):
    order_id = db.get_next_order_id()
    if order_id is None:
        return -1
    # Insert each item by name → id mapping
    for name, qty in order.items():
        item = db.get_item_by_name(name)
        if not item:
            logger.error(f"Unknown item: {name}")
            return -1
        item_id, price = item
        if not db.insert_order_item(order_id, item_id, qty, price):
            return -1
    db.insert_order_tracking(order_id, "in progress")
    return order_id

async def complete_order(db, parameters: dict, session_id: str, contexts: list):
    # Rebuild order
    if session_id in inprogress_orders:
        order = inprogress_orders.pop(session_id)
    else:
        order = {}
        for ctx in contexts:
            if ctx['name'].endswith('/contexts/ongoing-order'):
                params = ctx.get('parameters', {})
                items = params.get('food_item', [])
                qtys = params.get('quantity', [])
                order = dict(zip(items, qtys))
                break
        if not order:
            return JSONResponse(content={"fulfillmentText": "No items found—please add items first."})
    # Customer details
    raw = parameters.get('customer_name')
    name = raw.get('name') if isinstance(raw, dict) else raw
    address = parameters.get('customer_address')
    phone = parameters.get('customer_phone')
    # Save and respond
    oid = await save_to_db(db, order)
    if oid == -1:
        return JSONResponse(content={"fulfillmentText": "System error—please try again."})
    db.insert_customer(oid, name, phone, address)
    total = db.get_total_order_price(oid)
    text = (
        f"Thank you, {name}! 🎉 Your order (ID: {oid}) is placed."
        f"\nDelivery: {address}. Contact: {phone}."
        f"\nTotal: ₹{total}"
    )
    return JSONResponse(content={"fulfillmentText": text})

async def add_to_order(db, parameters: dict, session_id: str, contexts: list):
    items = parameters.get('food_item', [])
    qtys = parameters.get('quantity', [])
    if not items or len(items) != len(qtys):
        return JSONResponse(content={"fulfillmentText": "Please specify items and quantities clearly."})
    inprogress_orders.setdefault(session_id, {}).update(dict(zip(items, qtys)))
    order_str = generic_helper.get_str_from_food_dict(inprogress_orders[session_id])
    return JSONResponse(content={"fulfillmentText": f"Order now: {order_str}. Anything else?"})

async def remove_from_order(db, parameters: dict, session_id: str, contexts: list):
    if session_id not in inprogress_orders:
        return JSONResponse(content={"fulfillmentText": "No active order found."})
    to_remove = parameters.get('food_item', [])
    current = inprogress_orders[session_id]
    removed = [i for i in to_remove if i in current]
    for i in removed: del current[i]
    if not current:
        text = "Your order is empty. Add new items?"
    else:
        text = f"Removed: {', '.join(removed)}. Remaining: {generic_helper.get_str_from_food_dict(current)}"
    return JSONResponse(content={"fulfillmentText": text})

async def track_order(db, parameters: dict, session_id: str, contexts: list):
    try: oid = int(parameters.get('order_id'))
    except: return JSONResponse(content={"fulfillmentText": "Invalid order ID."})
    status = db.get_order_status(oid)
    return JSONResponse(content={"fulfillmentText": f"Order {oid} is {status}." if status else f"No order {oid} found."})

async def get_menu(db, parameters: dict, session_id: str, contexts: list):
    items = db.get_food_items()
    if not items:
        return JSONResponse(content={"fulfillmentText": "Unable to fetch menu."})
    text = "Here’s our menu:\n" + "\n".join([f"{name} (ID:{item_id}): ₹{price}" for item_id, name, price in items])
    return JSONResponse(content={"fulfillmentText": text})

async def handle_welcome(db, parameters: dict, session_id: str, contexts: list):
    return JSONResponse(content={"fulfillmentText": "👋 Hi! Choose New order or Track order."})

async def handle_fallback(db, parameters: dict, session_id: str, contexts: list):
    return JSONResponse(content={"fulfillmentText": "🤔 Didn’t catch that—please choose New order or Track order."})

async def request_customer(db, parameters: dict, session_id: str, contexts: list):
    return JSONResponse(content={"fulfillmentText": "Send: Your name, phone, address to complete order."})