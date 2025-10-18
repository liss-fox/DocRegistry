import configparser
import psycopg
from psycopg import sql
import re
import main

russian_names = {

    "russian_tables_names": {
        "message_directions": "Направления писем",
        "organizations": "Организации",
        "message_types": "Типы писем",
        "users_info": "Пользователи",
    },

    "russian_column_names": {
        "id": "ID",
        "name": "Название",
        "mail_direction": "Направление почты",
        "organization": "Организация",
        "mail_type": "Тип письма",
        "mail_number": "Номер письма",
        "content": "Содержание",
        "note": "Заметка",
        "creator": "Создатель",
        "user_role": "Логин",
        "user_name": "Имя",
        "mail_date": "Дата",
        "user_password": "Пароль"
    }
}


def get_last_credentials():
    config = configparser.ConfigParser()
    config.read('last_credentials.ini')
    if 'LastCredentials' in config:
        last_username = config.get("LastCredentials", "last_username", fallback="")
        last_userpassword = config.get("LastCredentials", "last_userpassword", fallback="")
        return last_username, last_userpassword
    else:
        return None, None


def connect_to_database():
    config = configparser.ConfigParser()
    config.read("configdb.ini")
    db_name = config.get("Database", "db_name", fallback="")
    db_host = config.get("Database", "db_host", fallback="")
    db_port = config.get("Database", "db_port", fallback="")
    config = configparser.ConfigParser()
    config.read('last_credentials.ini')
    last_username = config.get("LastCredentials", "last_username", fallback="")
    last_userpassword = config.get("LastCredentials", "last_userpassword", fallback="")

    conn = psycopg.connect(dbname=db_name, user=last_username, password=last_userpassword, host=db_host,
                            port=db_port)
    return conn


def checking_tables_exists(conn):
    cursor = conn.cursor()
    sql_query = """
                CREATE TABLE IF NOT EXISTS message_directions
                (
                    id serial PRIMARY KEY,
                    name varchar(30) NOT NULL
                );

                CREATE TABLE IF NOT EXISTS message_types
                (
                    id serial PRIMARY KEY,
                    name varchar(30) NOT NULL
                );

                CREATE TABLE IF NOT EXISTS organizations
                (
                    id serial PRIMARY KEY,
                    name varchar(255) NOT NULL
                );

                CREATE TABLE IF NOT EXISTS letter_register
                (
                    id serial PRIMARY KEY,
                    fk_mail_direction int REFERENCES message_directions(id),
                    fk_organization int REFERENCES organizations(id),
                    fk_mail_type int REFERENCES message_types(id),
                    mail_number int NOT NULL,
                    mail_date date NOT NULL,
                    content varchar(255) NOT NULL,
                    note varchar(255),
                    creator varchar(50) NOT NULL
                );

                CREATE TABLE IF NOT EXISTS users_info 
                (
                    user_role VARCHAR(255) PRIMARY KEY,
                    user_name VARCHAR(255),
                    user_password VARCHAR(255)  
                );
                """

    cursor.execute(sql_query)
    conn.commit()


def fill_user_combobox(conn, table_name, combobox):
    cursor = conn.cursor()
    # Измените запрос на выборку так, чтобы он возвращал и id, и name
    cursor.execute(f"SELECT id, name FROM {table_name}")
    values = cursor.fetchall()
    combobox.clear()  # Очистить comboBox перед добавлением новых значений

    for value in values:
        id, name = value
        # Добавить каждое имя в comboBox, ассоциируя id как пользовательские данные
        combobox.addItem(name, id)


def fill_admin_combobox(conn, combobox):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_name != "
        "'letter_register'")
    tables = cursor.fetchall()
    combobox.clear()  # Очистить comboBox перед добавлением новых значений

    russian_table_names = russian_names.get("russian_tables_names", {})

    for table in tables:
        russian_table_name = russian_table_names.get(table[0], table[0])
        combobox.addItem(russian_table_name)  # Добавить каждое значение в comboBo


def get_table_data(table_name, conn):
    cursor = conn.cursor()
    cursor.execute(f"SELECT * FROM {table_name}")
    table_data = cursor.fetchall()
    return table_data, cursor


