from fastapi import APIRouter, HTTPException, status
from database.models import PerevalAddModel, PerevalResponseModel
from database.manager import DatabaseManager

router = APIRouter(prefix="/submitData", tags=["Перевалы"])

@router.post("/", response_model=PerevalResponseModel)
async def submit_data(pereval: PerevalAddModel):
    """
    Добавление нового перевала.
    """
    db = DatabaseManager()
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

@router.get("/{pereval_id}")
async def get_pereval(pereval_id: int):
    """
    Получить информацию о перевале по его ID.
    """
    db = DatabaseManager()
    result = db.get_pereval_by_id(pereval_id)
    
    if result:
        return result
    else:
        raise HTTPException(status_code=404, detail="Перевал не найден")



@router.patch("/{pereval_id}")
async def update_pereval(pereval_id: int, pereval_data: PerevalAddModel):
    """
    Обновить данные перевала, если он в статусе 'new'.
    """
    db = DatabaseManager()
    data = pereval_data.model_dump(exclude={'user'})
    success, message = db.update_pereval(pereval_id, data)
    
    if success:
        return {"state": 1, "message": message}
    else:
        return {"state": 0, "message": message}
    
@router.get("/")
async def get_perevals_by_email(user__email: str):
    """
    Получить список всех перевалов, отправленных пользователем с указанным email.
    """
    db = DatabaseManager()
    results = db.get_perevals_by_user_email(user__email)
    
    return results