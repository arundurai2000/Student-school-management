# School Management System — Setup, Demo & Architecture Guide

This guide explains what the project does, how the services work together, and how to start, test, and demo the full stack—including the Python PDF report microservice.

---

## Table of Contents

1. [What Is This Project?](#what-is-this-project)
2. [Architecture Overview](#architecture-overview)
3. [What Was Implemented (Skill Test)](#what-was-implemented-skill-test)
4. [Prerequisites](#prerequisites)
5. [One-Time Setup](#one-time-setup)
6. [Starting All Services](#starting-all-services)
7. [Demo Walkthrough](#demo-walkthrough)
8. [API Reference (Skill Test)](#api-reference-skill-test)
9. [Troubleshooting](#troubleshooting)
10. [Project Structure](#project-structure)

---

## What Is This Project?

This is a **School Management System** with three main parts:

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Frontend** | React + TypeScript + MUI | Web UI for admins, teachers, and students |
| **Backend** | Node.js + Express + PostgreSQL | REST API, authentication, business logic |
| **Python-service** | Flask + ReportLab | Standalone microservice that generates PDF student reports |

The **skill test** adds two things:

1. **Student CRUD handlers** in the Node.js backend (previously empty controller stubs).
2. **Python PDF microservice** that fetches student data from the Node.js API and returns a downloadable PDF report.

The Python service **never connects to the database directly**. It only talks to the Node.js backend over HTTP.

---

## Architecture Overview

```
┌─────────────┐     HTTP (browser)      ┌──────────────────┐
│   Frontend  │ ──────────────────────► │  Node.js Backend │
│  :5173      │                         │  :5007           │
└─────────────┘                         │                  │
                                        │  /api/v1/students│
┌─────────────┐     HTTP (API call)     │  /api/v1/auth    │
│   Python    │ ──────────────────────► │  ...             │
│  Service    │   (login + fetch data)  │                  │
│  :5008      │                         └────────┬─────────┘
└─────────────┘                                  │
       │                                         │ SQL
       │ generates PDF locally                  ▼
       ▼                                  ┌─────────────┐
  student_report.pdf                       │ PostgreSQL  │
                                           │ school_mgmt │
                                           └─────────────┘
```

### Request flow for PDF report

When you call `GET http://localhost:5008/api/v1/students/:id/report`:

1. **Python service** logs into the Node.js backend (`POST /api/v1/auth/login`) using credentials from `.env`.
2. It receives JWT cookies (`accessToken`, `refreshToken`) and a `csrfToken`.
3. It calls `GET /api/v1/students/:id` on the backend with those cookies and the `X-CSRF-TOKEN` header.
4. The backend validates auth, queries PostgreSQL, and returns student JSON.
5. The Python service builds a PDF with **ReportLab** and sends it back as a file download.

---

## What Was Implemented (Skill Test)

### 1. Backend — Student CRUD (`backend/src/modules/students/students-controller.js`)

| Endpoint | Method | Handler | Description |
|----------|--------|---------|-------------|
| `/api/v1/students` | GET | `handleGetAllStudents` | List students (optional filters: name, className, section, roll) |
| `/api/v1/students` | POST | `handleAddStudent` | Create a new student |
| `/api/v1/students/:id` | GET | `handleGetStudentDetail` | Get one student's full profile |
| `/api/v1/students/:id` | PUT | `handleUpdateStudent` | Update student details |
| `/api/v1/students/:id/status` | POST | `handleStudentStatus` | Enable/disable student system access |

### 2. Python-service (`Python-service/`)

| File | Role |
|------|------|
| `app.py` | Flask app; exposes `GET /api/v1/students/:id/report` and `GET /health` |
| `api_client.py` | Authenticates with the backend and fetches student JSON |
| `pdf_generator.py` | Turns student JSON into a formatted PDF |
| `.env` | Backend URL and login credentials |
| `requirements.txt` | Python dependencies |

---

## Prerequisites

Install before starting:

- **Node.js** v16+ and npm
- **PostgreSQL** v12+
- **Python** 3.9+ (on macOS, prefer `/usr/bin/python3` if pyenv Python has SSL issues)

---

## One-Time Setup

### 1. PostgreSQL database

```bash
# Create database
createdb -U postgres school_mgmt

# Run schema and seed data
cd assessment/seed_db
psql -U postgres -d school_mgmt -f tables.sql
psql -U postgres -d school_mgmt -f seed-db.sql
```

> If `postgres` user does not exist, create it in `psql` or use your local PostgreSQL superuser and update `DATABASE_URL` in `backend/.env`.

### 2. Backend

```bash
cd assessment/backend
npm install
cp .env.example .env   # if .env does not exist yet
# Ensure DATABASE_URL matches your PostgreSQL setup
npm start
```

Expected output: `Server running on port 5007`

### 3. Frontend (optional, for UI demo)

```bash
cd assessment/frontend
npm install
npm run dev
```

Opens at: **http://localhost:5173**

### 4. Python-service

```bash
cd assessment/Python-service
cp .env.example .env

# Use system Python on macOS if default python has SSL errors
/usr/bin/python3 -m pip install -r requirements.txt
```

`.env` contents:

```env
PORT=5008
BACKEND_API_URL=http://localhost:5007/api/v1
BACKEND_USERNAME=admin@school-admin.com
BACKEND_PASSWORD=3OU4zn3q6Zh9
```

---

## Starting All Services

Use **three terminal windows**:

### Terminal 1 — Backend

```bash
cd assessment/backend
npm start
```

| Service | URL |
|---------|-----|
| Backend API | http://localhost:5007 |

### Terminal 2 — Python PDF service

```bash
cd assessment/Python-service
/usr/bin/python3 app.py
```

| Service | URL |
|---------|-----|
| Python service | http://localhost:5008 |
| Health check | http://localhost:5008/health |

### Terminal 3 — Frontend (optional)

```bash
cd assessment/frontend
npm run dev
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |

### Demo credentials

```
Email:    admin@school-admin.com
Password: 3OU4zn3q6Zh9
```

---

## Demo Walkthrough

### Part A — Verify services are up

```bash
# Python service health
curl http://localhost:5008/health
# Expected: {"status":"ok"}

# Backend login
curl -s -c /tmp/cookies.txt -X POST http://localhost:5007/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin@school-admin.com","password":"3OU4zn3q6Zh9"}'
# Expected: JSON with user id, name, role, menus
```

### Part B — Prepare data (class, section, student)

Seed data includes the **admin user only**. You must create a class, section, and student before generating a PDF.

> **Why?** `user_profiles.class_name` and `section_name` are foreign keys to `classes` and `sections` tables.

```bash
# Get CSRF token from login cookies
CSRF=$(grep csrfToken /tmp/cookies.txt | awk '{print $NF}')

# 1. Create section
curl -s -b /tmp/cookies.txt -X POST http://localhost:5007/api/v1/sections \
  -H "Content-Type: application/json" \
  -H "X-CSRF-TOKEN: $CSRF" \
  -d '{"name": "A"}'

# 2. Create class
curl -s -b /tmp/cookies.txt -X POST http://localhost:5007/api/v1/classes \
  -H "Content-Type: application/json" \
  -H "X-CSRF-TOKEN: $CSRF" \
  -d '{"name": "10", "sections": "A"}'

# 3. Add student
curl -s -b /tmp/cookies.txt -X POST http://localhost:5007/api/v1/students \
  -H "Content-Type: application/json" \
  -H "X-CSRF-TOKEN: $CSRF" \
  -d '{
    "name": "Jane Student",
    "gender": "Female",
    "dob": "2010-05-15",
    "phone": "9876543210",
    "email": "jane.student@school.com",
    "class": "10",
    "section": "A",
    "roll": "12",
    "admissionDate": "2024-01-10",
    "fatherName": "John Student",
    "fatherPhone": "1111111111",
    "motherName": "Mary Student",
    "motherPhone": "2222222222",
    "guardianName": "John Student",
    "guardianPhone": "1111111111",
    "relationOfGuardian": "Father",
    "currentAddress": "123 Main Street",
    "permanentAddress": "456 Oak Avenue",
    "systemAccess": false
  }'
```

Expected: `{"message":"Student added..."}` (email failure message is OK in local dev).

```bash
# 4. List students and note the id
curl -s -b /tmp/cookies.txt -H "X-CSRF-TOKEN: $CSRF" \
  http://localhost:5007/api/v1/students
```

Example response:
```json
{"students":[{"id":4,"name":"Jane Student","email":"jane.student@school.com",...}]}
```

### Part C — Generate and download the PDF (main demo)

Replace `4` with the actual student `id` from the list above.

```bash
curl -o ~/Downloads/student_report.pdf \
  http://localhost:5008/api/v1/students/4/report

# Verify file size (should be several KB, not ~75 bytes)
ls -la ~/Downloads/student_report.pdf

# Open the PDF
open ~/Downloads/student_report.pdf
```

The PDF includes:

- Basic info (name, email, system access, reporter)
- Personal info (gender, DOB, phone)
- Academic info (class, section, roll, admission date)
- Parents & guardian details
- Address information

### Part D — Demo via frontend (optional)

1. Open http://localhost:5173
2. Login with demo credentials
3. Go to **Academics → Sections** and add section `A`
4. Go to **Academics → Classes** and add class `10`
5. Go to **Students → Add Student**, fill the form, save
6. Note the student ID from **Students → Student List**
7. Run the PDF curl command with that ID

---

## API Reference (Skill Test)

### Python service

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Service health check |
| GET | `/api/v1/students/:id/report` | Download PDF report for student `:id` |

**Example:**
```bash
curl -o report.pdf http://localhost:5008/api/v1/students/4/report
```

### Backend (student management)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/students` | List all students |
| POST | `/api/v1/students` | Create student |
| GET | `/api/v1/students/:id` | Get student detail |
| PUT | `/api/v1/students/:id` | Update student |
| POST | `/api/v1/students/:id/status` | Change student active status |

All backend routes (except auth) require:

- JWT cookies (`accessToken`, `refreshToken`)
- `X-CSRF-TOKEN` header

---

## Troubleshooting

### Port 5007 already in use

```bash
lsof -i :5007
kill $(lsof -t -i :5007)
```

Then restart the backend.

### Python `pip install` fails with SSL error

Use macOS system Python:

```bash
/usr/bin/python3 -m pip install -r requirements.txt
/usr/bin/python3 app.py
```

Or create a venv with system Python:

```bash
/usr/bin/python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

### `{"error":"Students not found"}`

No students in the database. Add a class, section, and student first (see Demo Walkthrough Part B).

### `{"error":"Unable to add student"}`

Usually means class/section don't exist. Create them before adding a student.

### PDF curl saves only ~75 bytes

- Wrong student ID (e.g. using `1` which is the admin, not a student)
- Python service not running or not restarted after code changes
- Check error: `curl http://localhost:5008/api/v1/students/4/report`

### `CSRF token cookie is missing` (Python service)

Fixed in `api_client.py` by manually parsing `Set-Cookie` headers. Restart the Python service after pulling changes:

```bash
/usr/bin/python3 app.py
```

### `Permission denied` when saving PDF

Save to a writable folder:

```bash
curl -o ~/Downloads/student_report.pdf http://localhost:5008/api/v1/students/4/report
```

### Email verification failed when adding student

Expected in local dev — the Resend API key in `backend/.env` is a placeholder. The student is still created successfully.

---

## Project Structure

```
assessment/
├── backend/                 # Node.js + Express API
│   └── src/modules/students/
│       └── students-controller.js   # CRUD handlers (skill test)
├── frontend/                # React + TypeScript UI
├── Python-service/          # PDF report microservice (skill test)
│   ├── app.py               # Flask routes
│   ├── api_client.py        # Backend API integration
│   ├── pdf_generator.py     # PDF creation
│   ├── requirements.txt
│   └── .env.example
├── seed_db/                 # Database schema & seed data
│   ├── tables.sql
│   └── seed-db.sql
└── DOCUMENTATION.md         # This file
```

---

## Quick Command Cheat Sheet

```bash
# Database
createdb -U postgres school_mgmt
psql -U postgres -d school_mgmt -f seed_db/tables.sql
psql -U postgres -d school_mgmt -f seed_db/seed-db.sql

# Backend
cd backend && npm install && npm start

# Python service
cd Python-service && cp .env.example .env
/usr/bin/python3 -m pip install -r requirements.txt
/usr/bin/python3 app.py

# Frontend (optional)
cd frontend && npm install && npm run dev

# Generate PDF (replace 4 with real student id)
curl -o ~/Downloads/student_report.pdf http://localhost:5008/api/v1/students/4/report
open ~/Downloads/student_report.pdf
```

---

## Summary

| What | How |
|------|-----|
| **Backend** | Manages students in PostgreSQL via REST API |
| **Python service** | Fetches student data from backend, generates PDF |
| **No direct DB access** | Python only uses `http://localhost:5007/api/v1` |
| **Main demo endpoint** | `GET /api/v1/students/:id/report` on port **5008** |

For questions about individual modules, see also:

- `backend/README.md`
- `frontend/README.md`
- `seed_db/README.md`

---

## Sharing with Your Team (Git)

The `assessment` folder is a self-contained Git repository ready to push to GitHub or Bitbucket.

### What is included in the repo

- Source code (backend, frontend, Python-service, seed_db)
- `DOCUMENTATION.md` (this guide)
- `.env.example` files (templates only)

### What is NOT included (by design)

- `.env` files (secrets — each developer copies from `.env.example`)
- `node_modules/` (run `npm install` locally)
- Python `venv/` and `__pycache__/`

### Push to a new remote (GitHub)

**1. Create an empty repo** on GitHub (no README, no .gitignore).

**2. Push from your machine:**

```bash
cd assessment
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

### Push to Bitbucket

```bash
cd assessment
git remote add origin https://bitbucket.org/YOUR_WORKSPACE/YOUR_REPO.git
git push -u origin main
```

### Team members — clone and run

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git
cd YOUR_REPO

# Copy env files
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
cp Python-service/.env.example Python-service/.env

# Then follow "One-Time Setup" and "Starting All Services" above
```

### First file to read after cloning

Point your team to **`DOCUMENTATION.md`** — it contains the full setup, demo, and troubleshooting guide.
