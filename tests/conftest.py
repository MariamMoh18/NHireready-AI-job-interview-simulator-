import os
import tempfile

# Isolate tests from the real database (instance/app.db). A throwaway sqlite
# file is used; this MUST be set before the app's config is loaded, because
# Flask-SQLAlchemy captures the URI at init time (updating app.config later
# does NOT rebind the engine).
_TEST_DB = os.path.join(tempfile.gettempdir(), "hire_ready_test.db").replace("\\", "/")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_TEST_DB}")

import pytest
from app import create_app
from flask_jwt_extended import create_access_token
from app.models import db, User


@pytest.fixture(scope="function")
def app():
    app = create_app()

    app.config.update(
        TESTING=True,
        JWT_SECRET_KEY="super-secret-jwt-key-for-testing-123",
        JWT_TOKEN_LOCATION=["headers"],
    )

    with app.app_context():
        # Clean slate each test — clears any rows left by a prior (possibly
        # crashed) run so tests don't collide on unique constraints.
        db.drop_all()
        db.create_all()

        yield app

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def test_user(app):
    with app.app_context():
        user = User(
            name="Test User",
            email="test@example.com",
            password_hash="hashed-password",
            experience_level="beginner"
        )

        db.session.add(user)
        db.session.commit()

        # STORE ID BEFORE SESSION CLOSES
        user_id = user.id

        # OPTIONAL: refresh object
        db.session.refresh(user)

        return {
            "id": user_id,
            "email": user.email
        }


@pytest.fixture
def auth_headers(app, test_user):
    with app.app_context():
        access_token = create_access_token(
            identity=str(test_user["id"])
        )

        return {
            "Authorization": f"Bearer {access_token}"
        }
