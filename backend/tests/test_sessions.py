"""Multi-session authentication: independent tokens for concurrent users/tabs."""


def _login(client, email, password="SecretPass123"):
    login = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert login.status_code == 200, login.text
    return login.json()


def _register_and_login(client, email, password="SecretPass123"):
    registered = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "display_alias": email.split("@")[0]},
    )
    assert registered.status_code == 201, registered.text
    return _login(client, email, password)


def _me(client, token):
    return client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
    )


def test_concurrent_sessions_for_different_users_and_tabs(client):
    alpha = _register_and_login(client, "alpha@example.com")
    beta = _register_and_login(client, "beta@example.com")
    alpha_second_tab = _login(client, "alpha@example.com")

    assert _me(client, alpha["access_token"]).json()["email"] == "alpha@example.com"
    assert _me(client, beta["access_token"]).json()["email"] == "beta@example.com"
    assert (
        _me(client, alpha_second_tab["access_token"]).json()["email"]
        == "alpha@example.com"
    )

    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": beta["refresh_token"]},
    )
    assert refreshed.status_code == 200
    beta_new = refreshed.json()

    assert _me(client, alpha["access_token"]).status_code == 200
    assert _me(client, beta["access_token"]).status_code == 200
    assert _me(client, beta_new["access_token"]).status_code == 200


def test_refresh_token_rejected_as_access_token(client):
    session = _register_and_login(client, "gamma@example.com")
    assert _me(client, session["refresh_token"]).status_code == 401
