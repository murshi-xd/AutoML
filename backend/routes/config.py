# backend/routes/config.py
from flask import Blueprint, jsonify

config_bp = Blueprint("config_bp", __name__)


@config_bp.route("/preprocessing_options", methods=["GET"])
def preprocessing_options():
    """The values accepted by /run_pipeline."""
    return jsonify({
        "missing_value_strategies": ["mean", "median", "mode", "drop"],
        "feature_engineering_strategies": ["log", "standard_scaling", "minmax_scaling", "onehot_encoding"],
        "outlier_detection_strategies": ["zscore", "iqr"],
        "outlier_methods": ["remove", "cap"],
    }), 200
