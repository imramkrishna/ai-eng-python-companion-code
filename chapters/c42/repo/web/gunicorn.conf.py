"""Gunicorn settings for the Atlas web container (read automatically from CWD)."""

import multiprocessing
import os

bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"
# ASGI: gunicorn manages processes, uvicorn runs the event loop inside each one.
worker_class = "uvicorn_worker.UvicornWorker"
default_workers = min(multiprocessing.cpu_count() * 2, 8)
workers = int(os.environ.get("WEB_CONCURRENCY", default_workers))
timeout = 60  # kill a worker stuck for 60 s; streamed answers send bytes sooner
graceful_timeout = 30  # on SIGTERM, let in-flight requests finish
keepalive = 5
max_requests = 1000  # recycle workers to contain slow memory leaks
max_requests_jitter = 100
accesslog = "-"  # stdout: the container runtime collects logs
errorlog = "-"
forwarded_allow_ips = os.environ.get("FORWARDED_ALLOW_IPS", "127.0.0.1")
