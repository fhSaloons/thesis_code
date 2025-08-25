from fastapi import APIRouter
from fastapi import Query

from services.file_handler import get_data_ticket_fields, get_csv_summary_and_preview, get_categorical_values, \
    update_current_status_with_latest_files, keep_latest_files_only

router = APIRouter()


@router.get("/input-ticket-fields")
async def get_data_input_fields(value: bool = Query(False)):
    result = await get_data_ticket_fields()
    keep_latest_files_only()
    update_current_status_with_latest_files()
    if value:
        categorial_values = await get_categorical_values(result)
        return categorial_values
    else:
        # return fields without categories
        return result


@router.get("/preview-csv")
async def get_data_preview_csv(filename: str):
    keep_latest_files_only()
    update_current_status_with_latest_files()
    result = await get_csv_summary_and_preview(filename)
    return result
