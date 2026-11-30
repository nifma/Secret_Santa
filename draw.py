import random


def assign_random_ward(conn_pool):
    with conn_pool.get_connection() as connection:
        connection.start_transaction()
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT tg_id FROM secret FOR UPDATE")
                user_ids = [tg_id for (tg_id,) in cursor.fetchall()]
                if len(user_ids) < 2:
                    connection.rollback()
                    print("At least two participants are required for the draw.")
                    return

                wards = user_ids.copy()
                while True:
                    random.shuffle(wards)
                    if all(user_id != ward_id for user_id, ward_id in zip(user_ids, wards)):
                        break

                cursor.executemany(
                    "UPDATE secret SET ward_tg_id = %s WHERE tg_id = %s",
                    list(zip(wards, user_ids)),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise

    print("Random assignments completed successfully.")


if __name__ == "__main__":
    from db import conn_pool

    if conn_pool is None:
        raise SystemExit("Could not connect to the database for the draw.")
    assign_random_ward(conn_pool)
