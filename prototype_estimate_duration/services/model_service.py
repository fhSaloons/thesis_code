# services.model_service.py
import ast
import json
import logging
import os
import re
import threading
from datetime import datetime, timedelta
import numpy as np
import time

import h2o
import joblib
import pandas as pd
from flaml import AutoML
from h2o.automl import H2OAutoML
from pycaret.regression import RegressionExperiment, load_model, predict_model
from sklearn.metrics import mean_squared_error, mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MultiLabelBinarizer

from config import UPLOAD_DIR
from services.file_handler import create_filename_and_filepath, read_csv_with_auto_delimiter_return_dataframe, \
    keep_latest_files_only, save_json_file, read_json_file, get_latest_filename
from state import current_status


def calculate_mae_and_sa(actual_values, predicted_values):
    # Compute MAE
    mae = mean_absolute_error(actual_values, predicted_values)

    # Generate random guesses (mean of actual values as random guesses)
    random_guesses = np.full_like(actual_values, np.mean(actual_values), dtype=float)

    # Compute MAE for random guesses
    random_mae = mean_absolute_error(actual_values, random_guesses)

    # Compute SA (Standardized Accuracy)
    sa = (mae / random_mae) * 100

    return mae, sa


def save_results_to_textfile(name, mae, sa, rmse,  model_name, filepath="evaluation_results_{model_name}_{timestamp}.txt"):
    # Create a unique filename based on model name and timestamp
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    unique_filepath = filepath.format(model_name=model_name, timestamp=timestamp)

    with open(unique_filepath, "w") as f:
        f.write(f"bestModel: {name}\n")
        f.write(f"MAE: {mae}\n")
        f.write(f"SA: {sa}%\n")
        f.write(f"RMSE: {rmse}\n")
        print(f"Results saved to {unique_filepath}")

