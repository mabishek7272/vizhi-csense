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
    
    # Check what's listening on port 5000
    stdin, stdout, stderr = ssh.exec_command("sudo lsof -i :5000")
    print("=== Port 5000 Listeners ===")
    print(stdout.read().decode())
    
    # Check systemd services
    stdin, stdout, stderr = ssh.exec_command("systemctl list-units --type=service | grep -i vfocus")
    print("\n=== vFocus Services ===")
    print(stdout.read().decode())
    
    # Stop and disable the old service
    print("\n=== Stopping old service ===")
    stdin, stdout, stderr = ssh.exec_command(f"echo '{PASS}' | sudo -S systemctl stop vfocusai.service 2>/dev/null || echo 'Service not found'")
    print(stdout.read().decode())
    print(stderr.read().decode())
    
    stdin, stdout, stderr = ssh.exec_command(f"echo '{PASS}' | sudo -S systemctl disable vfocusai.service 2>/dev/null || echo 'Service not found'")
    print(stdout.read().decode())
    print(stderr.read().decode())
    
    # Kill all gunicorn again
    stdin, stdout, stderr = ssh.exec_command(f"echo '{PASS}' | sudo -S killall -9 gunicorn 2>/dev/null || true")
    print("\nKilled all Gunicorn processes")
    
    # Start our new instance
    stdin, stdout, stderr = ssh.exec_command("cd ~/vizhi && nohup .venv/bin/gunicorn --worker-class sync --workers 4 --bind 0.0.0.0:5000 --timeout 300 --access-logfile - --error-logfile - coreai.app:app > gunicorn.log 2>&1 &")
    print("\nStarted new Gunicorn instance")
    
    ssh.close()
    print("\n✅ Done! Please wait 5 seconds and test the server.")
except Exception as e:
    print(f"Error: {e}")
