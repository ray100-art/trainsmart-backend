"""Report review workflow: rejected reports reopen training data; approval needs a resubmission."""
from tests.conftest import get_token


def _setup_reported_session(client):
    trainer_h = {"Authorization": f"Bearer {get_token(client, 'trainer1', 'Trainer1234!')}"}
    county_h = {"Authorization": f"Bearer {get_token(client, 'county1', 'County1234!')}"}

    sid = client.post("/api/v1/sessions", json={
        "title": "Report Workflow", "county": "Nairobi", "facility": "KNH",
        "start_date": "2026-06-01", "end_date": "2026-06-05",
    }, headers=trainer_h).json()["id"]
    assert client.patch(f"/api/v1/sessions/{sid}/approve", headers=county_h).status_code == 200

    pid = client.post(f"/api/v1/sessions/{sid}/participants", json={
        "name": "Jane Wanjiku", "cadre": "Nurse", "facility": "KNH", "status": "PRESENT",
    }, headers=trainer_h).json()["id"]

    res = client.patch(f"/api/v1/sessions/{sid}/report", json={
        "summary": "Done.", "challenges": "", "recommendations": "",
    }, headers=trainer_h)
    assert res.status_code == 200
    return sid, pid, trainer_h, county_h


def test_scores_locked_while_report_pending(client):
    sid, pid, trainer_h, _ = _setup_reported_session(client)
    res = client.patch(f"/api/v1/sessions/{sid}/participants/{pid}/scores",
                       json={"post_test_score": 90}, headers=trainer_h)
    assert res.status_code == 400


def test_rejected_report_reopens_training_data(client):
    sid, pid, trainer_h, county_h = _setup_reported_session(client)
    res = client.patch(f"/api/v1/sessions/{sid}/report/reject",
                       json={"note": "Post-test scores missing"}, headers=county_h)
    assert res.status_code == 200

    res = client.patch(f"/api/v1/sessions/{sid}/participants/{pid}/scores",
                       json={"post_test_score": 90}, headers=trainer_h)
    assert res.status_code == 200, res.json()
    assert res.json()["post_test_score"] == 90

    # Resubmitting locks the data again
    res = client.patch(f"/api/v1/sessions/{sid}/report", json={
        "summary": "Scores added.", "challenges": "", "recommendations": "",
    }, headers=trainer_h)
    assert res.status_code == 200
    res = client.patch(f"/api/v1/sessions/{sid}/participants/{pid}/scores",
                       json={"post_test_score": 95}, headers=trainer_h)
    assert res.status_code == 400


def test_rejected_report_cannot_be_approved_without_resubmission(client):
    sid, _, trainer_h, county_h = _setup_reported_session(client)
    client.patch(f"/api/v1/sessions/{sid}/report/reject", json={"note": "Fix"}, headers=county_h)

    res = client.patch(f"/api/v1/sessions/{sid}/report/approve", headers=county_h)
    assert res.status_code == 400

    client.patch(f"/api/v1/sessions/{sid}/report", json={
        "summary": "Fixed.", "challenges": "", "recommendations": "",
    }, headers=trainer_h)
    res = client.patch(f"/api/v1/sessions/{sid}/report/approve", headers=county_h)
    assert res.status_code == 200


def test_partial_score_update_keeps_other_score(client):
    trainer_h = {"Authorization": f"Bearer {get_token(client, 'trainer1', 'Trainer1234!')}"}
    county_h = {"Authorization": f"Bearer {get_token(client, 'county1', 'County1234!')}"}
    sid = client.post("/api/v1/sessions", json={
        "title": "Partial", "county": "Nairobi", "facility": "KNH",
        "start_date": "2026-06-01", "end_date": "2026-06-05",
    }, headers=trainer_h).json()["id"]
    client.patch(f"/api/v1/sessions/{sid}/approve", headers=county_h)
    pid = client.post(f"/api/v1/sessions/{sid}/participants", json={
        "name": "A B", "cadre": "Nurse", "facility": "KNH",
    }, headers=trainer_h).json()["id"]

    client.patch(f"/api/v1/sessions/{sid}/participants/{pid}/scores",
                 json={"pre_test_score": 55}, headers=trainer_h)
    res = client.patch(f"/api/v1/sessions/{sid}/participants/{pid}/scores",
                       json={"post_test_score": 85}, headers=trainer_h)
    assert res.json()["pre_test_score"] == 55
    assert res.json()["post_test_score"] == 85


def test_certificate_emails_use_each_participants_own_facility(client):
    from unittest.mock import patch
    from app.core.config import settings

    trainer_h = {"Authorization": f"Bearer {get_token(client, 'trainer1', 'Trainer1234!')}"}
    county_h = {"Authorization": f"Bearer {get_token(client, 'county1', 'County1234!')}"}
    nat_h = {"Authorization": f"Bearer {get_token(client, 'natadmin', 'NatAdmin1!')}"}
    sid = client.post("/api/v1/sessions", json={
        "title": "Email Test", "county": "Nairobi", "facility": "KNH",
        "start_date": "2026-06-01", "end_date": "2026-06-05",
    }, headers=trainer_h).json()["id"]
    client.patch(f"/api/v1/sessions/{sid}/approve", headers=county_h)
    # Names match seeded users, so emails resolve via the unique-name lookup
    for name, facility in [("Trainer One", "KNH"), ("Trainer Two", "Mbagathi Hospital")]:
        pid = client.post(f"/api/v1/sessions/{sid}/participants", json={
            "name": name, "cadre": "Nurse", "facility": facility,
        }, headers=trainer_h).json()["id"]
        client.patch(f"/api/v1/sessions/{sid}/participants/{pid}/scores",
                     json={"post_test_score": 90}, headers=trainer_h)
    client.patch(f"/api/v1/sessions/{sid}/report", json={"summary": "Done."}, headers=trainer_h)
    client.patch(f"/api/v1/sessions/{sid}/report/approve", headers=county_h)

    sent = {}
    with patch.object(settings, "EMAIL_ENABLED", True), \
         patch("app.services.certificate_service.send_certificate_email",
               side_effect=lambda **kw: sent.__setitem__(kw["full_name"], kw["facility"])):
        res = client.patch(f"/api/v1/certificates/sessions/{sid}/issue", headers=nat_h)
    assert res.status_code == 200, res.json()
    assert sent == {"Trainer One": "KNH", "Trainer Two": "Mbagathi Hospital"}
