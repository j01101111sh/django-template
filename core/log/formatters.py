"""The JSON log format."""

import json
import logging
from datetime import UTC, datetime
from typing import override

from core.log.context import NO_REQUEST_ID
from core.log.filters import record_extras


class JsonFormatter(logging.Formatter):
    """Format each record as one line of JSON.

    Extras are included when they are plain values. Others, such as the request
    Django attaches, do not serialize and may hold secrets.
    """

    @override
    def format(self, record: logging.LogRecord) -> str:
        """Return ``record`` as a JSON object."""
        payload: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": getattr(record, "request_id", NO_REQUEST_ID),
            "message": record.getMessage(),
        }
        if bool(record.exc_info) and not bool(record.exc_text):
            record.exc_text = self.formatException(record.exc_info)
        if bool(record.exc_text):
            payload["exception"] = record.exc_text
        if bool(record.stack_info):
            payload["stack"] = self.formatStack(record.stack_info)
        for key, value in record_extras(record).items():
            if value is None or isinstance(value, str | int | float):
                payload.setdefault(key, value)
        return json.dumps(payload, ensure_ascii=False)
