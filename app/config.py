import os
from urllib.parse import quote_plus


class Config(object):
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key'
    SQLALCHEMY_DATABASE_URI = 'postgresql://{}:{}@{}:{}/{}'\
        .format(os.environ.get('DB_USER') or 'postgres',
                quote_plus(os.environ.get('DB_PASSWORD') or ''),
                os.environ.get('DB_HOST') or 'localhost',
                os.environ.get('DB_PORT') or '5432',
                os.environ.get('DB_NAME') or 'mini_amazon')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
