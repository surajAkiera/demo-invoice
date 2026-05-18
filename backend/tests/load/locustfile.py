"""
Aarama E-Invoicing — Load Tests (Locust)
════════════════════════════════════════

Usage:
  # Steady state (100 users)
  locust -f tests/load/locustfile.py --headless -u 100 -r 10 -t 5m --host http://localhost:8000

  # Burst test (ramp to 500)
  locust -f tests/load/locustfile.py --headless -u 500 -r 50 -t 3m --host http://localhost:8000

  # Web UI
  locust -f tests/load/locustfile.py --host http://localhost:8000
"""
import json
import random
import uuid
from datetime import datetime, timedelta

from locust import HttpUser, between, tag, task


# ── Test Data Generators ──

def random_trn():
    return f"100{random.randint(100000000000, 999999999999)}"

def random_invoice():
    """Generate a realistic UAE invoice payload."""
    num_lines = random.randint(1, 5)
    lines = []
    for i in range(num_lines):
        qty = round(random.uniform(1, 100), 2)
        price = round(random.uniform(10, 5000), 2)
        lines.append({
            "item_name": f"Item {i+1}",
            "quantity": qty,
            "unit_price": price,
            "vat_category": "S",
            "vat_rate": 5.0,
        })

    subtotal = sum(l["quantity"] * l["unit_price"] for l in lines)
    vat = round(subtotal * 0.05, 2)
    return {
        "invoice_number": f"INV-{uuid.uuid4().hex[:8].upper()}",
        "type_code": random.choice(["380", "381", "383"]),
        "issue_date": (datetime.now() - timedelta(days=random.randint(0, 30))).strftime("%Y-%m-%d"),
        "due_date": (datetime.now() + timedelta(days=random.randint(15, 60))).strftime("%Y-%m-%d"),
        "currency_code": "AED",
        "seller_name": random.choice([
            "Al Falah Trading LLC", "Gulf Tech Solutions", "Emirates Digital Svc",
            "Desert Rose Consulting", "Palm Trading FZE",
        ]),
        "seller_trn": random_trn(),
        "buyer_name": random.choice([
            "Abu Dhabi National Oil Co", "Dubai Ports World", "Etisalat",
            "Emirates NBD", "Majid Al Futtaim Group",
        ]),
        "buyer_trn": random_trn(),
        "subtotal": round(subtotal, 2),
        "vat_total": vat,
        "total_amount": round(subtotal + vat, 2),
        "lines": lines,
    }


# ── Scenario 1: Standard API User ──

class StandardUser(HttpUser):
    """Simulates a typical API integration user.
    Mix of invoice CRUD, validation, and dashboard reads."""

    wait_time = between(1, 3)
    weight = 5  # most common user type

    def on_start(self):
        """Login and store auth token."""
        resp = self.client.post("/api/v1/auth/login", json={
            "email": "dev@aarama.ae",
            "password": "dev123456",
        })
        if resp.status_code == 200:
            self.token = resp.json().get("access_token", "")
            self.headers = {"Authorization": f"Bearer {self.token}"}
        else:
            self.token = ""
            self.headers = {"X-API-Key": "aar_dev_test_key"}

    @tag("read")
    @task(5)
    def list_invoices(self):
        self.client.get(
            "/api/v1/invoices/?page=1&per_page=20",
            headers=self.headers,
            name="/invoices [list]",
        )

    @tag("read")
    @task(3)
    def dashboard_overview(self):
        self.client.get(
            "/api/v1/dashboard/overview",
            headers=self.headers,
            name="/dashboard/overview",
        )

    @tag("write")
    @task(2)
    def create_invoice(self):
        inv = random_invoice()
        resp = self.client.post(
            "/api/v1/invoices/",
            json=inv,
            headers=self.headers,
            name="/invoices [create]",
        )
        if resp.status_code == 201:
            invoice_id = resp.json().get("id", "")
            if invoice_id:
                # Immediately validate
                self.client.post(
                    f"/api/v1/invoices/{invoice_id}/validate",
                    headers=self.headers,
                    name="/invoices/{id}/validate",
                )

    @tag("read")
    @task(2)
    def analytics(self):
        self.client.get(
            "/api/v1/analytics/vat-summary",
            headers=self.headers,
            name="/analytics/vat-summary",
        )

    @tag("read")
    @task(1)
    def exceptions_list(self):
        self.client.get(
            "/api/v1/exceptions/?status=open&page=1",
            headers=self.headers,
            name="/exceptions [list]",
        )

    @tag("read")
    @task(1)
    def vendors_list(self):
        self.client.get(
            "/api/v1/vendors/?page=1",
            headers=self.headers,
            name="/vendors [list]",
        )


# ── Scenario 2: Bulk Upload User ──

class BulkUploadUser(HttpUser):
    """Simulates CSV bulk upload operations."""

    wait_time = between(5, 15)
    weight = 1

    def on_start(self):
        resp = self.client.post("/api/v1/auth/login", json={
            "email": "dev@aarama.ae", "password": "dev123456",
        })
        if resp.status_code == 200:
            self.headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}
        else:
            self.headers = {"X-API-Key": "aar_dev_test_key"}

    @tag("bulk")
    @task
    def bulk_validate(self):
        """Submit 10 invoices via sandbox validation."""
        for _ in range(10):
            inv = random_invoice()
            self.client.post(
                "/api/v1/platform/validate",
                json=inv,
                headers=self.headers,
                name="/platform/validate [sandbox]",
            )


# ── Scenario 3: Dashboard-Heavy User ──

class DashboardUser(HttpUser):
    """Simulates a user browsing the dashboard — read-heavy."""

    wait_time = between(2, 5)
    weight = 3

    def on_start(self):
        resp = self.client.post("/api/v1/auth/login", json={
            "email": "dev@aarama.ae", "password": "dev123456",
        })
        if resp.status_code == 200:
            self.headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}
        else:
            self.headers = {"X-API-Key": "aar_dev_test_key"}

    @tag("dashboard")
    @task(5)
    def overview(self):
        self.client.get("/api/v1/dashboard/overview", headers=self.headers)

    @tag("dashboard")
    @task(3)
    def recent_invoices(self):
        self.client.get("/api/v1/invoices/?page=1&per_page=10", headers=self.headers)

    @tag("dashboard")
    @task(2)
    def analytics_processing(self):
        self.client.get("/api/v1/analytics/processing-stats", headers=self.headers)

    @tag("dashboard")
    @task(2)
    def audit_trail(self):
        self.client.get("/api/v1/audit/?page=1&per_page=20", headers=self.headers)

    @tag("dashboard")
    @task(1)
    def vendor_performance(self):
        self.client.get("/api/v1/vendors/?page=1&per_page=50", headers=self.headers)


# ── Scenario 4: Health / Monitoring Prober ──

class MonitoringProber(HttpUser):
    """Simulates monitoring probes hitting health/metrics."""

    wait_time = between(10, 30)
    weight = 1

    @tag("health")
    @task(3)
    def health_check(self):
        self.client.get("/health", name="/health")

    @tag("health")
    @task(1)
    def metrics(self):
        self.client.get("/metrics", name="/metrics")

    @tag("health")
    @task(1)
    def platform_status(self):
        self.client.get("/api/v1/platform/status", name="/platform/status")
