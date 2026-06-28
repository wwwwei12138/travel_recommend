import pymysql
import redis
from app.config import config

class Database:
    def __init__(self):
        self._mysql_conn = None
        self._redis_conn = None
    
    @property
    def mysql(self):
        if self._mysql_conn is None or not self._mysql_conn.open:
            self._mysql_conn = pymysql.connect(
                host=config.MYSQL_HOST,
                port=config.MYSQL_PORT,
                user=config.MYSQL_USER,
                password=config.MYSQL_PASSWORD,
                database=config.MYSQL_DATABASE,
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor
            )
        return self._mysql_conn
    
    @property
    def redis(self):
        if self._redis_conn is None:
            self._redis_conn = redis.Redis(
                host=config.REDIS_HOST,
                port=config.REDIS_PORT,
                db=config.REDIS_DB,
                decode_responses=True
            )
        return self._redis_conn
    
    def close_mysql(self):
        if self._mysql_conn and self._mysql_conn.open:
            self._mysql_conn.close()
    
    def close_redis(self):
        if self._redis_conn:
            self._redis_conn.close()

db = Database()