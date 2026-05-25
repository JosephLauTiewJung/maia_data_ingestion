import pandas as pd
from pathlib import Path 
import papermill as pm 
# ingestion_type
ingestion_type = int(input("""Enter a number: 
1. customer
2. item\n"""))

# run the data_preparation logic 
if ingestion_type == 1: 
    # customer data_preparetion
    file_name = input("Enter the customer file name in the 'raw/' folder (e.g., Customer1.xlsx): ").strip()
    file_path = str(Path().resolve() / "raw" / file_name)
    pm.execute_notebook(
        "notebook/customer_data_preparation.ipynb", 
        "notebook/customer_data_preparation_executed.ipynb",
        parameters={"file_name": file_name, "file_path": file_path}
    )

elif ingestion_type == 2: 
    # item data preparation 
    file_name = input("Enter the item file name in the 'raw/' folder (e.g., items_v2_missed.csv): ").strip()
    file_path = str(Path().resolve() / "raw" / file_name)
    pm.execute_notebook(
        "notebook/item_data_preparation.ipynb", 
        "notebook/item_data_preparation_executed.ipynb",
        parameters={"file_name": file_name, "file_path": file_path}
    )

# status + error detail
# detail staged csv file?? / (original data with annotation)
