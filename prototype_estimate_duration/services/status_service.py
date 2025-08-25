from models.status_model import StatusResponse
from state import current_status
from services.file_handler import update_current_status_with_latest_files


def get_status():
    update_current_status_with_latest_files()
    return StatusResponse(**current_status)

def ready_for_model_calculation():
    data = current_status.get("data")
    types = current_status.get("types")
    return (
            isinstance(data, str) and bool(data.strip())  # non-empty string
            and current_status.get("model") is None
            and isinstance(types, str) and bool(types.strip())
    )