def process_multilable_columns(df, first_time):
    print("in processing mulicolum function")
    print(f"current status: {current_status}")
    # deal with multivariable columns

    filename_types = current_status["types"]
    if filename_types is None:
        raise ValueError("No valid filename provided for loading file types.")
    file_path = f"{UPLOAD_DIR}/{filename_types}"
    print(f"Full file type path: {file_path}")

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File type not found at path: {file_path}")

    with open(f"{UPLOAD_DIR}/{filename_types}") as f:
        field_types = json.load(f)
    print(f"Field types:", field_types)

    # Check for missing values and handle them
    if df.isnull().any().any():
        print("Warning: Missing values found. Filling with zeros.")

    # Check for non-numeric columns
    non_numeric_columns = df.select_dtypes(exclude=['number']).columns.tolist()
    print(f"Non-numeric columns before processing: {non_numeric_columns}")

    # Initialize a dictionary to store mappings
    mappings = {}
    mapping_file = 'mappings.csv'

    if first_time:
        # First pass: Convert categorical columns to numeric and create mappings
        for col in df.columns:
            if col in field_types:
                if field_types[col] == 'categorical':
                    # Check if all values in 'Reporter' are numeric strings
                    if df[col].astype(str).str.isnumeric().all():
                        df[col] = pd.to_numeric(df[col], errors='coerce')
                    else:
                        print(f"Some values in {col} are not numeric strings.")
                    df[col], unique = pd.factorize(df[col])
                    mappings[col] = unique.tolist()  # Store the mapping as a list
                    print(f"Converted categorical column '{col}' to numeric with mapping: {dict(enumerate(unique))}")
                elif field_types[col] == 'numeric':
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                    print(f"Converted column '{col}' to numeric.")
        # Save the mappings to a CSV file
        mappings_df = pd.DataFrame(dict([(k, pd.Series(v)) for k, v in mappings.items()]))
        mappings_df.to_csv(mapping_file, index=False)
        print(f"Mappings saved to {mapping_file}")
    else:
        # Load the mapping from the file
        mappings_df = pd.read_csv(mapping_file)
        for col in mappings_df.columns:
            mappings[col] = mappings_df[col].dropna().tolist()  # Load the mapping into the dictionary
            print(f"Loaded mapping for column '{col}': {mappings[col]}")

        # Convert categorical columns back to original values using the loaded mapping
        for col in mappings.keys():
            if col in df.columns:
                if field_types[col] == 'categorical':
                    # Create a mapping dictionary from the loaded values
                    mapping_dict = {val: i for i, val in enumerate(mappings[col])}
                    print(f"Mapping dictionary for '{col}': {mapping_dict}")

                    # Inspect the DataFrame before mapping
                    print("DataFrame before mapping:")
                    print(df[['Issue Type']])

                    # Check data type
                    print(f"Data type of 'Issue Type': {df['Issue Type'].dtype}")

                    # Standardize values in the DataFrame
                    df[col] = df[col].astype(str)  # Ensure the column is of string type
                    df[col] = df[col].str.replace(r'\s+', ' ', regex=True).str.strip()  # Clean whitespace
                    print(f"Unique values in '{col}' before mapping: {df[col].unique()}")

                    # Define a custom mapping function with debug prints
                    def custom_map(value):
                        if value in mapping_dict:
                            return mapping_dict[value]
                        else:
                            print(f"Value '{value}' not found in mapping.")
                            return 'Unknown'

                    # Apply the custom mapping function
                    df[col] = df[col].apply(custom_map)
                    print(f"Reconverted column '{col}' using loaded mapping: {df[col].unique()}")
                elif field_types[col] == 'numerical':
                    # Ensure numeric columns are converted to numeric types
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                    print(f"Converted column '{col}' back to numeric.")

    non_numeric_columns = df.select_dtypes(exclude=['number']).columns.tolist()
    print(f"Non-numeric columns before processing: {non_numeric_columns}")

    multilabel_cols = [col for col, col_type in field_types.items() if col_type == 'multilabel categorical']

    if first_time:
        class_map = {}  # Save class mappings for each column

        for col in multilabel_cols:
            df[col] = df[col].apply(lambda x: ast.literal_eval(x) if isinstance(x, str) else x)
            mlb = MultiLabelBinarizer()
            encoded = mlb.fit_transform(df[col])
            class_map[col] = list(mlb.classes_)

            encoded_df = pd.DataFrame(encoded, columns=[f"{col}_{cls}" for cls in mlb.classes_])
            df = pd.concat([df.drop(columns=[col]), encoded_df], axis=1)

        # Save the class map to file for reuse
        print(f"df_colums for later:", class_map)
        with open(os.path.join(UPLOAD_DIR, "multilabel_class_map.json"), "w") as f:
            json.dump(class_map, f)

    else:
        # Load class map from first run
        class_map_path = os.path.join(UPLOAD_DIR, "multilabel_class_map.json")
        if not os.path.exists(class_map_path):
            raise FileNotFoundError("Multilabel class map not found.")

        with open(class_map_path) as f:
            class_map = json.load(f)
        print("df column values:", class_map)
        for col in multilabel_cols:
            df[col] = df[col].apply(lambda x: ast.literal_eval(x) if isinstance(x, str) else x)

            known_labels = set(class_map[col])
            df[col] = df[col].apply(lambda labels: [label for label in labels if label in known_labels])
            all_labels = set(label for labels in df[col] for label in labels)
            unseen_labels = all_labels - known_labels
            if unseen_labels:
                print(f"Unseen labels in {col}: {unseen_labels}")

            mlb = MultiLabelBinarizer(classes=class_map[col])
            mlb.fit([])
            encoded = mlb.transform(df[col])
            all_classes = [f"{col}_{cls}" for cls in class_map[col]]
            encoded_df = pd.DataFrame(encoded, columns=[f"{col}_{cls}" for cls in mlb.classes_])
            encoded_df = encoded_df.reindex(columns=all_classes, fill_value=0)

            df = pd.concat([df.drop(columns=[col]), encoded_df], axis=1)


            trained_feature_path = os.path.join(UPLOAD_DIR, "flaml_feature_names.json")
            if os.path.exists(trained_feature_path):
                with open(trained_feature_path) as f:
                    trained_features = json.load(f)

                # Add any missing feature columns with zeros
                for col in trained_features:
                    if col not in df.columns:
                        df[col] = 0


    return df, field_types


