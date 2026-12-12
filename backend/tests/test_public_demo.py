import os
from types import SimpleNamespace
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

# Configure the public demo before importing its application.
os.environ["DEMO_MODE"] = "true"
os.environ["DEMO_DATABASE_URL"] = (
    "postgresql+psycopg://demo:demo@invoice-demo-test.neon.tech:5432/invoice_agent_demo"
)
os.environ["DEMO_DATABASE_ALLOWED_HOST"] = "invoice-demo-test.neon.tech"
os.environ["DEMO_FRONTEND_ALLOWED_HOST"] = "demo.example.com"
os.environ["DEMO_JWT_SECRET_KEY"] = (
    "temporary-test-only-secret-key-32chars-minimum"
)
os.environ["DEMO_USER_EMAIL"] = "demo.viewer@example.com"
os.environ["DEMO_FRONTEND_URL"] = "https://demo.example.com"

from demo_app.main import app
from app.database.connection import get_db
from app.models.user import User
from demo_app.routes import auth as auth_routes


class MockQuery:
    def __init__(self, user):
        self.user = user

    def filter(self, *criteria):
        return self

    def first(self):
        return self.user


class MockDatabase:
    def __init__(self, user):
        self.user = user
        self.queried_model = None

    def query(self, model):
        self.queried_model = model
        return MockQuery(self.user)


@pytest.fixture
def client_factory():
    clients = []

    def create_client(user):
        db = MockDatabase(user)

        def override_get_db():
            yield db

        app.dependency_overrides[get_db] = override_get_db

        client = TestClient(app)
        clients.append(client)

        return client, db

    yield create_client

    for client in clients:
        client.close()

    app.dependency_overrides.clear()


def make_demo_user(
    user_id=10,
    role="viewer",
    is_active=True,
    token_version=0,
):
    return SimpleNamespace(
        id=user_id,
        email="demo.viewer@example.com",
        role=role,
        is_active=is_active,
        token_version=token_version,
    )


def test_demo_session_issues_viewer_token(client_factory, monkeypatch):
    user = make_demo_user(user_id=25, token_version=3)
    client, db = client_factory(user)

    captured_arguments = {}

    def mock_create_access_token(**kwargs):
        captured_arguments.update(kwargs)
        return "mock-demo-token", 900

    monkeypatch.setattr(
        auth_routes,
        "create_access_token",
        mock_create_access_token,
    )

    response = client.post(
        "/api/v1/auth/demo-session",
        json={"email": "attacker@example.com", "role": "admin"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "access_token": "mock-demo-token",
        "token_type": "bearer",
        "expires_in": 900,
    }

    assert captured_arguments == {
        "user_id": 25,
        "role": "viewer",
        "token_version": 3,
    }

    assert db.queried_model is User


@pytest.mark.parametrize(
    "user",
    [
        None,
        make_demo_user(is_active=False),
        make_demo_user(role="admin"),
        make_demo_user(role="finance_reviewer"),
    ],
    ids=[
        "missing-user",
        "inactive-user",
        "admin-user",
        "finance-reviewer-user",
    ],
)
def test_demo_session_rejects_invalid_demo_user(
    client_factory,
    monkeypatch,
    user,
):
    client, _ = client_factory(user)

    def unexpected_token_creation(**kwargs):
        pytest.fail("A token must not be issued for an invalid demo user.")

    monkeypatch.setattr(
        auth_routes,
        "create_access_token",
        unexpected_token_creation,
    )

    response = client.post("/api/v1/auth/demo-session")

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "The public demo is temporarily unavailable."
    )

# Isolated role authorization tests.
from fastapi import Depends, FastAPI, HTTPException
from app.core.dependencies import get_current_user, require_roles


def create_role_test_client(user):
    role_app = FastAPI()

    @role_app.get("/protected")
    def protected_route(
        current_user=Depends(require_roles("viewer")),
    ):
        return {
            "user_id": current_user.id,
            "role": current_user.role,
        }

    def override_current_user():
        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Authentication required.",
            )
        return user

    role_app.dependency_overrides[get_current_user] = override_current_user

    return TestClient(role_app)


def test_viewer_can_access_viewer_endpoint():
    user = make_demo_user(user_id=10, role="viewer")
    client = create_role_test_client(user)

    try:
        response = client.get("/protected")

        assert response.status_code == 200
        assert response.json() == {
            "user_id": 10,
            "role": "viewer",
        }
    finally:
        client.close()


@pytest.mark.parametrize(
    "role",
    ["admin", "finance_reviewer"],
)
def test_non_viewer_roles_are_rejected(role):
    user = make_demo_user(user_id=20, role=role)
    client = create_role_test_client(user)

    try:
        response = client.get("/protected")

        assert response.status_code == 403
        assert response.json()["detail"] == (
            "You do not have permission to perform this action."
        )
    finally:
        client.close()


