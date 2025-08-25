
from services.file_handler import get_latest_filename, read_json_file, update_current_status_with_latest_files
from services.model_service import calculate_ticket_estimation, calculate_ticket_next_release
import json

async def get_result() -> object:
    result_filename = get_latest_filename("result")

    # Check if the result filename exists
    if result_filename is None:
        print("Filename of result does not exist. Calculating result...")

        # Attempt to calculate the result
        result = await calculate_result()

        # Check if the result calculation was successful and if the file was created
        result_filename = get_latest_filename("result")

        if result_filename is None:
            raise FileNotFoundError("No model file found after calculation.")


        print(f"Result file created: {result_filename}")
    release_predictions_filename = get_latest_filename("release_predictions")
    if release_predictions_filename is None:
        print("Filename of release_predictions does not exist. Calculating result...")

        result = await calculate_next_release()

        release_predictions_filename = get_latest_filename("release_pre")

        if release_predictions_filename is None:
            raise FileNotFoundError("No model file found after calculation.")


        print(f"Result file created: {release_predictions_filename}")

    result_contents = read_json_file(result_filename)
    value = result_contents["estimated_duration"] #38.1001010
    rounded_value = round(float(value))
    result_contents["estimated_duration"] = rounded_value
    release_predictions_contents = read_json_file(release_predictions_filename)

    combined = {**result_contents, **release_predictions_contents}

    print(json.dumps(combined, indent=4))
    return combined

async def calculate_result():
    filename = get_latest_filename("ticket_")
    if filename is None:
        raise FileNotFoundError("No ticket file found.")
    json_metadata = read_json_file(filename)
    ticket_estimation = await calculate_ticket_estimation(json_metadata)
    duration = ticket_estimation["estimated_duration"]
    #release = await calculate_ticket_next_release(duration)
    release = await calculate_next_release()
    update_current_status_with_latest_files()

async def calculate_next_release():
    release = await calculate_ticket_next_release()
    update_current_status_with_latest_files()
