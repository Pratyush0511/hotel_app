from fastapi import APIRouter, Form, Request, Depends
from fastapi.responses import RedirectResponse, HTMLResponse
from .database import db, generate_key
from bson import ObjectId

router = APIRouter()

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    hotel_name = request.cookies.get("hotel_name")
    if not hotel_name:
        return RedirectResponse("/login", status_code=303)

    # Fetch all customers for this hotel, sorted by newest first
    customers_cursor = db.customers.find({"hotelName": hotel_name}).sort("_id", -1)
    customers = await customers_cursor.to_list(100)

    # Make sure each customer dict has the correct keys for template
    for c in customers:
        c.setdefault("roomNumber", "")
        c.setdefault("name", "")
        c.setdefault("mobile", "")
        c.setdefault("key", "")

    return request.app.templates.TemplateResponse(
        "dashboard.html",
        {"request": request, "customers": customers, "hotel": hotel_name}
    )


@router.post("/customers")
async def add_customer(request: Request, roomNumber: str = Form(...), name: str = Form(...), mobile: str = Form(...)):
    hotel_name = request.cookies.get("hotel_name")
    if not hotel_name:
        return RedirectResponse("/login", status_code=303)

    result = await db.customers.insert_one({
        "hotelName": hotel_name,
        "roomNumber": roomNumber,
        "name": name,
        "mobile": mobile
    })
    key = generate_key(hotel_name, result.inserted_id)
    await db.customers.update_one({"_id": result.inserted_id}, {"$set": {"key": key}})
    return RedirectResponse("/dashboard", status_code=303)
