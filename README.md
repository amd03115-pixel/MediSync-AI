# MediSync AI – Hackathon Project

A simple, fully functional **Doctor & Patient Management Web App** built with Flask + SQLite.

---

## 🚀 Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the app
```bash
python app.py
```

### 3. Open in browser
```
http://127.0.0.1:5000
```

---

## 🔑 Demo Credentials

| Role    | Email                      | Password    |
|---------|----------------------------|-------------|
| Doctor  | dr.aisha@medisync.com      | doctor123   |
| Doctor  | dr.rohan@medisync.com      | doctor123   |
| Doctor  | dr.priya@medisync.com      | doctor123   |
| Patient | Register via /register     | (your own)  |

---

## 📁 Project Structure

```
MediSync AI/
├── app.py               ← Flask routes & app logic
├── database.py          ← SQLite setup & seed data
├── requirements.txt     ← Python dependencies
├── database/
│   └── medisync.db      ← SQLite database (auto-created)
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── patient_dashboard.html
│   ├── doctor_dashboard.html
│   └── book_appointment.html
└── static/
    └── css/
        └── style.css
```

---

## ✅ Features

- Patient registration & login
- Doctor login (5 pre-seeded doctors)
- Appointment booking with doctor, date, time & reason
- Patient dashboard – view all personal appointments + status
- Doctor dashboard – view all appointments, update status (Pending / Approved / Cancelled)
- Flash messages for feedback
- SQLite persistent storage

---

## 🛠 Tech Stack

| Layer    | Technology         |
|----------|--------------------|
| Backend  | Python Flask       |
| Frontend | HTML + CSS         |
| Database | SQLite (built-in)  |

---

*Built for Hackathon 2024 – MediSync AI*
