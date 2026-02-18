from fastapi import FastAPI
from routers import perevals
from dotenv import load_dotenv
import os

# Загружаем переменные окружения из .env файла
load_dotenv()

app = FastAPI(
    title="ФСТР. Перевалы API",
    description="REST API для мобильного приложения по добавлению горных перевалов",
    version="1.0.0"
)

# Подключаем роутер с эндпоинтами
app.include_router(perevals.router, prefix="/api")

@app.get("/")
def root():
    return {"message": "ФСТР. Перевалы API. Документация: /docs"}