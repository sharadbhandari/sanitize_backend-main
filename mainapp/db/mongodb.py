from datetime import datetime
from pymongo import MongoClient

class DBHandler():
    def __init__(self):
        mongodb_uri = "mongodb://localhost:27017"
        self.mongodb_uri = mongodb_uri
    
    def get_account(self, email):
        self.email = email
        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection_name = "users"
            self.collection = self.db[self.collection_name]
            self.filters = {"email": email, "$or": [{"status": "active"}, {"status": "admin"}]}
            self.result = self.collection.find_one(self.filters)
            return self.result
    

    def check_credits(self, user_uuid):
        self.user_uuid = user_uuid
        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["users"]
            self.filters = {"account_uuid": self.user_uuid}
            self.result = self.collection.find_one(self.filters)
            return self.result["credits"]


    def insert_single(self, user_uuid, result):
        self.user_uuid = user_uuid
        self.result = result
        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["singles"]
            self.insert = self.collection.insert_one({"user_uuid": self.user_uuid, "added_date": datetime.now() ,  "data_single": self.result})
            return self.insert.inserted_id


    def get_all_singles(self, user_uuid):
        self.user_uuid = user_uuid
        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["singles"]
            self.singles = self.collection.find()

            self.singles_list = []
            for single in self.singles:
                user_uuid_from_doc = single["user_uuid"]
                if  user_uuid_from_doc== self.user_uuid:
                    self.singles_list.append(single)
            return self.singles_list                

    
    def insert_batch(self, filename, request_id):
        self.filename = filename
        self.request_id = request_id
        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["batch"]
            self.result = self.collection.insert_one({"filename": self.filename, "request_id": self.request_id})
            return self.result.inserted_id
    

    def delete_batch(self, request_id):
        self.request_id = request_id
        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["batch"]
            self.filters = {"request_id": self.request_id}
            self.result = self.collection.delete_one(self.filters)
            return self.result.deleted_count
    

    def get_verification(self, request_id):
        self.request_id = request_id
        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["batch"]
            self.filters = {"request_id": self.request_id}
            self.result = self.collection.find_one(self.filters)
            return self.result
            

    def get_all_request_ids(self, user_uuid):
        self.user_uuid = user_uuid
        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["batch"]
            self.result = self.collection.find()

            self.request_id_list = []
            for doc in self.result:
                filename = doc["filename"].split("+",2)
                user_uuid_from_doc = filename[0]
                if  user_uuid_from_doc== self.user_uuid:
                    self.request_id_list.append(doc["request_id"])
        return self.request_id_list
    

    def adjust_credits(self, user_uuid, total):
        self.user_uuid = user_uuid
        self.total = total
        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["users"]
            self.filters = {"account_uuid": self.user_uuid}
            self.result = self.collection.find_one(self.filters)
            self.credits = self.result["credits"]
            self.credits = self.credits - self.total
            self.result = self.collection.update_one(self.filters, {"$set": {"credits": self.credits}})
            return self.result.acknowledged 


    def get_password(self, user_uuid):
        self.user_uuid = user_uuid
        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["users"]
            self.filters = {"account_uuid": self.user_uuid}
            self.result = self.collection.find_one(self.filters)
            return self.result["password"]


    def change_password(self, user_uuid, password):
        self.user_uuid = user_uuid
        self.password = password
        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["users"]
            self.filters = {"account_uuid": self.user_uuid}
            self.result = self.collection.update_one(self.filters, {"$set": {"password": self.password}})
            return self.result.acknowledged

    
    def create_account(self, account_details):
        self.account_uuid = account_details["account_uuid"]
        self.email = account_details["email"]
        self.password = account_details["password"]
        self.credits = account_details["credits"]
        self.status = account_details["status"]

        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["users"]
            self.result = self.collection.insert_one(
                {
                    "account_uuid": self.account_uuid,
                    "email": self.email,
                    "password": self.password,
                    "credits": self.credits,
                    "status": self.status
                }
            )
            return self.result.inserted_id


    def add_user_verification(self, post):
        self.email = post["email"]
        self.vid = post["vid"]

        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["verifications"]
            self.result = self.collection.insert_one(
                {
                    "email": self.email,
                    "verification_id": self.vid,
                }
            )
            return self.result.inserted_id


    def get_user_verification(self, email):
        self.email = email
        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["verifications"]
            self.filters = {"email": self.email}
            self.result = self.collection.find_one(self.filters)
            return self.result


    def reset_password(self, email, new_password):
        self.email = email
        self.new_password = new_password
        with MongoClient(self.mongodb_uri) as self.client:
            self.db = self.client["sanitization"]
            self.collection = self.db["users"]
            self.filters = {"email": self.email}
            self.update = self.collection.update_one(self.filters, {"$set": {"password": self.new_password}})
            if self.update.acknowledged:
                print(self.update.acknowledged)
                self.collection = self.db["verifications"]
                self.delete = self.collection.delete_one(self.filters)
                print(self.delete.acknowledged)
                return self.delete.acknowledged
