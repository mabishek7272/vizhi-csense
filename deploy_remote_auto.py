import paramiko
import os
import time

HOST = "103.118.158.161"
PORT = 18755
USER = "ubuntu"
PASS = "v9BJKpley8tdFA"
LOCAL_FILE = "vfocus_deploy.tar.gz"
REMOTE_FILE = "/tmp/vfocus_deploy.tar.gz"

def deploy():
    print(f"Connecting to {HOST}:{PORT}...")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HOST, port=PORT, username=USER, password=PASS)
    print("Connected.")

    # Upload File
    sftp = ssh.open_sftp()
    print(f"Uploading {LOCAL_FILE} to {REMOTE_FILE}...")
    sftp.put(LOCAL_FILE, REMOTE_FILE)
    sftp.close()
    print("Upload complete.")

    # Setup Commands
    commands = [
        # Stop Server (Force Kill ALL Gunicorn processes with SUDO)
        f"echo '{PASS}' | sudo -S killall -9 gunicorn 2>/dev/null || true",
        # CLEANUP: Delete old folder to remove conflicts
        "rm -rf ~/vizhi",
        
        # Install System Deps (Echo password to sudo)
        f"echo '{PASS}' | sudo -S apt-get update",
        f"echo '{PASS}' | sudo -S apt-get install -y python3-pip python3-venv ffmpeg libsm6 libxext6 reportlab",
        # Setup Dir
        "mkdir -p ~/vizhi",
        # Extract
        f"tar -xzf {REMOTE_FILE} -C ~/vizhi",
        # Setup Environment & Run
        "cd ~/vizhi && python3 -m venv .venv",
        "cd ~/vizhi && .venv/bin/pip install --upgrade pip",
        "cd ~/vizhi && .venv/bin/pip install -r requirements.txt",
        
        # Start Server
        "cd ~/vizhi && .venv/bin/gunicorn --worker-class sync --workers 1 --bind 0.0.0.0:5000 --daemon wsgi:app"
    ]

    for cmd in commands:
        print(f"Running: {cmd[:50]}...")
        stdin, stdout, stderr = ssh.exec_command(cmd)
        exit_status = stdout.channel.recv_exit_status()
        
        # Read output if needed
        out = stdout.read().decode().strip()
        err = stderr.read().decode().strip()
        
        if exit_status != 0:
            print(f"Error executing command: {cmd}")
            print(f"Error output: {err}")
            # Non-fatal for pkill, fatal for others? 
            # We'll continue but log it.
        else:
            print("Success")

    print("Deployment Configured and Started.")
    ssh.close()

if __name__ == "__main__":
    deploy()
