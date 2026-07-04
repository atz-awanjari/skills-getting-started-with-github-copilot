document.addEventListener("DOMContentLoaded", () => {
  // ── Tab navigation ──────────────────────────────────────────
  const tabBtns = document.querySelectorAll(".tab-btn");
  const tabPanels = document.querySelectorAll(".tab-panel");

  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      tabBtns.forEach((b) => b.classList.remove("active"));
      tabPanels.forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
    });
  });

  // ── Helpers ─────────────────────────────────────────────────
  function showMsg(elementId, text, type) {
    const el = document.getElementById(elementId);
    el.textContent = text;
    el.className = type;
    el.classList.remove("hidden");
    setTimeout(() => el.classList.add("hidden"), 6000);
  }

  function fmt(amount) {
    return "₹" + Number(amount).toLocaleString("en-IN", { minimumFractionDigits: 2 });
  }

  function populateSelect(selectId, accounts) {
    const sel = document.getElementById(selectId);
    if (!sel) return;
    sel.innerHTML = "";
    accounts.forEach((acc) => {
      const opt = document.createElement("option");
      opt.value = acc.account_id;
      opt.textContent = `${acc.account_id} – ${acc.name}`;
      sel.appendChild(opt);
    });
  }

  // ── Load Accounts ────────────────────────────────────────────
  let allAccounts = [];

  async function loadAccounts() {
    try {
      const res = await fetch("/accounts");
      allAccounts = await res.json();

      const list = document.getElementById("accounts-list");
      list.innerHTML = "";
      allAccounts.forEach((acc) => {
        const card = document.createElement("div");
        card.className = "account-card";
        const kycBadge = acc.kyc_status === "verified"
          ? '<span class="badge badge-verified">KYC Verified</span>'
          : '<span class="badge badge-pending">KYC Pending</span>';
        card.innerHTML = `
          <h4>${acc.name}</h4>
          <div class="balance">${fmt(acc.balance)}</div>
          <p><strong>Account ID:</strong> ${acc.account_id}</p>
          <p><strong>Type:</strong> ${acc.account_type}</p>
          <p><strong>UPI ID:</strong> ${acc.upi_id}</p>
          <p><strong>Email:</strong> ${acc.email}</p>
          <p style="margin-top:8px">${kycBadge}</p>
        `;
        list.appendChild(card);
      });

      // Populate all account selects
      ["kyc-account-id", "upi-from-account", "debit-account",
       "credit-account", "nb-from-account", "txn-account-select"].forEach(
        (id) => populateSelect(id, allAccounts)
      );
    } catch (err) {
      document.getElementById("accounts-list").innerHTML =
        '<p class="error">Failed to load accounts.</p>';
    }
  }

  loadAccounts();

  // ── KYC Form ─────────────────────────────────────────────────
  document.getElementById("kyc-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = {
      account_id: document.getElementById("kyc-account-id").value,
      pan_number: document.getElementById("kyc-pan").value.trim().toUpperCase(),
      aadhaar_number: document.getElementById("kyc-aadhaar").value.trim(),
      address: document.getElementById("kyc-address").value.trim()
    };
    try {
      const res = await fetch("/kyc/verify", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
      });
      const data = await res.json();
      if (res.ok) {
        showMsg("kyc-message", data.message, "success");
        e.target.reset();
        loadAccounts();
      } else {
        showMsg("kyc-message", data.detail || "KYC failed", "error");
      }
    } catch {
      showMsg("kyc-message", "Request failed. Please try again.", "error");
    }
  });

  // ── UPI Form ─────────────────────────────────────────────────
  document.getElementById("upi-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = {
      from_account_id: document.getElementById("upi-from-account").value,
      to_upi_id: document.getElementById("upi-to-id").value.trim(),
      amount: parseFloat(document.getElementById("upi-amount").value),
      remarks: document.getElementById("upi-remarks").value.trim()
    };
    try {
      const res = await fetch("/upi/transfer", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
      });
      const data = await res.json();
      if (res.ok) {
        showMsg("upi-message", `${data.message} | Txn: ${data.txn_id} | ${fmt(data.amount)}`, "success");
        e.target.reset();
        loadAccounts();
      } else {
        showMsg("upi-message", data.detail || "UPI transfer failed", "error");
      }
    } catch {
      showMsg("upi-message", "Request failed. Please try again.", "error");
    }
  });

  // ── Debit Card Form ───────────────────────────────────────────
  document.getElementById("debit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = {
      account_id: document.getElementById("debit-account").value,
      merchant: document.getElementById("debit-merchant").value.trim(),
      amount: parseFloat(document.getElementById("debit-amount").value),
      description: document.getElementById("debit-desc").value.trim()
    };
    try {
      const res = await fetch("/debit-card/transaction", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
      });
      const data = await res.json();
      if (res.ok) {
        showMsg("debit-message", `${data.message} | Txn: ${data.txn_id} | ${fmt(data.amount)}`, "success");
        e.target.reset();
        loadAccounts();
      } else {
        showMsg("debit-message", data.detail || "Debit card transaction failed", "error");
      }
    } catch {
      showMsg("debit-message", "Request failed. Please try again.", "error");
    }
  });

  // ── Credit Card Form ──────────────────────────────────────────
  document.getElementById("credit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = {
      account_id: document.getElementById("credit-account").value,
      merchant: document.getElementById("credit-merchant").value.trim(),
      amount: parseFloat(document.getElementById("credit-amount").value),
      description: document.getElementById("credit-desc").value.trim()
    };
    try {
      const res = await fetch("/credit-card/transaction", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
      });
      const data = await res.json();
      if (res.ok) {
        showMsg("credit-message",
          `${data.message} | Txn: ${data.txn_id} | ${fmt(data.amount)} | Outstanding: ${fmt(data.outstanding)}`,
          "success"
        );
        e.target.reset();
        loadAccounts();
      } else {
        showMsg("credit-message", data.detail || "Credit card transaction failed", "error");
      }
    } catch {
      showMsg("credit-message", "Request failed. Please try again.", "error");
    }
  });

  // ── Net Banking Form ──────────────────────────────────────────
  document.getElementById("netbanking-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = {
      from_account_id: document.getElementById("nb-from-account").value,
      to_account_id: document.getElementById("nb-to-account").value.trim().toUpperCase(),
      amount: parseFloat(document.getElementById("nb-amount").value),
      mode: document.getElementById("nb-mode").value,
      remarks: document.getElementById("nb-remarks").value.trim()
    };
    try {
      const res = await fetch("/net-banking/transfer", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
      });
      const data = await res.json();
      if (res.ok) {
        showMsg("netbanking-message", `${data.message} | Txn: ${data.txn_id} | ${fmt(data.amount)}`, "success");
        e.target.reset();
        loadAccounts();
      } else {
        showMsg("netbanking-message", data.detail || "Transfer failed", "error");
      }
    } catch {
      showMsg("netbanking-message", "Request failed. Please try again.", "error");
    }
  });

  // ── Transaction History ───────────────────────────────────────
  document.getElementById("load-txns-btn").addEventListener("click", async () => {
    const accountId = document.getElementById("txn-account-select").value;
    if (!accountId) return;
    try {
      const res = await fetch(`/transactions/${encodeURIComponent(accountId)}`);
      const data = await res.json();
      const listEl = document.getElementById("txn-list");
      if (!data.transactions || data.transactions.length === 0) {
        listEl.innerHTML = '<p class="muted">No transactions found.</p>';
        return;
      }
      listEl.innerHTML = data.transactions.map((txn) => `
        <div class="txn-item">
          <div class="txn-desc">${txn.description}</div>
          <div class="txn-mode">${txn.mode} &bull; ${txn.timestamp.replace("T", " ").substring(0, 16)}</div>
          <div class="txn-amount ${txn.type}">${txn.type === "credit" ? "+" : "-"}${fmt(txn.amount)}</div>
        </div>
      `).join("");
    } catch {
      document.getElementById("txn-list").innerHTML =
        '<p class="error">Failed to load transactions.</p>';
    }
  });

  // ── Open Account Form ─────────────────────────────────────────
  document.getElementById("open-account-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = {
      name: document.getElementById("oa-name").value.trim(),
      email: document.getElementById("oa-email").value.trim(),
      phone: document.getElementById("oa-phone").value.trim(),
      account_type: document.getElementById("oa-type").value,
      initial_deposit: parseFloat(document.getElementById("oa-deposit").value) || 0
    };
    try {
      const res = await fetch("/accounts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
      });
      const data = await res.json();
      if (res.ok) {
        showMsg("oa-message",
          `${data.message} | Account ID: ${data.account_id} | UPI: ${data.upi_id}`,
          "success"
        );
        e.target.reset();
        loadAccounts();
      } else {
        showMsg("oa-message", data.detail || "Account creation failed", "error");
      }
    } catch {
      showMsg("oa-message", "Request failed. Please try again.", "error");
    }
  });
});