def test_unauthenticated_user_is_rejected():
    client = create_role_test_client(None)

    try:
        response = client.get("/protected")

        assert response.status_code == 401
    finally:
        client.close()

# Actual JWT authentication tests.
from datetime import datetime, timedelta, timezone

from jose import jwt
from app.core.config import settings
from app.core.security import create_access_token


def create_jwt_test_client(user):
    test_app = FastAPI()

    @test_app.get("/authenticated")
    def authenticated_route(
        current_user=Depends(get_current_user),
    ):
        return {
            "user_id": current_user.id,
            "role": current_user.role,
        }

    db = MockDatabase(user)

    def override_get_db():
        yield db

    test_app.dependency_overrides[get_db] = override_get_db

    return TestClient(test_app)


def test_valid_viewer_jwt_is_accepted(monkeypatch):
    monkeypatch.setattr(settings, "JWT_ACCESS_TOKEN_EXPIRE_MINUTES", 15)

    user = make_demo_user(user_id=31, role="viewer", token_version=2)
    client = create_jwt_test_client(user)

    token, expires_in = create_access_token(
        user_id=31,
        role="viewer",
        token_version=2,
    )

    try:
        response = client.get(
            "/authenticated",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        assert response.json() == {
            "user_id": 31,
            "role": "viewer",
        }
        assert expires_in == 900
    finally:
        client.close()


def test_invalid_jwt_is_rejected():
    client = create_jwt_test_client(
        make_demo_user(user_id=32)
    )

    try:
        response = client.get(
            "/authenticated",
            headers={"Authorization": "Bearer invalid-token"},
        )

        assert response.status_code == 401
    finally:
        client.close()


def test_expired_jwt_is_rejected():
    user = make_demo_user(user_id=33)
    client = create_jwt_test_client(user)

    expired_time = datetime.now(timezone.utc) - timedelta(minutes=5)

    token = jwt.encode(
        {
            "sub": "33",
            "role": "viewer",
            "tv": 0,
            "iat": expired_time - timedelta(minutes=5),
            "exp": expired_time,
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    try:
        response = client.get(
            "/authenticated",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 401
    finally:
        client.close()


def test_outdated_token_version_is_rejected():
    user = make_demo_user(user_id=34, token_version=3)
    client = create_jwt_test_client(user)

    token, _ = create_access_token(
        user_id=34,
        role="viewer",
        token_version=2,
    )

    try:
        response = client.get(
            "/authenticated",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 401
    finally:
        client.close()


def test_inactive_user_with_valid_jwt_is_rejected():
    user = make_demo_user(
        user_id=35,
        role="viewer",
        is_active=False,
        token_version=0,
    )
    client = create_jwt_test_client(user)

    token, _ = create_access_token(
        user_id=35,
        role="viewer",
        token_version=0,
    )

    try:
        response = client.get(
            "/authenticated",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 401
    finally:
        client.close()


# Public demo risk route tests.
from demo_app.routes import risk as risk_routes


def make_demo_auth_headers(user):
    token, _ = create_access_token(
        user_id=user.id,
        role=user.role,
        token_version=user.token_version,
    )
    return {"Authorization": f"Bearer {token}"}


def test_risk_route_rejects_unauthenticated_request(client_factory):
    client, _ = client_factory(
        make_demo_user(user_id=41, role="viewer")
    )

    response = client.get(
        "/api/v1/demo/invoices/DEMO-INV-001/risk"
    )

    assert response.status_code == 401


def test_risk_route_rejects_admin_user(client_factory):
    user = make_demo_user(user_id=42, role="admin")
    client, _ = client_factory(user)

    response = client.get(
        "/api/v1/demo/invoices/DEMO-INV-001/risk",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 403


def test_risk_route_rejects_unknown_invoice_reference(
    client_factory,
    monkeypatch,
):
    user = make_demo_user(user_id=43, role="viewer")
    client, db = client_factory(user)

    monkeypatch.setattr(
        risk_routes,
        "get_demo_invoice_id_map",
        lambda session: {},
    )

    response = client.get(
        "/api/v1/demo/invoices/UNKNOWN-REF/risk",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Demo invoice not found."


def test_viewer_receives_sanitized_demo_risk_response(
    client_factory,
    monkeypatch,
):
    user = make_demo_user(user_id=44, role="viewer")
    client, db = client_factory(user)

    monkeypatch.setattr(
        risk_routes,
        "get_demo_invoice_id_map",
        lambda session: {"DEMO-INV-001": 123},
    )

    captured_arguments = {}

    def mock_analyze_demo_invoice_risk(
        db,
        invoice_id,
        public_reference,
    ):
        captured_arguments.update({
            "invoice_id": invoice_id,
            "public_reference": public_reference,
        })

        return {
            "reference": "DEMO-INV-001",
            "score": 72.5,
            "vendor_risk_score": 65.0,
            "invoice_anomaly_score": 77.5,
            "risk_level": "high",
            "scoring_breakdown": {
                "vendor_risk": {
                    "score": 65.0,
                    "weight": 0.4,
                    "weighted_contribution": 26.0,
                },
                "invoice_anomaly": {
                    "score": 77.5,
                    "weight": 0.6,
                    "weighted_contribution": 46.5,
                },
                "formula": "0.40 * vendor risk + 0.60 * invoice anomaly",
            },
            "risk_factors": [
                "Invoice contains indicators requiring human review."
            ],
            "fraud_confirmed": False,
            "automatic_decision": False,
            "disclaimer": (
                "Risk indicators are not proof of fraud. "
                "Human review is required."
            ),
        }

    monkeypatch.setattr(
        risk_routes,
        "analyze_demo_invoice_risk",
        mock_analyze_demo_invoice_risk,
    )

    response = client.get(
        "/api/v1/demo/invoices/DEMO-INV-001/risk",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 200

    result = response.json()

    assert result["reference"] == "DEMO-INV-001"
    assert result["score"] == 72.5
    assert result["risk_level"] == "high"
    assert result["fraud_confirmed"] is False
    assert result["automatic_decision"] is False

    assert result["scoring_breakdown"]["vendor_risk"]["score"] == 65.0
    assert result["scoring_breakdown"]["invoice_anomaly"]["score"] == 77.5

    assert captured_arguments == {
        "invoice_id": 123,
        "public_reference": "DEMO-INV-001",
    }

    assert "invoice_id" not in result
    assert "user_id" not in result
    assert "storage_key" not in result

# Public risk-factor sanitization tests.
from demo_app.services import risk as risk_service


def test_risk_factor_sanitizer_returns_only_allowlisted_messages():
    vendor_risk = {
        "risk_indicators": [
            {"type": "vendor_approval"},
            {"type": "unknown_internal_code"},
            {"type": "duplicate_invoices"},
            {"type": "vendor_approval"},
            "invalid-entry",
            None,
        ],
    }

    invoice_anomaly = {
        "findings": [
            {"code": "UNUSUALLY_HIGH_AMOUNT"},
            {"code": "UNKNOWN_CODE", "message": "Internal database error"},
            {"code": "ARITHMETIC_VALIDATION_FAILED"},
            {"code": "UNUSUALLY_HIGH_AMOUNT"},
            None,
        ],
    }

    result = risk_service._sanitize_risk_factors(
        vendor_risk,
        invoice_anomaly,
    )

    assert result == [
        risk_service.VENDOR_FACTOR_MESSAGES["vendor_approval"],
        risk_service.VENDOR_FACTOR_MESSAGES["duplicate_invoices"],
        risk_service.INVOICE_FACTOR_MESSAGES["UNUSUALLY_HIGH_AMOUNT"],
        risk_service.INVOICE_FACTOR_MESSAGES["ARITHMETIC_VALIDATION_FAILED"],
    ]

    assert "Internal database error" not in result
    assert "unknown_internal_code" not in result
    assert len(result) == len(set(result))


def test_risk_factor_sanitizer_ignores_untrusted_values():
    vendor_risk = {
        "risk_indicators": [
            {"type": "vendor_approval", "message": "SECRET: internal details"},
            {"type": ["unexpected", "list"]},
            {"type": None},
            123,
        ],
    }

    invoice_anomaly = {
        "findings": [
            {"code": "DUPLICATE_INVOICE", "details": "PRIVATE INVOICE DATA"},
            {"code": {"unexpected": "object"}},
            "invalid-entry",
        ],
    }

    result = risk_service._sanitize_risk_factors(
        vendor_risk,
        invoice_anomaly,
    )

    assert result == [
        risk_service.VENDOR_FACTOR_MESSAGES["vendor_approval"],
        risk_service.INVOICE_FACTOR_MESSAGES["DUPLICATE_INVOICE"],
    ]

    assert all("SECRET" not in message for message in result)
    assert all("PRIVATE" not in message for message in result)


def test_risk_factor_sanitizer_handles_empty_and_missing_data():
    assert risk_service._sanitize_risk_factors({}, {}) == []

    assert risk_service._sanitize_risk_factors(
        {"risk_indicators": []},
        {"findings": []},
    ) == []

# Public demo summary route tests.
from demo_app.routes import summary as summary_routes


def test_summary_route_rejects_unauthenticated_request(client_factory):
    client, _ = client_factory(
        make_demo_user(user_id=51, role="viewer")
    )

    response = client.get("/api/v1/demo/summary")

    assert response.status_code == 401


def test_summary_route_rejects_admin_user(client_factory):
    user = make_demo_user(user_id=52, role="admin")
    client, _ = client_factory(user)

    response = client.get(
        "/api/v1/demo/summary",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 403


def test_viewer_receives_demo_summary(client_factory, monkeypatch):
    user = make_demo_user(user_id=53, role="viewer")
    client, db = client_factory(user)

    query_results = iter([
        5,                  # Total invoices
        3,                  # Total vendors
        2,                  # Pending invoices
        2,                  # Approved invoices
        1,                  # Rejected invoices
        Decimal("1250.00"), # Total invoice value
    ])

    class SummaryMockQuery:
        def __init__(self, result):
            self.result = result

        def filter(self, *criteria):
            return self

        def scalar(self):
            return self.result

    original_query = db.query

    def mock_summary_query(expression):
        if expression is User:
            return original_query(expression)

        return SummaryMockQuery(next(query_results))

    monkeypatch.setattr(db, "query", mock_summary_query)

    response = client.get(
        "/api/v1/demo/summary",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json() == {
        "total_invoices": 5,
        "total_vendors": 3,
        "pending_invoices": 2,
        "approved_invoices": 2,
        "rejected_invoices": 1,
        "total_invoice_value": "1250.00",
        "currency": "INR",
    }

    assert "id" not in response.json()
    assert "email" not in response.json()
    assert "storage_key" not in response.json()


# Public demo invoice route tests.
from datetime import date

from app.models.invoice import Invoice
from demo_app.routes import invoices as invoice_routes


def make_demo_invoice(invoice_id=101):
    return SimpleNamespace(
        id=invoice_id,
        invoice_number="SECRET-INVOICE-001",
        vendor_id=501,
        invoice_date=date(2026, 12, 1),
        currency="INR",
        subtotal=Decimal("1000.00"),
        tax_amount=Decimal("180.00"),
        total_amount=Decimal("1180.00"),
        status="pending",
        storage_key="PRIVATE-STORAGE-KEY",
        original_filename="PRIVATE-INVOICE.pdf",
        content_type="application/pdf",
        file_path="PRIVATE-PATH",
        extracted_text="PRIVATE-EXTRACTED-TEXT",
        extraction_confidence=Decimal("0.99"),
        validation_results={"private": "SECRET"},
        created_at=None,
        vendor=SimpleNamespace(
            id=501,
            vendor_name="Synthetic Vendor Ltd",
            is_approved=True,
            email="private@example.com",
            phone="9999999999",
        ),
        line_items=[
            SimpleNamespace(
                id=701,
                description="Office supplies",
                quantity=Decimal("2.000"),
                unit_price=Decimal("500.00"),
                amount=Decimal("1000.00"),
            )
        ],
    )


class InvoiceListMockQuery:
    def __init__(self, invoices):
        self.invoices = invoices
        self.skip_value = 0
        self.limit_value = 20

    def count(self):
        return len(self.invoices)

    def options(self, *args):
        return self

    def order_by(self, *args):
        return self

    def offset(self, value):
        self.skip_value = value
        return self

    def limit(self, value):
        self.limit_value = value
        return self

    def all(self):
        return self.invoices[
            self.skip_value:self.skip_value + self.limit_value
        ]


class InvoiceDetailMockQuery:
    def __init__(self, invoice):
        self.invoice = invoice

    def options(self, *args):
        return self

    def filter(self, *criteria):
        return self

    def first(self):
        return self.invoice


def test_demo_invoice_list_rejects_unauthenticated_request(client_factory):
    client, _ = client_factory(make_demo_user())

    response = client.get("/api/v1/demo/invoices")

    assert response.status_code == 401


def test_demo_invoice_list_rejects_admin_user(client_factory):
    user = make_demo_user(role="admin")
    client, _ = client_factory(user)

    response = client.get(
        "/api/v1/demo/invoices",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 403


def test_viewer_receives_sanitized_demo_invoice_list(
    client_factory,
    monkeypatch,
):
    user = make_demo_user()
    client, db = client_factory(user)

    invoices = [
        make_demo_invoice(101),
        make_demo_invoice(102),
    ]

    original_query = db.query

    def mock_query(model):
        if model is User:
            return original_query(model)

        if model is Invoice:
            return InvoiceListMockQuery(invoices)

        pytest.fail(f"Unexpected database query: {model}")

    monkeypatch.setattr(db, "query", mock_query)

    monkeypatch.setattr(
        invoice_routes,
        "get_demo_invoice_reference_map",
        lambda db: {
            101: "DEMO-INV-001",
            102: "DEMO-INV-002",
        },
    )

    response = client.get(
        "/api/v1/demo/invoices",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["invoices"]) == 2

    first_invoice = data["invoices"][0]

    assert first_invoice["reference"] == "DEMO-INV-001"
    assert first_invoice["vendor_name"] == "Synthetic Vendor Ltd"
    assert first_invoice["vendor_approved"] is True
    assert first_invoice["currency"] == "INR"
    assert first_invoice["total_amount"] == "1180.00"

    assert first_invoice["line_items"] == [
        {
            "description": "Office supplies",
            "quantity": "2.000",
            "unit_price": "500.00",
            "amount": "1000.00",
        }
    ]

    private_fields = {
        "id",
        "invoice_number",
        "vendor_id",
        "storage_key",
        "original_filename",
        "content_type",
        "file_path",
        "extracted_text",
        "extraction_confidence",
        "validation_results",
        "created_at",
        "email",
        "phone",
    }

    assert private_fields.isdisjoint(first_invoice.keys())
    assert "PRIVATE" not in response.text
    assert "SECRET" not in response.text


def test_demo_invoice_list_supports_pagination(
    client_factory,
    monkeypatch,
):
    user = make_demo_user()
    client, db = client_factory(user)

    invoices = [
        make_demo_invoice(101),
        make_demo_invoice(102),
        make_demo_invoice(103),
    ]

    original_query = db.query

    def mock_query(model):
        if model is User:
            return original_query(model)

        if model is Invoice:
            return InvoiceListMockQuery(invoices)

        pytest.fail(f"Unexpected database query: {model}")

    monkeypatch.setattr(db, "query", mock_query)

    monkeypatch.setattr(
        invoice_routes,
        "get_demo_invoice_reference_map",
        lambda db: {
            101: "DEMO-INV-001",
            102: "DEMO-INV-002",
            103: "DEMO-INV-003",
        },
    )

    response = client.get(
        "/api/v1/demo/invoices?skip=1&limit=1",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert len(response.json()["invoices"]) == 1
    assert response.json()["invoices"][0]["reference"] == "DEMO-INV-002"


@pytest.mark.parametrize(
    "query",
    [
        "?skip=-1",
        "?limit=0",
        "?limit=101",
    ],
)
def test_demo_invoice_list_rejects_invalid_pagination(
    client_factory,
    query,
):
    user = make_demo_user()
    client, _ = client_factory(user)

    response = client.get(
        f"/api/v1/demo/invoices{query}",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 422


def test_demo_invoice_detail_rejects_unauthenticated_request(
    client_factory,
):
    client, _ = client_factory(make_demo_user())

    response = client.get("/api/v1/demo/invoices/DEMO-INV-001")

    assert response.status_code == 401


def test_demo_invoice_detail_rejects_admin_user(client_factory):
    user = make_demo_user(role="admin")
    client, _ = client_factory(user)

    response = client.get(
        "/api/v1/demo/invoices/DEMO-INV-001",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 403


def test_viewer_receives_sanitized_demo_invoice_detail(
    client_factory,
    monkeypatch,
):
    user = make_demo_user()
    client, db = client_factory(user)

    invoice = make_demo_invoice(101)

    original_query = db.query

    def mock_query(model):
        if model is User:
            return original_query(model)

        if model is Invoice:
            return InvoiceDetailMockQuery(invoice)

        pytest.fail(f"Unexpected database query: {model}")

    monkeypatch.setattr(db, "query", mock_query)

    monkeypatch.setattr(
        invoice_routes,
        "get_demo_invoice_reference_map",
        lambda db: {101: "DEMO-INV-001"},
    )

    response = client.get(
        "/api/v1/demo/invoices/DEMO-INV-001",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["reference"] == "DEMO-INV-001"
    assert data["vendor_name"] == "Synthetic Vendor Ltd"
    assert data["total_amount"] == "1180.00"
    assert len(data["line_items"]) == 1

    assert "id" not in data
    assert "invoice_number" not in data
    assert "storage_key" not in data
    assert "extracted_text" not in data
    assert "validation_results" not in data
    assert "PRIVATE" not in response.text
    assert "SECRET" not in response.text


def test_demo_invoice_detail_returns_404_for_unknown_reference(
    client_factory,
    monkeypatch,
):
    user = make_demo_user()
    client, db = client_factory(user)

    original_query = db.query

    def mock_query(model):
        if model is User:
            return original_query(model)

        pytest.fail("Invoice query must not run for an unknown reference.")

    monkeypatch.setattr(db, "query", mock_query)

    monkeypatch.setattr(
        invoice_routes,
        "get_demo_invoice_reference_map",
        lambda db: {101: "DEMO-INV-001"},
    )

    response = client.get(
        "/api/v1/demo/invoices/UNKNOWN",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Demo invoice not found."


# Public demo vendor route tests.
from app.models import Vendor
from demo_app.routes import vendors as vendor_routes


def make_demo_vendor(vendor_id=501, invoice_count=1):
    invoices = [
        SimpleNamespace(
            id=100 + index,
            invoice_number=f"SECRET-VENDOR-INVOICE-{index}",
            total_amount=Decimal("1180.00"),
            status="pending",
            validation_results={},
            invoice_date=date(2026, 12, 1),
            created_at=None,
            currency="INR",
        )
        for index in range(invoice_count)
    ]

    return SimpleNamespace(
        id=vendor_id,
        vendor_name=f"Synthetic Vendor {vendor_id}",
        email="private@example.com",
        phone="9999999999",
        is_approved=True,
        created_at=None,
        invoices=invoices,
    )


class VendorListMockQuery:
    def __init__(self, vendors):
        self.vendors = vendors
        self.skip_value = 0
        self.limit_value = 20

    def count(self):
        return len(self.vendors)

    def options(self, *args):
        return self

    def order_by(self, *args):
        return self

    def offset(self, value):
        self.skip_value = value
        return self

    def limit(self, value):
        self.limit_value = value
        return self

    def all(self):
        return self.vendors[
            self.skip_value:self.skip_value + self.limit_value
        ]


def test_demo_vendor_list_rejects_unauthenticated_request(client_factory):
    user = make_demo_user()
    client, _ = client_factory(user)

    response = client.get("/api/v1/demo/vendors")

    assert response.status_code == 401


def test_demo_vendor_list_rejects_admin_user(client_factory):
    user = make_demo_user(role="admin")
    client, _ = client_factory(user)

    response = client.get(
        "/api/v1/demo/vendors",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 403


def test_viewer_receives_sanitized_demo_vendor_list(
    client_factory,
    monkeypatch,
):
    user = make_demo_user()
    client, db = client_factory(user)

    vendor = make_demo_vendor()

    original_query = db.query

    def mock_query(model):
        if model is User:
            return original_query(model)

        if model is Vendor:
            return VendorListMockQuery([vendor])

        pytest.fail(f"Unexpected database query: {model}")

    monkeypatch.setattr(db, "query", mock_query)

    monkeypatch.setattr(
        vendor_routes,
        "analyze_vendor_risk",
        lambda **kwargs: {
            "risk_score": 10,
            "risk_level": "low",
        },
    )

    response = client.get(
        "/api/v1/demo/vendors",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert len(data["vendors"]) == 1

    result = data["vendors"][0]

    assert result["vendor_name"] == "Synthetic Vendor 501"
    assert result["is_approved"] is True
    assert result["invoice_count"] == 1
    assert result["total_invoice_value"] == "1180.00"
    assert result["currency"] == "INR"
    assert result["risk_score"] == 10
    assert result["risk_level"] == "low"

    assert "id" not in result
    assert "email" not in result
    assert "phone" not in result
    assert "created_at" not in result
    assert "invoice_number" not in response.text
    assert "private@example.com" not in response.text
    assert "9999999999" not in response.text


def test_demo_vendor_list_supports_pagination(
    client_factory,
    monkeypatch,
):
    user = make_demo_user()
    client, db = client_factory(user)

    vendors = [
        make_demo_vendor(vendor_id=501, invoice_count=0),
        make_demo_vendor(vendor_id=502, invoice_count=0),
        make_demo_vendor(vendor_id=503, invoice_count=0),
    ]

    original_query = db.query

    def mock_query(model):
        if model is User:
            return original_query(model)

        if model is Vendor:
            return VendorListMockQuery(vendors)

        pytest.fail(f"Unexpected database query: {model}")

    monkeypatch.setattr(db, "query", mock_query)

    monkeypatch.setattr(
        vendor_routes,
        "analyze_vendor_risk",
        lambda **kwargs: {
            "risk_score": 0,
            "risk_level": "low",
        },
    )

    response = client.get(
        "/api/v1/demo/vendors?skip=1&limit=1",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert len(data["vendors"]) == 1
    assert data["vendors"][0]["vendor_name"] == "Synthetic Vendor 502"


@pytest.mark.parametrize(
    "query_string",
    [
        "?skip=-1",
        "?limit=0",
        "?limit=101",
    ],
)
def test_demo_vendor_list_rejects_invalid_pagination(
    client_factory,
    query_string,
):
    user = make_demo_user()
    client, _ = client_factory(user)

    response = client.get(
        f"/api/v1/demo/vendors{query_string}",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 422


def test_demo_vendor_list_rejects_mixed_currencies(
    client_factory,
    monkeypatch,
):
    user = make_demo_user()
    client, db = client_factory(user)

    vendor = make_demo_vendor()
    vendor.invoices.append(
        SimpleNamespace(
            id=102,
            invoice_number="SECRET-VENDOR-INVOICE-2",
            total_amount=Decimal("100.00"),
            status="pending",
            validation_results={},
            invoice_date=date(2026, 12, 2),
            created_at=None,
            currency="USD",
        )
    )

    original_query = db.query

    def mock_query(model):
        if model is User:
            return original_query(model)

        if model is Vendor:
            return VendorListMockQuery([vendor])

        pytest.fail(f"Unexpected database query: {model}")

    monkeypatch.setattr(db, "query", mock_query)

    response = client.get(
        "/api/v1/demo/vendors",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "Unable to retrieve demo vendors."


# Public demo escalation route tests.
from datetime import datetime, timezone

from app.models import InvoiceEscalation
from demo_app.routes import escalations as escalation_routes


def make_demo_escalation(
    escalation_id=701,
    invoice_id=101,
    priority="high",
    status="open",
):
    now = datetime.now(timezone.utc)

    return SimpleNamespace(
        id=escalation_id,
        invoice_id=invoice_id,
        created_by_user_id=999,
        assigned_to_user_id=998,
        reason="PRIVATE INTERNAL ESCALATION REASON",
        priority=priority,
        status=status,
        resolution_notes="PRIVATE INTERNAL RESOLUTION NOTES",
        created_at=now,
        updated_at=now,
        resolved_at=None,
    )


class EscalationListMockQuery:
    def __init__(self, escalations):
        self.escalations = escalations
        self.skip_value = 0
        self.limit_value = 20

    def count(self):
        return len(self.escalations)

    def order_by(self, *args):
        return self

    def offset(self, value):
        self.skip_value = value
        return self

    def limit(self, value):
        self.limit_value = value
        return self

    def all(self):
        return self.escalations[
            self.skip_value:self.skip_value + self.limit_value
        ]


def test_demo_escalation_list_rejects_unauthenticated_request(
    client_factory,
):
    user = make_demo_user()
    client, _ = client_factory(user)

    response = client.get("/api/v1/demo/escalations")

    assert response.status_code == 401


def test_demo_escalation_list_rejects_admin_user(client_factory):
    user = make_demo_user(role="admin")
    client, _ = client_factory(user)

    response = client.get(
        "/api/v1/demo/escalations",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 403


def test_viewer_receives_sanitized_demo_escalations(
    client_factory,
    monkeypatch,
):
    user = make_demo_user()
    client, db = client_factory(user)

    escalation = make_demo_escalation()

    original_query = db.query

    def mock_query(model):
        if model is User:
            return original_query(model)

        if model is InvoiceEscalation:
            return EscalationListMockQuery([escalation])

        pytest.fail(f"Unexpected database query: {model}")

    monkeypatch.setattr(db, "query", mock_query)

    monkeypatch.setattr(
        escalation_routes,
        "get_demo_invoice_reference_map",
        lambda db: {101: "DEMO-INV-001"},
    )

    response = client.get(
        "/api/v1/demo/escalations",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert len(data["escalations"]) == 1

    result = data["escalations"][0]

    assert result["invoice_reference"] == "DEMO-INV-001"
    assert result["description"] == (
        "This synthetic invoice has been flagged for manual finance review."
    )
    assert result["priority"] == "high"
    assert result["status"] == "open"
    assert result["resolved_at"] is None

    assert "id" not in result
    assert "invoice_id" not in result
    assert "created_by_user_id" not in result
    assert "assigned_to_user_id" not in result
    assert "reason" not in result
    assert "resolution_notes" not in result

    assert "PRIVATE INTERNAL ESCALATION REASON" not in response.text
    assert "PRIVATE INTERNAL RESOLUTION NOTES" not in response.text


def test_demo_escalation_list_supports_pagination(
    client_factory,
    monkeypatch,
):
    user = make_demo_user()
    client, db = client_factory(user)

    escalations = [
        make_demo_escalation(escalation_id=701, invoice_id=101),
        make_demo_escalation(escalation_id=702, invoice_id=102),
        make_demo_escalation(escalation_id=703, invoice_id=103),
    ]

    original_query = db.query

    def mock_query(model):
        if model is User:
            return original_query(model)

        if model is InvoiceEscalation:
            return EscalationListMockQuery(escalations)

        pytest.fail(f"Unexpected database query: {model}")

    monkeypatch.setattr(db, "query", mock_query)

    monkeypatch.setattr(
        escalation_routes,
        "get_demo_invoice_reference_map",
        lambda db: {
            101: "DEMO-INV-001",
            102: "DEMO-INV-002",
            103: "DEMO-INV-003",
        },
    )

    response = client.get(
        "/api/v1/demo/escalations?skip=1&limit=1",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert len(data["escalations"]) == 1
    assert (
        data["escalations"][0]["invoice_reference"]
        == "DEMO-INV-002"
    )


@pytest.mark.parametrize(
    "query_string",
    [
        "?skip=-1",
        "?limit=0",
        "?limit=101",
    ],
)
def test_demo_escalation_list_rejects_invalid_pagination(
    client_factory,
    query_string,
):
    user = make_demo_user()
    client, _ = client_factory(user)

    response = client.get(
        f"/api/v1/demo/escalations{query_string}",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 422


def test_demo_escalation_list_rejects_missing_invoice_reference(
    client_factory,
    monkeypatch,
):
    user = make_demo_user()
    client, db = client_factory(user)

    escalation = make_demo_escalation()

    original_query = db.query

    def mock_query(model):
        if model is User:
            return original_query(model)

        if model is InvoiceEscalation:
            return EscalationListMockQuery([escalation])

        pytest.fail(f"Unexpected database query: {model}")

    monkeypatch.setattr(db, "query", mock_query)

    monkeypatch.setattr(
        escalation_routes,
        "get_demo_invoice_reference_map",
        lambda db: {},
    )

    response = client.get(
        "/api/v1/demo/escalations",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Unable to retrieve demo escalations."
    )



# Public demo rate-limit tests.
from demo_app import rate_limit as demo_rate_limit


def test_demo_rate_limit_blocks_after_maximum_requests(monkeypatch):
    client_ip = "rate-limit-unit-test"
    demo_rate_limit._requests.pop(client_ip, None)
    demo_rate_limit._blocked_until.pop(client_ip, None)

    clock = {"now": 1000.0}
    monkeypatch.setattr(
        demo_rate_limit,
        "monotonic",
        lambda: clock["now"],
    )

    assert demo_rate_limit.check_demo_rate_limit(client_ip) is None

    for _ in range(demo_rate_limit.MAX_DEMO_REQUESTS - 1):
        demo_rate_limit.record_demo_request(client_ip)

    assert demo_rate_limit.check_demo_rate_limit(client_ip) is None

    demo_rate_limit.record_demo_request(client_ip)

    assert (
        demo_rate_limit.check_demo_rate_limit(client_ip)
        == demo_rate_limit.BLOCK_SECONDS
    )

    clock["now"] += demo_rate_limit.BLOCK_SECONDS

    assert demo_rate_limit.check_demo_rate_limit(client_ip) is None


def test_demo_rate_limit_expires_old_requests(monkeypatch):
    client_ip = "rate-limit-window-test"
    demo_rate_limit._requests.pop(client_ip, None)
    demo_rate_limit._blocked_until.pop(client_ip, None)

    clock = {"now": 2000.0}
    monkeypatch.setattr(
        demo_rate_limit,
        "monotonic",
        lambda: clock["now"],
    )

    demo_rate_limit.record_demo_request(client_ip)

    clock["now"] += demo_rate_limit.WINDOW_SECONDS

    assert demo_rate_limit.check_demo_rate_limit(client_ip) is None
    assert client_ip not in demo_rate_limit._requests


def test_demo_session_returns_429_when_rate_limited(
    client_factory,
    monkeypatch,
):
    user = make_demo_user()
    client, _ = client_factory(user)

    monkeypatch.setattr(
        auth_routes,
        "check_demo_rate_limit",
        lambda client_ip: 42,
    )

    def unexpected_request_recording(client_ip):
        pytest.fail("A blocked request must not be recorded.")

    monkeypatch.setattr(
        auth_routes,
        "record_demo_request",
        unexpected_request_recording,
    )

    response = client.post("/api/v1/auth/demo-session")

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "42"
    assert response.json()["detail"] == (
        "Too many demo session requests. Try again later."
    )


# Public demo escalation value validation tests.
@pytest.mark.parametrize(
    ("priority", "escalation_status"),
    [
        ("unexpected_priority", "open"),
        ("high", "unexpected_status"),
    ],
)
def test_demo_escalation_rejects_unexpected_database_values(
    client_factory,
    monkeypatch,
    priority,
    escalation_status,
):
    user = make_demo_user()
    client, db = client_factory(user)

    escalation = make_demo_escalation(
        priority=priority,
        status=escalation_status,
    )

    original_query = db.query

    def mock_query(model):
        if model is User:
            return original_query(model)

        if model is InvoiceEscalation:
            return EscalationListMockQuery([escalation])

        pytest.fail(f"Unexpected database query: {model}")

    monkeypatch.setattr(db, "query", mock_query)

    monkeypatch.setattr(
        escalation_routes,
        "get_demo_invoice_reference_map",
        lambda db: {101: "DEMO-INV-001"},
    )

    response = client.get(
        "/api/v1/demo/escalations",
        headers=make_demo_auth_headers(user),
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Unable to retrieve demo escalations."
    )

    assert priority not in response.text
    assert escalation_status not in response.text


# Public demo application-level security tests.
def test_public_demo_root_returns_generic_information():
    client = TestClient(app)

    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "application": "Invoice Expense Agent Public Demo",
        "status": "success",
        "mode": "read-only",
        "data": "synthetic",
    }

    client.close()


def test_public_demo_health_check():
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "application": "Invoice Expense Agent Public Demo",
    }

    client.close()


@pytest.mark.parametrize(
    "path",
    [
        "/docs",
        "/redoc",
        "/openapi.json",
    ],
)
def test_public_demo_api_documentation_is_disabled(path):
    client = TestClient(app)

    response = client.get(path)

    assert response.status_code == 404

    client.close()


def test_public_demo_cors_allows_configured_frontend_origin():
    client = TestClient(app)

    response = client.options(
        "/api/v1/demo/summary",
        headers={
            "Origin": "https://demo.example.com",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == (
        "https://demo.example.com"
    )
    assert "access-control-allow-credentials" not in response.headers
    assert "GET" in response.headers["access-control-allow-methods"]

    client.close()


def test_public_demo_cors_rejects_unapproved_origin():
    client = TestClient(app)

    response = client.options(
        "/api/v1/demo/summary",
        headers={
            "Origin": "https://unapproved.example.org",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers

    client.close()
