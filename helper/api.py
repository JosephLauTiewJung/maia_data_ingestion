import requests
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def get_required_env(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


BASE_URL = get_required_env("BASE_URL")
LOGIN_URL = (
    f"{BASE_URL}/api/method/"
    "mindhive_erpnext_apis.mindhive_erpnext_apis.core.endpoints.v1.auth.login"
)

GET_DOCTYPE_URL = (
    f"{BASE_URL}/api/method/mindhive_erpnext_apis.mindhive_erpnext_apis.core.endpoints.v1.doctypes.get_data_by_doctype"
)
GET_WAREHOUSE_TREE_URL = (
    f'{BASE_URL}/api/method/mindhive_erpnext_apis.mindhive_erpnext_apis.endpoints.v1.general.warehouse.warehouse_tree_view'
)


SITE_HOST = get_required_env("SITE_HOST")
USERNAME = get_required_env("USERNAME")
PASSWORD = get_required_env("PASSWORD")
ACCESS_TOKEN = get_required_env("ACCESS_TOKEN")
REQUEST_HEADERS = {"Host": SITE_HOST}

def get_all_companies(): 
    """return all of the company"""
    access_token = login_if_needed()
    payload = {
        "doctype": "Company",
        "return_column": [
            "company_name"
        ],
        "pagination_flag": False,
        "frappe_metadata_flag": False,
        "rag_enable_flag": False,
        "rag_timeout": 15.0
    }

    headers = dict(REQUEST_HEADERS)
    headers["Authorization"] = f"Bearer {access_token}"
    response = requests.post(GET_DOCTYPE_URL, headers=headers, json=payload)
    return response.json()

def get_warehouse(company): 
    access_token = login_if_needed()
    payload = {
        "company": company
    }
    headers = dict(REQUEST_HEADERS)
    headers["Authorization"] = f"Bearer {access_token}"
    response = requests.get(GET_WAREHOUSE_TREE_URL, headers=headers, params=payload)
    return response.json()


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
        print(f"Response body: {response.text}")
    else: 
        print("login successfully")
    response.raise_for_status()
    response_json = response.json()
    return response_json["message"]["access_token"]

def get_doctype_data(doctype, columns): 
  access_token = login_if_needed()
  headers = dict(REQUEST_HEADERS)
  headers["Authorization"] = f"Bearer {access_token}"

  # construct payload 
  payload =   {
      "doctype": doctype,
      "return_column": columns,
      "pagination_flag": False,
      "sort_by": [
        {
          "column": "name",
          "order": "asc"
        }
      ]
    }
  # get item group from the database 
  response = requests.post(GET_DOCTYPE_URL, json=payload, headers=headers)
  return response.json()
