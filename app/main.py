from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from datetime import timedelta, datetime
from typing import List, Set

from app.models import (
    OrganizationCreate, OrganizationUpdate, OrganizationGet, 
    OrganizationDelete, LoginRequest, OrganizationResponse,
    LoginResponse, MessageResponse, hash_password, verify_password
)
from app.database import (
    organizations_collection, admins_collection, 
    super_admins_collection, get_organization_collection, client
)
from app.auth import (
    create_access_token, get_current_super_admin, 
    get_current_admin, get_current_user
)
from app.logger import log_action, get_all_logs, get_logs_by_organization
from app.config import get_settings

app = FastAPI(title="Multi-Tenant Organization Management API")

# Token blacklist for logout functionality
blacklisted_tokens: Set[str] = set()

# CORS middleware - Updated to allow frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

settings = get_settings()

# ==================== AUTHENTICATION MIDDLEWARE ====================

from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import Request

security_scheme = HTTPBearer()

async def verify_token_not_blacklisted(credentials: HTTPAuthorizationCredentials = Depends(security_scheme)):
    """Check if token is blacklisted"""
    token = credentials.credentials
    if token in blacklisted_tokens:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked. Please login again."
        )
    return token

# ==================== SUPER ADMIN ROUTES ====================

@app.post("/superadmin/login", response_model=LoginResponse)
async def super_admin_login(login_data: LoginRequest):
    """Super Admin login endpoint"""
    super_admin = super_admins_collection.find_one({"email": login_data.email})
    
    if not super_admin or not verify_password(login_data.password, super_admin["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    token_data = {
        "sub": login_data.email,
        "role": "super_admin",
        "user_id": str(super_admin["_id"])
    }
    
    access_token = create_access_token(
        data=token_data,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    log_action(
        user_email=login_data.email,
        user_name="Super Admin",
        organization=None,
        action="Super Admin Login",
        role="super_admin"
    )
    
    return LoginResponse(
        access_token=access_token,
        user_info={
            "email": login_data.email,
            "role": "super_admin"
        }
    )

@app.post("/org/create", response_model=OrganizationResponse)
async def create_organization(
    org_data: OrganizationCreate,
    current_user: dict = Depends(get_current_super_admin)
):
    """Create a new organization with admin user (Super Admin only)"""
    
    # Check if organization already exists
    existing_org = organizations_collection.find_one({
        "organization_name": org_data.organization_name
    })
    
    if existing_org:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organization already exists"
        )
    
    # Check if admin email already exists
    existing_admin = admins_collection.find_one({"email": org_data.email})
    if existing_admin:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin email already exists"
        )
    
    # Create collection name
    collection_name = f"org_{org_data.organization_name.lower().replace(' ', '_')}"
    
    # Hash password
    hashed_password = hash_password(org_data.password)
    
    # Create admin user
    admin_doc = {
        "email": org_data.email,
        "password": hashed_password,
        "organization_name": org_data.organization_name,
        "role": "admin",
        "created_at": str(datetime.utcnow())
    }
    admin_result = admins_collection.insert_one(admin_doc)
    
    # Create organization
    org_doc = {
        "organization_name": org_data.organization_name,
        "collection_name": collection_name,
        "admin_id": str(admin_result.inserted_id),
        "admin_email": org_data.email,
        "created_at": str(datetime.utcnow())
    }
    organizations_collection.insert_one(org_doc)
    
    # Create the organization's collection
    org_collection = get_organization_collection(org_data.organization_name)
    org_collection.insert_one({"initialized": True})
    
    log_action(
        user_email=current_user["sub"],
        user_name="Super Admin",
        organization=None,
        action=f"Created organization: {org_data.organization_name}",
        details={
            "organization_name": org_data.organization_name,
            "admin_email": org_data.email
        },
        role="super_admin"
    )
    
    return OrganizationResponse(
        organization_name=org_data.organization_name,
        collection_name=collection_name,
        admin_email=org_data.email,
        created_at=org_doc["created_at"]
    )

@app.get("/org/all")
async def get_all_organizations(current_user: dict = Depends(get_current_super_admin)):
    """Get all organizations (Super Admin only)"""
    
    orgs = list(organizations_collection.find({}, {"_id": 0}))
    
    log_action(
        user_email=current_user["sub"],
        user_name="Super Admin",
        organization=None,
        action="Viewed all organizations",
        role="super_admin"
    )
    
    return {"organizations": orgs, "count": len(orgs)}

@app.get("/org/get", response_model=OrganizationResponse)
async def get_organization(
    organization_name: str,
    current_user: dict = Depends(get_current_user)
):
    """Get organization details"""
    
    org = organizations_collection.find_one(
        {"organization_name": organization_name},
        {"_id": 0}
    )
    
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    # If admin, check if they belong to this organization
    if current_user.get("role") == "admin":
        if current_user.get("organization") != organization_name:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: You can only view your own organization"
            )
    
    log_action(
        user_email=current_user["sub"],
        user_name=current_user.get("name"),
        organization=organization_name if current_user.get("role") == "admin" else None,
        action=f"Viewed organization: {organization_name}",
        role=current_user.get("role", "admin")
    )
    
    return OrganizationResponse(**org)

