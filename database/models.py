from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# Модель для пользователя
class UserModel(BaseModel):
    email: EmailStr
    fam: str
    name: str
    otc: Optional[str] = ""
    phone: str

# Модель для координат
class CoordsModel(BaseModel):
    latitude: float
    longitude: float
    height: int

# Модель для уровня сложности
class LevelModel(BaseModel):
    winter: Optional[str] = ""
    summer: Optional[str] = ""
    autumn: Optional[str] = ""
    spring: Optional[str] = ""

# Модель для изображения
class ImageModel(BaseModel):
    data: str  # base64 или путь
    title: Optional[str] = ""

# Модель для входных данных POST /submitData
class PerevalAddModel(BaseModel):
    beauty_title: Optional[str] = ""
    title: str
    other_titles: Optional[str] = ""
    connect: Optional[str] = ""
    add_time: Optional[datetime] = None
    user: UserModel
    coords: CoordsModel
    level: LevelModel
    images: List[ImageModel] = []

# Модель для ответа
class PerevalResponseModel(BaseModel):
    status: int
    message: Optional[str] = None
    id: Optional[int] = None