"""FR-02 tests for basic record entry and style BOM maintenance."""


def test_records_can_be_created_and_edited(web, login):
    headers = login()
    client = web.post(
        "/records/clients",
        json={"company_name": "Example Apparel", "country": "Bangladesh", "contact_person": "A. Buyer", "email": "buyer@example.com"},
        headers=headers,
    )
    assert client.status_code == 201
    assert client.json()["company_name"] == "Example Apparel"

    supplier = web.post("/records/suppliers", json={"name": "Cotton House", "country": "Bangladesh"}, headers=headers)
    assert supplier.status_code == 201

    unit = web.post("/records/units", json={"name": "yard"}, headers=headers)
    assert unit.status_code == 201
    material = web.post(
        "/records/materials",
        json={"name": "Cotton jersey", "category": "fabric", "unit_id": unit.json()["id"], "hs_code": "600632"},
        headers=headers,
    )
    assert material.status_code == 201
    assert material.json()["unit_name"] == "yard"

    line = web.post("/records/production-lines", json={"name": "Line A"}, headers=headers)
    assert line.status_code == 201
    changed = web.patch(f"/records/production-lines/{line.json()['id']}", json={"name": "Line B"}, headers=headers)
    assert changed.status_code == 200
    assert changed.json()["name"] == "Line B"


def test_style_bom_can_be_replaced_and_is_returned_with_names(web, login):
    headers = login()
    unit = web.post("/records/units", json={"name": "yard"}, headers=headers).json()
    material = web.post(
        "/records/materials",
        json={"name": "Lining", "category": "fabric", "unit_id": unit["id"]},
        headers=headers,
    ).json()
    style = web.post(
        "/records/styles",
        json={
            "style_no": "ST-100",
            "description": "Basic shirt",
            "smv": 12.5,
            "bom_items": [{"material_id": material["id"], "consumption": 1.25, "consumption_basis": "per_piece"}],
        },
        headers=headers,
    )
    assert style.status_code == 201
    assert style.json()["bom_items"][0]["material_name"] == "Lining"

    updated = web.patch(
        f"/records/styles/{style.json()['id']}",
        json={
            "description": "Basic shirt v2",
            "bom_items": [{"material_id": material["id"], "consumption": 1.5, "consumption_basis": "per_dozen"}],
        },
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["description"] == "Basic shirt v2"
    assert updated.json()["bom_items"][0]["consumption_basis"] == "per_dozen"


def test_records_reject_duplicate_names_and_unknown_units(web, login):
    headers = login()
    payload = {"company_name": "Unique Buyer", "country": "Bangladesh"}
    assert web.post("/records/clients", json=payload, headers=headers).status_code == 201
    assert web.post("/records/clients", json=payload, headers=headers).status_code == 409
    bad_material = web.post(
        "/records/materials",
        json={"name": "Fabric", "category": "fabric", "unit_id": 999},
        headers=headers,
    )
    assert bad_material.status_code == 422
