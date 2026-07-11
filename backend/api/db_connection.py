import os
import pymongo
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env")

MONGO_URI = os.getenv("MONGO_URI", "mongodb+srv://rachepallinandini_db_user:Nandini2005@cluster0.dli41nw.mongodb.net/")
DB_NAME = os.getenv("MONGO_DB_NAME", "pharmacy_db")

client = pymongo.MongoClient(MONGO_URI)
db = client[DB_NAME]

# Collections
users_collection = db["users"]
categories_collection = db["categories"]
medicines_collection = db["medicines"]
cart_collection = db["cart"]
orders_collection = db["orders"]
