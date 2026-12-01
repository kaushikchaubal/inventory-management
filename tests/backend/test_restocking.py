"""
Tests for restocking API endpoints.
"""
from datetime import datetime

import pytest

import main


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Restock orders are stored in a module-level list, so isolate each test."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


# WDG-001: unit_cost 185.00, lead_time_days 14
# FLT-405: unit_cost 42.50, lead_time_days 5
VALID_ORDER = {
    "budget": 1000,
    "items": [
        {"item_sku": "WDG-001", "quantity": 2},
        {"item_sku": "FLT-405", "quantity": 10},
    ],
}


class TestRestockingEndpoints:
    """Test suite for restocking order endpoints."""

    def test_demand_includes_restocking_fields(self, client):
        """Forecasts expose the fields needed to price and time a restock."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        for forecast in response.json():
            assert forecast["unit_cost"] > 0
            assert forecast["lead_time_days"] > 0
            assert forecast["quantity_on_hand"] >= 0

    def test_create_restock_order(self, client):
        """A valid order returns 201 with server-computed total and lead time."""
        response = client.post("/api/restocking/orders", json=VALID_ORDER)
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert order["total_value"] == 2 * 185.00 + 10 * 42.50
        # Lead time is the slowest item (WDG-001 at 14 days), not the fastest or the sum
        assert order["lead_time_days"] == 14
        assert len(order["items"]) == 2

        created = datetime.fromisoformat(order["created_date"])
        expected = datetime.fromisoformat(order["expected_delivery"])
        assert (expected - created).days == 14

    def test_create_order_ignores_client_prices(self, client):
        """Client-supplied prices must not affect the total."""
        payload = {
            "budget": 1000,
            "items": [{"item_sku": "WDG-001", "quantity": 1, "unit_cost": 0.01}],
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201
        assert response.json()["total_value"] == 185.00

    def test_create_order_over_budget(self, client):
        """An order costing more than the budget is rejected."""
        payload = {**VALID_ORDER, "budget": 100}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400
        assert main.restock_orders == []

    def test_create_order_exactly_at_budget(self, client):
        """Spending exactly the budget is allowed."""
        payload = {"budget": 185, "items": [{"item_sku": "WDG-001", "quantity": 1}]}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

    def test_create_order_empty_items(self, client):
        """An order with no items is rejected."""
        response = client.post("/api/restocking/orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    def test_create_order_non_positive_quantity(self, client):
        """Zero or negative quantities are rejected."""
        for qty in (0, -5):
            payload = {"budget": 1000, "items": [{"item_sku": "WDG-001", "quantity": qty}]}
            response = client.post("/api/restocking/orders", json=payload)
            assert response.status_code == 422

    def test_create_order_unknown_sku(self, client):
        """An unknown SKU is rejected."""
        payload = {"budget": 1000, "items": [{"item_sku": "NOPE-999", "quantity": 1}]}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400

    def test_get_restock_orders_empty(self, client):
        """No submitted orders returns an empty list."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_get_restock_orders_newest_first(self, client):
        """Submitted orders are listed newest first."""
        first = client.post("/api/restocking/orders", json=VALID_ORDER).json()
        second = client.post("/api/restocking/orders", json=VALID_ORDER).json()

        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert [o["id"] for o in response.json()] == [second["id"], first["id"]]
