import pytest
import asyncio
from typing import AsyncGenerator, Generator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from httpx import AsyncClient
import os
import tempfile

from backend.app.main import app
from backend.app.db.database import get_db
from backend.app.db.models import Base
from backend.app.core.config import settings


# Test database URL - use in-memory SQLite for tests
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    """Create test database engine"""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        future=True
    )
    
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    # Clean up
    await engine.dispose()


@pytest.fixture
async def test_db(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create test database session"""
    TestSessionLocal = sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    
    async with TestSessionLocal() as session:
        yield session


@pytest.fixture
async def client(test_db) -> AsyncGenerator[AsyncClient, None]:
    """Create test HTTP client"""
    
    # Override the database dependency
    async def override_get_db():
        yield test_db
    
    app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    
    # Clean up
    app.dependency_overrides.clear()


@pytest.fixture
def sample_metadata():
    """Sample metadata for testing"""
    return {
        "dataset_id": "test_dataset_001",
        "file_path": "/data/sensors/lidar_001.pcd",
        "file_size_bytes": 1024000,
        "file_type": "pcd",
        "tags": {
            "driving_condition": "rain",
            "location": "sunnyvale",
            "weather": "cloudy",
            "time_of_day": "evening"
        },
        "sensor_data": {
            "lidar_points": 150000,
            "camera_resolution": "1920x1080",
            "gps_accuracy": 2.5,
            "speed_kmh": 45.0,
            "temperature_c": 22.0
        },
        "source_system": "vehicle_001",
        "ingestion_batch_id": "batch_20231201_001"
    }


@pytest.fixture
def sample_metadata_batch():
    """Sample batch of metadata for testing"""
    return [
        {
            "dataset_id": "test_dataset_batch",
            "file_path": f"/data/sensors/lidar_{i:03d}.pcd",
            "file_size_bytes": 1024000 + i * 1000,
            "file_type": "pcd",
            "tags": {
                "driving_condition": "sunny" if i % 2 == 0 else "rain",
                "location": "sunnyvale",
                "weather": "clear" if i % 2 == 0 else "cloudy",
                "time_of_day": "day" if i % 3 == 0 else "night"
            },
            "sensor_data": {
                "lidar_points": 150000 + i * 1000,
                "camera_resolution": "1920x1080",
                "gps_accuracy": 2.5 + i * 0.1,
                "speed_kmh": 45.0 + i * 2.0
            }
        }
        for i in range(5)
    ]


@pytest.fixture
def invalid_metadata():
    """Invalid metadata for testing validation"""
    return {
        "dataset_id": "",  # Empty required field
        "file_path": "/data/invalid.xyz",  # Invalid extension
        "tags": {
            # Missing required tags
            "optional_tag": "value"
        },
        "sensor_data": {
            "lidar_points": 5000,  # Below minimum threshold
            "camera_resolution": "invalid_format",  # Invalid format
            "gps_accuracy": 50.0  # Above threshold
        }
    }


@pytest.fixture
def temp_json_file():
    """Create temporary JSON file for CLI testing"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        yield f.name
    
    # Clean up
    try:
        os.unlink(f.name)
    except FileNotFoundError:
        pass


@pytest.fixture
def mock_validation_rules():
    """Mock validation rules for testing"""
    return [
        {
            "name": "test_schema_rule",
            "description": "Test schema validation",
            "rule_type": "schema",
            "rule_config": {
                "required_fields": ["dataset_id", "file_path"]
            },
            "severity": "error",
            "is_active": True,
            "applies_to_tags": {}
        },
        {
            "name": "test_range_rule",
            "description": "Test range validation",
            "rule_type": "range",
            "rule_config": {
                "ranges": {
                    "sensor_data.lidar_points": {"min": 10000, "max": 2000000}
                }
            },
            "severity": "error",
            "is_active": True,
            "applies_to_tags": {}
        }
    ]
