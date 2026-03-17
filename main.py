from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from sqlalchemy.orm import Session
from database import init_db, get_db, Patient, Appointment, Conversation, User, Doctor
from ai_agent import get_response, load_knowledge_base, is_knowledge_base_loaded
from dotenv import load_dotenv
import hashlib
from jose import JWTError, jwt
from datetime import datetime, timedelta
import os
from contextlib import asynccontextmanager

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "hospital-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    try:
        if not is_knowledge_base_loaded():
            print("Loading hospital knowledge base...")
            load_knowledge_base()
        else:
            print("Knowledge base already loaded!")
    except Exception as e:
        print(f"Error loading knowledge base: {e}")
        print("Continuing without knowledge base...")
    yield
    # Shutdown (if needed)

app = FastAPI(title="Hospital AI Agent", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
init_db()

# Helper functions
def hash_password(password: str):
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(plain: str, hashed: str):
    return hashlib.sha256(plain.encode()).hexdigest() == hashed

def create_token(data: dict):
    expire = datetime.now() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    data.update({"exp": expire})
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

# Routes

# Home
@app.get("/")
def home():
    return {"message": "Hospital AI Agent is running!"}

# Patient chat page
@app.get("/chat")
def chat_page():
    return FileResponse("templates/chat.html")

# Chatbot alias
@app.get("/chatbot")
def chatbot_page():
    return FileResponse("templates/chat.html")

# Admin dashboard
@app.get("/dashboard")
def dashboard_page():
    return FileResponse("templates/admin.html")

# Register
@app.post("/register")
def register(data: dict, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == data.get("email")).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered!")
    user = User(
        email=data.get("email"),
        password=hash_password(data.get("password")),
        name=data.get("name"),
        role=data.get("role", "staff")
    )
    db.add(user)
    db.commit()
    return {"message": "Account created!"}

# Login
@app.post("/login")
def login(data: dict, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.get("email")).first()
    if not user or not verify_password(data.get("password"), user.password):
        raise HTTPException(status_code=401, detail="Wrong email or password!")
    token = create_token({"sub": user.email})
    return {"token": token, "name": user.name, "role": user.role}

# Chat endpoint
@app.post("/api/chat")
async def chat(data: dict, db: Session = Depends(get_db)):
    question = data.get("question", "")
    patient_name = data.get("name", "Patient")
    channel = data.get("channel", "website")

    answer = get_response(question, patient_name, channel)

    conversation = Conversation(
        patient_name=patient_name,
        channel=channel,
        question=question,
        answer=answer
    )
    db.add(conversation)
    db.commit()

    return {"answer": answer}

# Book appointment
@app.post("/api/book-appointment")
async def book_appointment(data: dict, db: Session = Depends(get_db)):
    appointment = Appointment(
        patient_name=data.get("patient_name"),
        patient_phone=data.get("patient_phone"),
        patient_email=data.get("patient_email"),
        doctor_name=data.get("doctor_name"),
        specialty=data.get("specialty"),
        date=data.get("date"),
        time=data.get("time"),
        notes=data.get("notes", "")
    )
    db.add(appointment)
    db.commit()
    return {"message": "Appointment booked!", "id": appointment.id}

# Save patient
@app.post("/api/save-patient")
async def save_patient(data: dict, db: Session = Depends(get_db)):
    patient = Patient(
        name=data.get("name"),
        email=data.get("email"),
        phone=data.get("phone"),
        age=data.get("age"),
        problem=data.get("problem")
    )
    db.add(patient)
    db.commit()
    return {"message": "Patient saved!"}

# Get appointments
@app.get("/api/appointments")
async def get_appointments(db: Session = Depends(get_db)):
    appointments = db.query(Appointment).all()
    return {"appointments": [
        {
            "id": a.id,
            "patient_name": a.patient_name,
            "patient_phone": a.patient_phone,
            "doctor_name": a.doctor_name,
            "specialty": a.specialty,
            "date": a.date,
            "time": a.time,
            "status": a.status,
            "created_at": str(a.created_at)
        } for a in appointments
    ]}

# Get patients
@app.get("/api/patients")
async def get_patients(db: Session = Depends(get_db)):
    patients = db.query(Patient).all()
    return {"patients": [
        {
            "id": p.id,
            "name": p.name,
            "email": p.email,
            "phone": p.phone,
            "age": p.age,
            "problem": p.problem,
            "created_at": str(p.created_at)
        } for p in patients
    ]}

# Get conversations
@app.get("/api/conversations")
async def get_conversations(db: Session = Depends(get_db)):
    conversations = db.query(Conversation).all()
    return {"conversations": [
        {
            "id": c.id,
            "patient_name": c.patient_name,
            "channel": c.channel,
            "question": c.question,
            "answer": c.answer,
            "created_at": str(c.created_at)
        } for c in conversations
    ]}

# Add doctor
@app.post("/api/add-doctor")
async def add_doctor(data: dict, db: Session = Depends(get_db)):
    doctor = Doctor(
        name=data.get("name"),
        specialty=data.get("specialty"),
        email=data.get("email"),
        phone=data.get("phone"),
        available_days=data.get("available_days"),
        available_times=data.get("available_times")
    )
    db.add(doctor)
    db.commit()
    return {"message": "Doctor added!"}

# Get doctors
@app.get("/api/doctors")
async def get_doctors(db: Session = Depends(get_db)):
    doctors = db.query(Doctor).all()
    return {"doctors": [
        {
            "id": d.id,
            "name": d.name,
            "specialty": d.specialty,
            "available_days": d.available_days,
            "available_times": d.available_times
        } for d in doctors
    ]}

# Update appointment status
@app.put("/api/appointments/{appointment_id}")
async def update_appointment(appointment_id: int, data: dict, db: Session = Depends(get_db)):
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found!")
    appointment.status = data.get("status", appointment.status)
    db.commit()
    return {"message": "Appointment updated!"}

# Export appointments CSV
@app.get("/api/export-appointments")
async def export_appointments(db: Session = Depends(get_db)):
    appointments = db.query(Appointment).all()
    csv = "ID,Patient,Phone,Doctor,Specialty,Date,Time,Status\n"
    for a in appointments:
        csv += f"{a.id},{a.patient_name},{a.patient_phone},{a.doctor_name},{a.specialty},{a.date},{a.time},{a.status}\n"
    return JSONResponse(content={"csv": csv})