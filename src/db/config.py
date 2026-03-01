import os

DB_URL = os.getenv("AFIP_DB_URL", "postgresql://afip:afip@localhost:5432/afip")