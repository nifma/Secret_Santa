import random
from mysql.connector import pooling

from db import fetch_query


# Функция выполнения MySQL-запроса
def execute_query(conn_pool, query, arguments=None):
    connection = conn_pool.get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(query, arguments)
        connection.commit()
        return cursor.fetchall()
    except Exception as e:
        print(f"Error executing query: {e}")
        connection.rollback()
    finally:
        cursor.close()
        connection.close()

# Основной скрипт
def assign_random_ward(conn_pool):
    # Получаем всех пользователей из таблицы `secret`
    users_query = "SELECT tg_id FROM secret"
    users = fetch_query(conn_pool, users_query)

    if not users:
        print("No users found in the secret table.")
        return

    user_ids = [user[0] for user in users]

    # Составляем случайное распределение
    assignments = {}
    while True:
        shuffled = user_ids[:]
        random.shuffle(shuffled)
        assignments = {user: ward for user, ward in zip(user_ids, shuffled)}

        # Проверяем, что никто не назначен сам себе
        if all(user != assignments[user] for user in user_ids):
            break

    # Обновляем базу данных
    for user_id, ward_id in assignments.items():
        update_query = "UPDATE secret SET ward_tg_id = %s WHERE tg_id = %s"
        execute_query(conn_pool, update_query, (ward_id, user_id))

    print("Random assignments completed successfully.")

# Настройка пула соединений
conn_pool = pooling.MySQLConnectionPool(
    pool_name="mypool",
    pool_size=5,
    host="194.58.119.183",
    database="secret_santa",
    user="secret_santa_admin",
    password="pX3sU6fL6x"
)

# Запуск
assign_random_ward(conn_pool)
