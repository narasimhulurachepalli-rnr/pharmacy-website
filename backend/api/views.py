import os
import jwt
import bcrypt
import datetime
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from bson import ObjectId

from .db_connection import (
    users_collection,
    categories_collection,
    medicines_collection,
    cart_collection,
    orders_collection,
)
from .authentication import JWTAuthentication, MongoUser
from .permissions import IsAdminUser, IsCustomerUser


# Helper: Generate JWT token
def generate_token(user_id, role):
    payload = {
        "userId": str(user_id),
        "role": role,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(days=7),
        "iat": datetime.datetime.utcnow(),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


# Helper: Serialize MongoDB documents to JSON compatible dicts
def serialize_doc(doc):
    if not doc:
        return None
    doc["id"] = str(doc["_id"])
    del doc["_id"]
    if "password" in doc:
        del doc["password"]
    return doc


def serialize_list(docs):
    return [serialize_doc(doc) for doc in docs]


# ==========================================
# AUTHENTICATION APIS
# ==========================================

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        data = request.data
        name = data.get("name")
        email = data.get("email")
        password = data.get("password")
        phone = data.get("phone", "")
        address = data.get("address", "")
        role = data.get("role", "customer")  # default role is customer

        if not name or not email or not password:
            return Response(
                {"error": "Please provide name, email, and password"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Check if user already exists
        if users_collection.find_one({"email": email}):
            return Response(
                {"error": "User with this email already exists"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Hash password
        hashed_password = bcrypt.hashpw(
            password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")

        user_doc = {
            "name": name,
            "email": email,
            "password": hashed_password,
            "phone": phone,
            "address": address,
            "role": role if role in ["customer", "admin"] else "customer",
            "isActive": True,
            "createdAt": datetime.datetime.utcnow().isoformat(),
        }

        result = users_collection.insert_one(user_doc)
        user_id = result.inserted_id

        # Generate Token
        token = generate_token(user_id, user_doc["role"])

        user_doc["id"] = str(user_id)
        del user_doc["_id"]
        del user_doc["password"]

        return Response(
            {"token": token, "user": user_doc, "message": "Registered successfully"},
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        data = request.data
        email = data.get("email")
        password = data.get("password")

        if not email or not password:
            return Response(
                {"error": "Please provide email and password"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user_doc = users_collection.find_one({"email": email})
        if not user_doc:
            return Response(
                {"error": "Invalid email or password"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Check if active
        if not user_doc.get("isActive", True):
            return Response(
                {"error": "Your account has been deactivated/blocked. Contact administrator."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Verify password
        if not bcrypt.checkpw(password.encode("utf-8"), user_doc["password"].encode("utf-8")):
            return Response(
                {"error": "Invalid email or password"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        token = generate_token(user_doc["_id"], user_doc["role"])

        serialized_user = serialize_doc(user_doc)

        return Response(
            {"token": token, "user": serialized_user, "message": "Logged in successfully"},
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        return Response({"message": "Logged out successfully"}, status=status.HTTP_200_OK)


class ProfileView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_doc = users_collection.find_one({"_id": ObjectId(request.user.id)})
        if not user_doc:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(serialize_doc(user_doc), status=status.HTTP_200_OK)

    def put(self, request):
        data = request.data
        user_id = request.user.id

        update_fields = {}
        if "name" in data:
            update_fields["name"] = data["name"]
        if "phone" in data:
            update_fields["phone"] = data["phone"]
        if "address" in data:
            update_fields["address"] = data["address"]
        if "password" in data and data["password"]:
            update_fields["password"] = bcrypt.hashpw(
                data["password"].encode("utf-8"), bcrypt.gensalt()
            ).decode("utf-8")

        if not update_fields:
            return Response(
                {"error": "No update fields provided"}, status=status.HTTP_400_BAD_REQUEST
            )

        users_collection.update_one({"_id": ObjectId(user_id)}, {"$set": update_fields})

        updated_user = users_collection.find_one({"_id": ObjectId(user_id)})
        return Response(serialize_doc(updated_user), status=status.HTTP_200_OK)


# ==========================================
# CATEGORY APIS
# ==========================================

class CategoryListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated(), IsAdminUser()]

    def get(self, request):
        categories = list(categories_collection.find({}))
        return Response(serialize_list(categories), status=status.HTTP_200_OK)

    def post(self, request):
        name = request.data.get("categoryName")
        desc = request.data.get("description", "")

        if not name:
            return Response(
                {"error": "categoryName is required"}, status=status.HTTP_400_BAD_REQUEST
            )

        if categories_collection.find_one({"categoryName": name}):
            return Response(
                {"error": "Category already exists"}, status=status.HTTP_400_BAD_REQUEST
            )

        cat_doc = {"categoryName": name, "description": desc}
        result = categories_collection.insert_one(cat_doc)
        cat_doc["id"] = str(result.inserted_id)
        del cat_doc["_id"]

        return Response(cat_doc, status=status.HTTP_201_CREATED)


class CategoryDetailView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated(), IsAdminUser()]

    def get(self, request, pk):
        try:
            cat = categories_collection.find_one({"_id": ObjectId(pk)})
            if not cat:
                return Response({"error": "Category not found"}, status=status.HTTP_404_NOT_FOUND)
            return Response(serialize_doc(cat), status=status.HTTP_200_OK)
        except Exception:
            return Response({"error": "Invalid ID format"}, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, pk):
        try:
            cat = categories_collection.find_one({"_id": ObjectId(pk)})
            if not cat:
                return Response({"error": "Category not found"}, status=status.HTTP_404_NOT_FOUND)

            name = request.data.get("categoryName")
            desc = request.data.get("description")

            update_data = {}
            if name is not None:
                update_data["categoryName"] = name
            if desc is not None:
                update_data["description"] = desc

            categories_collection.update_one({"_id": ObjectId(pk)}, {"$set": update_data})
            updated_cat = categories_collection.find_one({"_id": ObjectId(pk)})
            return Response(serialize_doc(updated_cat), status=status.HTTP_200_OK)
        except Exception:
            return Response({"error": "Invalid ID format or error updating"}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            res = categories_collection.delete_one({"_id": ObjectId(pk)})
            if res.deleted_count == 0:
                return Response({"error": "Category not found"}, status=status.HTTP_404_NOT_FOUND)
            return Response({"message": "Category deleted successfully"}, status=status.HTTP_200_OK)
        except Exception:
            return Response({"error": "Invalid ID format"}, status=status.HTTP_400_BAD_REQUEST)


# ==========================================
# MEDICINE APIS
# ==========================================

class MedicineListCreateView(APIView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated(), IsAdminUser()]

    def get(self, request):
        query = {}
        category = request.query_params.get("category")
        min_price = request.query_params.get("minPrice")
        max_price = request.query_params.get("maxPrice")
        q = request.query_params.get("q")
        sort_by = request.query_params.get("sortBy")

        if category:
            query["category"] = category
        if min_price or max_price:
            price_query = {}
            if min_price:
                price_query["$gte"] = float(min_price)
            if max_price:
                price_query["$lte"] = float(max_price)
            query["price"] = price_query

        if q:
            # Case insensitive search on name, brand, description
            query["$or"] = [
                {"medicineName": {"$regex": q, "$options": "i"}},
                {"brand": {"$regex": q, "$options": "i"}},
                {"description": {"$regex": q, "$options": "i"}},
            ]

        # Sorting logic
        sort_config = []
        if sort_by == "name_asc":
            sort_config = [("medicineName", 1)]
        elif sort_by == "name_desc":
            sort_config = [("medicineName", -1)]
        elif sort_by == "price_asc":
            sort_config = [("price", 1)]
        elif sort_by == "price_desc":
            sort_config = [("price", -1)]
        else:
            # Default sorting by creation or name
            sort_config = [("medicineName", 1)]

        medicines = list(medicines_collection.find(query).sort(sort_config))
        return Response(serialize_list(medicines), status=status.HTTP_200_OK)

    def post(self, request):
        data = request.data
        name = data.get("medicineName")
        brand = data.get("brand")
        category = data.get("category")
        price = data.get("price")
        stock = data.get("stock")
        desc = data.get("description", "")
        expiry = data.get("expiryDate", "")
        manufacturer = data.get("manufacturer", "")

        if not name or not brand or not category or price is None or stock is None:
            return Response(
                {"error": "Please provide name, brand, category, price, and stock"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Image parsing: Can be file or url
        image_url = ""
        if "image" in request.FILES:
            img_file = request.FILES["image"]
            fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, "medicines"), base_url="/media/medicines/")
            filename = fs.save(img_file.name, img_file)
            image_url = fs.url(filename)
        elif "image" in data and isinstance(data["image"], str):
            image_url = data["image"]

        med_doc = {
            "medicineName": name,
            "brand": brand,
            "category": category,
            "price": float(price),
            "stock": int(stock),
            "description": desc,
            "image": image_url,
            "expiryDate": expiry,
            "manufacturer": manufacturer,
        }

        result = medicines_collection.insert_one(med_doc)
        med_doc["id"] = str(result.inserted_id)
        del med_doc["_id"]

        return Response(med_doc, status=status.HTTP_201_CREATED)


class MedicineDetailView(APIView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated(), IsAdminUser()]

    def get(self, request, pk):
        try:
            med = medicines_collection.find_one({"_id": ObjectId(pk)})
            if not med:
                return Response({"error": "Medicine not found"}, status=status.HTTP_404_NOT_FOUND)
            return Response(serialize_doc(med), status=status.HTTP_200_OK)
        except Exception:
            return Response({"error": "Invalid ID format"}, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, pk):
        try:
            med = medicines_collection.find_one({"_id": ObjectId(pk)})
            if not med:
                return Response({"error": "Medicine not found"}, status=status.HTTP_404_NOT_FOUND)

            data = request.data
            update_data = {}

            # Populate fields
            for field in ["medicineName", "brand", "category", "description", "expiryDate", "manufacturer"]:
                if field in data:
                    update_data[field] = data[field]
            if "price" in data:
                update_data["price"] = float(data["price"])
            if "stock" in data:
                update_data["stock"] = int(data["stock"])

            # Image update
            if "image" in request.FILES:
                img_file = request.FILES["image"]
                fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, "medicines"), base_url="/media/medicines/")
                filename = fs.save(img_file.name, img_file)
                update_data["image"] = fs.url(filename)
            elif "image" in data and isinstance(data["image"], str):
                update_data["image"] = data["image"]

            medicines_collection.update_one({"_id": ObjectId(pk)}, {"$set": update_data})
            updated_med = medicines_collection.find_one({"_id": ObjectId(pk)})
            return Response(serialize_doc(updated_med), status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": f"Error updating: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            res = medicines_collection.delete_one({"_id": ObjectId(pk)})
            if res.deleted_count == 0:
                return Response({"error": "Medicine not found"}, status=status.HTTP_404_NOT_FOUND)
            return Response({"message": "Medicine deleted successfully"}, status=status.HTTP_200_OK)
        except Exception:
            return Response({"error": "Invalid ID format"}, status=status.HTTP_400_BAD_REQUEST)


class MedicineSearchView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        q = request.query_params.get("q", "")
        query = {}
        if q:
            query["$or"] = [
                {"medicineName": {"$regex": q, "$options": "i"}},
                {"brand": {"$regex": q, "$options": "i"}},
                {"description": {"$regex": q, "$options": "i"}},
            ]
        medicines = list(medicines_collection.find(query))
        return Response(serialize_list(medicines), status=status.HTTP_200_OK)


class MedicineCategoryView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, category):
        medicines = list(medicines_collection.find({"category": category}))
        return Response(serialize_list(medicines), status=status.HTTP_200_OK)


class MedicineLowStockView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        medicines = list(medicines_collection.find({"stock": {"$lte": 15}}))
        return Response(serialize_list(medicines), status=status.HTTP_200_OK)


# ==========================================
# CART APIS
# ==========================================

class CartView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsCustomerUser]

    # Helper to calculate cart total and enrich items with medicine details
    def get_enriched_cart(self, user_id):
        cart_doc = cart_collection.find_one({"userId": str(user_id)})
        if not cart_doc:
            cart_doc = {"userId": str(user_id), "items": [], "total": 0.0}
            cart_collection.insert_one(cart_doc)
            # Remove MongoDB's inserted _id to serialize
            cart_doc = cart_collection.find_one({"userId": str(user_id)})

        enriched_items = []
        total = 0.0
        dirty = False

        for item in cart_doc.get("items", []):
            med_id = item["medicineId"]
            med_doc = medicines_collection.find_one({"_id": ObjectId(med_id)})
            if med_doc:
                item_price = float(med_doc["price"])
                subtotal = item_price * int(item["quantity"])
                total += subtotal
                
                enriched_items.append({
                    "medicineId": med_id,
                    "medicineName": med_doc["medicineName"],
                    "brand": med_doc["brand"],
                    "price": item_price,
                    "image": med_doc.get("image", ""),
                    "quantity": int(item["quantity"]),
                    "stock": int(med_doc["stock"]),
                    "subtotal": subtotal
                })
                # Sync price in item if it changed
                if item.get("price") != item_price:
                    item["price"] = item_price
                    dirty = True
            else:
                # Medicine was deleted, mark cart dirty to clean it up
                dirty = True

        if dirty or cart_doc.get("total") != total:
            # Sync cart in DB if dirty
            cleaned_items = [{"medicineId": i["medicineId"], "quantity": i["quantity"], "price": i["price"]} for i in enriched_items]
            cart_collection.update_one(
                {"userId": str(user_id)},
                {"$set": {"items": cleaned_items, "total": total}}
            )
            cart_doc["total"] = total
            cart_doc["items"] = cleaned_items

        cart_doc["items"] = enriched_items
        return serialize_doc(cart_doc)

    def get(self, request):
        cart = self.get_enriched_cart(request.user.id)
        return Response(cart, status=status.HTTP_200_OK)


class CartAddView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsCustomerUser]

    def post(self, request):
        user_id = str(request.user.id)
        medicine_id = request.data.get("medicineId")
        qty = int(request.data.get("quantity", 1))

        if not medicine_id:
            return Response({"error": "medicineId is required"}, status=status.HTTP_400_BAD_REQUEST)

        # Get medicine to check stock and price
        try:
            med_doc = medicines_collection.find_one({"_id": ObjectId(medicine_id)})
            if not med_doc:
                return Response({"error": "Medicine not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception:
            return Response({"error": "Invalid medicine ID format"}, status=status.HTTP_400_BAD_REQUEST)

        if med_doc["stock"] < qty:
            return Response({"error": f"Insufficient stock. Only {med_doc['stock']} left."}, status=status.HTTP_400_BAD_REQUEST)

        # Get or create cart
        cart_doc = cart_collection.find_one({"userId": user_id})
        if not cart_doc:
            cart_doc = {"userId": user_id, "items": [], "total": 0.0}
            cart_collection.insert_one(cart_doc)
            cart_doc = cart_collection.find_one({"userId": user_id})

        items = cart_doc.get("items", [])
        
        # Check if item exists in cart
        found = False
        for item in items:
            if item["medicineId"] == medicine_id:
                new_qty = item["quantity"] + qty
                if med_doc["stock"] < new_qty:
                    return Response({"error": f"Cannot add more. Insufficient stock. Only {med_doc['stock']} left in total."}, status=status.HTTP_400_BAD_REQUEST)
                item["quantity"] = new_qty
                item["price"] = float(med_doc["price"])
                found = True
                break

        if not found:
            items.append({
                "medicineId": medicine_id,
                "quantity": qty,
                "price": float(med_doc["price"])
            })

        # Recalculate total
        total = sum(float(item["price"]) * int(item["quantity"]) for item in items)

        # Update cart in db
        cart_collection.update_one(
            {"userId": user_id},
            {"$set": {"items": items, "total": total}}
        )

        return Response({"message": "Item added to cart successfully"}, status=status.HTTP_200_OK)


class CartUpdateView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsCustomerUser]

    def put(self, request):
        user_id = str(request.user.id)
        medicine_id = request.data.get("medicineId")
        qty = int(request.data.get("quantity"))

        if not medicine_id or qty is None:
            return Response({"error": "medicineId and quantity are required"}, status=status.HTTP_400_BAD_REQUEST)

        # Fetch medicine details
        try:
            med_doc = medicines_collection.find_one({"_id": ObjectId(medicine_id)})
            if not med_doc:
                return Response({"error": "Medicine not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception:
            return Response({"error": "Invalid medicine ID format"}, status=status.HTTP_400_BAD_REQUEST)

        cart_doc = cart_collection.find_one({"userId": user_id})
        if not cart_doc:
            return Response({"error": "Cart not found"}, status=status.HTTP_404_NOT_FOUND)

        items = cart_doc.get("items", [])

        if qty <= 0:
            # Remove item
            items = [item for item in items if item["medicineId"] != medicine_id]
        else:
            if med_doc["stock"] < qty:
                return Response({"error": f"Insufficient stock. Only {med_doc['stock']} left."}, status=status.HTTP_400_BAD_REQUEST)
            
            # Update qty
            for item in items:
                if item["medicineId"] == medicine_id:
                    item["quantity"] = qty
                    item["price"] = float(med_doc["price"])
                    break

        total = sum(float(item["price"]) * int(item["quantity"]) for item in items)
        cart_collection.update_one(
            {"userId": user_id},
            {"$set": {"items": items, "total": total}}
        )

        return Response({"message": "Cart updated successfully"}, status=status.HTTP_200_OK)


class CartRemoveView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsCustomerUser]

    def delete(self, request, pk):
        user_id = str(request.user.id)
        cart_doc = cart_collection.find_one({"userId": user_id})
        if not cart_doc:
            return Response({"error": "Cart not found"}, status=status.HTTP_404_NOT_FOUND)

        items = cart_doc.get("items", [])
        items = [item for item in items if item["medicineId"] != pk]

        total = sum(float(item["price"]) * int(item["quantity"]) for item in items)
        cart_collection.update_one(
            {"userId": user_id},
            {"$set": {"items": items, "total": total}}
        )

        return Response({"message": "Item removed from cart"}, status=status.HTTP_200_OK)


class CartClearView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsCustomerUser]

    def delete(self, request):
        user_id = str(request.user.id)
        cart_collection.update_one(
            {"userId": user_id},
            {"$set": {"items": [], "total": 0.0}}
        )
        return Response({"message": "Cart cleared successfully"}, status=status.HTTP_200_OK)


# ==========================================
# ORDER APIS
# ==========================================

class OrderListCreateView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Admin gets all, customer gets their own
        if request.user.role == "admin":
            orders = list(orders_collection.find({}).sort("createdAt", -1))
        else:
            orders = list(orders_collection.find({"userId": str(request.user.id)}).sort("createdAt", -1))
        return Response(serialize_list(orders), status=status.HTTP_200_OK)

    def post(self, request):
        user_id = str(request.user.id)
        payment_method = request.data.get("paymentMethod", "Cash on Delivery")
        shipping_address = request.data.get("address", request.user.address)

        if not shipping_address:
            return Response(
                {"error": "Please provide a shipping address"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Get customer cart
        cart_doc = cart_collection.find_one({"userId": user_id})
        if not cart_doc or not cart_doc.get("items"):
            return Response(
                {"error": "Your cart is empty. Add items before placing an order."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        items = cart_doc.get("items", [])
        order_items = []
        total_amount = 0.0

        # Verify stock and prepare order items
        for item in items:
            med_id = item["medicineId"]
            qty = int(item["quantity"])

            med_doc = medicines_collection.find_one({"_id": ObjectId(med_id)})
            if not med_doc:
                return Response(
                    {"error": f"Medicine with ID {med_id} no longer exists."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            if med_doc["stock"] < qty:
                return Response(
                    {"error": f"Insufficient stock for '{med_doc['medicineName']}'. Only {med_doc['stock']} units left."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            item_price = float(med_doc["price"])
            subtotal = item_price * qty
            total_amount += subtotal

            order_items.append({
                "medicineId": med_id,
                "medicineName": med_doc["medicineName"],
                "brand": med_doc["brand"],
                "price": item_price,
                "quantity": qty,
            })

        # Deduct stock
        for item in items:
            med_id = item["medicineId"]
            qty = int(item["quantity"])
            medicines_collection.update_one(
                {"_id": ObjectId(med_id)},
                {"$inc": {"stock": -qty}}
            )

        # Create Order
        order_doc = {
            "userId": user_id,
            "customerName": request.user.name,
            "items": order_items,
            "totalAmount": total_amount,
            "paymentMethod": payment_method,
            "shippingAddress": shipping_address,
            "status": "Pending",
            "createdAt": datetime.datetime.utcnow().isoformat()
        }

        result = orders_collection.insert_one(order_doc)
        order_doc["id"] = str(result.inserted_id)
        del order_doc["_id"]

        # Clear cart
        cart_collection.update_one(
            {"userId": user_id},
            {"$set": {"items": [], "total": 0.0}}
        )

        return Response(order_doc, status=status.HTTP_201_CREATED)


class OrderDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            order = orders_collection.find_one({"_id": ObjectId(pk)})
            if not order:
                return Response({"error": "Order not found"}, status=status.HTTP_404_NOT_FOUND)

            # Check if permitted (admin or owner)
            if request.user.role != "admin" and order["userId"] != str(request.user.id):
                return Response({"error": "Access denied"}, status=status.HTTP_403_FORBIDDEN)

            return Response(serialize_doc(order), status=status.HTTP_200_OK)
        except Exception:
            return Response({"error": "Invalid ID format"}, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, pk):
        try:
            order = orders_collection.find_one({"_id": ObjectId(pk)})
            if not order:
                return Response({"error": "Order not found"}, status=status.HTTP_404_NOT_FOUND)

            new_status = request.data.get("status")
            if not new_status:
                return Response({"error": "status is required"}, status=status.HTTP_400_BAD_REQUEST)

            # Access controls:
            if request.user.role == "admin":
                # Admin can set to any status
                pass
            else:
                # Customer can only cancel order, and only if it's currently Pending
                if order["userId"] != str(request.user.id):
                    return Response({"error": "Access denied"}, status=status.HTTP_403_FORBIDDEN)
                
                if new_status != "Cancelled":
                    return Response({"error": "Customers can only cancel orders"}, status=status.HTTP_400_BAD_REQUEST)

                if order["status"] != "Pending":
                    return Response({"error": "Orders can only be cancelled before dispatch"}, status=status.HTTP_400_BAD_REQUEST)

            # If transitioning to Cancelled, restore medicine stock
            if new_status == "Cancelled" and order["status"] != "Cancelled":
                for item in order.get("items", []):
                    med_id = item["medicineId"]
                    qty = int(item["quantity"])
                    medicines_collection.update_one(
                        {"_id": ObjectId(med_id)},
                        {"$inc": {"stock": qty}}
                    )

            orders_collection.update_one(
                {"_id": ObjectId(pk)},
                {"$set": {"status": new_status}}
            )

            updated_order = orders_collection.find_one({"_id": ObjectId(pk)})
            return Response(serialize_doc(updated_order), status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": f"Error updating: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        # Admin only
        if request.user.role != "admin":
            return Response({"error": "Access denied"}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            res = orders_collection.delete_one({"_id": ObjectId(pk)})
            if res.deleted_count == 0:
                return Response({"error": "Order not found"}, status=status.HTTP_404_NOT_FOUND)
            return Response({"message": "Order deleted successfully"}, status=status.HTTP_200_OK)
        except Exception:
            return Response({"error": "Invalid ID format"}, status=status.HTTP_400_BAD_REQUEST)


# ==========================================
# ADMIN DASHBOARD APIS
# ==========================================

class DashboardSummaryView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        total_medicines = medicines_collection.count_documents({})
        total_categories = categories_collection.count_documents({})
        total_orders = orders_collection.count_documents({})
        total_users = users_collection.count_documents({"role": "customer"})
        low_stock_count = medicines_collection.count_documents({"stock": {"$lte": 15}})

        # Revenue: Sum of Delivered orders
        delivered_orders = list(orders_collection.find({"status": "Delivered"}))
        total_revenue = sum(float(order["totalAmount"]) for order in delivered_orders)

        return Response({
            "totalMedicines": total_medicines,
            "totalCategories": total_categories,
            "totalOrders": total_orders,
            "totalUsers": total_users,
            "lowStockMedicinesCount": low_stock_count,
            "totalRevenue": total_revenue
        }, status=status.HTTP_200_OK)


class DashboardRevenueView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        # Return last 7 days daily revenue for charts
        today = datetime.datetime.utcnow().date()
        daily_revenue = []

        for i in range(6, -1, -1):
            date_str = (today - datetime.timedelta(days=i)).isoformat()
            
            # Match date prefix (YYYY-MM-DD) in createdAt ISO string
            orders_on_date = list(orders_collection.find({
                "status": "Delivered",
                "createdAt": {"$regex": f"^{date_str}"}
            }))
            
            day_revenue = sum(float(o["totalAmount"]) for o in orders_on_date)
            daily_revenue.append({
                "date": date_str,
                "revenue": day_revenue
            })

        return Response(daily_revenue, status=status.HTTP_200_OK)


class DashboardLowStockView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        low_stock_medicines = list(medicines_collection.find({"stock": {"$lte": 15}}))
        return Response(serialize_list(low_stock_medicines), status=status.HTTP_200_OK)


class DashboardRecentOrdersView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        recent_orders = list(orders_collection.find({}).sort("createdAt", -1).limit(5))
        return Response(serialize_list(recent_orders), status=status.HTTP_200_OK)


# ==========================================
# ADMIN USER MANAGEMENT APIS
# ==========================================

class UserListView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        users = list(users_collection.find({"role": "customer"}).sort("createdAt", -1))
        return Response(serialize_list(users), status=status.HTTP_200_OK)


class UserStatusView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsAdminUser]

    def put(self, request, pk):
        try:
            user = users_collection.find_one({"_id": ObjectId(pk)})
            if not user:
                return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

            is_active = request.data.get("isActive")
            if is_active is None:
                return Response({"error": "isActive field is required"}, status=status.HTTP_400_BAD_REQUEST)

            users_collection.update_one(
                {"_id": ObjectId(pk)},
                {"$set": {"isActive": bool(is_active)}}
            )

            updated_user = users_collection.find_one({"_id": ObjectId(pk)})
            return Response(serialize_doc(updated_user), status=status.HTTP_200_OK)
        except Exception:
            return Response({"error": "Invalid ID format"}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            res = users_collection.delete_one({"_id": ObjectId(pk)})
            if res.deleted_count == 0:
                return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)
            return Response({"message": "User deleted successfully"}, status=status.HTTP_200_OK)
        except Exception:
            return Response({"error": "Invalid ID format"}, status=status.HTTP_400_BAD_REQUEST)
