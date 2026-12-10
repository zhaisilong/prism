"""Prism test support package.

During tests, failure logs are redirected to a temporary directory so the real
user cache directory is never written.
"""
import atexit
import os
import shutil
import tempfile

if "PRISM_FAILURE_LOG_DIR" not in os.environ:
    _failure_logs = tempfile.mkdtemp(prefix="prism-test-failure-logs-")
    os.environ["PRISM_FAILURE_LOG_DIR"] = _failure_logs
    atexit.register(shutil.rmtree, _failure_logs, ignore_errors=True)
