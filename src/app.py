"""
BFSI Banking Platform API

A FastAPI application for a Bank with Fintech integrations covering
UPI payments, debit card, credit card, net banking, and KYC verification.
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
import os
import uuid
from datetime import datetime
from pathlib import Path

app = FastAPI(
    title="FinBank API",
    description="BFSI Banking Platform with UPI, Debit Card, Credit Card, Net Banking & KYC"
)

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# ---------------------------------------------------------------------------
# In-memory data stores
# ---------------------------------------------------------------------------

accounts = {
    "ACC001": {
        "account_id": "ACC001",
        "name": "Aarav Sharma",
        "email": "aarav.sharma@finbank.in",
        "phone": "9876543210",
        "balance": 125000.00,
        "account_type": "Savings",
        "kyc_status": "verified",
        "upi_id": "aarav.sharma@finbank",
        "debit_card": {
            "card_number": "****  ****  ****  1234",
            "expiry": "12/27",
            "status": "active"
        },
        "credit_card": {
            "card_number": "****  ****  ****  5678",
            "expiry": "06/28",
            "credit_limit": 200000.00,
            "outstanding": 15000.00,
            "status": "active"
        },
        "net_banking": {"status": "enabled"},
        "transactions": [
            {
                "txn_id": "TXN10001",
                "type": "credit",
                "mode": "NEFT",
                "amount": 50000.00,
                "description": "Salary Credit",
                "timestamp": "2025-06-01T09:00:00"
            },
            {
                "txn_id": "TXN10002",
                "type": "debit",
                "mode": "UPI",
                "amount": 1200.00,
                "description": "UPI to priya@upi",
                "timestamp": "2025-06-03T13:22:00"
            }
        ]
    },
    "ACC002": {
        "account_id": "ACC002",
        "name": "Priya Verma",
        "email": "priya.verma@finbank.in",
        "phone": "9123456780",
        "balance": 43500.00,
        "account_type": "Current",
        "kyc_status": "pending",
        "upi_id": "priya.verma@finbank",
        "debit_card": {
            "card_number": "****  ****  ****  4321",
            "expiry": "03/26",
            "status": "active"
        },
        "credit_card": None,
        "net_banking": {"status": "enabled"},
        "transactions": [
            {
                "txn_id": "TXN20001",
                "type": "credit",
                "mode": "IMPS",
                "amount": 20000.00,
                "description": "Transfer from ACC001",
                "timestamp": "2025-06-05T11:00:00"
            }
        ]
    }
}

# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------


class KYCRequest(BaseModel):
    account_id: str
    pan_number: str
    aadhaar_number: str
    address: str


class UPITransferRequest(BaseModel):
    from_account_id: str
    to_upi_id: str
    amount: float
    remarks: str = ""


class DebitCardTransactionRequest(BaseModel):
    account_id: str
    merchant: str
    amount: float
    description: str = ""


class CreditCardTransactionRequest(BaseModel):
    account_id: str
    merchant: str
    amount: float
    description: str = ""


class NetBankingTransferRequest(BaseModel):
    from_account_id: str
    to_account_id: str
    amount: float
    mode: str = "NEFT"
    remarks: str = ""


class NewAccountRequest(BaseModel):
    name: str
    email: str
    phone: str
    account_type: str = "Savings"
    initial_deposit: float = 0.0

# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def _make_txn(mode: str, txn_type: str, amount: float, description: str) -> dict:
    return {
        "txn_id": "TXN" + uuid.uuid4().hex[:8].upper(),
        "type": txn_type,
        "mode": mode,
        "amount": amount,
        "description": description,
        "timestamp": datetime.utcnow().isoformat()
    }

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


# --- Accounts ---

@app.get("/accounts")
def get_accounts():
    """Return summary of all accounts (no sensitive card details)."""
    summary = []
    for acc in accounts.values():
        summary.append({
            "account_id": acc["account_id"],
            "name": acc["name"],
            "email": acc["email"],
            "phone": acc["phone"],
            "account_type": acc["account_type"],
            "balance": acc["balance"],
            "kyc_status": acc["kyc_status"],
            "upi_id": acc["upi_id"]
        })
    return summary


@app.get("/accounts/{account_id}")
def get_account(account_id: str):
    """Return full account details."""
    if account_id not in accounts:
        raise HTTPException(status_code=404, detail="Account not found")
    return accounts[account_id]


@app.post("/accounts")
def create_account(req: NewAccountRequest):
    """Open a new bank account."""
    acc_id = "ACC" + str(len(accounts) + 1).zfill(3)
    upi_id = req.name.replace(" ", ".").lower() + "@finbank"
    accounts[acc_id] = {
        "account_id": acc_id,
        "name": req.name,
        "email": req.email,
        "phone": req.phone,
        "balance": req.initial_deposit,
        "account_type": req.account_type,
        "kyc_status": "pending",
        "upi_id": upi_id,
        "debit_card": None,
        "credit_card": None,
        "net_banking": {"status": "disabled"},
        "transactions": []
    }
    if req.initial_deposit > 0:
        accounts[acc_id]["transactions"].append(
            _make_txn("CASH", "credit", req.initial_deposit, "Initial deposit")
        )
    return {"message": f"Account {acc_id} created successfully", "account_id": acc_id, "upi_id": upi_id}


# --- KYC ---

@app.post("/kyc/verify")
def verify_kyc(req: KYCRequest):
    """Submit KYC documents for verification."""
    if req.account_id not in accounts:
        raise HTTPException(status_code=404, detail="Account not found")
    if len(req.pan_number) != 10:
        raise HTTPException(status_code=400, detail="Invalid PAN number (must be 10 characters)")
    if len(req.aadhaar_number) != 12 or not req.aadhaar_number.isdigit():
        raise HTTPException(status_code=400, detail="Invalid Aadhaar number (must be 12 digits)")
    accounts[req.account_id]["kyc_status"] = "verified"
    return {"message": f"KYC verified successfully for account {req.account_id}"}


# --- UPI ---

@app.post("/upi/transfer")
def upi_transfer(req: UPITransferRequest):
    """Send money via UPI."""
    if req.from_account_id not in accounts:
        raise HTTPException(status_code=404, detail="Source account not found")
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    acc = accounts[req.from_account_id]
    if acc["kyc_status"] != "verified":
        raise HTTPException(status_code=403, detail="KYC not verified. Complete KYC to use UPI.")
    if acc["balance"] < req.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    acc["balance"] -= req.amount
    txn = _make_txn("UPI", "debit", req.amount, f"UPI to {req.to_upi_id}: {req.remarks}")
    acc["transactions"].append(txn)
    # Credit recipient if they exist in the system
    for dest_acc in accounts.values():
        if dest_acc["upi_id"] == req.to_upi_id:
            dest_acc["balance"] += req.amount
            dest_acc["transactions"].append(
                _make_txn("UPI", "credit", req.amount, f"UPI from {acc['upi_id']}: {req.remarks}")
            )
            break
    return {"message": "UPI transfer successful", "txn_id": txn["txn_id"], "amount": req.amount}


# --- Debit Card ---

@app.post("/debit-card/transaction")
def debit_card_transaction(req: DebitCardTransactionRequest):
    """Process a debit card transaction."""
    if req.account_id not in accounts:
        raise HTTPException(status_code=404, detail="Account not found")
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    acc = accounts[req.account_id]
    if acc.get("debit_card") is None or acc["debit_card"]["status"] != "active":
        raise HTTPException(status_code=400, detail="Debit card not active")
    if acc["balance"] < req.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    acc["balance"] -= req.amount
    txn = _make_txn("DEBIT_CARD", "debit", req.amount,
                    f"Debit card at {req.merchant}: {req.description}")
    acc["transactions"].append(txn)
    return {"message": "Debit card transaction successful", "txn_id": txn["txn_id"], "amount": req.amount}


# --- Credit Card ---

@app.post("/credit-card/transaction")
def credit_card_transaction(req: CreditCardTransactionRequest):
    """Process a credit card transaction."""
    if req.account_id not in accounts:
        raise HTTPException(status_code=404, detail="Account not found")
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    acc = accounts[req.account_id]
    if acc.get("credit_card") is None or acc["credit_card"]["status"] != "active":
        raise HTTPException(status_code=400, detail="Credit card not active or not issued")
    available = acc["credit_card"]["credit_limit"] - acc["credit_card"]["outstanding"]
    if req.amount > available:
        raise HTTPException(status_code=400, detail=f"Credit limit exceeded. Available: ₹{available:.2f}")
    acc["credit_card"]["outstanding"] += req.amount
    txn = _make_txn("CREDIT_CARD", "debit", req.amount,
                    f"Credit card at {req.merchant}: {req.description}")
    acc["transactions"].append(txn)
    return {
        "message": "Credit card transaction successful",
        "txn_id": txn["txn_id"],
        "amount": req.amount,
        "outstanding": acc["credit_card"]["outstanding"]
    }


# --- Net Banking ---

@app.post("/net-banking/transfer")
def net_banking_transfer(req: NetBankingTransferRequest):
    """Transfer funds via Net Banking (NEFT/RTGS/IMPS)."""
    if req.from_account_id not in accounts:
        raise HTTPException(status_code=404, detail="Source account not found")
    if req.to_account_id not in accounts:
        raise HTTPException(status_code=404, detail="Destination account not found")
    if req.from_account_id == req.to_account_id:
        raise HTTPException(status_code=400, detail="Cannot transfer to the same account")
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    if req.mode not in ("NEFT", "RTGS", "IMPS"):
        raise HTTPException(status_code=400, detail="Mode must be one of: NEFT, RTGS, IMPS")
    src = accounts[req.from_account_id]
    dst = accounts[req.to_account_id]
    if src["net_banking"]["status"] != "enabled":
        raise HTTPException(status_code=403, detail="Net Banking is not enabled for source account")
    if src["balance"] < req.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    src["balance"] -= req.amount
    dst["balance"] += req.amount
    debit_txn = _make_txn(req.mode, "debit", req.amount,
                          f"{req.mode} to {req.to_account_id}: {req.remarks}")
    credit_txn = _make_txn(req.mode, "credit", req.amount,
                           f"{req.mode} from {req.from_account_id}: {req.remarks}")
    src["transactions"].append(debit_txn)
    dst["transactions"].append(credit_txn)
    return {
        "message": f"{req.mode} transfer successful",
        "txn_id": debit_txn["txn_id"],
        "amount": req.amount
    }


# --- Transactions ---

@app.get("/transactions/{account_id}")
def get_transactions(account_id: str):
    """Fetch transaction history for an account."""
    if account_id not in accounts:
        raise HTTPException(status_code=404, detail="Account not found")
    return {
        "account_id": account_id,
        "transactions": list(reversed(accounts[account_id]["transactions"]))
    }
