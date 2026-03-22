#!/usr/bin/env python3
import paramiko
import sys

HOST = "103.118.158.161"
PORT = 18755
USER = "ubuntu"
PASS = "v9BJKpley8tdFA"

try:
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HOST, port=PORT, username=USER, password=PASS)
    
    # Check DIST_DIR on server
    stdin, stdout, stderr = ssh.exec_command(
        "cd ~/vizhi && .venv/bin/python3 -c \"from coreai.app import DIST_DIR; import os; print(f'DIST_DIR: {DIST_DIR}'); print(f'Exists: {os.path.exists(DIST_DIR)}'); print(f'Contents: {os.listdir(DIST_DIR) if os.path.exists(DIST_DIR) else \\\"N/A\\\"}')\""
    )
    
    print("=== Server DIST_DIR Check ===")
    print(stdout.read().decode())
    err = stderr.read().decode()
    if err:
        print("STDERR:", err)
    
    ssh.close()
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)
