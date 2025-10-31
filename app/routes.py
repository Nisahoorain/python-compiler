from __future__ import annotations

import io
import time
import contextlib
import signal
from dataclasses import dataclass
from typing import Any, Dict

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask import current_app

from . import db
from .models import Submission

main_bp = Blueprint("main", __name__)


@dataclass
class ExecutionResult:
    output: str
    error: str | None
    runtime_ms: int


class TimeoutException(Exception):
    pass


def _timeout_handler(signum, frame):  # type: ignore[no-untyped-def]
    raise TimeoutException("Execution timed out")


# Whitelisted standard modules users can import
ALLOWED_MODULES = {
    "math", "cmath", "random", "statistics",
    "itertools", "functools", "collections",
    "decimal", "fractions",
    "datetime", "re", "string",
    "heapq", "bisect", "array",
    "typing", "json", "uuid", "time",
}


def make_safe_import():
    real_import = __import__

    def safe_import(name, globals=None, locals=None, fromlist=(), level=0):  # type: ignore[no-untyped-def]
        root = name.split(".")[0]
        if root not in ALLOWED_MODULES:
            raise ImportError(f"Import not allowed: {name}")
        return real_import(name, globals, locals, fromlist, level)

    return safe_import


@main_bp.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        code = (request.form.get("code") or "").strip()
        if not code:
            flash("Please enter some Python code.", "warning")
            return redirect(url_for("main.index"))

        result = execute_python_safely(code, current_app.config.get("EXECUTION_TIMEOUT_SECONDS", 3))

        submission = Submission(code=code, output=result.output, error=result.error)
        db.session.add(submission)
        db.session.commit()

        return render_template("index.html", code=code, result=result)

    # GET
    return render_template("index.html", code="", result=None)


@main_bp.route("/history")
def history():
    submissions = Submission.query.order_by(Submission.created_at.desc()).limit(50).all()
    return render_template("history.html", submissions=submissions)


@main_bp.route("/history/clear", methods=["POST"])
def clear_history():
    db.session.query(Submission).delete()
    db.session.commit()
    flash("History cleared.", "info")
    return redirect(url_for("main.history"))


@main_bp.route("/api/run", methods=["POST"])
def api_run():
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip()
    if not code:
        return jsonify({"error": "No code provided."}), 400

    result = execute_python_safely(code, current_app.config.get("EXECUTION_TIMEOUT_SECONDS", 3))

    submission = Submission(code=code, output=result.output, error=result.error)
    db.session.add(submission)
    db.session.commit()

    return jsonify({
        "output": result.output,
        "error": result.error,
        "runtime_ms": result.runtime_ms,
    })


# Minimal sandbox: restrict builtins, capture stdout, enforce a short timeout, and limit output size.
# This remains insufficient for hostile untrusted code in production; use proper sandboxing.

def execute_python_safely(code: str, timeout_seconds: int) -> ExecutionResult:
    safe_import = make_safe_import()

    safe_builtins: Dict[str, Any] = {
        "__builtins__": {
            "print": print,
            "range": range,
            "len": len,
            "sum": sum,
            "min": min,
            "max": max,
            "abs": abs,
            "__import__": safe_import,
        }
    }

    stdout_buffer = io.StringIO()

    start = time.perf_counter()
    try:
        if hasattr(signal, "SIGALRM"):
            signal.signal(signal.SIGALRM, _timeout_handler)
            signal.alarm(timeout_seconds)

        with contextlib.redirect_stdout(stdout_buffer):
            try:
                compiled = compile(code, "<user_code>", "exec")
                exec(compiled, safe_builtins, {})
                error_msg = None
            except TimeoutException as te:  # pragma: no cover
                error_msg = str(te)
            except Exception as ex:  # noqa: BLE001
                error_msg = f"{type(ex).__name__}: {ex}"
    finally:
        if hasattr(signal, "SIGALRM"):
            signal.alarm(0)

    runtime_ms = int((time.perf_counter() - start) * 1000)

    output_text = stdout_buffer.getvalue()

    # Limit output to avoid excessive payloads
    max_len = 10000
    if len(output_text) > max_len:
        output_text = output_text[:max_len] + "\n... (output truncated)"

    return ExecutionResult(output=output_text, error=error_msg, runtime_ms=runtime_ms)
