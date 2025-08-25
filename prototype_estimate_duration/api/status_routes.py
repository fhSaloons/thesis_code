from fastapi import APIRouter, BackgroundTasks

from models.status_model import StatusResponse
from services.status_service import get_status, ready_for_model_calculation
from services.model_service import calculate_best_regression_model
from services.file_handler import update_current_status_with_latest_files, keep_latest_files_only, get_latest_filename, read_json_file

router = APIRouter()


@router.get("/status", response_model=StatusResponse)
async def status(background_tasks: BackgroundTasks):
    update_current_status_with_latest_files()
    keep_latest_files_only()
    #if ready_for_model_calculation():
    #    background_tasks.add_task(calculate_best_regression_model)
    return get_status()

@router.get("/ticket")
async def get_ticket():
    name = get_latest_filename("ticket")
    content = read_json_file(name)
    print("Ticket values: ", content)
    return content
