"""`GET /api/v1/health`: sonda de salud sin autenticacion (healthcheck del contenedor)."""

from sqlalchemy.exc import OperationalError

from app.core.database import get_session
from app.main import app


class UnreachableSession:
    async def execute(self, *_args, **_kwargs):
        raise OperationalError("SELECT 1", {}, ConnectionRefusedError("down"))


async def test_health_returns_ok_without_authentication(client) -> None:
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


async def test_health_returns_503_with_project_error_shape_when_database_is_down(
    client,
) -> None:
    async def override_unreachable_session():
        yield UnreachableSession()

    previous_override = app.dependency_overrides[get_session]
    app.dependency_overrides[get_session] = override_unreachable_session
    try:
        response = await client.get("/api/v1/health")
    finally:
        app.dependency_overrides[get_session] = previous_override

    assert response.status_code == 503
    body = response.json()
    assert body["code"] == "database_unavailable"
    assert body["message"] == "La base de datos no está disponible"
    assert set(body) == {"code", "message", "details"}


def test_openapi_declares_health_503_as_error_response() -> None:
    operation = app.openapi()["paths"]["/api/v1/health"]["get"]

    response = operation["responses"]["503"]
    schema = response["content"]["application/json"]["schema"]
    assert schema["$ref"].endswith("/ErrorResponse")
    assert "database_unavailable" in response["description"]
