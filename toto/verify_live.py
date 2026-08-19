import urllib.request
import json
import sys

def verify_deployment(url):
    print(f"Verifying deployment at: {url}")
    
    # 1. Check health endpoint
    health_url = f"{url}/api/health/live"
    try:
        with urllib.request.urlopen(health_url, timeout=10) as response:
            if response.status == 200:
                data = json.loads(response.read().decode())
                if data.get("ok"):
                    print("✅ /api/health/live is OK")
                else:
                    print(f"❌ /api/health/live returned unexpected data: {data}")
            else:
                print(f"❌ /api/health/live returned status {response.status}")
    except Exception as e:
        print(f"❌ Could not reach /api/health/live: {e}")

    # 2. Check public site
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            if response.status == 200:
                print(f"✅ Public site {url} is reachable")
            else:
                print(f"❌ Public site {url} returned status {response.status}")
    except Exception as e:
        print(f"❌ Could not reach public site {url}: {e}")

if __name__ == "__main__":
    target = "https://totomimi.com"
    if len(sys.argv) > 1:
        target = sys.argv[1]
    verify_deployment(target)
