# Thesis_code - Prototype

This folder containes the implementation for the prototype to estimate duration with AutoML.
The prototype is part of a master thesis.

## Setup
1. Create and activate the conda environment:
   ```bash
   conda create -n pycaret3-env python=3.10
   conda activate pycaret3-env
   pip install -r requirements.txt
2. Run the prototype with Uvicorn:
   ```bash
   python -m uvicorn main:app --reload
4. Open your browser at:
   - API docs: http://127.0.0.1:8000/docs
   - App UI: http://127.0.0.1:8000
  
