def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_identity(client):
    response = client.get("/identity")

    assert response.status_code == 200
    assert response.json() == {
        "assistant_name": "LUNA",
        "wake_word": "LUNA",
    }

