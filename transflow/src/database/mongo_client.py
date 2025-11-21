import os
from pymongo import MongoClient
from pymongo.collection import Collection

MONGO_URL = os.getenv("MONGO_URL", "mongodb://mongo:27017/")
MONGO_DATABASE = os.getenv("MONGO_DATABASE", "transflow")

class MongoDBClient:
    def __init__(self, mongo_url: str, database_name: str):
        self.client = MongoClient(mongo_url)
        self.db = self.client[database_name]

    def get_collection(self, collection_name: str) -> Collection:
        return self.db[collection_name]

mongo_client = MongoDBClient(MONGO_URL, MONGO_DATABASE)

def get_database() -> Collection:
    return mongo_client.get_collection("corridas")
