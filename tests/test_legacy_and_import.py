"""Tests for legacy certificate verification and import."""
import io

from tests.conftest import get_token


def test_verify_legacy_certificate(client):
    admin_h = {"Authorization": f"Bearer {get_token(client, 'sysadmin', 'Admin1234!')}"}

    csv_data = """serial,participant_name,cadre,facility,course,county,start_date,end_date,post_test_score,issued_date,era
LEG-PRE-2015-001,Peter Ochieng,Nurse,KNH,HIV Basics,Nairobi,2015-03-01,2015-03-05,90,2015-03-10,pre_2018
"""
    res = client.post(
        "/api/v1/certificates/legacy/import",
        files={"file": ("legacy.csv", io.BytesIO(csv_data.encode()), "text/csv")},
        headers=admin_h,
    )
    assert res.status_code == 200
    assert res.json()["imported"] == 1

    res = client.get("/api/v1/certificates/verify/LEG-PRE-2015-001?era=pre_2018")
    assert res.status_code == 200
    data = res.json()
    assert data["valid"] is True
    assert data["source"] == "legacy"
    assert data["era"] == "pre_2018"
    assert data["participant_name"] == "Peter Ochieng"


def test_verify_legacy_wrong_era_not_found(client):
    admin_h = {"Authorization": f"Bearer {get_token(client, 'sysadmin', 'Admin1234!')}"}
    csv_data = """serial,participant_name,cadre,facility,course,county,start_date,end_date,post_test_score,issued_date,era
LEG-POST-2019-001,Mary Achieng,Nurse,KNH,HIV Refresher,Nairobi,2019-03-01,2019-03-05,88,2019-03-10,post_2018
"""
    client.post(
        "/api/v1/certificates/legacy/import",
        files={"file": ("legacy.csv", io.BytesIO(csv_data.encode()), "text/csv")},
        headers=admin_h,
    )

    res = client.get("/api/v1/certificates/verify/LEG-POST-2019-001?era=pre_2018")
    assert res.status_code == 404


def test_bulk_import_participants(client):
    trainer_h = {"Authorization": f"Bearer {get_token(client, 'trainer1', 'Trainer1234!')}"}
    county_h = {"Authorization": f"Bearer {get_token(client, 'county1', 'County1234!')}"}

    res = client.post("/api/v1/sessions", json={
        "title": "Bulk Import Training", "county": "Nairobi",
        "facility": "KNH", "start_date": "2026-06-01", "end_date": "2026-06-05",
    }, headers=trainer_h)
    sid = res.json()["id"]
    client.patch(f"/api/v1/sessions/{sid}/approve", headers=county_h)

    csv_data = """name,cadre,facility,staff_number,status,pre_test_score,post_test_score
Alice Mwangi,Nurse,KNH,MOH001,PRESENT,60,85
Bob Otieno,Doctor,KNH,,PRESENT,70,90
"""
    res = client.post(
        f"/api/v1/sessions/{sid}/participants/import",
        files={"file": ("participants.csv", io.BytesIO(csv_data.encode()), "text/csv")},
        headers=trainer_h,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["imported"] == 2
    assert body["errors"] == []

    res = client.get(f"/api/v1/sessions/{sid}", headers=trainer_h)
    assert len(res.json()["participants"]) == 2


def test_participant_import_accepts_excel_headers_and_skips_duplicates(client):
    trainer_h = {"Authorization": f"Bearer {get_token(client, 'trainer1', 'Trainer1234!')}"}
    county_h = {"Authorization": f"Bearer {get_token(client, 'county1', 'County1234!')}"}
    sid = client.post("/api/v1/sessions", json={
        "title": "Excel Import", "county": "Nairobi",
        "facility": "KNH", "start_date": "2026-06-01", "end_date": "2026-06-05",
    }, headers=trainer_h).json()["id"]
    client.patch(f"/api/v1/sessions/{sid}/approve", headers=county_h)

    # Excel-style: BOM, capitalised headers with spaces, a repeated row
    csv_data = "﻿Name,Cadre,Facility,Staff Number,Status,Pre Test Score,Post Test Score\r\n" \
               "Alice Mwangi,Nurse,KNH,MOH001,present,60,85\r\n" \
               "Bob Otieno,Doctor,KNH,,PRESENT,70,90\r\n" \
               "alice  mwangi,Nurse,knh,,PRESENT,60,85\r\n"
    upload = lambda: client.post(
        f"/api/v1/sessions/{sid}/participants/import",
        files={"file": ("p.csv", io.BytesIO(csv_data.encode("utf-8")), "text/csv")},
        headers=trainer_h,
    ).json()

    body = upload()
    assert body["imported"] == 2, body
    assert len(body["errors"]) == 1 and "already in this session" in body["errors"][0]["message"]

    again = upload()
    assert again["imported"] == 0
    assert len(again["errors"]) == 3

    parts = client.get(f"/api/v1/sessions/{sid}", headers=trainer_h).json()["participants"]
    assert len(parts) == 2
    alice = next(p for p in parts if p["name"] == "Alice Mwangi")
    assert alice["post_test_score"] == 85 and alice["staff_number"] == "MOH001"


def test_legacy_import_skips_serial_repeated_in_same_file(client):
    admin_h = {"Authorization": f"Bearer {get_token(client, 'sysadmin', 'Admin1234!')}"}
    row = "MOH-LEG-NAI-2017-00099,Jane W,Nurse,KNH,HIV Training,Nairobi,2017-06-01,2017-06-05,85,2017-06-10,pre_2018"
    csv_data = ("Serial,Participant Name,Cadre,Facility,Course,County,Start Date,End Date,"
                "Post Test Score,Issued Date,Era\n" + row + "\n" + row + "\n")
    res = client.post(
        "/api/v1/certificates/legacy/import",
        files={"file": ("legacy.csv", io.BytesIO(csv_data.encode()), "text/csv")},
        headers=admin_h,
    )
    assert res.status_code == 200, res.json()
    assert res.json()["imported"] == 1
    assert res.json()["skipped"] == 1
