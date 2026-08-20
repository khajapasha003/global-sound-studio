import requests
import sys

def check_dashboard():
    url = "http://localhost:8080/dashboard"
    try:
        response = requests.get(url, timeout=10)
        # 200 is good, but in a real CI environment might return 302 to auth if not logged in
        if response.status_code in [200, 302]:
            print(f"Dashboard route accessible (Status: {response.status_code}).")
            return True
        else:
            print(f"Dashboard returned unexpected status code {response.status_code}")
            return False
    except Exception as e:
        print(f"Error connecting to dashboard: {e}")
        return False

if __name__ == "__main__":
    if check_dashboard():
        sys.exit(0)
    else:
        sys.exit(1)
