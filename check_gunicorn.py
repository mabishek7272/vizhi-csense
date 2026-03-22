#!/usr/bin/env python3
import paramiko

HOST = "103.118.158.161"
PORT = 18755
USER = "ubuntu"
PASS = "v9BJKpley8tdFA"

try:
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HOST, port=PORT, username=USER, password=PASS)
    
    # Check Gunicorn process
    stdin, stdout, stderr = ssh.exec_command("ps aux | grep gunicorn | grep -v grep")
    print("=== Gunicorn Processes ===")
    print(stdout.read().decode())
    
    # Check if app is responding locally on server
    stdin, stdout, stderr = ssh.exec_command("curl -s http://localhost:5000/ | head -n 10")
    print("\n=== Local curl test ===")
    print(stdout.read().decode())
    
    # Check Gunicorn logs (last 20 lines)
    stdin, stdout, stderr = ssh.exec_command("journalctl -u gunicorn -n 20 --no-pager 2>/dev/null || echo 'No systemd logs'")
    print("\n=== Gunicorn Logs ===")
    print(stdout.read().decode())
    
    ssh.close()
except Exception as e:
    print(f"Error: {e}")