@app.put("/org/update", response_model=MessageResponse)
async def update_organization(
    org_data: OrganizationUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update organization details"""
    
    org = organizations_collection.find_one({"organization_name": org_data.organization_name})
    
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    # Check permissions
    if current_user.get("role") == "admin":
        if current_user.get("organization") != org_data.organization_name:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: You can only update your own organization"
            )
    
    update_fields = {}
    admin_update_fields = {}
    
    # Handle organization name change
    if org_data.new_organization_name and org_data.new_organization_name != org_data.organization_name:
        # Check if new name already exists
        existing = organizations_collection.find_one({"organization_name": org_data.new_organization_name})
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New organization name already exists"
            )
        
        # Create new collection
        new_collection_name = f"org_{org_data.new_organization_name.lower().replace(' ', '_')}"
        old_collection = get_organization_collection(org_data.organization_name)
        new_collection = get_organization_collection(org_data.new_organization_name)
        
        # Copy data to new collection
        documents = list(old_collection.find({}))
        if documents:
            new_collection.insert_many(documents)
        
        # Drop old collection
        old_collection.drop()
        
        update_fields["organization_name"] = org_data.new_organization_name
        update_fields["collection_name"] = new_collection_name
        admin_update_fields["organization_name"] = org_data.new_organization_name
    
    # Update admin email
    if org_data.email:
        # Check if email already exists for another admin
        existing_admin = admins_collection.find_one({
            "email": org_data.email,
            "organization_name": {"$ne": org_data.organization_name}
        })
        if existing_admin:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already exists for another organization"
            )
        
        update_fields["admin_email"] = org_data.email
        admin_update_fields["email"] = org_data.email
    
    # Update admin password
    if org_data.password:
        admin_update_fields["password"] = hash_password(org_data.password)
    
    # Update organization
    if update_fields:
        organizations_collection.update_one(
            {"organization_name": org_data.organization_name},
            {"$set": update_fields}
        )
    
    # Update admin
    if admin_update_fields:
        admins_collection.update_one(
            {"organization_name": org_data.organization_name},
            {"$set": admin_update_fields}
        )
    
    log_action(
        user_email=current_user["sub"],
        user_name=current_user.get("name"),
        organization=org_data.organization_name if current_user.get("role") == "admin" else None,
        action=f"Updated organization: {org_data.organization_name}",
        details=update_fields,
        role=current_user.get("role", "admin")
    )
    
    return MessageResponse(
        message="Organization updated successfully",
        details=update_fields
    )

@app.delete("/org/delete", response_model=MessageResponse)
async def delete_organization(
    organization_name: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete organization"""
    
    org = organizations_collection.find_one({"organization_name": organization_name})
    
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    # Check permissions
    if current_user.get("role") == "admin":
        if current_user.get("organization") != organization_name:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: You can only delete your own organization"
            )
    
    # Delete organization collection
    org_collection = get_organization_collection(organization_name)
    org_collection.drop()
    
    # Delete admin
    admins_collection.delete_one({"organization_name": organization_name})
    
    # Delete organization
    organizations_collection.delete_one({"organization_name": organization_name})
    
    log_action(
        user_email=current_user["sub"],
        user_name=current_user.get("name"),
        organization=organization_name if current_user.get("role") == "admin" else None,
        action=f"Deleted organization: {organization_name}",
        role=current_user.get("role", "admin")
    )
    
    return MessageResponse(
        message=f"Organization '{organization_name}' deleted successfully"
    )

# ==================== ADMIN ROUTES ====================

@app.post("/admin/login", response_model=LoginResponse)
async def admin_login(login_data: LoginRequest):
    """Admin login endpoint"""
    
    admin = admins_collection.find_one({"email": login_data.email})
    
    if not admin or not verify_password(login_data.password, admin["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    token_data = {
        "sub": login_data.email,
        "role": "admin",
        "organization": admin["organization_name"],
        "user_id": str(admin["_id"])
    }
    
    access_token = create_access_token(
        data=token_data,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    log_action(
        user_email=login_data.email,
        user_name="Admin",
        organization=admin["organization_name"],
        action="Admin Login",
        role="admin"
    )
    
    return LoginResponse(
        access_token=access_token,
        user_info={
            "email": login_data.email,
            "role": "admin",
            "organization": admin["organization_name"]
        }
    )

# ==================== LOGOUT ROUTE ====================

@app.post("/logout", response_model=MessageResponse)
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    current_user: dict = Depends(get_current_user)
):
    """Logout endpoint - Blacklists the current token"""
    token = credentials.credentials
    blacklisted_tokens.add(token)
    
    log_action(
        user_email=current_user["sub"],
        user_name=current_user.get("name", "User"),
        organization=current_user.get("organization"),
        action="User Logout",
        role=current_user.get("role", "admin")
    )
    
    return MessageResponse(
        message="Logged out successfully. Token has been revoked."
    )

# ==================== LOGS ROUTES ====================

@app.get("/logs/all")
async def get_logs(current_user: dict = Depends(get_current_super_admin)):
    """Get all logs (Super Admin only)"""
    
    logs = get_all_logs()
    
    return {"logs": logs, "count": len(logs)}

@app.get("/logs/organization/{organization_name}")
async def get_organization_logs(
    organization_name: str,
    current_user: dict = Depends(get_current_admin)
):
    """Get logs for a specific organization"""
    
    # If admin, check if they belong to this organization
    if current_user.get("role") == "admin":
        if current_user.get("organization") != organization_name:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: You can only view logs for your own organization"
            )
    
    logs = get_logs_by_organization(organization_name)
    
    return {"logs": logs, "count": len(logs)}

# ==================== HEALTH CHECK ====================

@app.get("/")
async def root():
    return {
        "message": "Multi-Tenant Organization Management API",
        "version": "1.0.0",
        "endpoints": {
            "super_admin_login": "/superadmin/login",
            "admin_login": "/admin/login",
            "logout": "/logout",
            "create_organization": "/org/create",
            "get_all_organizations": "/org/all",
            "get_organization": "/org/get",
            "update_organization": "/org/update",
            "delete_organization": "/org/delete",
            "get_all_logs": "/logs/all",
            "get_organization_logs": "/logs/organization/{organization_name}"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)