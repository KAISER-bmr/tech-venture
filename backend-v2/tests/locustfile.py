"""Synthetic workload for a dedicated development/staging database ONLY."""
import os
import uuid

from locust import HttpUser, between, task

if os.getenv("I_UNDERSTAND_SYNTHETIC_TEST_DATA") != "yes":
    raise RuntimeError("Set I_UNDERSTAND_SYNTHETIC_TEST_DATA=yes for an isolated test environment.")


class WebsiteUser(HttpUser):
    wait_time = between(1, 4)

    @task(8)
    def events(self):
        self.client.get("/api/events")

    @task(2)
    def register(self):
        rid = uuid.uuid4().hex
        phone = "+91" + str(6000000000 + int(rid[:10], 16) % 3999999999)
        self.client.post("/api/registrations/simple", json={
            "event": "Job Fair Candidate",
            "name": "Synthetic Load Test",
            "email": f"{rid}@example.com",
            "phone": phone,
            "college": "Staging Only",
            "team": "Testing",
            "extra": "Test roles",
            "consent": True,
        }, headers={"Idempotency-Key": rid})
