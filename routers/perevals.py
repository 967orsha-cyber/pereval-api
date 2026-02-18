from fastapi import APIRouter, HTTPException, status
from database.models import PerevalAddModel, PerevalResponseModel
from database.manager import DatabaseManager

router = APIRouter(prefix="/submitData", tags=["Перевалы"])

@router.post("/", response_model=PerevalResponseModel)
async def submit_data(pereval: PerevalAddModel):
    """
    Добавление нового перевала.
    Принимает JSON с данными о перевале, сохраняет в БД.
    Возвращает ID новой записи или ошибку.
    """
    db = DatabaseManager()
    
    # Конвертируем Pydantic модель в словарь для DatabaseManager
    data = pereval.model_dump()
    
    success, pereval_id, message = db.add_pereval(data)
    
    if success:
        return {
            "status": 200,
            "message": None,
            "id": pereval_id
        }
    else:
        return {
            "status": 500,
            "message": message,
            "id": None
        }