# Load and preprocess data
def load_preprocessed_data():
    filename_data = current_status["data"]
    print(f"Loading data file: {filename_data}")
    if filename_data is None:
        raise ValueError("No valid filename provided for loading preprocessed data.")
    file_path = f"{UPLOAD_DIR}/{filename_data}"
    print(f"Full file data path: {file_path}")

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found at path: {file_path}")

    df = read_csv_with_auto_delimiter_return_dataframe(file_path)

    df_multi, field_types = process_multilable_columns(df, True)

    print("Actual_original columns:  ", list(df.columns))
    with open("model_columns_orig.json", "w") as f:
        json.dump(list(df.columns), f)
    return df_multi, field_types


# PyCaret regression
def run_pycaret_model(df, result_dict, field_types):
    print("Started pycaret calculation")
    target = df.columns[0]

    # Separate columns by type
    categorical_features = []
    multilabel_cols = []
    numeric_features = []

    for col, col_type in field_types.items():
        if col == target:
            continue  # skip target from feature lists
        if col_type.lower() == 'categorical':
            categorical_features.append(col)
        elif col_type.lower() == 'numerical':
            numeric_features.append(col)
        else:  # multi columns
            multilabel_cols.append(col)


    for ml_col in multilabel_cols:
        categorical_features += [col for col in df.columns if col.startswith(f"{ml_col}_")]
    print("Categorical features:", categorical_features)
    print("Numerical features:", numeric_features)
    exp = RegressionExperiment()
    exp.setup(data=df, target=target, categorical_features=categorical_features, numeric_features=numeric_features,
              session_id=42, verbose=False)
    best_model = exp.compare_models()
    model_name = type(best_model).__name__
    print(model_name)
    predictions = exp.predict_model(best_model)

    # Get actual and predicted values
    actual_values = predictions[target].values
    predicted_values = predictions['prediction_label'].values

    # Debug: Print lengths to ensure they are the same
    print(f"Pycaret: Length of actual values (y_true): {len(actual_values)}")
    print(f"Pycaret: Length of predicted values (y_pred): {len(predicted_values)}")

    # Calculate MAE and SA
    mae, sa = calculate_mae_and_sa(actual_values, predicted_values)
    rmse = mean_squared_error(predictions[target], predictions['prediction_label'], squared=False)
    name, file_path = create_filename_and_filepath("model_pycaret")
    save_results_to_textfile(model_name, mae, sa, rmse, name)



    exp.save_model(best_model, file_path)
    print("Ended pycaret calculation")
    result_dict['pycaret'] = (best_model, rmse, model_name)


# Auto-sklearn regression
# def run_autosklearn_model(df, result_dict):
#     target = df.columns[0]
#     X = df.drop(columns=[target])
#     y = df[target]
#     X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
#
#     automl = autosklearn.regression.AutoSklearnRegressor(time_left_for_this_task=120, per_run_time_limit=30)
#     automl.fit(X_train, y_train)
#
#     preds = automl.predict(X_test)
#     rmse = mean_squared_error(y_test, preds, squared=False)
#     joblib.dump(automl, f"{UPLOAD_DIR}/autosklearn_best_model.pkl")
#     result_dict['autosklearn'] = (automl, rmse)

def run_flaml_model(df, result_dict):
    print("Started flaml calculation")
    target = df.columns[0]
    x = df.drop(columns=[target])
    y = df[target]

    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.2, random_state=42)

    print("x_train shape:", x_train.shape)
    print("y_train shape:", y_train.shape)
    trained_feature_names = list(x_train.columns)
    with open(os.path.join(UPLOAD_DIR, "flaml_feature_names.json"), "w") as f:
        json.dump(trained_feature_names, f)

    logging.getLogger("flaml.automl").setLevel(logging.WARNING)
    automl = AutoML()
    automl.fit(x_train, y_train, task="regression", time_budget=120)
    preds = automl.predict(x_test)

    #actual and predicted values
    actual_values = y_test.values
    predicted_values = preds.flatten()

    # Calculate MAE and SA and RMSE
    mae, sa = calculate_mae_and_sa(actual_values, predicted_values)
    rmse = mean_squared_error(y_test, preds, squared=False)
    model_name = type(automl.best_estimator).__name__
    name, file_path = create_filename_and_filepath("model_flaml")
    save_results_to_textfile(model_name, mae, sa, rmse, "flaml")



    joblib.dump(automl.model, file_path)
    print("Ended flaml calculation")
    model_features = getattr(automl, "feature_names", None)
    if model_features is None:
        print("Model does not have 'feature_names' attribute; cannot verify feature alignment.")
    else:
        print("Model has 'feature_names' attribute", model_features)
    result_dict['flaml'] = (name, rmse, model_name)


