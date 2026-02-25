import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2 import sql
import os
from typing import Dict, Any, Tuple, Optional

class DatabaseManager:
    """Класс для работы с базой данных перевалов"""
    
    def __init__(self):
        """Инициализация подключения к БД через переменные окружения"""
        self.conn_params = {
            'host': os.getenv('FSTR_DB_HOST'),
            'port': os.getenv('FSTR_DB_PORT'),
            'database': 'pereval_db',  # или другое название БД
            'user': os.getenv('FSTR_DB_LOGIN'),
            'password': os.getenv('FSTR_DB_PASS')
        }
        
    def _get_connection(self):
        """Создание соединения с БД"""
        return psycopg2.connect(**self.conn_params, cursor_factory=RealDictCursor)
    
    def add_pereval(self, data: Dict[str, Any]) -> Tuple[bool, Optional[int], str]:
        """
        Главный метод для добавления нового перевала.
        Возвращает: (успех, id_перевала, сообщение)
        """
        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cur:
                    # 1. Добавляем или находим пользователя
                    user_id = self._add_user(cur, data['user'])
                    
                    # 2. Добавляем координаты
                    coords_id = self._add_coords(cur, data['coords'])
                    
                    # 3. Добавляем уровни сложности
                    level_id = self._add_levels(cur, data.get('level', {}))
                    
                    # 4. Добавляем перевал
                    pereval_id = self._add_pereval_record(
                        cur, data, user_id, coords_id, level_id
                    )
                    
                    # 5. Добавляем изображения
                    if 'images' in data and data['images']:
                        self._add_images(cur, pereval_id, data['images'])
                    
                    return True, pereval_id, "Успешно добавлено"
                    
        except psycopg2.Error as e:
            return False, None, f"Ошибка базы данных: {str(e)}"
        except KeyError as e:
            return False, None, f"Отсутствует обязательное поле: {str(e)}"
        finally:
            conn.close()
    
    def _add_user(self, cur, user_data: Dict) -> int:
        """Добавление пользователя или получение существующего"""
        
        # Проверяем, есть ли уже пользователь с таким email
        cur.execute(
            "SELECT id FROM users WHERE email = %s",
            (user_data['email'],)
        )
        existing = cur.fetchone()
        
        if existing:
            return existing['id']
        
        # Если нет - добавляем
        cur.execute(
            """INSERT INTO users (email, fam, name, otc, phone) 
               VALUES (%s, %s, %s, %s, %s) RETURNING id""",
            (user_data['email'], user_data['fam'], user_data['name'], 
             user_data.get('otc', ''), user_data['phone'])
        )
        return cur.fetchone()['id']
    
    def _add_coords(self, cur, coords_data: Dict) -> int:
        """Добавление координат"""
        cur.execute(
            """INSERT INTO coords (latitude, longitude, height) 
               VALUES (%s, %s, %s) RETURNING id""",
            (coords_data['latitude'], coords_data['longitude'], coords_data['height'])
        )
        return cur.fetchone()['id']
    
    def _add_levels(self, cur, levels_data: Dict) -> int:
        """Добавление уровней сложности"""
        cur.execute(
            """INSERT INTO levels (winter, summer, autumn, spring) 
               VALUES (%s, %s, %s, %s) RETURNING id""",
            (levels_data.get('winter', ''), levels_data.get('summer', ''),
             levels_data.get('autumn', ''), levels_data.get('spring', ''))
        )
        return cur.fetchone()['id']
    
    def _add_pereval_record(self, cur, data: Dict, user_id: int, 
                           coords_id: int, level_id: int) -> int:
        """Добавление записи о перевале"""
        cur.execute(
            """INSERT INTO perevals 
               (beauty_title, title, other_titles, connect, add_time, 
                user_id, coords_id, level_id, status) 
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
            (data.get('beauty_title', ''), data['title'], 
             data.get('other_titles', ''), data.get('connect', ''),
             data.get('add_time', 'now()'), user_id, coords_id, level_id, 'new')
        )
        return cur.fetchone()['id']
    
    def _add_images(self, cur, pereval_id: int, images_data: list):
        """Добавление изображений"""
        for img in images_data:
            cur.execute(
                """INSERT INTO images (pereval_id, data, title) 
                   VALUES (%s, %s, %s)""",
                (pereval_id, img['data'], img.get('title', ''))
            )
    
    def get_pereval_by_id(self, pereval_id: int) -> Optional[Dict]:
        """Получение полной информации о перевале по ID"""
        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT 
                            p.*,
                            row_to_json(u.*) as user,
                            row_to_json(c.*) as coords,
                            row_to_json(l.*) as level,
                            (SELECT json_agg(row_to_json(i.*)) FROM images i WHERE i.pereval_id = p.id) as images
                        FROM perevals p
                        JOIN users u ON p.user_id = u.id
                        JOIN coords c ON p.coords_id = c.id
                        JOIN levels l ON p.level_id = l.id
                        WHERE p.id = %s
                    """, (pereval_id,))
                    return cur.fetchone()
        finally:
            conn.close()

    def update_pereval(self, pereval_id: int, new_data: Dict) -> Tuple[bool, str]:
    
        
        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cur:
                    # Проверяем статус
                    cur.execute("SELECT status FROM perevals WHERE id = %s", (pereval_id,))
                    result = cur.fetchone()
                    
                    if not result:
                        return False, "Перевал не найден"
                    
                    if result['status'] != 'new':
                        return False, f"Редактирование невозможно: статус '{result['status']}'"
                    
                    # Обновляем координаты
                    if 'coords' in new_data:
                        cur.execute("SELECT coords_id FROM perevals WHERE id = %s", (pereval_id,))
                        coords_id = cur.fetchone()['coords_id']
                        
                        cur.execute("""
                            UPDATE coords 
                            SET latitude = %s, longitude = %s, height = %s
                            WHERE id = %s
                        """, (new_data['coords']['latitude'], 
                              new_data['coords']['longitude'],
                              new_data['coords']['height'], 
                              coords_id))
                    
                    # Обновляем уровни
                    if 'level' in new_data:
                        cur.execute("SELECT level_id FROM perevals WHERE id = %s", (pereval_id,))
                        level_id = cur.fetchone()['level_id']
                        
                        cur.execute("""
                            UPDATE levels 
                            SET winter = %s, summer = %s, autumn = %s, spring = %s
                            WHERE id = %s
                        """, (new_data['level'].get('winter', ''),
                              new_data['level'].get('summer', ''),
                              new_data['level'].get('autumn', ''),
                              new_data['level'].get('spring', ''),
                              level_id))
                    
                    # Обновляем основные поля перевала
                    update_fields = []
                    values = []
                    
                    for field in ['beauty_title', 'title', 'other_titles', 'connect']:
                        if field in new_data:
                            update_fields.append(field)
                            values.append(new_data[field])
                    
                    if update_fields:
                        query = f"""
                            UPDATE perevals 
                            SET {', '.join([f"{field} = %s" for field in update_fields])}
                            WHERE id = %s
                        """
                        values.append(pereval_id)
                        cur.execute(query, values)
                    
                    # Обновляем изображения (удаляем старые, добавляем новые)
                    if 'images' in new_data:
                        cur.execute("DELETE FROM images WHERE pereval_id = %s", (pereval_id,))
                        for img in new_data['images']:
                            cur.execute(
                                """INSERT INTO images (pereval_id, data, title) VALUES (%s, %s, %s)""",
                                (pereval_id, img['data'], img.get('title', ''))
                            )
                    
                    return True, "Запись успешно обновлена"
                    
        except Exception as e:
            return False, f"Ошибка: {str(e)}"
        finally:
            conn.close()

    def update_pereval(self, pereval_id: int, new_data: Dict) -> Tuple[bool, str]:
        """
        Обновление данных перевала, если он в статусе 'new'
        Возвращает: (успех, сообщение)
        """
        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cur:
                    # Проверяем статус
                    cur.execute("SELECT status FROM perevals WHERE id = %s", (pereval_id,))
                    result = cur.fetchone()
                    
                    if not result:
                        return False, "Перевал не найден"
                    
                    if result['status'] != 'new':
                        return False, f"Редактирование невозможно: статус '{result['status']}'"
                    
                    # Обновляем координаты
                    if 'coords' in new_data:
                        cur.execute("SELECT coords_id FROM perevals WHERE id = %s", (pereval_id,))
                        coords_id = cur.fetchone()['coords_id']
                        
                        cur.execute("""
                            UPDATE coords 
                            SET latitude = %s, longitude = %s, height = %s
                            WHERE id = %s
                        """, (new_data['coords']['latitude'], 
                              new_data['coords']['longitude'],
                              new_data['coords']['height'], 
                              coords_id))
                    
                    # Обновляем уровни
                    if 'level' in new_data:
                        cur.execute("SELECT level_id FROM perevals WHERE id = %s", (pereval_id,))
                        level_id = cur.fetchone()['level_id']
                        
                        cur.execute("""
                            UPDATE levels 
                            SET winter = %s, summer = %s, autumn = %s, spring = %s
                            WHERE id = %s
                        """, (new_data['level'].get('winter', ''),
                              new_data['level'].get('summer', ''),
                              new_data['level'].get('autumn', ''),
                              new_data['level'].get('spring', ''),
                              level_id))
                    
                    # Обновляем основные поля перевала
                    update_fields = []
                    values = []
                    
                    for field in ['beauty_title', 'title', 'other_titles', 'connect']:
                        if field in new_data:
                            update_fields.append(sql.Identifier(field))
                            values.append(new_data[field])
                    
                    if update_fields:
                        values.append(pereval_id)
                        query = sql.SQL("UPDATE perevals SET {} WHERE id = %s").format(
                            sql.SQL(', ').join(
                                sql.SQL("{} = %s").format(field) for field in update_fields
                            )
                        )
                        cur.execute(query, values)
                    
                    # Обновляем изображения (удаляем старые, добавляем новые)
                    if 'images' in new_data:
                        cur.execute("DELETE FROM images WHERE pereval_id = %s", (pereval_id,))
                        self._add_images(cur, pereval_id, new_data['images'])
                    
                    return True, "Запись успешно обновлена"
                    
        except psycopg2.Error as e:
            return False, f"Ошибка базы данных: {str(e)}"
        finally:
            conn.close()
    
    def get_perevals_by_user_email(self, email: str) -> list:
        """Получение всех перевалов пользователя по email"""
        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT p.*, u.fam, u.name, u.otc
                        FROM perevals p
                        JOIN users u ON p.user_id = u.id
                        WHERE u.email = %s
                        ORDER BY p.add_time DESC
                    """, (email,))
                    return cur.fetchall()
        finally:
            conn.close()