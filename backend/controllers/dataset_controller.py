import os

from bson.objectid import ObjectId

from utils.db import Database


class DatasetController:
    """Lists, reads and deletes datasets. Every query is limited to the dataset's owner."""

    @staticmethod
    def _query(dataset_id, user_id):
        if not ObjectId.is_valid(dataset_id):
            return None
        return {"_id": ObjectId(dataset_id), "user_id": user_id}

    @staticmethod
    def list_datasets(user_id):
        datasets = list(Database.get_collection("datasets").find(
            {"user_id": user_id},
            {"_id": 1, "file_id": 1, "custom_name": 1, "uploaded_at": 1, "user_id": 1},
        ))
        for dataset in datasets:
            dataset["_id"] = str(dataset["_id"])
        return datasets

    @staticmethod
    def get_dataset_details(dataset_id, user_id):
        query = DatasetController._query(dataset_id, user_id)
        dataset = Database.get_collection("datasets").find_one(query) if query else None
        if dataset:
            dataset["_id"] = str(dataset["_id"])
        return dataset

    @staticmethod
    def delete_dataset(dataset_id, user_id):
        query = DatasetController._query(dataset_id, user_id)
        dataset = Database.get_collection("datasets").find_one_and_delete(query) if query else None
        if not dataset:
            return False

        # Remove the uploaded file and the processed copy too
        file = Database.get_collection("files").find_one_and_delete(
            {"file_id": dataset.get("file_id"), "user_id": user_id}
        ) or {}
        for path in (dataset.get("processed_file_path"), file.get("file_path")):
            if path and os.path.exists(path):
                os.remove(path)
        return True
