import pytest
from fastapi.testclient import TestClient
from main import app
from database.manager import DatabaseManager

client = TestClient(app)

class TestPerevalAPI:
    """Тесты для API перевалов"""
    
    def setup_method(self):
        """Подготовка перед каждым тестом"""
        self.db = DatabaseManager()
        # Очищаем тестовые данные (если нужно)
    
    def test_root_endpoint(self):
        """Тест корневого эндпоинта"""
        response = client.get("/")
        assert response.status_code == 200
        assert "message" in response.json()
    
    def test_add_pereval(self):
        """Тест добавления перевала"""
        test_data = {
            "title": "Тестовый перевал",
            "user": {
                "email": "test@test.com",
                "fam": "Тестов",
                "name": "Тест",
                "phone": "1234567890"
            },
            "coords": {
                "latitude": 45.0,
                "longitude": 45.0,
                "height": 1000
            },
            "level": {},
            "images": []
        }
        
        response = client.post("/api/submitData/", json=test_data)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == 200
        assert data["id"] is not None
        
        # Сохраняем ID для следующих тестов
        self.pereval_id = data["id"]
    
    def test_get_pereval_by_id(self):
        """Тест получения перевала по ID"""
        # Сначала добавляем перевал
        self.test_add_pereval()
        
        # Получаем его по ID
        response = client.get(f"/api/submitData/{self.pereval_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == self.pereval_id
        assert data["title"] == "Тестовый перевал"
    
    def test_update_pereval(self):
        """Тест обновления перевала"""
        # Сначала добавляем перевал
        self.test_add_pereval()
        
        # Данные для обновления
        update_data = {
            "title": "Обновленный перевал",
            "user": {
                "email": "test@test.com",
                "fam": "Тестов",
                "name": "Тест",
                "phone": "1234567890"
            },
            "coords": {
                "latitude": 45.0,
                "longitude": 45.0,
                "height": 1000
            },
            "level": {},
            "images": []
        }
        
        response = client.patch(f"/api/submitData/{self.pereval_id}", json=update_data)
        assert response.status_code == 200
        data = response.json()
        assert data["state"] == 1
        
        # Проверяем, что обновилось
        response = client.get(f"/api/submitData/{self.pereval_id}")
        assert response.json()["title"] == "Обновленный перевал"
    
    def test_get_perevals_by_email(self):
        """Тест получения перевалов по email"""
        # Сначала добавляем перевал
        self.test_add_pereval()
        
        # Получаем список по email
        response = client.get("/api/submitData/?user__email=test@test.com")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0