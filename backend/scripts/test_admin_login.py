import json
from getpass import getpass
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE_URL = "http://127.0.0.1:8000"

email = input("Admin email: ").strip()
password = getpass("Admin password (hidden): ")

try:
    payload = json.dumps({
        "email": email,
        "password": password
    }).encode("utf-8")

    login_request = Request(
        BASE_URL + "/api/v1/auth/login",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urlopen(login_request, timeout=15) as response:
        login_data = json.loads(response.read().decode("utf-8"))
        print("\nLOGIN STATUS:", response.status)
        print("TOKEN TYPE:", login_data.get("token_type"))
        print("TOKEN EXPIRY (seconds):", login_data.get("expires_in"))

    token = login_data["access_token"]

    me_request = Request(
        BASE_URL + "/api/v1/auth/me",
        headers={"Authorization": "Bearer " + token},
        method="GET"
    )

    with urlopen(me_request, timeout=15) as response:
        user_data = json.loads(response.read().decode("utf-8"))
        print("\nAUTHENTICATED USER STATUS:", response.status)
        print("User ID:", user_data.get("id"))
        print("Email:", user_data.get("email"))
        print("Role:", user_data.get("role"))
        print("Active:", user_data.get("is_active"))

    print("\nJWT AUTHENTICATION TEST PASSED")

except HTTPError as error:
    print("HTTP ERROR:", error.code)
    print(error.read().decode("utf-8"))

except URLError as error:
    print("CONNECTION ERROR:", error.reason)
    print("Check whether the existing backend server is running.")

finally:
    password = None
