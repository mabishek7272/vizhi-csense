import paramiko

HOST = "103.118.158.161"
PORT = 18755
USER = "ubuntu"
PASS = "v9BJKpley8tdFA"

def check():
    print(f"Connecting to {HOST}:{PORT}...")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HOST, port=PORT, username=USER, password=PASS)
    
    cmd = "ls -R ~/vizhi/coreai/client/dist"
    print(f"Running: {cmd}")
    stdin, stdout, stderr = ssh.exec_command(cmd)
    print(stdout.read().decode())
    print(stderr.read().decode())
    ssh.close()

if __name__ == "__main__":
    check()
