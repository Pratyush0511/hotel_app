from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi import APIRouter, Form, UploadFile, Cookie, Request
from fastapi.responses import JSONResponse
from passlib.hash import bcrypt
from .database import db
import pdfplumber

router = APIRouter()

# Show login page
@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return request.app.templates.TemplateResponse("login.html", {"request": request})


# Show register page
@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return request.app.templates.TemplateResponse("register.html", {"request": request})

# Handle login
@router.post("/login")
async def login(hotel_name: str = Form(...), password: str = Form(...)):
    hotel = await db.hotels.find_one({"hotelName": hotel_name})
    if not hotel or not bcrypt.verify(password, hotel["password"]):
        return RedirectResponse("/login", status_code=303)
    
    response = RedirectResponse("/dashboard", status_code=303)
    # Set the cookie with the same name used in add_pdfs
    response.set_cookie("hotel_name", hotel_name, path="/")
    return response


# Handle registration
@router.post("/register")
async def register(
    hotel_name: str = Form(...),
    password: str = Form(...),
    pdfs: list[UploadFile] = []
):
    existing = await db.hotels.find_one({"hotelName": hotel_name})
    if existing:
        return RedirectResponse("/login", status_code=303)

    pdf_texts = []
    for pdf in pdfs[:20]:
        content = await pdf.read()
        with open(f"temp_{pdf.filename}", "wb") as f:
            f.write(content)
        try:
            import pdfplumber
            with pdfplumber.open(f"temp_{pdf.filename}") as p:
                text = "\n".join([page.extract_text() or "" for page in p.pages])
                pdf_texts.append(text)
        except Exception as e:
            print("PDF error:", e)

    hashed_password = bcrypt.hash(password)

    # Insert new hotel into DB
    await db.hotels.insert_one({
        "hotelName": hotel_name,
        "password": hashed_password,
        "pdfText": pdf_texts
    })

    # Redirect to dashboard and set cookie
    response = RedirectResponse("/dashboard", status_code=303)
    response.set_cookie("hotel_name", hotel_name, path="/")
    return response



# Add PDFs endpoint without password
@router.post("/add_pdfs")
async def add_pdfs(
    pdfs: list[UploadFile] = [],
    hotel_name: str | None = Cookie(None)  # use the cookie set at login
):
    if not hotel_name:
        return JSONResponse({"error": "Not logged in"}, status_code=401)

    hotel = await db.hotels.find_one({"hotelName": hotel_name})
    if not hotel:
        return JSONResponse({"error": "Hotel not found"}, status_code=404)

    pdf_texts = []
    for pdf in pdfs[:20]:
        content = await pdf.read()
        with open(f"temp_{pdf.filename}", "wb") as f:
            f.write(content)
        try:
            import pdfplumber
            with pdfplumber.open(f"temp_{pdf.filename}") as p:
                text = "\n".join([page.extract_text() or "" for page in p.pages])
                pdf_texts.append(text)
        except Exception as e:
            print(f"PDF error: {e}")

    # Fix pdfText if it is a string
    if "pdfText" in hotel and isinstance(hotel["pdfText"], str):
        hotel["pdfText"] = [hotel["pdfText"]]
        await db.hotels.update_one(
            {"_id": hotel["_id"]},
            {"$set": {"pdfText": hotel["pdfText"]}}
        )

    # Append new PDFs to the array
    await db.hotels.update_one(
        {"_id": hotel["_id"]},
        {"$push": {"pdfText": {"$each": pdf_texts}}}
    )

    return JSONResponse({"message": f"{len(pdf_texts)} PDFs added successfully"})
