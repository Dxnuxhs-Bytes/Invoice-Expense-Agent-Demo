import json
from getpass import getpass
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE_URL = "http://127.0.0.1:8000/api/v1/invoices/"

def test_request(label, token=None):
    headers = {}
    if token is not None:
        headers["Authorization"] = "Bearer " + token

    request = Request(BASE_URL, headers=headers, method="GET")

    try:
        with urlopen(request, timeout=15) as response:
            print(f"{label}: HTTP {response.status}")
            return response.status
    except HTTPError as error:
        print(f"{label}: HTTP {error.code}")
        return error.code

print("=== AUTHENTICATION ENFORCEMENT TESTS ===")

no_token_status = test_request("No token")
invalid_token_status = test_request("Invalid token", "invalid.jwt.token")

email = input("\nAdmin email: ").strip()
password = getpass("Admin password (hidden): ")

payload = json.dumps({
    "email": email,
    "password": password
}).encode("utf-8")

login_request = Request(
    "http://127.0.0.1:8000/api/v1/auth/login",
    data=payload,
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    with urlopen(login_request, timeout=15) as response:
        token = json.loads(response.read().decode("utf-8"))["access_token"]

    admin_status = test_request("Valid admin token", token)

    print("\n=== RESULTS ===")
    print("No token rejected:", no_token_status == 401)
    print("Invalid token rejected:", invalid_token_status == 401)
    print("Admin access allowed:", admin_status == 200)

    if no_token_status == 401 and invalid_token_status == 401 and admin_status == 200:
        print("\nALL AUTHENTICATION TESTS PASSED")
    else:
        print("\nONE OR MORE TESTS NEED INVESTIGATION")

except HTTPError as error:
    print("LOGIN FAILED:", error.code)
    print(error.read().decode("utf-8"))

finally:
    password = None
