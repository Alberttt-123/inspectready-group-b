"""Each process owns a separate SQLite file or a separate MySQL database.
JSON document persistence keeps the classroom migration small and explicit.
"""
import json
import os
import sqlite3
from pathlib import Path

class Store:
    def __init__(self, service):
        self.service = service
        self.mysql = os.getenv('DB_ENGINE', 'sqlite') == 'mysql'
        self.path = Path(os.getenv('DATA_DIR', 'runtime')) / (service + '.db')
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = self.connection()
        try:
            cur = db.cursor()
            cur.execute('CREATE TABLE IF NOT EXISTS records (id VARCHAR(64) PRIMARY KEY, body LONGTEXT NOT NULL)' if self.mysql else 'CREATE TABLE IF NOT EXISTS records (id TEXT PRIMARY KEY, body TEXT NOT NULL)')
            db.commit()
        finally:
            db.close()

    def connection(self):
        if self.mysql:
            import MySQLdb
            return MySQLdb.connect(host=os.environ['DB_HOST'], port=int(os.getenv('DB_PORT','3306')), user=os.environ['DB_USER'], passwd=os.environ['DB_PASSWORD'], db=os.environ['DB_NAME'], charset='utf8mb4')
        return sqlite3.connect(self.path)

    def put(self, key, value):
        db = self.connection()
        try:
            cur = db.cursor()
            sql = 'REPLACE INTO records (id,body) VALUES (%s,%s)' if self.mysql else 'INSERT OR REPLACE INTO records (id,body) VALUES (?,?)'
            cur.execute(sql, (key, json.dumps(value, allow_nan=False)))
            db.commit()
        finally:
            db.close()

    def get(self, key):
        db = self.connection()
        try:
            cur = db.cursor(); cur.execute('SELECT body FROM records WHERE id=' + ('%s' if self.mysql else '?'), (key,))
            row = cur.fetchone()
            return json.loads(row[0]) if row else None
        finally:
            db.close()

    def all(self):
        db = self.connection()
        try:
            cur = db.cursor(); cur.execute('SELECT body FROM records ORDER BY id')
            return [json.loads(r[0]) for r in cur.fetchall()]
        finally:
            db.close()
