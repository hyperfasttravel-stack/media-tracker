from fastapi.testclient import TestClient
from main import app
from parser import parse_media_title

client = TestClient(app)


def test_parse_anime_title():
    res = parse_media_title("Клинок, рассекающий демонов 1 сезон 5 серия смотреть онлайн бесплатно", duration_min=24)
    assert res["title_ru"] == "Клинок, рассекающий демонов"
    assert res["category"] == "anime"
    assert res["season"] == 1
    assert res["episode"] == 5


def test_parse_series_s_e():
    res = parse_media_title("Во все тяжкие S03E07 — HD 1080", duration_min=48)
    assert res["title_ru"] == "Во все тяжкие"
    assert res["category"] == "series"
    assert res["season"] == 3
    assert res["episode"] == 7


def test_parse_movie():
    res = parse_media_title("Интерстеллар (2014) смотреть онлайн в хорошем качестве", duration_min=169)
    assert res["title_ru"] == "Интерстеллар"
    assert res["category"] == "movie"
    assert res["episode"] == 1


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_watch_requires_token():
    resp = client.post("/api/watch", json={"raw_title": "Наруто 1 серия", "duration_min": 24})
    assert resp.status_code == 401