def run_h2o_automl_model(df, result_dict):
    print("Started h2o calculation")
    h2o.init(max_mem_size="4G", nthreads=1)

    target = df.columns[0]
    data_h2o = h2o.H2OFrame(df)
    train, test = data_h2o.split_frame(ratios=[0.8], seed=42)

    x = [col for col in df.columns if col != target]
    y = target

    aml = H2OAutoML(max_runtime_secs=120, seed=42)
    aml.train(x=x, y=y, training_frame=train)

    preds = aml.leader.predict(test).as_data_frame().values.flatten()
    actuals = test[y].as_data_frame().values.flatten()
    print(f"Actuals length: {len(actuals)}, Predictions length: {len(preds)}")

    # Calculate MAE and SA and RMSE
    mae, sa = calculate_mae_and_sa(actuals, preds)
    rmse = mean_squared_error(actuals, preds, squared=False)
    model_id = aml.leader.model_id
    save_results_to_textfile(model_id, mae, sa, rmse, "h2o")

    h2o.save_model(model=aml.leader, path=UPLOAD_DIR, force=True)
    result_dict['h2o'] = ("AutoML", rmse, model_id)
    print("Ended h2o calculation")
    h2o.shutdown(prompt=False)


async def calculate_best_regression_model():
    df, field_types = load_preprocessed_data()
    results = {}
    print("DF:", df.head(5))

    # Run in parallel
    t1 = threading.Thread(target=run_pycaret_model, args=(df.copy(), results, field_types))
    t2 = threading.Thread(target=run_flaml_model, args=(df.copy(), results))
    t3 = threading.Thread(target=run_h2o_automl_model, args=(df.copy(), results))

    t1.start()
    t2.start()
    t3.start()

    t1.join()
    t2.join()
    t3.join()

    # Choose best by RMSE
    if not results:
        raise ValueError("No models trained successfully.")
    best_key = min(results, key=lambda k: results[k][1])
    best_model, best_rmse, best_name = results[best_key]
    metadata = {"best_key": best_key, "best_rmse": best_rmse, "best_name": best_name}
    name = await save_json_file("best_model", metadata)
    print(f"Best model: {best_key} with RMSE: {best_rmse} and {best_name}")

    current_status["model"] = best_name
    keep_latest_files_only()
    return best_key  # You can also return the model object or save location


async def calculate_ticket_estimation(ticket):
    ticket_df = pd.DataFrame([ticket])
    print("Actual:  ", list(ticket_df.columns))
    ticket_df_multi, field_types = process_multilable_columns(ticket_df, False)
    model_pro = find_best_model()
    model_filename = get_latest_filename(model_pro)
    if model_filename is None:
        raise FileNotFoundError("No model file found with name:", model_pro)
    print("Model filename:", model_filename)
    model_path = os.path.join(UPLOAD_DIR, model_filename)
    print(f"Model path:", model_path)

    # PYCARET
    if "pycaret" in model_pro:
        model_name_no_ext = os.path.splitext(model_filename)[0]
        model_path = os.path.join(UPLOAD_DIR, model_name_no_ext)
        print("Using pycaret to calculate ticket estimation")
        exp = load_model(str(model_path))
        prediction_df = predict_model(exp, data=ticket_df_multi)
        prediction = prediction_df["prediction_label"].iloc[0]
    # FLAML
    elif "flaml" in model_pro:
        print("Using flaml to calculate ticket estimation")
        print(ticket_df_multi["Components_BH"])
        ticket_df_multi.to_csv('ddf_output.csv', index=False)
        # Load trained feature names
        with open(os.path.join(UPLOAD_DIR, "flaml_feature_names.json")) as f:
            trained_feature_names = json.load(f)
        # Ensure all required columns are present
        for col in trained_feature_names:
            if col not in ticket_df_multi.columns:
                ticket_df_multi[col] = 0  # Add missing columns with default value

        # Reorder columns to match the training order
        ticket_df_multi = ticket_df_multi[trained_feature_names]
        print(ticket_df_multi.head(5))

        model: AutoML = joblib.load(model_path)
        prediction = predict_with_error_handling(model, ticket_df_multi)
    # H2O AutoML
    elif "AutoML" in model_pro:
        print("Using h2o to calculate ticket estimation")
        h2o.init()
        h2o_model = h2o.load_model(model_path)
        h2o_df = h2o.H2OFrame(ticket_df_multi)
        prediction_h2o = h2o_model.predict(h2o_df)
        prediction = prediction_h2o.as_data_frame().iloc[0, 0]

    else:
        raise ValueError("Unknown model type or unsupported format")

    result = {"estimated_duration": float(prediction)}
    name = await save_json_file("result", result)
    print("Estimated duration:", prediction)
    return result


