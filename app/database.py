from pymongo import MongoClient
from app.config import get_settings

settings = get_settings()

client = MongoClient(settings.MONGO_URI)

# Master database for storing organization metadata
master_db = client["master_database"]
organizations_collection = master_db["organizations"]
admins_collection = master_db["admins"]
super_admins_collection = master_db["super_admins"]
logs_collection = master_db["logs"]

def get_organization_collection(org_name: str):
    """Get the collection for a specific organization"""
    collection_name = f"org_{org_name.lower().replace(' ', '_')}"
    # Get the database first, then the collection within it
    org_db = client[collection_name]
    return org_db["data"]  # Return the 'data' collection within the organization database

def create_super_admin():
    """Create default super admin if not exists"""
    from app.models import hash_password
    
    existing = super_admins_collection.find_one({"email": "superadmin@admin.com"})
    if not existing:
        super_admin = {
            "email": "superadmin@admin.com",
            "password": hash_password("SuperAdmin@123"),
            "role": "super_admin"
        }
        super_admins_collection.insert_one(super_admin)
        print("Super admin created with email: superadmin@admin.com and password: SuperAdmin@123")

# Create super admin on startup
create_super_admin()