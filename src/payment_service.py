"""
Payment Service Module

Provides mock UPI and Card payment processing for a BFSI application.
Endpoints:
  POST /pay/upi   - Process a UPI payment
  POST /pay/card  - Process a credit/debit card payment
"""

import re
import uuid
import asyncio
import random
from datetime import datetime, timezone

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator

router = APIRouter(prefix="/pay", tags=["payments"])

# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

_UPI_PATTERN = re.compile(r"^[\w.\-]+@[a-zA-Z]{3,}$")
_CARD_NUMBER_PATTERN = re.compile(r"^\d{16}$")
_EXPIRY_PATTERN = re.compile(r"^(0[1-9]|1[0-2])/(\d{2})$")
_CVV_PATTERN = re.compile(r"^\d{3,4}$")

TRANSACTION_STATUSES = ["SUCCESS", "PENDING", "FAILED"]
TRANSACTION_WEIGHTS = [0.7, 0.2, 0.1]  # 70% success, 20% pending, 10% failed


class UPIPaymentRequest(BaseModel):
    upi_id: str
    amount: float
    remarks: str = ""

    @field_validator("upi_id")
    @classmethod
    def validate_upi_id(cls, v: str) -> str:
        if not _UPI_PATTERN.match(v):
            raise ValueError(
                "Invalid UPI ID. Must be in the format 'username@bankname' "
                "(e.g. john@okaxis, jane@upi)."
            )
        return v

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Amount must be a positive number.")
        return round(v, 2)


class CardPaymentRequest(BaseModel):
    card_number: str
    card_holder: str
    expiry: str
    cvv: str
    amount: float
    card_type: str = "CREDIT"

    @field_validator("card_number")
    @classmethod
    def validate_card_number(cls, v: str) -> str:
        digits = v.replace(" ", "").replace("-", "")
        if not _CARD_NUMBER_PATTERN.match(digits):
            raise ValueError("Card number must be exactly 16 digits.")
        return digits

    @field_validator("expiry")
    @classmethod
    def validate_expiry(cls, v: str) -> str:
        match = _EXPIRY_PATTERN.match(v)
        if not match:
            raise ValueError("Expiry must be in MM/YY format (e.g. 09/27).")
        month, year = int(match.group(1)), int(match.group(2))
        now = datetime.now(timezone.utc)
        # Sliding-window century: 00–49 → 2000–2049, 50–99 → 1950–1999
        current_century = (now.year // 100) * 100
        exp_year = current_century + year
        if exp_year > now.year + 50:
            exp_year -= 100
        if (exp_year, month) < (now.year, now.month):
            raise ValueError("Card has expired.")
        return v

    @field_validator("cvv")
    @classmethod
    def validate_cvv(cls, v: str) -> str:
        if not _CVV_PATTERN.match(v):
            raise ValueError("CVV must be 3 or 4 digits.")
        return v

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Amount must be a positive number.")
        return round(v, 2)

    @field_validator("card_type")
    @classmethod
    def validate_card_type(cls, v: str) -> str:
        allowed = {"CREDIT", "DEBIT"}
        if v.upper() not in allowed:
            raise ValueError(f"card_type must be one of {allowed}.")
        return v.upper()


class TransactionResponse(BaseModel):
    transaction_id: str
    status: str
    message: str
    amount: float
    timestamp: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _generate_transaction_id() -> str:
    return f"TXN-{uuid.uuid4().hex[:12].upper()}"


def _pick_status() -> str:
    return random.choices(TRANSACTION_STATUSES, weights=TRANSACTION_WEIGHTS, k=1)[0]


def _build_response(status: str, amount: float) -> TransactionResponse:
    messages = {
        "SUCCESS": "Transaction completed successfully.",
        "PENDING": "Transaction is pending. Please check after some time.",
        "FAILED": "Transaction failed. Please retry or contact your bank.",
    }
    return TransactionResponse(
        transaction_id=_generate_transaction_id(),
        status=status,
        message=messages[status],
        amount=amount,
        timestamp=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/upi", response_model=TransactionResponse, status_code=200)
async def pay_via_upi(request: UPIPaymentRequest):
    """Process a UPI payment.

    Validates the UPI ID format and amount, simulates processing delay,
    and returns a transaction result with a unique transaction ID.
    """
    # Simulate network / bank processing delay (0.2 – 0.8 s)
    await asyncio.sleep(random.uniform(0.2, 0.8))

    status = _pick_status()
    response = _build_response(status, request.amount)

    http_status = 200 if status != "FAILED" else 402
    return JSONResponse(content=response.model_dump(), status_code=http_status)


@router.post("/card", response_model=TransactionResponse, status_code=200)
async def pay_via_card(request: CardPaymentRequest):
    """Process a credit or debit card payment.

    Validates card number (16 digits), expiry (MM/YY), CVV (3-4 digits),
    and amount. Simulates processing delay and returns a transaction result.
    """
    # Simulate network / bank processing delay (0.3 – 1.0 s)
    await asyncio.sleep(random.uniform(0.3, 1.0))

    status = _pick_status()
    response = _build_response(status, request.amount)

    http_status = 200 if status != "FAILED" else 402
    return JSONResponse(content=response.model_dump(), status_code=http_status)
