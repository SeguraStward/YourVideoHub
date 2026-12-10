"""Print the OpenAPI schema; the frontend generates its API types from it.

Usage: ``uv run python -m app.openapi_export > ../frontend/src/api/openapi.json``
"""

import json

from app.config import Settings
from app.main import create_app


def main() -> None:
    schema = create_app(Settings(static_dir=None)).openapi()
    print(json.dumps(schema, indent=2, sort_keys=True))  # noqa: T201


if __name__ == "__main__":
    main()
