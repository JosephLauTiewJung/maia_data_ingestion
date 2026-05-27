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

def get_warehouse(company): 
    access_token = login_if_needed()
    payload = {
        "company": company
    }
    headers = dict(REQUEST_HEADERS)
    headers["Authorization"] = f"Bearer {access_token}"
    response = requests.get(GET_WAREHOUSE_TREE_URL, headers=headers, params=payload)
    return response.json()
def extract_keys(data):
    keys = []
    
    for node in data:
        # Extract the key from the current node
        if "key" in node:
            keys.append(node["key"])
        
        # Recursively process children if they exist
        if "children" in node and node["children"]:
            keys.extend(extract_keys(node["children"]))
            
    return keys

# Example Usage with your payload:
response_data = get_warehouse("Devil May Cry")

warehouse_data = response_data["message"]["data"]
all_keys = extract_keys(warehouse_data)


# TEST CHANGES  