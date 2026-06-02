import json
import os

# --- Storage File Configuration ---
DATA_FILE = "finance_data.json"

# --- Backend Data ---
finance_data = {}
budgets = {"Daily": 0.0, "Weekly": 0.0, "Monthly": 0.0}


def load_data():
    """Loads saved finance data and budgets. Returns False if corrupted."""
    global finance_data, budgets

    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as file:
                loaded_json = json.load(file)

                # We use .clear() and .update() to safely modify the dictionaries in place
                finance_data.clear()
                finance_data.update(loaded_json.get("finance_data", {}))

                budgets.clear()
                budgets.update(loaded_json.get("budgets", {"Daily": 0.0, "Weekly": 0.0, "Monthly": 0.0}))
            return True
        except json.JSONDecodeError:
            # If the file is corrupted, we return False so the main file can show an error
            return False

    # If file doesn't exist yet, that's fine (first time running)
    return True


def save_data():
    """Saves current finance data and budgets. Returns False if failed."""
    master_data = {
        "finance_data": finance_data,
        "budgets": budgets
    }
    try:
        with open(DATA_FILE, "w") as file:
            json.dump(master_data, file, indent=4)
        return True
    except IOError:
        return False