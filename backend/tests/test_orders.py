"""First M5 slice: create and list orders with size/colour quantities."""


def make_order_dependencies(web, headers):
    client = web.post(
        "/records/clients",
        json={"company_name": "Northwind Clothing", "country": "Bangladesh"},
        headers=headers,
    ).json()
    unit = web.post("/records/units", json={"name": "piece"}, headers=headers).json()
    material = web.post(
        "/records/materials",
        json={"name": "Cotton jersey", "category": "fabric", "unit_id": unit["id"]},
        headers=headers,
    ).json()
    style = web.post(
        "/records/styles",
        json={
            "style_no": "NW-100",
            "description": "Basic tee",
            "bom_items": [{"material_id": material["id"], "consumption": 1, "consumption_basis": "per_piece"}],
        },
        headers=headers,
    ).json()
    return client, style


def test_create_and_list_order_with_size_colour_rows(web, login):
    headers = login()
    client, style = make_order_dependencies(web, headers)
    created = web.post(
        "/orders",
        json={
            "order_no": "NW-2027-01",
            "client_id": client["id"],
            "style_id": style["id"],
            "unit_price": "5.25",
            "currency": "USD",
            "delivery_date": "2027-03-15",
            "items": [
                {"size": "M", "colour": "Navy", "pieces": 120},
                {"size": "L", "colour": "Navy", "pieces": 80},
            ],
        },
        headers=headers,
    )
    assert created.status_code == 201
    order = created.json()
    assert order["status"] == "inquiry"
    assert order["client_name"] == "Northwind Clothing"
    assert order["style_no"] == "NW-100"
    assert [(item["size"], item["colour"], item["pieces"]) for item in order["items"]] == [
        ("M", "Navy", 120), ("L", "Navy", 80)
    ]

    listed = web.get("/orders", headers=headers)
    assert listed.status_code == 200
    assert listed.json()[0]["order_no"] == "NW-2027-01"
    searched = web.get("/orders", params={"q": "navy", "status": "inquiry"}, headers=headers)
    assert len(searched.json()) == 1
    history = web.get(f"/orders/{order['id']}/status-history", headers=headers).json()
    assert len(history) == 1
    assert history[0]["old_status"] is None
    assert history[0]["new_status"] == "inquiry"


def test_order_rejects_duplicate_size_colour_pairs_and_duplicate_order_number(web, login):
    headers = login()
    client, style = make_order_dependencies(web, headers)
    payload = {
        "order_no": "NW-DUP-1",
        "client_id": client["id"],
        "style_id": style["id"],
        "unit_price": "5.25",
        "currency": "USD",
        "delivery_date": "2027-03-15",
        "items": [
            {"size": "M", "colour": "Navy", "pieces": 10},
            {"size": "m", "colour": " navy ", "pieces": 5},
        ],
    }
    assert web.post("/orders", json=payload, headers=headers).status_code == 422

    payload["items"] = [{"size": "M", "colour": "Navy", "pieces": 10}]
    assert web.post("/orders", json=payload, headers=headers).status_code == 201
    assert web.post("/orders", json=payload, headers=headers).status_code == 409


def test_order_rejects_delivery_date_in_the_past(web, login):
    headers = login()
    client, style = make_order_dependencies(web, headers)
    reply = web.post(
        "/orders",
        json={
            "order_no": "NW-PAST-1", "client_id": client["id"], "style_id": style["id"],
            "unit_price": "5.25", "currency": "USD", "delivery_date": "2000-01-01",
            "items": [{"size": "M", "colour": "Navy", "pieces": 25}],
        },
        headers=headers,
    )
    assert reply.status_code == 422


def test_only_admin_and_merchandiser_can_create_orders(web, add_user, login):
    client, style = make_order_dependencies(web, login())
    payload = {
        "order_no": "NW-ROLE-1", "client_id": client["id"], "style_id": style["id"],
        "unit_price": "4.00", "currency": "USD", "delivery_date": "2027-03-15",
        "items": [{"size": "S", "colour": "Black", "pieces": 12}],
    }
    assert web.post("/orders", json=payload, headers=add_user("management")).status_code == 403


def test_order_lifecycle_records_each_valid_transition_and_rejects_skips(web, login):
    headers = login()
    client, style = make_order_dependencies(web, headers)
    created = web.post(
        "/orders",
        json={
            "order_no": "NW-LIFE-1", "client_id": client["id"], "style_id": style["id"],
            "unit_price": "5.25", "currency": "USD", "delivery_date": "2027-03-15",
            "items": [{"size": "M", "colour": "Navy", "pieces": 25}],
        },
        headers=headers,
    ).json()
    order_id = created["id"]

    skipped = web.post(f"/orders/{order_id}/status", json={"status": "shipped"}, headers=headers)
    assert skipped.status_code == 409
    for status in ("costed", "confirmed", "material_sourcing", "in_production", "quality_check", "shipped", "paid", "closed"):
        changed = web.post(f"/orders/{order_id}/status", json={"status": status}, headers=headers)
        assert changed.status_code == 200
        assert changed.json()["status"] == status
        if status in ("in_production", "quality_check"):
            cancelled = web.post(f"/orders/{order_id}/status", json={"status": "cancelled"}, headers=headers)
            assert cancelled.status_code == 409

    history = web.get(f"/orders/{order_id}/status-history", headers=headers)
    assert history.status_code == 200
    assert [entry["new_status"] for entry in history.json()] == [
        "inquiry", "costed", "confirmed", "material_sourcing", "in_production", "quality_check", "shipped", "paid", "closed",
    ]
    assert web.post(f"/orders/{order_id}/status", json={"status": "cancelled"}, headers=headers).status_code == 409


def test_merchandiser_can_start_material_sourcing_after_confirmation(web, login, add_user):
    admin_headers = login()
    client, style = make_order_dependencies(web, admin_headers)
    merch_headers = add_user("merchandiser")
    created = web.post(
        "/orders",
        json={
            "order_no": "NW-SOURCE-1", "client_id": client["id"], "style_id": style["id"],
            "unit_price": "5.25", "currency": "USD", "delivery_date": "2027-03-15",
            "items": [{"size": "M", "colour": "Navy", "pieces": 25}],
        },
        headers=merch_headers,
    ).json()
    for status in ("costed", "confirmed", "material_sourcing"):
        reply = web.post(f"/orders/{created['id']}/status", json={"status": status}, headers=merch_headers)
        assert reply.status_code == 200
        assert reply.json()["status"] == status
