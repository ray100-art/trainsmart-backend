"""People registry: search and update validation."""
from tests.conftest import get_token


def _person(client, headers, **overrides):
    body = {
        "national_id": "12345678", "first_name": "Jane", "middle_name": "Akinyi",
        "last_name": "Wanjiku", "gender": "Female", "qualification": "Nurse",
        "facility": "KNH", "county": "Nairobi",
    }
    body.update(overrides)
    res = client.post("/api/v1/people", json=body, headers=headers)
    assert res.status_code == 201, res.json()
    return res.json()


def test_search_by_full_name_and_id(client):
    h = {"Authorization": f"Bearer {get_token(client, 'trainer1', 'Trainer1234!')}"}
    _person(client, h)
    _person(client, h, national_id="87654321", first_name="John", middle_name=None, last_name="Kamau")

    for q, expected in [("Jane Wanjiku", "Jane"), ("wanjiku jane", "Jane"),
                        ("Jane Akinyi Wanjiku", "Jane"), ("12345678", "Jane"), ("John Kamau", "John")]:
        items = client.get("/api/v1/people", params={"q": q}, headers=h).json()["items"]
        assert [p["first_name"] for p in items] == [expected], q

    assert client.get("/api/v1/people", params={"q": "Jane Kamau"}, headers=h).json()["items"] == []


def test_blank_required_field_rejected_on_update(client):
    h = {"Authorization": f"Bearer {get_token(client, 'trainer1', 'Trainer1234!')}"}
    pid = _person(client, h)["id"]
    res = client.patch(f"/api/v1/people/{pid}", json={"facility": "   "}, headers=h)
    assert res.status_code == 400
    res = client.patch(f"/api/v1/people/{pid}", json={"phone": ""}, headers=h)
    assert res.status_code == 200
