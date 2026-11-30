from mysql.connector import Error, pooling
from config_reader import DatabaseConfig, get_config


def create_pool():
    """Создание пула соединений с базой данных"""
    try:
        db_config: DatabaseConfig = get_config(model=DatabaseConfig, root_key="database")
        pool = pooling.MySQLConnectionPool(
            pool_size=db_config.pool_size,
            host=db_config.host,
            user=db_config.user,
            password=db_config.password,
            database=db_config.database
        )
        print("Пул соединений создан")
        return pool
    except Error as e:
        print(f"Ошибка при создании пула соединений: {e}")
        return None


def execute_query(pool, query, arguments=None):
    """Выполнение SQL-запроса"""
    connection = None
    try:
        connection = pool.get_connection()
        cursor = connection.cursor()
        cursor.execute(query, arguments)
        connection.commit()
    except Error as e:
        print(f"Ошибка при выполнении запроса: {e}")
    finally:
        if connection:
            connection.close()


def fetch_query(pool, query, arguments=None):
    """Выполнение SQL-запроса с возвратом данных"""
    connection = None
    try:
        connection = pool.get_connection()
        cursor = connection.cursor()
        cursor.execute(query, arguments)
        result = cursor.fetchall()
        return result
    except Error as e:
        print(f"Ошибка при выполнении запроса: {e}")
        return None
    finally:
        if connection:
            connection.close()


def get_secret_info(tg_id: int):
    res = fetch_query(conn_pool, "SELECT * FROM secret WHERE tg_id = %s", [tg_id])
    if len(res) == 0:
        return None
    return res[0]


conn_pool = create_pool()
