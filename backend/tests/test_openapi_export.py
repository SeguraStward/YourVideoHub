import json

import pytest

from app.openapi_export import main


def test_export_prints_openapi_schema_with_health_route(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main()

    schema = json.loads(capsys.readouterr().out)
    assert schema["info"]["title"] == "YourVideoHub"
    assert "/api/health" in schema["paths"]
