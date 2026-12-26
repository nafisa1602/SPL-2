"""FR-01 Login and access, FR-12 Audit trail."""

COSTING = {
    "pieces": 7891,
    "unit_price": "4.75",
    "material_cost": "23999.53",
    "wash_per_dozen": "4.50",
    "cm_per_dozen": "13.00",
    "additional_percent": "7",
}


def test_wrong_password_is_refused(web):
    reply = web.post("/auth/login", data={"username": "admin@example.com", "password": "wrong"})
    assert reply.status_code == 401


def test_me_shows_the_role_but_never_the_password(web, login):
    me = web.get("/auth/me", headers=login()).json()
    assert me["role"] == "administrator"
    assert not any("password" in key for key in me)


def test_no_login_means_no_access(web):
    assert web.get("/users").status_code == 401
    assert web.post("/costing/calculate", json=COSTING).status_code == 401


def test_only_the_administrator_manages_users(web, add_user):
    assert web.get("/users", headers=add_user("merchandiser")).status_code == 403


def test_profit_is_hidden_from_the_production_officer(web, add_user):
    production = add_user("production_officer")
    merchandiser = add_user("merchandiser")
    assert web.post("/costing/calculate", json=COSTING, headers=production).status_code == 403
    reply = web.post("/costing/calculate", json=COSTING, headers=merchandiser)
    assert reply.json()["planned_profit"] == -648.75


def test_deactivated_user_is_locked_out_at_once(web, login, add_user):
    accountant = add_user("accountant")
    user_id = web.get("/auth/me", headers=accountant).json()["id"]
    web.patch(f"/users/{user_id}", json={"is_active": False}, headers=login())
    assert web.get("/auth/me", headers=accountant).status_code == 401


def test_same_email_cannot_be_used_twice(web, login):
    again = {"name": "X", "email": "ADMIN@example.com", "password": "long-enough", "role": "accountant"}
    assert web.post("/users", json=again, headers=login()).status_code == 409


def test_administrator_cannot_lock_themselves_out(web, login):
    assert web.patch("/users/1", json={"is_active": False}, headers=login()).status_code == 409


def test_changes_are_written_to_the_audit_trail(web, login, add_user):
    add_user("accountant")
    web.patch("/users/2", json={"name": "New name"}, headers=login())
    latest = web.get("/audit-logs", headers=login()).json()[0]
    assert latest["action"] == "update"
    assert latest["old"]["name"] == "accountant"
    assert latest["new"]["name"] == "New name"
    assert "password" not in str(latest)
