import io


def test_document_upload_extraction_mismatch_and_verification(client, records_headers):
    projects = client.get("/api/projects", headers=records_headers).json()
    demo_proj = next(p for p in projects if p["project_code"] == "DEMO-NH16-CHN-KVP")
    parcels = client.get(f"/api/parcels?project_id={demo_proj['id']}", headers=records_headers).json()
    target_parcel = parcels[0]

    # Upload a text-based PDF fixture with deliberate survey mismatch to test anomaly detection
    sample_text = (
        b"Patta No: PAT-9988\n"
        b"Survey No: 999/9Z\n"
        b"Subdivision No: 9Z\n"
        b"Recorded Owner: Test Claimant Name\n"
        b"Village: Red Hills (DEMO)\n"
        b"Taluk: Madhavaram\n"
        b"District: Tiruvallur\n"
        b"Land Extent: 5.50 Acres\n"
        b"Land Classification: Residential\n"
        b"Registration Date: 2023-05-10\n"
        b"Issuing Authority: Tahsildar Madhavaram\n"
    )
    files = {"file": ("test_patta_mismatch.pdf", io.BytesIO(sample_text), "application/pdf")}
    data = {
        "project_id": str(demo_proj["id"]),
        "document_category": "Patta",
        "parcel_id": str(target_parcel["id"]),
    }

    up_res = client.post("/api/documents/upload", headers=records_headers, data=data, files=files)
    assert up_res.status_code == 201, up_res.text
    doc = up_res.json()
    assert doc["extracted_fields"]["survey_number"] == "999/9Z"
    assert len(doc["inconsistencies"]) >= 1  # Survey mismatch + extent discrepancy flagged

    # Officer human verification workflow
    ver_res = client.post(
        f"/api/documents/{doc['id']}/verify",
        headers=records_headers,
        json={"status": "Verified", "officer_comments": "Cross-checked with FMB register during test."},
    )
    assert ver_res.status_code == 200
    assert ver_res.json()["verification_status"] == "Verified"


def test_reject_invalid_file_extension(client, records_headers):
    projects = client.get("/api/projects", headers=records_headers).json()
    pid = projects[0]["id"]
    files = {"file": ("malicious.exe", io.BytesIO(b"MZ1234"), "application/octet-stream")}
    res = client.post(
        "/api/documents/upload",
        headers=records_headers,
        data={"project_id": str(pid), "document_category": "Patta"},
        files=files,
    )
    assert res.status_code == 400