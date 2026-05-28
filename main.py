import os
from pathlib import Path 
import papermill as pm
from helper.api import get_all_companies

# helper functions
def execute_notebook(notebook, file_name, company=""): 
    file_path = str(Path().resolve() / "raw" / file_name)
    output_notebook = str(Path(notebook).with_name(f"{Path(notebook).stem}_executed.ipynb"))
    os.environ["FILE_NAME"] = file_name
    os.environ["FILE_PATH"] = file_path
    os.environ["COMPANY"] = company
    pm.execute_notebook(notebook, output_notebook)

def choose_raw_file(): 
    raw_dir = Path().resolve() / "raw"
    files = sorted(path for path in raw_dir.iterdir() if path.is_file())

    if not files: 
        raise FileNotFoundError(f"No files found in {raw_dir}")

    print("Available files in raw:\n")
    for index, file_path in enumerate(files, start=1): 
        print(f'{index}. {file_path.name}')

    while True: 
        choice = int(input("Enter a number to pick a file (e.g. 1, 2, 3, ....): "))
        try: 
            if 1 <= choice <= len(files): 
                file_name = files[choice - 1].name
                print(f'{file_name} is chose!')
                return file_name
        except ValueError: 
            print('Please enter number only')

def display_final_message(): 
    print("Done!!")
    print("Report saved to report/report.csv")
    print("Please review facet mapping at /staging/mapped_item_facets.csv")
    print("Please review erros at staging/review.csv")
    print("Modified dataset is saved to /output")

def choose_ingestion_type():
    print("\nSelect ingestion type:")
    print("  1. Customer")
    print("  2. Item")

    while True:
        choice = input("\nEnter your choice (1 or 2): ").strip()
        if choice in {"1", "2"}:
            return int(choice)
        print("Invalid choice. Please enter 1 for Customer or 2 for Item.")

def check_company_existence(company): 
    # get all company 
    data = get_all_companies().get("message").get("data")
    all_companies = [i.get("company_name") for i in data]
    # raise if company doesn't exist
    if company not in all_companies: 
        raise "Company doesn't exist!"

def main(): 
    # ingestion_type
    ingestion_type = choose_ingestion_type()

    # run the data_preparation logic 
    if ingestion_type == 1: 
        # customer data_preparetion
        file_name = choose_raw_file().strip()
        execute_notebook("notebook/customer_data_preparation.ipynb", file_name=file_name,  company="Devil May Cry") # TODO: delete company, for testing purpose only

    elif ingestion_type == 2: 
        # item data preparation 
        file_name = choose_raw_file().strip()
        company = input("Enter the company name: ").strip()
        check_company_existence(company=company)
        execute_notebook(notebook="notebook/item_data_preparation.ipynb", file_name=file_name, company=company)

    display_final_message()

if __name__ == "__main__":
    main()
