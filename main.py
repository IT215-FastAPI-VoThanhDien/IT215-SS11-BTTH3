from fastapi import FastAPI, HTTPException, Depends, Request, status
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from pydantic import BaseModel, Field
from datetime import datetime
import pytz

SQLALCHEMY_DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/medical_db"
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class MedicalDevice(Base):
    __tablename__ = "medical_devices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_code = Column(String(50), unique=True, nullable=False)
    device_name = Column(String(255), nullable=False)
    manufacturer = Column(String(255), nullable=False)
    status = Column(String(100), nullable=False)

Base.metadata.create_all(bind=engine)

class DeviceCreate(BaseModel):
    device_code: str = Field(..., min_length=1)
    device_name: str = Field(..., min_length=1)
    manufacturer: str = Field(..., min_length=1)
    status: str = Field(..., min_length=1)

app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def send_response(status_code: int, message: str, error, data, path: str):
    return {
        "statusCode": status_code,
        "message": message,
        "error": error,
        "data": data,
        "path": path,
        "timestamp": datetime.now(pytz.timezone("Asia/Ho_Chi_Minh")).isoformat()
    }

@app.post("/medical-devices", status_code=status.HTTP_201_CREATED)
def create_device(device: DeviceCreate, request: Request, db: Session = Depends(get_db)):
    existing = db.query(MedicalDevice).filter(MedicalDevice.device_code == device.device_code).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail=send_response(400, "Device code already exists", "Bad Request", None, request.url.path)
        )

    new_device = MedicalDevice(
        device_code=device.device_code,
        device_name=device.device_name,
        manufacturer=device.manufacturer,
        status=device.status
    )

    try:
        db.add(new_device)
        db.commit()
        db.refresh(new_device)
        
        res_data = {
            "id": new_device.id,
            "device_code": new_device.device_code,
            "device_name": new_device.device_name,
            "manufacturer": new_device.manufacturer,
            "status": new_device.status
        }
        return send_response(201, "Thêm thiết bị y tế thành công", None, res_data, request.url.path)
    
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=send_response(500, "Internal Server Error", str(e), None, request.url.path)
        )

@app.get("/medical-devices")
def get_devices(request: Request, db: Session = Depends(get_db)):
    devices = db.query(MedicalDevice).all()
    res_data = [
        {
            "id": d.id,
            "device_code": d.device_code,
            "device_name": d.device_name,
            "manufacturer": d.manufacturer,
            "status": d.status
        } for d in devices
    ]
    return send_response(200, "Lấy danh sách thiết bị thành công", None, res_data, request.url.path)

@app.get("/medical-devices/{device_id}")
def get_device_detail(device_id: int, request: Request, db: Session = Depends(get_db)):
    device = db.query(MedicalDevice).filter(MedicalDevice.id == device_id).first()
    
    if not device:
        raise HTTPException(
            status_code=404,
            detail=send_response(404, "Device not found", "Not Found", None, request.url.path)
        )

    res_data = {
        "id": device.id,
        "device_code": device.device_code,
        "device_name": device.device_name,
        "manufacturer": device.manufacturer,
        "status": device.status
    }
    return send_response(200, "Lấy chi tiết thiết bị thành công", None, res_data, request.url.path)