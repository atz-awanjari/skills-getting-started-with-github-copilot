"""
Integration tests for the Mergington High School API and Payment Service.

Uses pytest with the FastAPI TestClient (synchronous wrapper over httpx).
Tests are structured using the AAA (Arrange-Act-Assert) pattern.
"""

import sys
import os
import pytest
from fastapi.testclient import TestClient

# Make src/ importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from app import app  # noqa: E402

client = TestClient(app)


# ---------------------------------------------------------------------------
# Activities API tests
# ---------------------------------------------------------------------------

class TestGetActivities:
    def test_returns_all_activities(self):
        # Arrange / Act
        response = client.get("/activities")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        assert len(data) > 0

    def test_activity_has_required_fields(self):
        # Arrange / Act
        response = client.get("/activities")
        activities = response.json()

        # Assert
        for name, details in activities.items():
            assert "description" in details
            assert "schedule" in details
            assert "max_participants" in details
            assert "participants" in details
            assert isinstance(details["participants"], list)


class TestSignupForActivity:
    def test_valid_signup_succeeds(self):
        # Arrange
        activity = "Chess Club"
        email = "newstudent@mergington.edu"

        # Act
        response = client.post(
            f"/activities/{activity}/signup",
            params={"email": email},
        )

        # Assert
        assert response.status_code == 200
        assert "message" in response.json()

        # Cleanup: remove participant so other tests are not affected
        client.delete(f"/activities/{activity}/signup", params={"email": email})

    def test_signup_for_nonexistent_activity_returns_404(self):
        # Arrange
        activity = "Nonexistent Club"
        email = "student@mergington.edu"

        # Act
        response = client.post(
            f"/activities/{activity}/signup",
            params={"email": email},
        )

        # Assert
        assert response.status_code == 404

    def test_duplicate_signup_returns_400(self):
        # Arrange
        activity = "Programming Class"
        email = "duplicate@mergington.edu"
        client.post(f"/activities/{activity}/signup", params={"email": email})

        # Act – sign up the same email again
        response = client.post(
            f"/activities/{activity}/signup",
            params={"email": email},
        )

        # Assert
        assert response.status_code == 400
        assert "already signed up" in response.json()["detail"].lower()

        # Cleanup
        client.delete(f"/activities/{activity}/signup", params={"email": email})


class TestUnregisterFromActivity:
    def test_valid_unregister_succeeds(self):
        # Arrange
        activity = "Drama Club"
        email = "temp@mergington.edu"
        client.post(f"/activities/{activity}/signup", params={"email": email})

        # Act
        response = client.delete(
            f"/activities/{activity}/signup",
            params={"email": email},
        )

        # Assert
        assert response.status_code == 200
        assert "Unregistered" in response.json()["message"]

    def test_unregister_not_enrolled_returns_400(self):
        # Arrange
        activity = "Science Club"
        email = "nothere@mergington.edu"

        # Act
        response = client.delete(
            f"/activities/{activity}/signup",
            params={"email": email},
        )

        # Assert
        assert response.status_code == 400


# ---------------------------------------------------------------------------
# Payment API – UPI tests
# ---------------------------------------------------------------------------

class TestUPIPayment:
    def _pay(self, payload: dict):
        return client.post("/pay/upi", json=payload)

    def test_valid_upi_payment_returns_transaction(self):
        # Arrange
        payload = {"upi_id": "john@okaxis", "amount": 500.0}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code in (200, 402)
        data = response.json()
        assert "transaction_id" in data
        assert data["status"] in ("SUCCESS", "PENDING", "FAILED")
        assert data["amount"] == 500.0
        assert data["transaction_id"].startswith("TXN-")

    def test_invalid_upi_id_returns_422(self):
        # Arrange
        payload = {"upi_id": "not-a-valid-upi", "amount": 100.0}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code == 422

    def test_upi_missing_at_sign_returns_422(self):
        # Arrange
        payload = {"upi_id": "johndoe", "amount": 100.0}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code == 422

    def test_zero_amount_returns_422(self):
        # Arrange
        payload = {"upi_id": "jane@upi", "amount": 0}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code == 422

    def test_negative_amount_returns_422(self):
        # Arrange
        payload = {"upi_id": "jane@upi", "amount": -50.0}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code == 422

    def test_missing_upi_id_returns_422(self):
        # Arrange
        payload = {"amount": 200.0}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code == 422


# ---------------------------------------------------------------------------
# Payment API – Card tests
# ---------------------------------------------------------------------------

class TestCardPayment:
    _valid_payload = {
        "card_number": "4111111111111111",
        "card_holder": "Jane Doe",
        "expiry": "12/30",
        "cvv": "123",
        "amount": 999.99,
        "card_type": "CREDIT",
    }

    def _pay(self, payload: dict):
        return client.post("/pay/card", json=payload)

    def test_valid_card_payment_returns_transaction(self):
        # Arrange
        payload = dict(self._valid_payload)

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code in (200, 402)
        data = response.json()
        assert "transaction_id" in data
        assert data["status"] in ("SUCCESS", "PENDING", "FAILED")
        assert data["transaction_id"].startswith("TXN-")

    def test_debit_card_is_accepted(self):
        # Arrange
        payload = {**self._valid_payload, "card_type": "DEBIT"}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code in (200, 402)

    def test_invalid_card_number_length_returns_422(self):
        # Arrange
        payload = {**self._valid_payload, "card_number": "12345"}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code == 422

    def test_non_numeric_card_number_returns_422(self):
        # Arrange
        payload = {**self._valid_payload, "card_number": "abcd1234efgh5678"}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code == 422

    def test_expired_card_returns_422(self):
        # Arrange
        payload = {**self._valid_payload, "expiry": "01/20"}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code == 422

    def test_invalid_expiry_format_returns_422(self):
        # Arrange
        payload = {**self._valid_payload, "expiry": "2030-12"}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code == 422

    def test_invalid_cvv_length_returns_422(self):
        # Arrange
        payload = {**self._valid_payload, "cvv": "12"}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code == 422

    def test_invalid_card_type_returns_422(self):
        # Arrange
        payload = {**self._valid_payload, "card_type": "PREPAID"}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code == 422

    def test_zero_amount_returns_422(self):
        # Arrange
        payload = {**self._valid_payload, "amount": 0}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code == 422

    def test_four_digit_cvv_is_accepted(self):
        # Arrange
        payload = {**self._valid_payload, "cvv": "1234"}

        # Act
        response = self._pay(payload)

        # Assert
        assert response.status_code in (200, 402)
