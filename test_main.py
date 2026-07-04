import os
import pytest
from fastapi.testclient import TestClient

# Import the FastAPI app and the DB_FILE variable from main
import main
from main import app

# We override the database file name to ensure tests don't affect our production database
main.DB_FILE = "test_notes.db"

@pytest.fixture(scope="module", autouse=True)
def setup_and_teardown_db():
    """
    Setup: Initialize the clean test database before running tests.
    Teardown: Delete the test database file after all tests finish.
    """
    # Force db re-initialization with the new test db file
    main.init_db()
    
    yield  # This is where the tests will run
    
    # Cleanup after tests finish
    if os.path.exists("test_notes.db"):
        os.remove("test_notes.db")


def test_get_notes_initially_empty():
    """
    Test that the notes list is empty on a fresh database.
    """
    client = TestClient(app)
    response = client.get("/api/notes")
    assert response.status_code == 200
    assert response.json() == []


def test_create_note():
    """
    Test creating a new note via the POST API.
    """
    client = TestClient(app)
    note_data = {
        "title": "Test Title",
        "content": "Test content details...",
        "color": "#bfdbfe"
    }
    
    response = client.post("/api/notes", json=note_data)
    assert response.status_code == 201
    
    data = response.json()
    assert "id" in data
    assert data["title"] == "Test Title"
    assert data["content"] == "Test content details..."
    assert data["color"] == "#bfdbfe"
    assert "created_at" in data
    
    # Verify the note is now returned by the GET API
    get_response = client.get("/api/notes")
    assert get_response.status_code == 200
    notes = get_response.json()
    assert len(notes) == 1
    assert notes[0]["id"] == data["id"]
    assert notes[0]["title"] == "Test Title"


def test_create_note_validation():
    """
    Test that sending empty title AND empty content returns a 400 Bad Request.
    """
    client = TestClient(app)
    invalid_data = {
        "title": "   ",
        "content": "   "
    }
    response = client.post("/api/notes", json=invalid_data)
    assert response.status_code == 400
    assert "detail" in response.json()


def test_delete_note():
    """
    Test deleting a note via the DELETE API.
    """
    client = TestClient(app)
    # First, create a note
    response = client.post("/api/notes", json={"title": "Delete Me", "content": "Quickly"})
    note_id = response.json()["id"]
    
    # Delete it
    del_response = client.delete(f"/api/notes/{note_id}")
    assert del_response.status_code == 200
    assert del_response.json() == {"message": f"Note with ID {note_id} deleted successfully"}
    
    # Try deleting it again (should return 404)
    del_response_again = client.delete(f"/api/notes/{note_id}")
    assert del_response_again.status_code == 404
