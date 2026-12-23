import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.python_service.app import app as flask_app  # noqa: E402


def app(environ, start_response):
    # Vercel splits the URL into SCRIPT_NAME and PATH_INFO.
    # Since Flask routes include '/api', recombine them before dispatching.
    script_name = environ.get("SCRIPT_NAME", "")
    path_info = environ.get("PATH_INFO", "")

    environ["PATH_INFO"] = script_name + path_info
    environ["SCRIPT_NAME"] = ""

    return flask_app(environ, start_response)
