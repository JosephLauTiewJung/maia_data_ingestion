import requests
BASE_URL = "http://localhost:8000"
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


SITE_HOST = "erpnext.mindhive-maia.localhost"
USERNAME = "Administrator"
PASSWORD = "123456"
ACCESS_TOKEN = "3be8fbe54cbf8082be0a2e5a718192"
REQUEST_HEADERS = {"Host": SITE_HOST}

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