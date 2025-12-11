from datetime import datetime
from app.database import logs_collection
from typing import Optional

def log_action(
    user_email: str,
    user_name: Optional[str],
    organization: Optional[str],
    action: str,
    details: Optional[dict] = None,
    role: str = "admin"
):

    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "user_email": user_email,
        "user_name": user_name or "N/A",
        "organization": organization or "N/A",
        "role": role,
        "action": action,
        "details": details or {}
    }
    
    logs_collection.insert_one(log_entry)
    print(f"[LOG] {role.upper()} - {user_email} - {action}")

def get_all_logs():

    logs = list(logs_collection.find({}, {"_id": 0}).sort("timestamp", -1))
    return logs

def get_logs_by_organization(organization: str):
    """Retrieve logs for a specific organization"""
    logs = list(logs_collection.find(
        {"organization": organization}, 
        {"_id": 0}
    ).sort("timestamp", -1))
    return logs