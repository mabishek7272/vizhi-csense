import multiprocessing
import os

# Server socket
bind = "0.0.0.0:5000"
backlog = 2048

# Worker processes (match CPU cores)
workers = 4
worker_class = "sync"
worker_connections = 1000
timeout = 300  # 5 minutes for AI processing
keepalive = 5

# Logging
accesslog = "/var/log/vfocusai/access.log"
errorlog = "/var/log/vfocusai/error.log"
loglevel = "info"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Process naming
proc_name = "vfocusai"

# Server mechanics
daemon = False
pidfile = "/var/run/vfocusai/vfocusai.pid"
umask = 0
user = "www-data"
group = "www-data"

# SSL (if using)
# keyfile = "/etc/ssl/private/vfocusai.key"
# certfile = "/etc/ssl/certs/vfocusai.crt"

# Preload app for better performance
preload_app = True

# Restart workers after this many requests (prevent memory leaks)
max_requests = 1000
max_requests_jitter = 50

# Worker tmp directory
worker_tmp_dir = "/dev/shm"
