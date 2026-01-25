import psycopg2 as psy
from psycopg2.extras import DictCursor
import os
from dotenv import load_dotenv
from psycopg2.extensions import connection as Connection, cursor as Cursor
from psycopg2.pool import SimpleConnectionPool
from typing import Dict, List
from fastapi import HTTPException


# Decide which environment to use
load_dotenv()

ENV = os.getenv("ENV", "dev").upper()

connection_pool = SimpleConnectionPool(
    1,
    10,
    dbname = os.getenv(f"{ENV}_DB_NAME"),
    user = os.getenv(f"{ENV}_DB_USER"),
    password = os.getenv(f"{ENV}_DB_PASSWORD"),
    host = os.getenv(f"{ENV}_DB_HOST")
)

def get_connection() -> Connection:
    connection =  connection_pool.getconn()
    return connection

def release_connection(connection : Connection):
    connection_pool.putconn(connection)

def register_user(user_data : Dict):
    try:
        connection = get_connection()
        cur = connection.cursor()

        cur.execute("INSERT INTO users(username, email, password_hash) VALUES(%s, %s, %s)", (user_data["username"],user_data["email"],user_data["password_hash"]))

        connection.commit()
        cur.close()
    except Exception as e:
        connection.rollback()
        raise 
    finally:
        release_connection(connection)

def get_user_details(username: str) -> Dict:
    SELECT_QUERY = """SELECT * FROM users WHERE username = %s"""
    try:
        connection = get_connection()
        cur = connection.cursor(cursor_factory=DictCursor)

        cur.execute(SELECT_QUERY, (username,))
        row_count = cur.rowcount
        user_details  = cur.fetchone()
        
        cur.close()
        
        if user_details is None:
            return None
        
        return dict(user_details)
    finally:
        release_connection(connection)
        

def get_user_by_id(id : int) -> Dict | None:
    try:
        connection = get_connection()
        cur = connection.cursor(cursor_factory=DictCursor)

        cur.execute("SELECT id,username,email,created_at FROM users WHERE id = %s",(id,))
        user_data = cur.fetchone()
        cur.close()
        if user_data is None:
            return None
        return dict(user_data)
    finally:
        release_connection(connection)

def create_post(user_id: int, title:str, content: str) -> Dict:
    try:
        connection = get_connection()
        cur = connection.cursor(cursor_factory=DictCursor)

        INSERT_QUERY = """INSERT INTO posts(user_id, title, content) VALUES
        (%s ,%s ,%s)
        RETURNING *;
        """

        cur.execute(INSERT_QUERY, (user_id,title,content))
        post_reponse = cur.fetchone()


        connection.commit()
        cur.close()
        
        return dict(post_reponse)

    except Exception as e:
        connection.rollback()
        raise
    finally:
        release_connection(connection)

def get_all_posts() -> List[Dict]:
    try:
        connection = get_connection()
        cur = connection.cursor(cursor_factory=DictCursor)
        
        SELECT_QUERY = """SELECT p.id, u.id AS user_id,u.username, p.title, p.content, p.created_at, p.updated_at
        FROM posts p
        JOIN users u
        ON p.user_id = u.id
        ORDER BY p.created_at DESC;
        """

        cur.execute(SELECT_QUERY)
        rows = cur.fetchall()

        posts = [dict(row) for row in rows]

        cur.close()
        return posts
    finally:
        release_connection(connection)

def get_post_by_id(post_id : int) -> Dict:
    try:
        connection = get_connection()
        cur = connection.cursor(cursor_factory=DictCursor)

        SELECT_QUERY = """SELECT p.id, u.id AS user_id,u.username, p.title, p.content, p.created_at, p.updated_at
        FROM posts p
        JOIN users u
        ON p.user_id = u.id
        WHERE p.id = %s;
        """
        
        cur.execute(SELECT_QUERY, (post_id,))
        post_data = cur.fetchone()

        cur.close()

        if post_data is None:
            return None

        return dict(post_data)
    finally:
        release_connection(connection)

def update_post_by_id(post_id : int, update_data : Dict) -> Dict:
    try:
        connection = get_connection()
        cur = connection.cursor(cursor_factory= DictCursor)

        data = []
        update_query = """UPDATE posts SET """

        for field,value in update_data.items():
            data.append(value)
            update_query += f"{field} = %s,"

        update_query += "updated_at = NOW() "
        update_query += " WHERE id = %s;"
        data.append(post_id)

        cur.execute(update_query, tuple(data))
        
        connection.commit()

        updated_post = get_post_by_id(post_id)
        
        cur.close()

        return updated_post
    except Exception as e:
        connection.rollback()
        raise
    finally:
        release_connection(connection)

def delete_post_by_id(post_id : int) -> None:
    try :
        connection = get_connection()
        cur = connection.cursor()

        cur.execute("DELETE FROM posts WHERE id = %s", (post_id,))

        connection.commit()
        cur.close()

    except Exception as e:
        connection.rollback()
        raise

    finally:
        release_connection(connection)

def get_posts_paginated(limit : int, cursor_data : Dict | None = None) -> List[Dict]:
    try:
        connection = get_connection()
        cur = connection.cursor(cursor_factory=DictCursor)

        if cursor_data is None:
            SELECT_QUERY = """SELECT p.id, p.user_id, u.username, p.title, p.content, p.created_at, p.updated_at
                        FROM posts p
                        JOIN users u
                        ON p.user_id = u.id
                        ORDER BY p.created_at DESC, p.id DESC
                        LIMIT %s"""
            cur.execute(SELECT_QUERY, (limit,))
        else:
            SELECT_QUERY = """SELECT p.id, p.user_id, u.username, p.title, p.content, p.created_at, p.updated_at
                        FROM posts p
                        JOIN users u
                        ON p.user_id = u.id
                        WHERE (p.created_at, p.id) < (%s, %s)
                        ORDER BY p.created_at DESC, p.id DESC
                        LIMIT %s"""
            cur.execute(SELECT_QUERY, (cursor_data["created_at"],cursor_data["id"], limit))
        
        rows = cur.fetchall()
        cur.close()

        return [dict(row) for row in rows]
    finally:
        release_connection(connection)