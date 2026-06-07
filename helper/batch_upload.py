from pathlib import Path
import csv
import json
import time
import requests
import os
from dotenv import load_dotenv

load_dotenv()


def get_required_env(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def get_company_name():
    return get_required_env("COMPANY")

# =========================
# Common settings
# =========================
BASE_URL = get_required_env("BASE_URL")
SITE_HOST = get_required_env("SITE_HOST")
USERNAME = get_required_env("USERNAME")
PASSWORD = get_required_env("PASSWORD")
ACCESS_TOKEN = get_required_env("ACCESS_TOKEN")
REQUEST_HEADERS = {"Host": SITE_HOST}


CUSTOMER_CSV_FILE_PATH = Path().resolve() / "output" / "customer_output.csv"
ITEM_CSV_FILE_PATH = Path().resolve() / "output" / "item_output.csv"

GENERATE_PRESIGNED_URL_API = (
    f"{BASE_URL}/api/method/"
    "mindhive_erpnext_apis.mindhive_erpnext_apis.endpoints.v1.general.file.generate_presigned_upload_url"
)

CUSTOMER_BULK_UPLOAD_API = (
    f"{BASE_URL}/api/method/"
    "mindhive_erpnext_apis.mindhive_erpnext_apis.endpoints.v1.sales_agent_workspace.customer.create_bulk_customer_async"
)

ITEM_BULK_UPLOAD_API = (
    f"{BASE_URL}/api/method/mindhive_erpnext_apis.mindhive_erpnext_apis.endpoints.v1.general.item.create_bulk_item_async"
)

LOGIN_URL = (
    f"{BASE_URL}/api/method/"
    "mindhive_erpnext_apis.mindhive_erpnext_apis.core.endpoints.v1.auth.login"
)

JOB_STATUS_URL = (
    f"{BASE_URL}/api/method/"
    "mindhive_erpnext_apis.mindhive_erpnext_apis.endpoints.v1.sales_agent_workspace.customer.get_bulk_customer_job_status"
)
# =========================
# Helper
# =========================


def get_job_status(job_id, access_token):
    print("getting job status....")
    payload = {
        "job_id": job_id
    }
    headers = dict(REQUEST_HEADERS)
    headers["Authorization"] = f"Bearer {access_token}"

    response = requests.post(JOB_STATUS_URL, json=payload, headers=headers)
    response.raise_for_status()
    data = response.json()
    return data.get("message", {}).get("data", {}).get("job_status")


def get_log_details(job_id, access_token): 
    print("getting log details")
    payload = {
        "job_id": job_id
    }
    headers = dict(REQUEST_HEADERS)
    headers['Authorization'] = f'Bearer {access_token}'
    response = requests.post(JOB_STATUS_URL, json=payload, headers=headers)
    response.raise_for_status()
    data = response.json()
    return data.get("message").get("data").get("log_details")

def get_item_log_details(result): 
    print('getting item log details...')
    return result.get("message").get("log_details")

def get_item_upload_status(result): 
    return result.get("message").get("status")


def login_if_needed(): 
    print("login...")
    payload = {
        "usr": USERNAME,
        "pwd": PASSWORD,
    }
    response = requests.post(LOGIN_URL, json=payload, headers=REQUEST_HEADERS)

    print("Login status:", response.status_code)
    if response.status_code != 200:
        print("login fail!")
    else: 
        print("login successfully")
    response.raise_for_status()
    data = response.json()
    return data["message"]["access_token"]


def request_json(method, url, payload=None, access_token=None):
    headers = dict(REQUEST_HEADERS)
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"

    response = requests.request(
        method=method,
        url=url,
        json=payload,
        headers=headers,
        timeout=60,
    )

    print(f"\n{method} {url}")
    print("Status:", response.status_code)

    try:
        data = response.json()
    except Exception:
        print("Raw response:", response.text)
        response.raise_for_status()
        return None

    response.raise_for_status()
    return data

def write_report(log_details=None, error_message=None): 
    """write the final report to report.csv"""
    report_file_path = Path().resolve() / 'report' / "report.csv"
    report_file_path.parent.mkdir(parents=True, exist_ok=True)

    if error_message is not None: 
        with open(report_file_path, "w", newline="", encoding="utf-8") as f: 
            f.write(error_message)
        return 

    if isinstance(log_details, str):
        log_details = log_details.strip()
        if log_details.startswith(("http://", "https://")):
            response = requests.get(log_details, timeout=120)
            response.raise_for_status()
            with open(report_file_path, "wb") as f:
                f.write(response.content)
            print(f"Downloaded final report to {report_file_path}")
            return
    
    if not log_details:
        rows = [{"message": "No log details returned from API"}]
    elif isinstance(log_details, list):
        rows = log_details
    elif isinstance(log_details, dict):
        rows = [log_details]
    else:
        rows = [{"log_details": str(log_details)}]

    normalized_rows = []
    for row in rows:
        if isinstance(row, dict):
            normalized_rows.append({
                key: json.dumps(value) if isinstance(value, (dict, list)) else value
                for key, value in row.items()
            })
        else:
            normalized_rows.append({"log_details": str(row)})

    fieldnames = sorted({key for row in normalized_rows for key in row.keys()})
    with open(report_file_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(normalized_rows)

    print(f"Final report written to {report_file_path}")

def watch_job_status(job_id, access_token, interval_seconds=5): 
    termination_flag = ["failed", "success", "completed", "partial success"]
    counter = 0
    while True: 
        print(f"watching job status-{counter}")
        current_status = get_job_status(job_id=job_id, access_token=access_token)
        print(f"current_status: {current_status}")
        if not current_status: 
            print("No job status returned yet")
            time.sleep(interval_seconds)
            counter += 1
            continue
        current_status = current_status.lower()
        if current_status in termination_flag: 
            log_details = get_log_details(job_id=job_id, access_token=access_token)
            if current_status == 'failed': 
                print('job failed...')
                print(f'csv log report: {log_details}')
            elif current_status == "success": 
                print("job success!")
            elif current_status == 'partial success': 
                print("job partial sucess!")
            elif current_status == 'completed': 
                print("job completed!")
            write_report(log_details)
            break 
        time.sleep(interval_seconds)
        counter += 1
# =========================
# Step 1: Generate S3 presigned upload URL
# =========================
def generate_presigned_upload_url(file_path, access_token):
    file_path = Path(file_path)

    payload = {
        "files": [
            {
                "filename": file_path.name,
                "content_type": "text/csv",
            }
        ]
    }

    data = request_json("POST", GENERATE_PRESIGNED_URL_API, payload, access_token)

    # Usually ERPNext custom method response is inside "message"
    message = data.get("message", data)

    file_info = message.get("files", message.get("data"))[0]

    upload_url = file_info.get("upload_url", file_info["presigned_url"])
    print(f'upload_url: {upload_url}')
    s3_file_key = file_info.get("file_key", file_info["s3_file_key"])
    print(f's3_file_key: {s3_file_key}')
    return upload_url, s3_file_key


# =========================
# Step 2: Upload CSV to S3
# =========================
def upload_file_to_s3(upload_url, file_path):
    file_path = Path(file_path)

    with open(file_path, "rb") as file:
        response = requests.put(
            upload_url,
            data=file,
            headers={
                "Content-Type": "text/csv"
            },
            timeout=120,
        )

    print("\nPUT S3 Upload")
    print("Status:", response.status_code)
    print("Response:", response.text)

    response.raise_for_status()


# =========================
# Step 3: Call bulk customer upload API
# =========================
def call_bulk_customer_upload(file_path, s3_file_key, company_name, access_token):
    file_path = Path(file_path)

    payload = {
        "file": {
            "file_bytes_str": "",
            "file_name": file_path.name,
            "file_s3_file_key": s3_file_key,
        },
        "is_company": True,
        "company": company_name,
    }

    data = request_json("POST", CUSTOMER_BULK_UPLOAD_API, payload, access_token)
    return data

def call_bulk_item_upload(file_path, s3_file_key, access_token):
    file_path = Path(file_path)
    payload = {
        "file": {
            "file_url": None,
            "file_bytes_str": "",
            "file_s3_file_key": s3_file_key,
            "file_name": file_path.name,
            "index": None
        },
        "company": get_company_name()
    }

    data = request_json("POST", ITEM_BULK_UPLOAD_API, payload, access_token)
    return data
# =========================
# Main flow
# =========================
def main(usr_choice):
    try: 
        access_token = login_if_needed()

        choice = usr_choice

        result = ""
        if choice == 1: 
            file_path = Path(CUSTOMER_CSV_FILE_PATH)
            if not file_path.exists():
                raise FileNotFoundError(f"CSV file not found: {file_path}")
                print("Step 1: Generating presigned S3 upload URL...")
            upload_url, s3_file_key = generate_presigned_upload_url(file_path, access_token)

            print("\nUpload URL:", upload_url)
            print("S3 File Key:", s3_file_key)

            print(f"\nStep 2: Uploading {file_path.name} to S3...")
            upload_file_to_s3(upload_url, file_path)

            result = call_bulk_customer_upload(
                file_path=file_path,
                s3_file_key=s3_file_key,
                company_name=get_company_name(),
                access_token=access_token,
            )
            print("Final result:", result)

        if choice == 2: 
            file_path = Path(ITEM_CSV_FILE_PATH)
            if not file_path.exists():
                raise FileNotFoundError(f"CSV file not found: {file_path}")
                print("Step 1: Generating presigned S3 upload URL...")
            upload_url, s3_file_key = generate_presigned_upload_url(file_path, access_token)

            print("\nUpload URL:", upload_url)
            print("S3 File Key:", s3_file_key)

            print(f"\nStep 2: Uploading {file_path.name} to S3...")
            upload_file_to_s3(upload_url, file_path)
            result = call_bulk_item_upload(
                file_path=file_path,
                s3_file_key=s3_file_key,
                access_token=access_token
            )
            status = result.get("message").get("status")
            log_details = result.get("message").get("data").get("log_details")
            print(f'status: {status}')
            print(f'log_details: {log_details}')
        print("\nDone.")

        print("Waiting for the job status....")
        job_id = result.get("message").get("data").get("job_id")
        watch_job_status(job_id=job_id, access_token=access_token, interval_seconds=5)
    except Exception as e: 
        error_message = f"""Error! Refer to the error message below: 
        {type(e).__name__}: {e}"""
        write_report(error_message=error_message)
if __name__ == "__main__":
    choice = int(input("Enter your choice: \n 1. customer: \n 2. item"))
    main(usr_choice=choice)
