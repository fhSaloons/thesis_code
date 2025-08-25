from fastapi import APIRouter
from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from services.file_handler import update_current_status_with_latest_files, keep_latest_files_only
from services.result_service import get_result

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
def input_data_screen(request: Request):
    keep_latest_files_only()
    update_current_status_with_latest_files()
    return templates.TemplateResponse("input_model.html", {"request": request, "active_step": "input_model"})


@router.get("/input-releases", response_class=HTMLResponse)
def input_duration_screen(request: Request):
    keep_latest_files_only()
    update_current_status_with_latest_files()
    return templates.TemplateResponse("input_releases.html", {"request": request, "active_step": "input_releases"})


@router.get("/input-ticket", response_class=HTMLResponse)
def input_duration_screen(request: Request):
    keep_latest_files_only()
    update_current_status_with_latest_files()
    return templates.TemplateResponse("input_ticket.html", {"request": request, "active_step": "input_ticket"})


@router.get("/result", response_class=HTMLResponse)
async def result_screen(request: Request):
    keep_latest_files_only()
    update_current_status_with_latest_files()
    result = await get_result()
    return templates.TemplateResponse("result.html", {"request": request, "active_step": "result", **result})