def get_letter_register_data(conn):
    query = """
    SELECT 
        lr.mail_date,
        md.name AS mail_direction,
        org.name AS organization,
        mt.name AS mail_type,
        lr.mail_number,
        lr.content,
        lr.note,
        lr.creator
    FROM 
        letter_register lr
    JOIN 
        message_directions md ON lr.fk_mail_direction = md.id
    JOIN 
        organizations org ON lr.fk_organization = org.id
    JOIN 
        message_types mt ON lr.fk_mail_type = mt.id
    ORDER BY 
        lr.mail_date DESC;
    """
    cursor = conn.cursor()
    cursor.execute(query)
    table_data = cursor.fetchall()
    return table_data, cursor


def get_letter_register_data_filtered(conn, direction, organization, date_from, date_to):
    query = """
    SELECT
        lr.mail_number,
        md.name AS mail_direction,
        org.name AS organization,
        mt.name AS mail_type,
        lr.mail_date,
        lr.content,
        lr.note,
        lr.creator
    FROM 
        letter_register lr
    JOIN 
        message_directions md ON lr.fk_mail_direction = md.id
    JOIN 
        organizations org ON lr.fk_organization = org.id
    JOIN 
        message_types mt ON lr.fk_mail_type = mt.id
    WHERE 
        1=1
    """

    params = []

    if direction:
        query += " AND md.name = %s"
        params.append(direction)

    if organization:
        query += " AND org.name = %s"
        params.append(organization)

    if date_from and date_to:
        query += " AND lr.mail_date BETWEEN %s AND %s"
        params.append(date_from)
        params.append(date_to)
    elif date_from:
        query += " AND lr.mail_date >= %s"
        params.append(date_from)
    elif date_to:
        query += " AND lr.mail_date <= %s"
        params.append(date_to)

    query += " ORDER BY lr.mail_number DESC"

    cursor = conn.cursor()

    try:
        cursor.execute(query, params)
        table_data = cursor.fetchall()
    except Exception as e:
        print(f"Ошибка при выполнении запроса: {e}")
        table_data = []
    finally:
        cursor.close()

    return table_data, cursor


def get_table_data_by_content(conn, text):
    query = """
    SELECT 
        lr.id,
        md.name AS mail_direction,
        org.name AS organization,
        mt.name AS mail_type,
        lr.mail_number,
        lr.mail_date,
        lr.content,
        lr.note,
        lr.creator
    FROM 
        letter_register lr
    JOIN 
        message_directions md ON lr.fk_mail_direction = md.id
    JOIN 
        organizations org ON lr.fk_organization = org.id
    JOIN 
        message_types mt ON lr.fk_mail_type = mt.id
    WHERE 
        lr.content ILIKE %s
    ORDER BY 
        lr.mail_number 
    """
    param = f"%{text}%"
    cursor = conn.cursor()

    try:
        cursor.execute(query, (param,))
        table_data = cursor.fetchall()
    except Exception as e:
        print(f"Ошибка при выполнении запроса: {e}")
        table_data = []
    finally:
        cursor.close()

    return table_data, cursor


def create_new_user_query(conn, user_role_input, user_name_input, user_password_input):
    # Проверяем, что user_role_input содержит только допустимые символы
    if not re.match(r'^[a-z0-9_]+$', user_role_input):
        raise ValueError("Имя пользователя может содержать только буквы, цифры и подчёркивания")
    
    cursor = conn.cursor()
    try:
        # Формируем безопасный SQL-запрос с использованием psycopg.sql
        create_role_query = sql.SQL("CREATE USER {user_role} WITH PASSWORD {password};").format(
            user_role=sql.Identifier(user_role_input),
            password=sql.Literal(user_password_input)
        )
        cursor.execute(create_role_query)
        # Предоставляем права SELECT и INSERT на все таблицы в схеме public
        grant_privileges_query = sql.SQL("GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA public TO {user_role};").format(
            user_role=sql.Identifier(user_role_input)
        )
        cursor.execute(grant_privileges_query)
        # Предоставляем права на последовательности
        grant_sequences_privileges_query = sql.SQL(
            "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {user_role};"
        ).format(user_role=sql.Identifier(user_role_input))
        cursor.execute(grant_sequences_privileges_query)
        # Отзываем все права на таблицу users_info
        revoke_privileges_query = sql.SQL("REVOKE ALL PRIVILEGES ON TABLE users_info FROM {user_role};").format(
            user_role=sql.Identifier(user_role_input)
        )
        cursor.execute(revoke_privileges_query)
        # Вставляем запись в таблицу users_info
        insert_user_info_query = """
            INSERT INTO users_info (user_role, user_name, user_password)
            VALUES (%s, %s, %s);
        """
        cursor.execute(insert_user_info_query, (user_role_input, user_name_input, user_password_input))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()


