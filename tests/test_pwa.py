def test_manifest_served(client):
    res = client.get("/manifest.webmanifest")
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("application/manifest+json")
    data = res.json()
    assert data["name"] == "BNI Referral Portal"
    assert data["display"] == "standalone"
    assert data["start_url"] == "/"
    assert any(icon["sizes"] == "512x512" for icon in data["icons"])


def test_service_worker_served(client):
    res = client.get("/static/sw.js")
    assert res.status_code == 200
    assert "text/javascript" in res.headers["content-type"]
    assert "bni-portal" in res.text


def test_pwa_icons_served(client):
    assert client.get("/static/img/icon-192.png").status_code == 200
    assert client.get("/static/img/icon-512.png").status_code == 200
    assert client.get("/static/img/apple-touch-icon.png").status_code == 200
    assert client.get("/static/img/favicon.svg").status_code == 200


def test_login_page_links_pwa(client):
    html = client.get("/login").text
    assert 'rel="manifest"' in html
    assert 'apple-touch-icon' in html
    assert 'serviceWorker' in html


def test_static_not_no_store(client):
    # Static assets must be cacheable for the service worker to work.
    res = client.get("/static/css/app.css")
    assert res.status_code == 200
    assert "no-store" not in res.headers.get("cache-control", "")


def test_api_requests_still_no_store(client, member_token):
    res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {member_token}"})
    assert res.status_code == 200
    assert "no-store" in res.headers.get("cache-control", "")
