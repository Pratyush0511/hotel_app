from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    raise ValueError("⚠️ MONGO_URI not found in environment variables")

client = AsyncIOMotorClient(MONGO_URI)
db = client["hotel_db"]

def generate_key(hotel_name, customer_id):
    return f"{hotel_name}_{str(customer_id)}"
