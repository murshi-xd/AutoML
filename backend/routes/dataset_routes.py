from flask import Blueprint, jsonify

from controllers.dataset_controller import DatasetController
from utils.auth import current_user_id

dataset_bp = Blueprint("dataset_bp", __name__)


@dataset_bp.route("/datasets", methods=["GET"])
def list_datasets():
    return jsonify({"datasets": DatasetController.list_datasets(current_user_id())}), 200


@dataset_bp.route("/datasets/<dataset_id>", methods=["GET"])
def get_dataset_details(dataset_id):
    dataset = DatasetController.get_dataset_details(dataset_id, current_user_id())
    if not dataset:
        return jsonify({"error": "Dataset not found"}), 404
    return jsonify({"dataset": dataset}), 200


@dataset_bp.route("/datasets/<dataset_id>", methods=["DELETE"])
def delete_dataset(dataset_id):
    if not DatasetController.delete_dataset(dataset_id, current_user_id()):
        return jsonify({"error": "Dataset not found"}), 404
    return jsonify({"message": "Dataset deleted successfully"}), 200
