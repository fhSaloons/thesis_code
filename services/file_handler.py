import csv
import json
import os
import uuid
from datetime import datetime
from pathlib import Path
import shutil

import pandas as pd
from fastapi import HTTPException

from config import UPLOAD_DIR
from state import current_status as global_status

def delete_old_folders(folder_prefix: str):
    base_folder = Path.cwd()

    # Find all folders that match the prefix
    folders = sorted([f for f in base_folder.glob(f"{folder_prefix}*") if f.is_dir()], key=lambda f: f.name)

    # Check if there are multiple folders
    if len(folders) > 1:
        # Keep the latest folder (the last one in the sorted list)
        latest_folder = folders[-1]

        # Delete all other folders
        for old_folder in folders[:-1]:
            try:
                shutil.rmtree(old_folder)  # Recursively delete the folder
                print(f"Deleted folder: {old_folder.name}")
            except Exception as e:
                print(f"Error deleting folder {old_folder}: {e}")
    else:
        print("No old folders to delete.")

# remove type file and model files for old data
def remove_type_file_and_model(folder_path: str = UPLOAD_DIR):
    folder = Path(folder_path)
    delete_old_folders("catboost_1")
    # Group files by prefix
    prefixes = ["field_types_", "model_", "AutoML", "best_model"]

    for prefix in prefixes:
        # List files starting with the prefix
        files = sorted([f for f in folder.glob(f"{prefix}*") if f.is_file()], key=lambda f: f.stat().st_mtime,
                       reverse=True)

        # delete the rest
        for old_file in files:
            try:
                old_file.unlink()
                print(f"Deleted old file: {old_file.name}")
            except Exception as e:
                print(f"Error deleting file {old_file}: {e}")


# cleanup of files
def keep_latest_files_only(folder_path: str = UPLOAD_DIR):
    folder = Path(folder_path)
    delete_old_folders("catboost_1")
    # Group files by prefix
    prefixes = ["data_", "releases_", "field_types_", "model_pycaret_", "model_flaml_", "AutoML", "ticket_", "result_", "release_predictions"]

    for prefix in prefixes:
        # List files starting with the prefix
        files = sorted([f for f in folder.glob(f"*{prefix}*") if f.is_file()], key=lambda f: f.stat().st_mtime,
                       reverse=True)

        # Keep the newest, delete the rest
        for old_file in files[1:]:
            try:
                old_file.unlink()
                print(f"Deleted old file: {old_file.name}")
            except Exception as e:
                print(f"Error deleting file {old_file}: {e}")


def get_latest_filename(prefix, folder_path: str = UPLOAD_DIR):
    folder = Path(folder_path)
    files = [f for f in folder.glob(f"*{prefix}*") if f.is_file()]
    if not files:
        return None
    # Sort by modification time descending, newest first
    latest_file = max(files, key=lambda f: f.stat().st_mtime)
    return latest_file.name


def read_json_file(filename: str):
    try:
        file_path = os.path.join(UPLOAD_DIR, filename)
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"Error decoding JSON: {e}")


def update_current_status_with_latest_files(upload_dir: str = UPLOAD_DIR, current_status: dict = None):
    if current_status is None:
        current_status = global_status
    latest_data_file = get_latest_filename( "data_")
    latest_releases_file = get_latest_filename("releases_")
    latest_type_file = get_latest_filename("field_types_")
    latest_model_file = get_latest_filename( "best_model")
    latest_ticket_file = get_latest_filename( "ticket_")

    current_status["data"] = latest_data_file
    current_status["releases"] = latest_releases_file
    current_status["types"] = latest_type_file
    current_status["ticket"] = latest_ticket_file

    if latest_model_file is None:
        current_status["model"] = None
    else:
        current_status["model"] = read_json_file(latest_model_file)["best_name"]


async def read_csv_sample(file_path, sample_size=10):
    with open(file_path, newline='', encoding='utf-8') as csvfile:
        sample = csvfile.read(1024)
        csvfile.seek(0)
        dialect = csv.Sniffer().sniff(sample, delimiters=",;")
        reader = csv.reader(csvfile, dialect)
        header = next(reader)
        rows = [row for _, row in zip(range(sample_size), reader)]
    return header, rows



async def get_data_ticket_fields():
    latest_types_file = get_latest_filename( "field_types_")
    if not latest_types_file:
        raise HTTPException(status_code=404, detail="No field types saved yet.")

    field_types = read_json_file(latest_types_file)

    return {"filename": latest_types_file, "fields": field_types
    }


