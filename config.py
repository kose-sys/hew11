import os

class Config:
    SECRET_KEY = 'secret-key'
    SQLALCHEMY_DATABASE_URI = 'mysql+mysqlconnector://root:root@localhost/hew11db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    
# steam APIキー
STEAM_API_KEY = "3E1FA38D78D23684ABCF6CCD7FCCA39A"