def edit_old_user_query(conn, user_role_input, user_name_input, user_password_input):
    cursor = conn.cursor()
    # Выполняем SQL запрос для обновления данных пользователя
    sql_query = f"""
                UPDATE users_info 
                SET user_name = '{user_name_input}', user_password = '{user_password_input}'
                WHERE user_role = '{user_role_input}';

                ALTER ROLE {user_role_input} WITH PASSWORD '{user_password_input}';
                COMMIT;
                """
    cursor.execute(sql_query)
    conn.commit()


def delete_user_query(conn, user_role_item):
    cursor = conn.cursor()

    cursor.execute(
        f"SELECT table_catalog, table_schema FROM information_schema.role_table_grants WHERE grantee = '{user_role_item}';")
    # Получение результата запроса
    result = cursor.fetchall()
    # Извлечение данных из результата
    if not result:
        print(f"No grants found for role {user_role_item}")
        return

    for row in result:
        database_name, schema_name = row

    try:
        sql_revoke_privilege = f"""
        REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA {schema_name} FROM {user_role_item};
        REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA {schema_name} FROM {user_role_item};
        REVOKE ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA {schema_name} FROM {user_role_item};
        REVOKE ALL PRIVILEGES ON DATABASE {database_name} FROM {user_role_item};
        """
        cursor.execute(sql_revoke_privilege)

        # Удаляем запись из таблицы users_info
        sql_delete_user_info_query = f"DELETE FROM users_info WHERE user_role = '{user_role_item}';"
        cursor.execute(sql_delete_user_info_query)

        # Удаляем роль из БД PostgreSQL
        sql_delete_role_query = f"DROP ROLE IF EXISTS {user_role_item};"
        cursor.execute(sql_delete_role_query)

        conn.commit()
    except Exception as e:
        error_message = "Ошибка при выполнении SQL-запроса: " + str(e)
        print(error_message)


def add_new_record(conn, table_name, user_input):
    cursor = conn.cursor()
    try:
        sql_query = f"INSERT INTO {table_name} (name) VALUES (%s);"
        cursor.execute(sql_query, (user_input,))
        conn.commit()
    except Exception as e:
        print(f"Ошибка при добавлении новой записи: {str(e)}")


def delete_admin_record(conn, selected_table, record_id):
    cursor = conn.cursor()
    try:
        english_table_name = None
        for key, value in russian_names["russian_tables_names"].items():
            if value == selected_table:
                english_table_name = key
                break
        if english_table_name:
            sql_query = f"DELETE FROM {english_table_name} WHERE id = %s;"
            cursor.execute(sql_query, (record_id,))
            conn.commit()
        else:
            print(f"Таблица с русским названием '{selected_table}' не найдена.")
    except Exception as e:
        print(f"Ошибка при удалении записи: {str(e)}")


def insert_record(conn, direction_id, organization_id, type_id, content, note, date):
    cursor = conn.cursor()
    creatorname, creatorpassword = get_last_credentials()

    # SQL запрос для присвоения номера письма
    query = """
    INSERT INTO letter_register (fk_mail_direction, fk_organization, fk_mail_type, mail_number, content, note, creator, mail_date)
    VALUES (%s, %s, %s, (
        SELECT COALESCE(MAX(mail_number) + 1, 1)
        FROM letter_register
        WHERE fk_mail_direction = %s AND fk_organization = %s
    ), %s, %s, %s, %s);
    """
    params = (direction_id, organization_id, type_id, direction_id, organization_id, content, note, creatorname, date)

    # Выполнение запроса с параметрами
    try:
        cursor.execute(query, params)
        conn.commit()  # Зафиксировать транзакцию
    except Exception as e:
        conn.rollback()  # Откат в случае ошибки
        print(f"Ошибка при записи: {str(e)}")
    finally:
        cursor.close()
