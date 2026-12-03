"""
tests/conftest.py – pytest fixtures shared across the test suite.
"""
import os
import pytest

# Force demo mode and in-memory SQLite for all tests
os.environ["LANWATCH_DEMO_MODE"] = "true"
os.environ["FLASK_ENV"] = "development"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"


@pytest.fixture(scope="session")
def app():
    """Create the Flask application configured for testing."""
    from app import create_app

    _app = create_app("development")
    _app.config["TESTING"] = True
    _app.config["WTF_CSRF_ENABLED"] = False
    _app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    _app.config["DEMO_MODE"] = True

    with _app.app_context():
        from app.extensions import db
        db.create_all()
        yield _app
        db.drop_all()


@pytest.fixture()
def client(app):
    """HTTP test client."""
    return app.test_client()


@pytest.fixture()
def db_session(app):
    """Database session for setup/teardown in tests."""
    from app.extensions import db

    with app.app_context():
        yield db
        db.session.rollback()


@pytest.fixture()
def registered_user(client, app):
    """Create and return a test user (idempotent), logged in."""
    with app.app_context():
        from app.extensions import db
        from app.models import User

        # Use a unique username per test run to avoid UNIQUE constraint errors
        # when the session-scoped in-memory DB already has this user from a
        # previous test.
        user = User.query.filter_by(username="testuser").first()
        if user is None:
            user = User(username="testuser", email="test@example.com", is_admin=True)
            user.set_password("password123")
            user.consent_given = True
            db.session.add(user)
            db.session.commit()

    # Log in via test client
    client.post("/auth/login", data={"username": "testuser", "password": "password123"})
    return user