async def check_and_save_file(file, filename_d_or_r, which_data = "data"):
    print("enter check_and_save_file")
    if file.content_type != 'text/csv':
        global_status[filename_d_or_r] = None
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a CSV file.")
    content = await file.read()
    if not content:
        global_status[filename_d_or_r] = None
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    decoded_content = content.decode('utf-8').splitlines()
    # detect delimiter
    sniffer = csv.Sniffer()
    sample = "\n".join(decoded_content[:5])  # Use a few lines to sample
    dialect = sniffer.sniff(sample, delimiters=",;")

    reader = csv.reader(decoded_content, dialect)

    try:
        # Read the header
        header = next(reader)
    except StopIteration:
        raise HTTPException(status_code=400, detail="CSV file should have a title row.")

    # Read the data rows
    data_rows = list(reader)
    if len(data_rows) < 2:
        raise HTTPException(status_code=400, detail="CSV file should have at least 2 input rows.")

    if which_data == "releases":
        print("enter which_data - releases")

        if 'date' not in header:
            print("data is not in header")
            raise HTTPException(status_code=400, detail="CSV file must have 'date' column.")
        print("data was in headers")
        date_idx = header.index('date')

        # Parse dates and check if any is in the future
        now = datetime.now()
        future_dates_found = False

        for row in data_rows:
            try:
                release_date_str = row[date_idx]
                release_date = datetime.strptime(release_date_str, "%d.%m.%y")
                if release_date > now:
                    future_dates_found = True
                    break
            except (IndexError, ValueError):
                print("there was an error with either missing date or invalid format")

                continue

        if not future_dates_found:
            print("no future dates found")
            raise HTTPException(status_code=400, detail="CSV file must contain at least one future release date.")
    print("past release check")
    filename, file_path = create_filename_and_filepath(filename_d_or_r, "csv")

    # save csv
    file.file.seek(0)
    with open(file_path, "wb") as f:
        while chunk := await file.read(1024):
            f.write(chunk)

    global_status[filename_d_or_r] = filename
    print("Updated current_status:", global_status)

    return await get_csv_summary_and_preview(filename, header, data_rows)


async def get_csv_summary_and_preview(filename: str, header: list[str] = None,
                                      data_rows: list[list[str]] = None) -> dict:
    if header is None or data_rows is None:
        header, data_rows = await read_csv_sample(os.path.join(UPLOAD_DIR, filename), 5)
    return {"filename": filename, "rows_count": 1 + len(data_rows),  # 1 for header
        "header": header, "first_row": data_rows[:5] if data_rows else None}


def create_filename_and_filepath(filename_d_or_r, file_extension=None):

    today_str = datetime.now().strftime("%d.%m.%Y_%H-%M")
    short_uuid = str(uuid.uuid4())[:6]

    if file_extension:
        name = f"{filename_d_or_r}_{today_str}_{short_uuid}.{file_extension}"
    else:
        name = f"{filename_d_or_r}_{today_str}_{short_uuid}"

    file_path = os.path.join(UPLOAD_DIR, name)
    return name, file_path


async def save_json_file(filename_d_or_r, metadata):
    name, file_path = create_filename_and_filepath(filename_d_or_r, "json")
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=4)
    return name


async def get_unique_categorical_values(file_path, categorical_fields):
    unique_values = {field: set() for field in categorical_fields}

    with open(file_path, newline='', encoding='utf-8') as csvfile:
        dialect = csv.Sniffer().sniff(csvfile.read(1024), delimiters=",;")
        csvfile.seek(0)
        reader = csv.DictReader(csvfile, dialect=dialect)

        for row in reader:
            for field in categorical_fields:
                value = row.get(field)
                if value:
                    unique_values[field].add(value)

    # Convert sets to sorted lists
    return {field: sorted(list(vals)) for field, vals in unique_values.items()}


async def get_categorical_values(result):
    fields = result["fields"]

    # convert dict to list of dicts
    if isinstance(fields, dict):
        fields = [{"name": k, "type": v} for k, v in fields.items()]

    categorical_fields = [f["name"] for f in fields if f["type"] == "categorical"]
    file_path = os.path.join(UPLOAD_DIR, global_status["data"])
    unique_cats = await get_unique_categorical_values(file_path, categorical_fields)

    # Return only the categories in a separate key
    return {"filename": result["filename"], "fields": result["fields"], "categories": unique_cats}

def read_csv_with_auto_delimiter_return_dataframe(file_path):
    with open(file_path, newline='', encoding='utf-8') as f:
        sample = f.read(1024)  # check delimiter
        f.seek(0)  # back to start of file
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            delimiter = dialect.delimiter
        except csv.Error:
            # fallback delimiter
            delimiter = ','
        return pd.read_csv(f, delimiter=delimiter)

# async def infer_field_types(file_path, sample_size=10):
#     header, rows = await read_csv_sample(file_path, sample_size)
#
#     # Skip first column
#     fields = header[1:]
#     field_samples = list(zip(*[row[1:] for row in rows if len(row) >= len(header)]))
#
#     types = []
#     for samples in field_samples:
#         if all(is_numeric(s) for s in samples):
#             types.append("numerical")
#         elif all(is_category(s) for s in samples):
#             types.append("categorical")
#         else:
#             types.append("string")
#     return fields, types


# def is_numeric(value):
#     try:
#         float(value)
#         return True
#     except:
#         return False


# def is_category(value):
#     # You can improve this logic (e.g. if value is in a fixed set of categories)
#     return isinstance(value, str) and not is_numeric(value)