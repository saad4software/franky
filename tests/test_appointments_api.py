"""HTTP tests for `/appointments` routes."""

from __future__ import annotations

from httpx import AsyncClient


def _sample_create_payload() -> dict:
    return {
        "title": "Annual checkup",
        "description": "Routine visit",
        "start_time": "2026-06-01T10:00:00+00:00",
        "end_time": "2026-06-01T11:00:00+00:00",
        "location": "Main clinic",
        "status": "scheduled",
    }


def _unwrap_success_json(data: dict) -> dict | list:
    assert data.get("success") is True
    assert "data" in data
    return data["data"]


async def test_list_appointments_empty(client: AsyncClient) -> None:
    response = await client.get("/appointments/")
    assert response.status_code == 200
    body = response.json()
    assert _unwrap_success_json(body) == []


async def test_create_and_get_appointment(client: AsyncClient) -> None:
    payload = _sample_create_payload()
    create_res = await client.post("/appointments/", json=payload)
    assert create_res.status_code == 201
    created = _unwrap_success_json(create_res.json())
    assert created["title"] == payload["title"]
    assert created["id"] is not None
    appointment_id = created["id"]

    get_res = await client.get(f"/appointments/{appointment_id}")
    assert get_res.status_code == 200
    fetched = _unwrap_success_json(get_res.json())
    assert fetched["id"] == appointment_id
    assert fetched["title"] == payload["title"]


async def test_get_appointment_not_found(client: AsyncClient) -> None:
    response = await client.get("/appointments/99999")
    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["data"] is None


async def test_list_pagination(client: AsyncClient) -> None:
    for i in range(3):
        await client.post(
            "/appointments/",
            json={
                **_sample_create_payload(),
                "title": f"Appt {i}",
            },
        )

    all_res = await client.get("/appointments/", params={"limit": 100})
    assert len(_unwrap_success_json(all_res.json())) == 3

    page = await client.get("/appointments/", params={"offset": 1, "limit": 2})
    assert len(_unwrap_success_json(page.json())) == 2


async def test_update_appointment(client: AsyncClient) -> None:
    create_res = await client.post("/appointments/", json=_sample_create_payload())
    appointment_id = _unwrap_success_json(create_res.json())["id"]

    patch_res = await client.patch(
        f"/appointments/{appointment_id}",
        json={"title": "Updated title", "status": "completed"},
    )
    assert patch_res.status_code == 200
    updated = _unwrap_success_json(patch_res.json())
    assert updated["title"] == "Updated title"
    assert updated["status"] == "completed"


async def test_update_not_found(client: AsyncClient) -> None:
    response = await client.patch(
        "/appointments/99999",
        json={"title": "Nope"},
    )
    assert response.status_code == 404
    assert response.json()["success"] is False


async def test_delete_appointment(client: AsyncClient) -> None:
    create_res = await client.post("/appointments/", json=_sample_create_payload())
    appointment_id = _unwrap_success_json(create_res.json())["id"]

    delete_res = await client.delete(f"/appointments/{appointment_id}")
    assert delete_res.status_code == 204
    assert delete_res.content == b""

    get_res = await client.get(f"/appointments/{appointment_id}")
    assert get_res.status_code == 404


async def test_delete_not_found(client: AsyncClient) -> None:
    response = await client.delete("/appointments/99999")
    assert response.status_code == 404
    assert response.json()["success"] is False


async def test_create_validation_error(client: AsyncClient) -> None:
    response = await client.post(
        "/appointments/",
        json={"title": ""},
    )
    assert response.status_code == 400
    body = response.json()
    assert body["success"] is False
    assert body["data"] is None
