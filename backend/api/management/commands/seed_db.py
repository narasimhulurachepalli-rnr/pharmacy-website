import datetime
import bcrypt
from django.core.management.base import BaseCommand
from bson import ObjectId

from api.db_connection import (
    users_collection,
    categories_collection,
    medicines_collection,
    cart_collection,
    orders_collection,
)

class Command(BaseCommand):
    help = "Seeds the MongoDB database with sample categories, medicines, users, and orders."

    def handle(self, *args, **options):
        self.stdout.write("Clearing existing database collections...")
        users_collection.delete_many({})
        categories_collection.delete_many({})
        medicines_collection.delete_many({})
        cart_collection.delete_many({})
        orders_collection.delete_many({})

        self.stdout.write("Seeding categories...")
        categories_data = [
            {"categoryName": "Pain Relief", "description": "Medicines for reducing headache, bodyache, and fever."},
            {"categoryName": "Diabetes", "description": "Medicines for controlling diabetes and insulin regulation."},
            {"categoryName": "Vitamin Supplements", "description": "Multivitamins, health drinks, and energy boosters."},
            {"categoryName": "Skin Care", "description": "Dermatological creams, moisturizers, and lotions."},
            {"categoryName": "Baby Care", "description": "Baby powders, lotions, soaps, and baby essentials."},
            {"categoryName": "Allergy", "description": "Antihistamines and allergy relief pills."}
        ]
        categories_collection.insert_many(categories_data)
        self.stdout.write(f"Successfully seeded {len(categories_data)} categories.")

        self.stdout.write("Seeding medicines...")
        medicines_data = [
            {
                "medicineName": "Paracetamol 650",
                "brand": "Cipla",
                "category": "Pain Relief",
                "price": 45.0,
                "stock": 120,
                "description": "Used to treat mild to moderate pain (from headaches, menstrual periods, toothaches, backaches, osteoarthritis, or cold/flu aches) and reduce fever.",
                "image": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?q=80&w=300&auto=format&fit=crop",
                "expiryDate": "2028-12-31",
                "manufacturer": "Cipla Ltd"
            },
            {
                "medicineName": "Dolo 650",
                "brand": "Micro Labs",
                "category": "Pain Relief",
                "price": 38.0,
                "stock": 90,
                "description": "Contains Paracetamol which is clinically proven to reduce fever and mild-to-moderate pain.",
                "image": "https://images.unsplash.com/photo-1584017911766-d451b3d0e843?q=80&w=300&auto=format&fit=crop",
                "expiryDate": "2028-06-30",
                "manufacturer": "Micro Labs Ltd"
            },
            {
                "medicineName": "Metformin 500",
                "brand": "Sun Pharma",
                "category": "Diabetes",
                "price": 80.0,
                "stock": 65,
                "description": "An oral diabetes medicine that helps control blood sugar levels for people with type 2 diabetes.",
                "image": "https://images.unsplash.com/photo-1611079830811-b65d1a34c9f1?q=80&w=300&auto=format&fit=crop",
                "expiryDate": "2027-10-31",
                "manufacturer": "Sun Pharmaceutical Industries Ltd"
            },
            {
                "medicineName": "Vitamin C Tablets",
                "brand": "Himalaya",
                "category": "Vitamin Supplements",
                "price": 150.0,
                "stock": 50,
                "description": "Helps boost immunity, acts as a powerful antioxidant, and supports healthy skin and joints.",
                "image": "https://images.unsplash.com/photo-1616679911721-fe6eec14f7cd?q=80&w=300&auto=format&fit=crop",
                "expiryDate": "2029-01-15",
                "manufacturer": "The Himalaya Drug Company"
            },
            {
                "medicineName": "Cetirizine",
                "brand": "Dr. Reddy's",
                "category": "Allergy",
                "price": 65.0,
                "stock": 150,
                "description": "An antihistamine used to relieve allergy symptoms such as watery eyes, runny nose, itching eyes/nose, sneezing, and hives.",
                "image": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?q=80&w=300&auto=format&fit=crop",
                "expiryDate": "2027-08-31",
                "manufacturer": "Dr. Reddy's Laboratories"
            },
            {
                "medicineName": "Moisturizing Cream",
                "brand": "Nivea",
                "category": "Skin Care",
                "price": 220.0,
                "stock": 40,
                "description": "Intensively moisturizes and refreshes the skin, leaving it feeling soft and supple.",
                "image": "https://images.unsplash.com/photo-1620916566398-39f1143ab7be?q=80&w=300&auto=format&fit=crop",
                "expiryDate": "2028-03-31",
                "manufacturer": "Nivea India Pvt Ltd"
            },
            {
                "medicineName": "Baby Lotion",
                "brand": "Johnson's",
                "category": "Baby Care",
                "price": 180.0,
                "stock": 70,
                "description": "Designed specifically for baby's delicate skin, keeping it soft, smooth, and nourished for 24 hours.",
                "image": "https://images.unsplash.com/photo-1603006905003-be475563bc59?q=80&w=300&auto=format&fit=crop",
                "expiryDate": "2027-05-31",
                "manufacturer": "Johnson & Johnson"
            }
        ]
        medicines_collection.insert_many(medicines_data)
        self.stdout.write(f"Successfully seeded {len(medicines_data)} medicines.")

        self.stdout.write("Seeding users...")
        users_data = [
            {
                "name": "Admin",
                "email": "admin@pharmacy.com",
                "password": bcrypt.hashpw("admin123".encode("utf-8"), bcrypt.gensalt()).decode("utf-8"),
                "phone": "9999999999",
                "address": "Pharmacy HQ, Main Office, Delhi",
                "role": "admin",
                "isActive": True,
                "createdAt": datetime.datetime.utcnow().isoformat()
            },
            {
                "name": "Rahul Sharma",
                "email": "rahul@gmail.com",
                "password": bcrypt.hashpw("rahul123".encode("utf-8"), bcrypt.gensalt()).decode("utf-8"),
                "phone": "9876543210",
                "address": "123 Green Avenue, Delhi",
                "role": "customer",
                "isActive": True,
                "createdAt": datetime.datetime.utcnow().isoformat()
            },
            {
                "name": "Priya Verma",
                "email": "priya@gmail.com",
                "password": bcrypt.hashpw("priya123".encode("utf-8"), bcrypt.gensalt()).decode("utf-8"),
                "phone": "9876543211",
                "address": "456 Rose Lane, Mumbai",
                "role": "customer",
                "isActive": True,
                "createdAt": datetime.datetime.utcnow().isoformat()
            }
        ]
        users_collection.insert_many(users_data)
        self.stdout.write(f"Successfully seeded {len(users_data)} users.")

        self.stdout.write("Seeding orders...")
        # Fetch inserted objects to reference their IDs correctly
        user_rahul = users_collection.find_one({"email": "rahul@gmail.com"})
        user_priya = users_collection.find_one({"email": "priya@gmail.com"})
        
        med_para = medicines_collection.find_one({"medicineName": "Paracetamol 650"})
        med_vit_c = medicines_collection.find_one({"medicineName": "Vitamin C Tablets"})

        orders_data = [
            {
                "userId": str(user_rahul["_id"]),
                "customerName": user_rahul["name"],
                "items": [
                    {
                        "medicineId": str(med_para["_id"]),
                        "medicineName": med_para["medicineName"],
                        "brand": med_para["brand"],
                        "price": float(med_para["price"]),
                        "quantity": 2
                    }
                ],
                "totalAmount": float(med_para["price"]) * 2,
                "paymentMethod": "Cash on Delivery",
                "shippingAddress": user_rahul["address"],
                "status": "Pending",
                "createdAt": (datetime.datetime.utcnow() - datetime.timedelta(days=2)).isoformat()
            },
            {
                "userId": str(user_priya["_id"]),
                "customerName": user_priya["name"],
                "items": [
                    {
                        "medicineId": str(med_vit_c["_id"]),
                        "medicineName": med_vit_c["medicineName"],
                        "brand": med_vit_c["brand"],
                        "price": float(med_vit_c["price"]),
                        "quantity": 1
                    }
                ],
                "totalAmount": float(med_vit_c["price"]) * 1,
                "paymentMethod": "Cash on Delivery",
                "shippingAddress": user_priya["address"],
                "status": "Delivered",
                "createdAt": (datetime.datetime.utcnow() - datetime.timedelta(days=1)).isoformat()
            }
        ]
        orders_collection.insert_many(orders_data)
        self.stdout.write(f"Successfully seeded {len(orders_data)} orders.")
        
        self.stdout.write(self.style.SUCCESS("Database seeding completed successfully!"))
