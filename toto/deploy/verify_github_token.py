import os
import requests
import sys

def verify_token(token):
    """Checks if the GitHub PAT token has the required permissions."""
    headers = {"Authorization": f"token {token}"}
    try:
        # Check basic auth
        user_resp = requests.get("https://api.github.com/user", headers=headers)
        if user_resp.status_code != 200:
            print("❌ Invalid Token: Unauthorized")
            return False
        
        user_data = user_resp.json()
        print(f"✅ Authenticated as: {user_data.get('login')}")
        
        # Check scopes
        scopes = user_resp.headers.get("X-OAuth-Scopes", "").split(", ")
        print(f"📡 Scopes found: {', '.join(scopes)}")
        
        if 'repo' not in scopes:
            print("⚠️ Warning: 'repo' scope missing. Pulling private repos might fail.")
        
        # Check specific repo access
        repo_resp = requests.get("https://api.github.com/repos/khajapasha003/TotoAndMimi", headers=headers)
        if repo_resp.status_code == 200:
            print("✅ Access to khajapasha003/TotoAndMimi verified")
        else:
            print(f"❌ Cannot access repository (Status: {repo_resp.status_code})")
            return False
            
        return True
    except Exception as e:
        print(f"❌ Connection error: {str(e)}")
        return False

if __name__ == "__main__":
    if len(sys.argv) > 1:
        token = sys.argv[1]
    else:
        token = os.getenv("GITHUB_TOKEN")
        
    if not token:
        print("Usage: python verify_github_token.py <YOUR_GITHUB_TOKEN>")
        sys.exit(1)
        
    if verify_token(token):
        print("\n🚀 Ready for deployment!")
    else:
        sys.exit(1)
