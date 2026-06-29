import os
from pathlib import Path 
import papermill as pm
from helper.api import get_all_companies
from helper import batch_upload

# helper functions
def cleanup_previous_run_files(): 
    files_to_remove = [
        Path().resolve() / "staging" / "review.csv",
        Path().resolve() / "report" / "report.csv",
    ]

    for file_path in files_to_remove:
        if file_path.exists():
            file_path.unlink()
            print(f"Removed previous run file: {file_path}")

def execute_notebook(notebook, file_name, company="", ingestion_type=""): 
    file_path = str(Path().resolve() / "raw" / file_name)
    output_notebook = str(Path(notebook).with_name(f"{Path(notebook).stem}_executed.ipynb"))
    os.environ["FILE_NAME"] = file_name
    os.environ["FILE_PATH"] = file_path
    os.environ["COMPANY"] = company
    os.environ["INGESTION_TYPE"] = ingestion_type
    pm.execute_notebook(notebook, output_notebook, log_output=True)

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

def display_done_mapping_message():
    print("Please review erros at staging/review.csv")
    print("Modified dataset is saved to /output")

def choose_ingestion_type():
    print("\nSelect ingestion type:")
    print("  1. Customer")
    print("  2. Item")
    print("  3. Quit")
    while True:
        choice = input("\nEnter your choice (e.g. 1): ").strip()
        if choice == "1":
            return "customer"
        if choice == "2":
            return "item"
        if choice == "3": 
            return "quit"
        print("Invalid choice. Please enter an integer")

def check_company_existence(company): 
    # get all company 
    data = get_all_companies().get("message").get("data")
    all_companies = [i.get("company_name") for i in data]
    # raise if company doesn't exist
    if company not in all_companies: 
        raise Exception("Company does not exist!!")

def upload_csv(usr_choice):
    batch_upload.main(usr_choice=usr_choice)

def display_upload_csv_message(usr_choice):
    while True:
        try:
            can_upload_csv = input("Upload csv? y/n: ")
            if can_upload_csv == "y":
                upload_csv(usr_choice=usr_choice)
            else:
                return
        except ValueError:
            print("Please enter y or n")

def main():
    # initialize the environment 
    cleanup_previous_run_files()
    while True: 
        ingestion_type = choose_ingestion_type()
        if ingestion_type.lower() == 'quit': 
            display_final_message()
            break
        # run the data_preparation logic 
        if ingestion_type == "customer": 
            # customer data_preparetion
            file_name = choose_raw_file().strip()
            execute_notebook(
                "notebook/customer_data_preparation.ipynb",
                file_name=file_name,
                company="Devil May Cry", # TODO: delete company, for testing purpose only
                ingestion_type=ingestion_type,
            )
            display_done_mapping_message()
            display_upload_csv_message(usr_choice=1)
        elif ingestion_type == "item": 
            # item data preparation 
            file_name = choose_raw_file().strip()
            company = input("Enter the company name: ").strip()
            check_company_existence(company=company)
            execute_notebook(
                notebook="notebook/item_data_preparation.ipynb",
                file_name=file_name,
                company=company,
                ingestion_type=ingestion_type,
            )
            display_done_mapping_message()
            display_upload_csv_message(usr_choice=2)

if __name__ == "__main__":
    main()
