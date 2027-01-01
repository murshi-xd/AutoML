# routes/eda_routes.py

from flask import Blueprint
from controllers.eda_controller import EDAController

eda_bp = Blueprint("eda_bp", __name__)
eda_controller = EDAController()

# Register EDA-related endpoints
eda_bp.add_url_rule("/eda_visual", view_func=eda_controller.generate_plot, methods=["POST"])


eda_bp.add_url_rule(
    "/save_plot", 
    view_func=eda_controller.save_plot, 
    methods=["POST"]
)

eda_bp.add_url_rule(
    "/get_plots", 
    view_func=eda_controller.get_plots, 
    methods=["GET"]
)

eda_bp.add_url_rule(
    "/delete_plot/<plot_id>", 
    view_func=eda_controller.delete_plot, 
    methods=["DELETE"]
)
