from steps.data_ingestion_step import data_ingestion_step
from steps.data_splitter_step import data_splitter_step
from steps.feature_engineering_step import feature_engineering_step
from steps.handle_missing_values_step import handle_missing_values_step
from steps.model_building_step import model_building_step
from steps.model_evaluator_step import model_evaluator_step
from steps.outlier_detection_step import outlier_detection_step
from zenml import Model, pipeline


@pipeline(model=Model(name="AutoML Model"))
def ml_pipeline(
    file_path: str,
    feature_strategy: str,
    missing_value_feature_strategy: str,
    feature_columns: list,
    outlier_column: str,
    outlier_strategy: str,
    outlier_method: str,
    outlier_threshold: float,
    target_column: str,
    mlflow_tracking_uri: str,
    experiment_name: str,
    run_id: str,
):
    """Clean a dataset, train a model on it and evaluate the model on held-out rows."""
    raw_data = data_ingestion_step(file_path=file_path)
    filled_data = handle_missing_values_step(raw_data, strategy=missing_value_feature_strategy)
    engineered_data = feature_engineering_step(
        filled_data, strategy=feature_strategy, features=feature_columns
    )
    clean_data = outlier_detection_step(
        engineered_data,
        column_name=outlier_column,
        strategy=outlier_strategy,
        method=outlier_method,
        threshold=outlier_threshold,
    )
    X_train, X_test, y_train, y_test = data_splitter_step(clean_data, target_column=target_column)
    model = model_building_step(
        X_train=X_train,
        y_train=y_train,
        mlflow_tracking_uri=mlflow_tracking_uri,
        experiment_name=experiment_name,
        run_id=run_id,
    )
    model_evaluator_step(trained_model=model, X_test=X_test, y_test=y_test, run_id=run_id)
    return model
