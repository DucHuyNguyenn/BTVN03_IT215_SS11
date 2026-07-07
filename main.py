from fastapi import FastAPI, Depends, HTTPException, Request, status
from sqlalchemy import create_engine, Column, Integer, String, Enum
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from pydantic import BaseModel, Field
from typing import Literal
from fastapi.responses import JSONResponse
from datetime import datetime

# ==========================
# Kết nối MySQL
# ==========================

DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/medical_db"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False
)

Base = declarative_base()

# ==========================
# Model
# ==========================

class MedicalDeviceModel(Base):
    __tablename__ = "medical_devices"

    id = Column(Integer, primary_key=True, index=True)
    device_code = Column(String(50), unique=True, nullable=False)
    device_name = Column(String(255), nullable=False)
    department = Column(String(100), nullable=False)
    status = Column(
        Enum("ACTIVE", "INACTIVE"),
        nullable=False,
        default="ACTIVE"
    )


Base.metadata.create_all(bind=engine)

# ==========================
# Pydantic
# ==========================

class DeviceCreate(BaseModel):
    device_code: str = Field(..., min_length=3)
    device_name: str = Field(..., min_length=3)
    department: str = Field(..., min_length=1)
    status: Literal["ACTIVE", "INACTIVE"] = "ACTIVE"


# ==========================
# Dependency
# ==========================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==========================
# Response chuẩn
# ==========================

def response_model(status_code, message, error=None, data=None, path=""):
    return {
        "statusCode": status_code,
        "message": message,
        "error": error,
        "data": data,
        "path": path,
        "timestamp": datetime.now().isoformat()
    }


def json_response(status_code, message, error=None, data=None, path=""):
    return JSONResponse(
        status_code=status_code,
        content=response_model(status_code, message, error, data, path)
    )


# ==========================
# FastAPI
# ==========================

app = FastAPI()

# ==========================
# Health
# ==========================

@app.get("/health")
def health():
    return {"message": "API is running"}

# ==========================
# POST /devices
# ==========================

@app.post("/devices", status_code=status.HTTP_201_CREATED)
def create_device(
    device: DeviceCreate,
    request: Request,
    db: Session = Depends(get_db)
):

    try:

        new_device = MedicalDeviceModel(
            device_code=device.device_code,
            device_name=device.device_name,
            department=device.department,
            status=device.status
        )

        db.add(new_device)
        db.commit()
        db.refresh(new_device)

        data = {
            "id": new_device.id,
            "device_code": new_device.device_code,
            "device_name": new_device.device_name,
            "department": new_device.department,
            "status": new_device.status
        }

        return json_response(
            201,
            "Thêm thiết bị y tế thành công",
            None,
            data,
            request.url.path
        )

    except SQLAlchemyError:

        db.rollback()

        return json_response(
            400,
            "Thêm thiết bị thất bại",
            "Duplicate device code hoặc lỗi database",
            None,
            request.url.path
        )

# ==========================
# GET /devices
# ==========================

@app.get("/devices")
def get_all_devices(
    request: Request,
    db: Session = Depends(get_db)
):

    devices = db.query(MedicalDeviceModel).all()

    data = []

    for device in devices:
        data.append({
            "id": device.id,
            "device_code": device.device_code,
            "device_name": device.device_name,
            "department": device.department,
            "status": device.status
        })

    return json_response(
        200,
        "Lấy danh sách thiết bị thành công",
        None,
        data,
        request.url.path
    )

# ==========================
# GET /devices/{device_id}
# ==========================

@app.get("/devices/{device_id}")
def get_device(
    device_id: int,
    request: Request,
    db: Session = Depends(get_db)
):

    device = (
        db.query(MedicalDeviceModel)
        .filter(MedicalDeviceModel.id == device_id)
        .first()
    )

    if device is None:
        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )

    data = {
        "id": device.id,
        "device_code": device.device_code,
        "device_name": device.device_name,
        "department": device.department,
        "status": device.status
    }

    return json_response(
        200,
        "Lấy thông tin thiết bị thành công",
        None,
        data,
        request.url.path
    )