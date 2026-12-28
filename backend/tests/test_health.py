from fastapi.testclient import TestClient

from app.core.config import Settings
from main import app

client = TestClient(app)


def test_home_returns_welcome_message():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to Stylemate!"}


def test_health_returns_healthy():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_cors_allows_configured_origin():
    response = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_blocks_unconfigured_origin():
    response = client.get("/health", headers={"Origin": "https://evil.example.com"})
    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


def test_settings_parses_comma_separated_origins():
    cfg = Settings(
        _env_file=None,
        allowed_origins="http://localhost:5173, https://stylemate.vercel.app , ",
    )
    assert cfg.allowed_origins_list == [
        "http://localhost:5173",
        "https://stylemate.vercel.app",
    ]
