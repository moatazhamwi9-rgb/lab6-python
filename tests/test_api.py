import pytest
from fastapi.testclient import TestClient

from api.app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(tmp_path / "heroes.json")
    return TestClient(app)


def create_hero(client, name="Artem"):
    response = client.post("/api/v1/heroes", json={"name": name, "heroClassCode": "warrior"})
    assert response.status_code == 201
    return response.json()


def test_swagger_and_catalog(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi").status_code == 200
    assert len(client.get("/api/v1/hero-classes").json()) == 3
    assert len(client.get("/api/v1/locations").json()) == 4
    assert len(client.get("/api/v1/tactics").json()) == 3
    assert len(client.get("/api/v1/shop/items").json()) > 0


def test_create_and_get_hero(client):
    created = create_hero(client)
    assert created["name"] == "Artem"
    assert created["gold"] == 50
    assert client.get("/api/v1/heroes/Artem").json()["name"] == "Artem"
    assert client.get("/api/v1/heroes").status_code == 200


def test_duplicate_and_missing_hero_errors(client):
    create_hero(client)
    duplicate = client.post("/api/v1/heroes", json={"name": "Artem", "heroClassCode": "warrior"})
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "HERO_ALREADY_EXISTS"
    missing = client.get("/api/v1/heroes/Ghost")
    assert missing.status_code == 404
    assert missing.json()["code"] == "HERO_NOT_FOUND"


def test_purchase_sale_and_equipment(client):
    create_hero(client)
    purchase = client.post("/api/v1/heroes/Artem/purchases", json={"itemCode": "chainmail"})
    assert purchase.status_code == 200
    assert purchase.json()["hero"]["gold"] == 10
    equip = client.post("/api/v1/heroes/Artem/equipment-changes", json={"inventoryIndex": 0})
    assert equip.status_code == 200
    sale = client.post("/api/v1/heroes/Artem/sales", json={"inventoryIndex": 0})
    assert sale.status_code == 200
    assert sale.json()["price"] == 20


def test_insufficient_gold_and_invalid_inventory_index(client):
    create_hero(client)
    response = client.post("/api/v1/heroes/Artem/purchases", json={"itemCode": "plate-armor"})
    assert response.status_code == 409
    assert response.json()["code"] == "INSUFFICIENT_GOLD"
    bad_index = client.post("/api/v1/heroes/Artem/sales", json={"inventoryIndex": 99})
    assert bad_index.status_code == 400


def test_expedition_and_journal(client):
    create_hero(client)
    response = client.post("/api/v1/heroes/Artem/expeditions", json={
        "locationCode": "forest", "tacticCode": "balanced", "seed": 7
    })
    assert response.status_code == 200
    assert "battle" in response.json()
    assert "hero" in response.json()
    journal = client.get("/api/v1/heroes/Artem/expeditions")
    assert journal.status_code == 200
    assert isinstance(journal.json(), list)


def test_invalid_request_has_consistent_error(client):
    response = client.post("/api/v1/heroes", json={"name": "", "heroClassCode": "warrior"})
    assert response.status_code == 400
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert set(response.json()) == {"code", "message"}


def test_unknown_class_and_blank_name_are_client_errors(client):
    unknown_class = client.post("/api/v1/heroes", json={"name": "NewHero", "heroClassCode": "unknown"})
    assert unknown_class.status_code == 400
    assert unknown_class.json()["code"] == "UNKNOWN_HERO_CLASS"
    blank_name = client.post("/api/v1/heroes", json={"name": "   ", "heroClassCode": "warrior"})
    assert blank_name.status_code == 400
    assert blank_name.json()["code"] == "VALIDATION_ERROR"


def test_created_hero_location_header_is_usable(client):
    response = client.post("/api/v1/heroes", json={"name": "Маг Артур", "heroClassCode": "mage"})
    assert response.status_code == 201
    assert "%20" in response.headers["location"]
    assert client.get(response.headers["location"]).status_code == 200
