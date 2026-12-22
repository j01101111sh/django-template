"""Exit with 0 if the web server in this container answers /healthz, else with 1.

The Dockerfile's HEALTHCHECK runs this. The image has no curl.
"""

import os
import sys
from http import HTTPStatus
from http.client import HTTPConnection, HTTPException


def is_healthy(port: int) -> bool:
    """Return whether ``/healthz`` on this machine answers 200."""
    # Unlike urllib, http.client ignores proxy variables such as HTTP_PROXY.
    connection = HTTPConnection("127.0.0.1", port, timeout=4)
    try:
        connection.request("GET", "/healthz")
        return connection.getresponse().status == HTTPStatus.OK
    except OSError, HTTPException:
        return False
    finally:
        connection.close()


if __name__ == "__main__":
    # The same default as the start script in the Dockerfile.
    sys.exit(0 if is_healthy(int(os.environ.get("PORT") or 8000)) else 1)
