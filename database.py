from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# Hospital Staff/Admin
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True)
    password = Column(String)
    name = Column(String)
    role = Column(String, default="staff")
    created_at = Column(DateTime, default=datetime.now)

# Doctors
class Doctor(Base):
    __tablename__ = "doctors"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    specialty = Column(String)
    email = Column(String)
    phone = Column(String)
    available_days = Column(String)
    available_times = Column(String)
    created_at = Column(DateTime, default=datetime.now)

# Patients
class Patient(Base):
    __tablename__ = "patients"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    email = Column(String)
    phone = Column(String)
    age = Column(String)
    problem = Column(String)
    created_at = Column(DateTime, default=datetime.now)

# Appointments
class Appointment(Base):
    __tablename__ = "appointments"
    id = Column(Integer, primary_key=True)
    patient_name = Column(String)
    patient_phone = Column(String)
    patient_email = Column(String)
    doctor_name = Column(String)
    specialty = Column(String)
    date = Column(String)
    time = Column(String)
    status = Column(String, default="pending")
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.now)

# Conversations
class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(Integer, primary_key=True)
    patient_name = Column(String)
    channel = Column(String)
    question = Column(Text)
    answer = Column(Text)
    created_at = Column(DateTime, default=datetime.now)

# Create tables
def init_db():
    Base.metadata.create_all(engine)

# Get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()