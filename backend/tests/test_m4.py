"""M4 user-management and searchable audit-trail coverage."""


def test_admin_can_list_and_update_staff_accounts(web, login, add_user):
    staff_headers = add_user("accountant")
    staff_id = web.get("/auth/me", headers=staff_headers).json()["id"]

    listed = web.get("/users", headers=login())
    assert listed.status_code == 200
    assert any(user["id"] == staff_id for user in listed.json())

    changed = web.patch(f"/users/{staff_id}", json={"name": "Accounts Team", "is_active": False}, headers=login())
    assert changed.status_code == 200
    assert changed.json()["name"] == "Accounts Team"
    assert changed.json()["is_active"] is False


def test_audit_search_filters_by_changed_value_and_table(web, login, add_user):
    staff_headers = add_user("accountant")
    staff_id = web.get("/auth/me", headers=staff_headers).json()["id"]
    changed = web.patch(
        f"/users/{staff_id}",
        json={"name": "M4 Search Target"},
        headers=login(),
    )
    assert changed.status_code == 200

    found = web.get("/audit-logs", params={"q": "M4 Search Target", "action": "update", "table_name": "users"}, headers=login())
    assert found.status_code == 200
    assert len(found.json()) == 1
    assert found.json()[0]["new"]["name"] == "M4 Search Target"
    assert found.json()[0]["user_name"] == "Admin"


def test_management_can_read_audit_but_merchandiser_cannot(web, add_user):
    assert web.get("/audit-logs", headers=add_user("management")).status_code == 200
    assert web.get("/audit-logs", headers=add_user("merchandiser")).status_code == 403
