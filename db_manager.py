import mysql.connector

# Replace these with your actual sandbox details
DB_CONFIG = {
    'host': 'localhost',
    'port': 51887,
    'user': 'msandbox',
    'password': 'u7826v2n',
    'database': 'gms_schema'
}

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)
