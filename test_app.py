
import os

# Set test database BEFORE importing app
os.environ["MONGO_URI"] = (
    "mongodb://localhost:27017/test_student_db"
)

import pytest
from bson.objectid import ObjectId
from app import app, mongo


@pytest.fixture
def client():
    app.config["TESTING"] = True

    client = app.test_client()

    # Setup: prepare a clean test database
    with app.app_context():
        mongo.db.students.delete_many({})

        mongo.db.students.insert_one({
            "_id": ObjectId("66fddff25f4b5f6a0a123456"),
            "name": "Test Student",
            "email": "test@student.com",
            "course": "Flask"
        })

    yield client

    # Teardown: clean test data after each test
    with app.app_context():
        mongo.db.students.delete_many({})


def test_home_page(client):
    """Test if home page loads correctly"""

    response = client.get('/')

    assert response.status_code == 200
    assert b"Test Student" in response.data


def test_add_student(client):
    """Test adding a new student"""

    data = {
        "name": "New User",
        "email": "new@user.com",
        "course": "Python"
    }

    response = client.post(
        '/add',
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"New User" in response.data


def test_update_student(client):
    """Test updating a student"""

    student_id = "66fddff25f4b5f6a0a123456"

    data = {
        "name": "Updated Name",
        "email": "updated@student.com",
        "course": "Updated Course"
    }

    response = client.post(
        f'/update/{student_id}',
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Updated Name" in response.data


def test_delete_student(client):
    """Test deleting a student"""

    # Insert temporary student
    with app.app_context():
        result = mongo.db.students.insert_one({
            "name": "Temp User",
            "email": "temp@user.com",
            "course": "Temp Course"
        })

        student_id = result.inserted_id

        # Verify student exists before deletion
        assert mongo.db.students.find_one({
            "_id": student_id
        }) is not None

    response = client.get(
        f'/delete/{student_id}',
        follow_redirects=True
    )

    assert response.status_code == 200

    # Verify student has actually been deleted
    with app.app_context():
        deleted_student = mongo.db.students.find_one({
            "_id": student_id
        })

        assert deleted_student is None
