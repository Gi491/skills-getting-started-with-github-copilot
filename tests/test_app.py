from fastapi.testclient import TestClient
import pytest

from src.app import activities, app


TEST_ACTIVITY = "Test Activity"


@pytest.fixture
def client_and_activity(monkeypatch):
    monkeypatch.setitem(
        activities,
        TEST_ACTIVITY,
        {
            "description": "Activity used by API tests",
            "schedule": "Mondays",
            "max_participants": 10,
            "participants": [],
        },
    )
    with TestClient(app) as client:
        yield client, activities[TEST_ACTIVITY]


def test_get_activities_returns_activity_data_and_disables_caching(client_and_activity):
    # Arrange
    client, activity = client_and_activity

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json()[TEST_ACTIVITY] == activity
    assert response.headers["cache-control"] == "no-store"


def test_signup_adds_participant(client_and_activity):
    # Arrange
    client, activity = client_and_activity
    email = "student@example.edu"

    # Act
    response = client.post(
        f"/activities/{TEST_ACTIVITY}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for {TEST_ACTIVITY}"}
    assert email in activity["participants"]


def test_signup_rejects_duplicate_participant(client_and_activity):
    # Arrange
    client, activity = client_and_activity
    email = "student@example.edu"
    activity["participants"].append(email)

    # Act
    response = client.post(
        f"/activities/{TEST_ACTIVITY}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"
    assert activity["participants"] == [email]


def test_signup_rejects_unknown_activity(client_and_activity):
    # Arrange
    client, _ = client_and_activity

    # Act
    response = client.post(
        "/activities/Unknown%20Activity/signup",
        params={"email": "student@example.edu"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant(client_and_activity):
    # Arrange
    client, activity = client_and_activity
    email = "student@example.edu"
    activity["participants"].append(email)

    # Act
    response = client.delete(
        f"/activities/{TEST_ACTIVITY}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {email} from {TEST_ACTIVITY}"}
    assert email not in activity["participants"]


def test_unregister_rejects_unknown_activity(client_and_activity):
    # Arrange
    client, _ = client_and_activity

    # Act
    response = client.delete(
        "/activities/Unknown%20Activity/signup",
        params={"email": "student@example.edu"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_rejects_unregistered_participant(client_and_activity):
    # Arrange
    client, activity = client_and_activity
    email = "student@example.edu"

    # Act
    response = client.delete(
        f"/activities/{TEST_ACTIVITY}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"
    assert activity["participants"] == []
