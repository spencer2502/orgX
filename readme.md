# Multi-Tenant Organization Management System

A full-stack application for managing multiple organizations with role-based access control, built with FastAPI and vanilla JavaScript.

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Running the Application](#running-the-application)
- [Project Structure](#project-structure)
- [API Documentation](#api-documentation)
- [Design Choices](#design-choices)
- [Testing](#testing)

## 🎯 Overview

This is a multi-tenant organization management system that allows a Super Admin to create and manage multiple organizations, each with its own admin. The system features:

- **Super Admin Portal**: Manage all organizations, create new ones, and monitor system-wide activities
- **Organization Admin Portal**: Manage individual organization details and settings
- **Comprehensive Logging**: Track all user actions across the system
- **Secure Authentication**: JWT-based authentication with token blacklisting for logout
- **Multi-Tenancy**: Each organization has its own isolated data collection in MongoDB

## ✨ Features

### Super Admin Capabilities

✅ Create new organizations with admin credentials  
✅ View all organizations in the system  
✅ Update any organization's details  
✅ Delete organizations  
✅ View all system logs across organizations  
✅ Monitor system statistics

### Organization Admin Capabilities

✅ View own organization details  
✅ Update organization information (name, email, password)  
✅ View organization-specific logs  
✅ Cannot access other organizations' data

### Authentication & Security

✅ JWT token-based authentication  
✅ Password hashing with bcrypt  
✅ Role-based access control (RBAC)  
✅ Secure logout with token blacklisting  
✅ Token expiration (30 minutes default)

### Logging & Audit

✅ All user actions logged with timestamp  
✅ Logs include user email, role, organization, and action details  
✅ Super Admin can view all logs  
✅ Admins can view only their organization's logs

## 🏗️ Architecture

### High-Level System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                             │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │              Frontend (index.html)                          │ │
│  │  • Login Interface (Super Admin / Admin)                   │ │
│  │  • Super Admin Dashboard                                   │ │
│  │  • Admin Dashboard                                         │ │
│  │  • JWT Token Management (localStorage)                    │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              ↕ HTTP/HTTPS (REST API)
┌─────────────────────────────────────────────────────────────────┐
│                      APPLICATION LAYER                           │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                 FastAPI Backend                             │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐  │ │
│  │  │   main.py    │  │   auth.py    │  │   logger.py     │  │ │
│  │  │  API Routes  │  │ JWT Auth &   │  │ Action Logging  │  │ │
│  │  │              │  │ RBAC         │  │                 │  │ │
│  │  └──────────────┘  └──────────────┘  └─────────────────┘  │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐  │ │
│  │  │  models.py   │  │  config.py   │  │  database.py    │  │ │
│  │  │  Pydantic    │  │  Settings    │  │  DB Connection  │  │ │
│  │  │  Schemas     │  │  Management  │  │                 │  │ │
│  │  └──────────────┘  └──────────────┘  └─────────────────┘  │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │              Middleware & Security                          │ │
│  │  • CORS Handler                                            │ │
│  │  • JWT Token Validator                                     │ │
│  │  • Token Blacklist Manager                                 │ │
│  │  • Role-Based Access Control                               │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              ↕ MongoDB Driver (PyMongo)
┌─────────────────────────────────────────────────────────────────┐
│                        DATA LAYER                                │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                    MongoDB Atlas                            │ │
│  │                                                             │ │
│  │  ┌──────────────────────────────────────────────────────┐ │ │
│  │  │            master_database                            │ │ │
│  │  │  • organizations (org metadata)                      │ │ │
│  │  │  • admins (admin users)                              │ │ │
│  │  │  • super_admins (super admin users)                 │ │ │
│  │  │  • logs (all system logs)                           │ │ │
│  │  └──────────────────────────────────────────────────────┘ │ │
│  │                                                             │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │ │
│  │  │ org_tech_corp│  │org_healthcare│  │org_finance...│   │ │
│  │  │  • data      │  │  • data      │  │  • data      │   │ │
│  │  │  (org data)  │  │  (org data)  │  │  (org data)  │   │ │
│  │  └──────────────┘  └──────────────┘  └──────────────┘   │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow Diagram

```
┌─────────────┐
│   Browser   │
│  (Frontend) │
└──────┬──────┘
       │
       │ 1. Login Request (email, password)
       ↓
┌──────────────────┐
│  POST /login     │
│  (main.py)       │
└──────┬───────────┘
       │
       │ 2. Validate Credentials
       ↓
┌──────────────────┐
│  database.py     │
│  Query User      │
└──────┬───────────┘
       │
       │ 3. Generate JWT Token
       ↓
┌──────────────────┐
│  auth.py         │
│  create_token()  │
└──────┬───────────┘
       │
       │ 4. Return Token + User Info
       ↓
┌─────────────────┐
│  Frontend       │
│  Store Token    │
│  (localStorage) │
└──────┬──────────┘
       │
       │ 5. API Requests (with Bearer Token)
       ↓
┌──────────────────┐
│  Middleware      │
│  Verify Token    │
│  Check Blacklist │
└──────┬───────────┘
       │
       │ 6. Check Role & Permissions
       ↓
┌──────────────────┐
│  RBAC Check      │
│  (auth.py)       │
└──────┬───────────┘
       │
       │ 7. Execute Operation
       ↓
┌──────────────────┐
│  Database        │
│  CRUD Operation  │
└──────┬───────────┘
       │
       │ 8. Log Action
       ↓
┌──────────────────┐
│  logger.py       │
│  Save Log Entry  │
└──────┬───────────┘
       │
       │ 9. Return Response
       ↓
┌─────────────────┐
│  Frontend       │
│  Update UI      │
└─────────────────┘
```

## 🛠️ Tech Stack

### Backend

- **FastAPI** - Modern Python web framework
- **Python 3.8+** - Programming language
- **PyMongo** - MongoDB driver for Python
- **Pydantic** - Data validation and settings management
- **python-jose** - JWT token handling
- **passlib + bcrypt** - Password hashing
- **python-dotenv** - Environment variable management
- **uvicorn** - ASGI server

### Frontend

- **HTML5** - Markup
- **CSS3** - Styling with gradients and animations
- **Vanilla JavaScript** - No frameworks, pure JS
- **Fetch API** - HTTP requests
- **localStorage** - Client-side token storage

### Database

- **MongoDB Atlas** - Cloud-hosted NoSQL database
- **Multi-collection architecture** for multi-tenancy

## 📋 Prerequisites

Before running this application, ensure you have:

- Python 3.8 or higher installed
- MongoDB Atlas account (or local MongoDB instance)
- pip (Python package installer)
- Web browser (Chrome, Firefox, Safari, or Edge)
- Internet connection (for MongoDB Atlas)

## 🚀 Installation

### Step 1: Clone or Download the Project

```bash
# Create project directory
mkdir org-management-system
cd org-management-system

# Create folder structure
mkdir -p backend/app
mkdir frontend
```

### Step 2: Set Up Backend

#### 2.1 Create Backend Files

Place all backend Python files in `backend/app/`:

- main.py
- config.py
- database.py
- models.py
- auth.py
- logger.py

Also create `__init__.py` in the app folder:

```bash
touch backend/app/__init__.py
```

#### 2.2 Create requirements.txt

In the backend folder, create `requirements.txt`:

```txt
fastapi==0.109.0
uvicorn==0.27.0
pymongo==4.6.1
python-jose[cryptography]==3.3.0
passlib==1.7.4
bcrypt==4.0.1
python-dotenv==1.0.0
pydantic==2.5.3
pydantic-settings==2.1.0
python-multipart==0.0.6
```

#### 2.3 Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

#### 2.4 Create .env File

In the backend folder, create `.env`:

```env
MONGO_URI="your mongodb uri"
SECRET_KEY="your-super-secret"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

**Important**: Generate a strong SECRET_KEY:

```python
import secrets
print(secrets.token_urlsafe(32))
```

### Step 3: Set Up Frontend

Place `index.html` in the frontend folder.

## ▶️ Running the Application

### Method 1: Using Command Line

#### Start Backend Server

```bash
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

You should see:

```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
Super admin created with email: superadmin@admin.com and password: SuperAdmin@123
```

#### Start Frontend Server

**Option A: Python HTTP Server**

```bash
cd frontend
python -m http.server 8080
```

Then open: http://localhost:8080

**Option B: Direct File Access**

Simply double-click `index.html` to open in your browser.

### Method 2: Using VS Code

1. Install "Live Server" extension
2. Right-click on `index.html`
3. Select "Open with Live Server"

### Method 3: Production Deployment

For production, use:

```bash
# Backend
cd backend
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Frontend
# Deploy index.html to any static hosting service (Netlify, Vercel, GitHub Pages, etc.)
```

## 📁 Project Structure

```
org-management-system/
│
├── backend/
│   ├── app/
│   │   ├── __init__.py           # Python package marker
│   │   ├── main.py               # FastAPI app & routes
│   │   ├── config.py             # Configuration settings
│   │   ├── database.py           # MongoDB connection & setup
│   │   ├── models.py             # Pydantic models & password hashing
│   │   ├── auth.py               # JWT authentication & authorization
│   │   └── logger.py             # Logging functionality
│   │
│   ├── .env                      # Environment variables (DO NOT COMMIT)
│   ├── requirements.txt          # Python dependencies
│   └── README.md                 # This file
│
├── frontend/
│   └── index.html                # Complete web interface
│
└── docs/
    ├── FRONTEND_SETUP.md         # Frontend setup guide
    ├── POSTMAN_GUIDE.md          # API testing guide
    └── DESIGN_CHOICES.md         # Design decisions
```

## 📚 API Documentation

### Access Interactive API Docs

Once the backend is running, visit:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Authentication Endpoints

| Method | Endpoint            | Description              | Auth Required |
| ------ | ------------------- | ------------------------ | ------------- |
| POST   | `/superadmin/login` | Super Admin login        | No            |
| POST   | `/admin/login`      | Organization Admin login | No            |
| POST   | `/logout`           | Logout (blacklist token) | Yes           |

### Organization Management

| Method | Endpoint                               | Description              | Auth Required     |
| ------ | -------------------------------------- | ------------------------ | ----------------- |
| POST   | `/org/create`                          | Create organization      | Super Admin       |
| GET    | `/org/all`                             | Get all organizations    | Super Admin       |
| GET    | `/org/get?organization_name={name}`    | Get organization by name | Admin/Super Admin |
| PUT    | `/org/update`                          | Update organization      | Admin/Super Admin |
| DELETE | `/org/delete?organization_name={name}` | Delete organization      | Admin/Super Admin |

### Logging Endpoints

| Method | Endpoint                    | Description           | Auth Required     |
| ------ | --------------------------- | --------------------- | ----------------- |
| GET    | `/logs/all`                 | Get all system logs   | Super Admin       |
| GET    | `/logs/organization/{name}` | Get organization logs | Admin/Super Admin |

## 🧪 Testing

### Default Credentials

**Super Admin:**

- Email: superadmin@admin.com
- Password: SuperAdmin@123

### Test Scenarios

#### 1. Super Admin Flow

```bash
1. Login as super admin
2. Create organization "TechCorp" with admin email test@techcorp.com
3. View all organizations (should see TechCorp)
4. View all logs (should see creation log)
5. Logout
6. Try to access /org/all without token (should fail)
```

#### 2. Admin Flow

```bash
1. Login as admin (test@techcorp.com)
2. View organization details
3. Try to view another organization (should fail - 403)
4. Update organization name to "TechCorp Inc"
5. View logs for your organization
6. Logout
```

#### 3. Security Testing

```bash
1. Login and copy JWT token from localStorage
2. Logout
3. Try to use old token in API request
4. Should receive "Token has been revoked" error
```

### Using Postman

See docs/POSTMAN_GUIDE.md for detailed API testing instructions.
