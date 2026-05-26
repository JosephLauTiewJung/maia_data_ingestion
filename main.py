import os
from pathlib import Path 
import papermill as pm

# helper functions
def execute_notebook(notebook, file_name, company=None): 
    file_path = str(Path().resolve() / "raw" / file_name)
    output_notebook = str(Path(notebook).with_name(f"{Path(notebook).stem}_executed.ipynb"))
    os.environ["FILE_NAME"] = file_name
    os.environ["FILE_PATH"] = file_path
    os.environ["COMPANY"] = company
    pm.execute_notebook(notebook, output_notebook)


# ingestion_type
ingestion_type = int(input("""Enter a number: 
1. customer
2. item\n"""))

# run the data_preparation logic 
if ingestion_type == 1: 
    # customer data_preparetion
    file_name = input("Enter the customer file name in the 'raw/' folder (e.g., Customer1.xlsx): ").strip()
    execute_notebook("notebook/customer_data_preparation.ipynb", file_name=file_name)

elif ingestion_type == 2: 
    # item data preparation 
    file_name = input("Enter the item file name in the 'raw/' folder (e.g., items_v2_missed.csv): ").strip()
    company = input("Enter the company name: ").strip()
    execute_notebook(notebook="notebook/item_data_preparation.ipynb", file_name=file_name, company=company)

# status + error detail
# detail staged csv file?? / (original data with annotation)
