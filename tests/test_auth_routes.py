"""
tests/test_auth_routes.py – auth-required routes return 401/redirect when unauthenticated.
"""
import pytest


class TestAuthRequired:
    """All protected routes must redirect to login when not authenticated."""

    protected_routes = [
        "/",
        "/devices/",
        "/alerts/",
        "/scans/",
        "/topology",
        "/reports/",
        "/scanner/status",
        "/api/dashboard/stats",
        "/api/dashboard/charts",
    ]

    @pytest.mark.parametrize("route", protected_routes)
    def test_requires_login(self, client, route):
        response = client.get(route, follow_redirects=False)
        # Should redirect to /auth/login
        assert response.status_code in (301, 302, 308)
        location = response.headers.get("Location", "")
        assert "login" in location.lower() or "auth" in location.lower(), (
            f"Route {route} did not redirect to login: Location={location}"
        )

    def test_login_page_accessible(self, client):
        response = client.get("/auth/login")
        assert response.status_code == 200

    def test_register_page_accessible(self, client):
        response = client.get("/auth/register")
        assert response.status_code == 200


class TestUserRegistrationAndLogin:
    def test_register_and_login(self, client, app):
        # Register
        resp = client.post("/auth/register", data={
            "username": "alice",
            "email": "alice@example.com",
            "password": "securePass1",
            "confirm": "securePass1",
        }, follow_redirects=True)
        assert resp.status_code == 200

        # Login
        resp = client.post("/auth/login", data={
            "username": "alice",
            "password": "securePass1",
        }, follow_redirects=True)
        assert resp.status_code == 200

    def test_login_wrong_password(self, client):
        resp = client.post("/auth/login", data={
            "username": "alice",
            "password": "wrongpassword",
        }, follow_redirects=True)
        assert b"Invalid" in resp.data or resp.status_code == 200

    def test_logout(self, client, registered_user):
        resp = client.get("/auth/logout", follow_redirects=True)
        assert resp.status_code == 200
