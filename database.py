import psycopg2 as psy
import os
from dotenv import load_dotenv
from psycopg2.extensions import connection as Connection, cursor as Cursor
from psycopg2.pool import SimpleConnectionPool


# Decide which environment to use
load_dotenv()

connection_pool = SimpleConnectionPool(
    1,
    10,
    dbname = os.getenv("DB_NAME"),
    user = os.getenv("DB_USER"),
    password = os.getenv("DB_PASSWORD"),
    host = os.getenv("DB_HOST")
)