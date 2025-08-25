from fastapi import APIRouter, Request, BackgroundTasks, HTTPException
from fastapi import Form, UploadFile, File
from fastapi.responses import RedirectResponse, JSONResponse
from services.model_service import calculate_best_regression_model, calculate_ticket_estimation, calculate_ticket_next_release
from services.status_service import ready_for_model_calculation
from services.file_handler import check_and_save_file, keep_latest_files_only, update_current_status_with_latest_files, \
    save_json_file, remove_type_file_and_model
from state import current_status

router = APIRouter()


@router.post("/ml-data", response_class=JSONResponse)
async def upload_ml_data(file: UploadFile = File(...)):
    result = await check_and_save_file(file, "data")
    keep_latest_files_only()
    remove_type_file_and_model()
    update_current_status_with_latest_files()
    return result


@router.post("/input-releases", response_class=JSONResponse)
async def upload_releases(file: UploadFile = File(...)):
    result = await check_and_save_file(file, "releases", "releases")
    keep_latest_files_only()
    update_current_status_with_latest_files()
    return result


@router.post("/submit-ticket", response_class=RedirectResponse)
async def submit_duration(request: Request):
    keep_latest_files_only()
    update_current_status_with_latest_files()
    data = await request.json()
    print("Received ticket input:", data)
    result = await save_json_file("ticket", data)

    try:
        # Calculate ticket estimation
        ticket_estimation = await calculate_ticket_estimation(data)
        duration = ticket_estimation["estimated_duration"]

        # Calculate the next release
        release = await calculate_ticket_next_release(duration)

        # Update current status with latest files
        update_current_status_with_latest_files()

        # Redirect to results page
        return RedirectResponse("/result", status_code=301)

    except Exception as e:
        print(f"Error during ticket processing: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while processing the ticket.")


@router.post("/input-field-types")
async def receive_field_types(request: Request, background_tasks: BackgroundTasks):
    keep_latest_files_only()
    update_current_status_with_latest_files()
    try:
        field_types = await request.json()
        print("Received field types:", field_types)
        name = await save_json_file("field_types", field_types)
        update_current_status_with_latest_files()
        print("current status", current_status)
        if ready_for_model_calculation():
            print("Starting model calculation...")
            name = await calculate_best_regression_model()
            print("End model calculation...")
        return {"status": "success", "fields": field_types, "filename": name}
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse({"status": "error", "detail": str(e)}, status_code=500)
