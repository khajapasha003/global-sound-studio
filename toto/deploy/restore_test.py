import sqlite3
import os
import sys

def test_restore(backup_path):
    print(f"Testing restore for: {backup_path}")
    test_db = "/tmp/test_restore.db"
    
    if os.path.exists(test_db):
        os.remove(test_db)
        
    try:
        # Simulate restore by copying
        import shutil
        shutil.copy2(backup_path, test_db)
        
        # Verify integrity
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()
        
        # Check if basic tables exist
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]
        
        required_tables = ['songs', 'audit_logs']
        for table in required_tables:
            if table not in tables:
                print(f"[ERROR] Table {table} missing in backup!")
                return False
        
        # Check record count
        cursor.execute("SELECT COUNT(*) FROM audit_logs")
        count = cursor.fetchone()[0]
        print(f"[OK] Backup verified. Found {count} audit log entries.")
        
        conn.close()
        return True
    except Exception as e:
        print(f"[ERROR] Restore test failed: {e}")
        return False
    finally:
        if os.path.exists(test_db):
            os.remove(test_db)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 restore_test.py <backup_file_path>")
        sys.exit(1)
    
    success = test_restore(sys.argv[1])
    sys.exit(0 if success else 1)
