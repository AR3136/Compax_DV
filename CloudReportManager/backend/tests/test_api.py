import pytest
from httpx import AsyncClient
from main import app
from datetime import datetime, timedelta

API_KEY = "super-secret-key"

@pytest.mark.asyncio
async def test_query_data():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        # Query with no filters
        response = await ac.get("/api/query")
        assert response.status_code == 200
        assert "items" in response.json()
        assert "total" in response.json()

@pytest.mark.asyncio
async def test_query_with_source():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/api/query", params={"source": "PLC1"})
        assert response.status_code == 200
        data = response.json()
        for item in data["items"]:
            assert item["source"] == "PLC1"

@pytest.mark.asyncio
async def test_export_csv():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/api/export", params={"format": "csv"})
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv"
        assert "attachment" in response.headers["content-disposition"]

@pytest.mark.asyncio
async def test_export_txt():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/api/export", params={"format": "txt"})
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/plain"
        assert "attachment" in response.headers["content-disposition"]

@pytest.mark.asyncio
async def test_ingest_protected():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        # No header
        response = await ac.post("/api/ingest", json=[])
        assert response.status_code == 403
        
        # Wrong key
        response = await ac.post("/api/ingest", json=[], headers={"X-API-KEY": "wrong"})
        assert response.status_code == 403
        
        # Correct key
        response = await ac.post("/api/ingest", json=[], headers={"X-API-KEY": API_KEY})
        assert response.status_code == 200
