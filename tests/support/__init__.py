"""Prism 测试支持包。

测试期间把失败日志重定向到临时目录，避免写入真实的用户缓存目录。
"""
import atexit
import os
import shutil
import tempfile

if "PRISM_FAILURE_LOG_DIR" not in os.environ:
    _failure_logs = tempfile.mkdtemp(prefix="prism-test-failure-logs-")
    os.environ["PRISM_FAILURE_LOG_DIR"] = _failure_logs
    atexit.register(shutil.rmtree, _failure_logs, ignore_errors=True)
