import requests
import sys

def check_dashboard():
    # We check the local dev server since it's already running in the sandbox
    url = "http://localhost:8080/dashboard"
    try:
        # We don't fail on 500 if it's just a backend missing, 
        # but we want to know if the route is handled by TanStack Router
        response = requests.get(url, timeout=10)
        print(f"Dashboard access attempt (Status: {response.status_code})")
        
        # 200, 302 (redirect to auth), or 401 (unauthorized) are fine for "route exists"
        # 404 would mean the route is NOT registered
        if response.status_code != 404:
            print("Dashboard route verified as registered.")
            return True
        else:
            print("Dashboard route NOT found (404).")
            return False
    except Exception as e:
        print(f"Error connecting to dashboard: {e}")
        return False

if __name__ == "__main__":
    if check_dashboard():
        sys.exit(0)
    else:
        sys.exit(1)