def find_best_model():
    latest_filename = get_latest_filename("best_model")
    if latest_filename is None:
        raise FileNotFoundError("No best_model file found")
    json_metadata = read_json_file(latest_filename)
    if json_metadata is None:
        raise ValueError(f"File {latest_filename} is empty or invalid")
    return json_metadata["best_key"] + ""


async def calculate_ticket_next_release(ticket_estimation: int = -1):
    # get ticket estimation if not provided
    if ticket_estimation < 0:
        json_metadata = read_json_file(get_latest_filename("result"))
        if json_metadata is None:
            raise FileNotFoundError("No result file found.")
        ticket_estimation = json_metadata["estimated_duration"]
        if ticket_estimation < 0:
            raise ValueError("Ticket estimation is missing or invalid.")

    # load latest release dates
    release_dates_filename = f"{UPLOAD_DIR}/" + get_latest_filename("releases_")
    if not release_dates_filename:
        raise FileNotFoundError("No release file found.")
    df = read_csv_with_auto_delimiter_return_dataframe(release_dates_filename)

    # Parse release name and date pairs
    release_info = []
    for _, row in df.iterrows():
        date_str = str(row.get("date", "")).strip()
        release_name = str(row.get("release", "")).strip()
        if not date_str or not release_name:
            continue
        try:
            parsed_date = datetime.strptime(date_str, "%d.%m.%y")
            release_info.append((release_name, parsed_date))
        except ValueError:
            continue  # Skip invalid date formats

    if not release_info:
        raise ValueError("No valid release dates found.")

    release_info.sort(key=lambda x: x[1])  # sort by date
    today = datetime.today()
    predicted_date = today + timedelta(days=ticket_estimation)

    probable_releases = []

    # Find releases within +-5 days of the predicted date
    release_info.sort(key=lambda x: x[1], reverse=True)  # sort by date
    for release_name, r_date in release_info:
        if r_date < predicted_date:
            days_diff = (r_date - predicted_date).days
            if days_diff >= -5:
                probability = round((ticket_estimation + days_diff) / ticket_estimation, 2)
                probable_releases.append(
                    {"release_name": release_name, "date": r_date.strftime("%d.%m.%Y"), "probability": probability})

    # include the next upcoming release after the predicted date
    release_info.sort(key=lambda x: x[1])  # sort by date
    for release_name, r_date in release_info:
        if r_date >= predicted_date:
            probable_releases.append(
                {"release_name": release_name, "date": r_date.strftime("%d.%m.%Y"), "probability": 1.0})
            break

    name = await save_json_file("release_predictions", {"predicted": probable_releases})
    print("Release predictions saved", probable_releases)
    return probable_releases


def predict_with_error_handling(model, df):
    try:
        prediction = model.predict(df)[0]
        return prediction
    except ValueError as e:
        print(f"Prediction error: {e}")

        # Extract the names of the unseen columns from the error message
        match = re.search(r"Feature names unseen at fit time:\s*-\s*(.*?)(?=\n\s*\n|$)", str(e), re.DOTALL)
        if match:
            # Split the matched string into individual column names
            unseen_columns = match.group(1).strip().split("\n- ")
            unseen_columns = [col.strip() for col in unseen_columns if col.strip()]  # Clean up the list

            # Remove the unseen columns from the DataFrame
            df = df.drop(columns=unseen_columns, errors='ignore')
            print(f"Removed unseen columns: {unseen_columns}")
        # Retry the prediction with the modified DataFrame
        try:
            prediction = model.predict(df)[0]
            return prediction
        except ValueError as e:
            print(f"Prediction error after removing columns: {e}")
            return None
