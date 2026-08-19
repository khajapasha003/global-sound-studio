import urllib.request
import json
import sys
import socket

def check_dns(domain, expected_ip):
    try:
        ip = socket.gethostbyname(domain)
        if ip == expected_ip:
            print(f"✅ DNS: {domain} points to {ip}")
            return True
        else:
            print(f"❌ DNS: {domain} points to {ip} (expected {expected_ip})")
            return False
    except Exception as e:
        print(f"❌ DNS error: {e}")
        return False

def verify_deployment(url):
    print(f"Verifying deployment at: {url}")
    
    # 1. Check health endpoint (detailed)
    health_url = f"{url}/api/health"
    try:
        with urllib.request.urlopen(health_url, timeout=10) as response:
            if response.status == 200:
                data = json.loads(response.read().decode())
                if data.get("ready"):
                    print("✅ /api/health is OK (Ready)")
                else:
                    print(f"⚠️ /api/health returned missing services: {data.get('services')}")
            else:
                print(f"❌ /api/health returned status {response.status}")
    except Exception as e:
        print(f"❌ Could not reach /api/health: {e}")

    # 2. Check health stats (Latency/Uptime)
    stats_url = f"{url}/api/health/stats"
    try:
        with urllib.request.urlopen(stats_url, timeout=10) as response:
            data = json.loads(response.read().decode())
            print(f"✅ System Stats: Latency={data.get('avg_latency_ms')}ms, Uptime={data.get('uptime_sec')}s")
    except Exception as e:
        print(f"ℹ️ /api/health/stats: {e} (Expected if unauthenticated)")

    # 3. Check public site
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            if response.status == 200:
                print(f"✅ Public site {url} is reachable")
            else:
                print(f"❌ Public site {url} returned status {response.status}")
    except Exception as e:
        print(f"❌ Could not reach public site {url}: {e}")

if __name__ == "__main__":
    target_ip = "35.154.47.136"
    domains = ["totomimi.com", "nextorainsight.com"]
    
    print("--- Production Verification ---")
    for domain in domains:
        check_dns(domain, target_ip)

    
    target = f"https://{domain}"
    if len(sys.argv) > 1:
        target = sys.argv[1]
    
    verify_deployment(target)
    print("--- Verification Complete ---")
