# ─────────────────────────────────────────────────────────
#  config.py  –  Edit these values before running the app
# ─────────────────────────────────────────────────────────

import os

# MySQL connection
DB_HOST     = os.environ.get("DB_HOST", "localhost")
DB_PORT     = 3306
DB_NAME     = "ecommerce"
DB_USER     = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "your_mysql_password")

# Flask
SECRET_KEY = os.environ.get("SECRET_KEY", "change-me")
DEBUG      = True
HOST       = "0.0.0.0"
PORT       = 5000

# Connection pool (mysql.connector.pooling uses pool_size)
POOL_MIN = 2
POOL_MAX = 10
