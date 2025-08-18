import pytest
from httpx import AsyncClient
import json
from uuid import UUID


class TestMetadataAPI:
    """Test metadata API endpoints"""
    
    @pytest.mark.asyncio
    async def test_create_metadata(self, client: AsyncClient, sample_metadata):
        """Test creating metadata record"""
        response = await client.post("/api/v1/metadata/", json=sample_metadata)
        
        assert response.status_code == 201
        data = response.json()
        
        assert data["dataset_id"] == sample_metadata["dataset_id"]
        assert data["file_path"] == sample_metadata["file_path"]
        assert data["tags"] == sample_metadata["tags"]
        assert data["sensor_data"] == sample_metadata["sensor_data"]
        assert "id" in data
        assert "created_at" in data
        
        # Validate UUID format
        UUID(data["id"])  # Should not raise exception
    
    @pytest.mark.asyncio
    async def test_get_metadata(self, client: AsyncClient, sample_metadata):
        """Test retrieving metadata record"""
        # First create a record
        create_response = await client.post("/api/v1/metadata/", json=sample_metadata)
        created_data = create_response.json()
        metadata_id = created_data["id"]
        
        # Then retrieve it
        response = await client.get(f"/api/v1/metadata/{metadata_id}")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["id"] == metadata_id
        assert data["dataset_id"] == sample_metadata["dataset_id"]
        assert data["file_path"] == sample_metadata["file_path"]
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_metadata(self, client: AsyncClient):
        """Test retrieving non-existent metadata"""
        fake_uuid = "00000000-0000-0000-0000-000000000000"
        response = await client.get(f"/api/v1/metadata/{fake_uuid}")
        
        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["detail"].lower()
    
    @pytest.mark.asyncio
    async def test_update_metadata(self, client: AsyncClient, sample_metadata):
        """Test updating metadata record"""
        # Create a record
        create_response = await client.post("/api/v1/metadata/", json=sample_metadata)
        created_data = create_response.json()
        metadata_id = created_data["id"]
        
        # Update it
        update_data = {
            "tags": {
                "driving_condition": "sunny",  # Changed from rain
                "location": "palo_alto",       # Changed from sunnyvale
                "new_tag": "new_value"
            }
        }
        
        response = await client.put(f"/api/v1/metadata/{metadata_id}", json=update_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["id"] == metadata_id
        assert data["tags"]["driving_condition"] == "sunny"
        assert data["tags"]["location"] == "palo_alto"
        assert data["tags"]["new_tag"] == "new_value"
        assert "updated_at" in data
    
    @pytest.mark.asyncio
    async def test_delete_metadata(self, client: AsyncClient, sample_metadata):
        """Test deleting metadata record"""
        # Create a record
        create_response = await client.post("/api/v1/metadata/", json=sample_metadata)
        created_data = create_response.json()
        metadata_id = created_data["id"]
        
        # Delete it
        response = await client.delete(f"/api/v1/metadata/{metadata_id}")
        
        assert response.status_code == 204
        
        # Verify it's gone
        get_response = await client.get(f"/api/v1/metadata/{metadata_id}")
        assert get_response.status_code == 404
    
    @pytest.mark.asyncio
    async def test_search_metadata_simple(self, client: AsyncClient, sample_metadata_batch):
        """Test simple metadata search"""
        # Create multiple records
        for metadata in sample_metadata_batch:
            await client.post("/api/v1/metadata/", json=metadata)
        
        # Search by tags
        response = await client.get(
            "/api/v1/metadata/search/simple",
            params={"tags": "driving_condition:sunny", "limit": 10}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "results" in data
        assert "total_count" in data
        assert data["total_count"] >= 0
        
        # All results should have sunny driving condition
        for result in data["results"]:
            assert result["tags"]["driving_condition"] == "sunny"
    
    @pytest.mark.asyncio
    async def test_search_metadata_advanced(self, client: AsyncClient, sample_metadata_batch):
        """Test advanced metadata search"""
        # Create multiple records
        for metadata in sample_metadata_batch:
            await client.post("/api/v1/metadata/", json=metadata)
        
        # Advanced search with multiple filters
        search_query = {
            "tags": {
                "driving_condition": "rain",
                "location": "sunnyvale"
            },
            "sensor_filters": {
                "lidar_points": {"min": 150000}
            },
            "limit": 5,
            "offset": 0,
            "order_by": "created_at",
            "order_direction": "desc"
        }
        
        response = await client.post("/api/v1/metadata/search", json=search_query)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "results" in data
        assert len(data["results"]) <= 5
        
        # Verify filters are applied
        for result in data["results"]:
            assert result["tags"]["driving_condition"] == "rain"
            assert result["tags"]["location"] == "sunnyvale"
    
    @pytest.mark.asyncio
    async def test_batch_create_metadata(self, client: AsyncClient, sample_metadata_batch):
        """Test batch metadata creation"""
        response = await client.post("/api/v1/metadata/batch", json=sample_metadata_batch)
        
        assert response.status_code == 200
        data = response.json()
        
        assert len(data) == len(sample_metadata_batch)
        
        # Verify all records were created
        for i, record in enumerate(data):
            assert record["dataset_id"] == sample_metadata_batch[i]["dataset_id"]
            assert record["file_path"] == sample_metadata_batch[i]["file_path"]
    
    @pytest.mark.asyncio
    async def test_batch_create_too_large(self, client: AsyncClient):
        """Test batch creation with too many records"""
        # Create a batch that's too large (>100 records)
        large_batch = [{"dataset_id": f"test_{i}", "file_path": f"/data/{i}.pcd", "tags": {}} for i in range(101)]
        
        response = await client.post("/api/v1/metadata/batch", json=large_batch)
        
        assert response.status_code == 400
        data = response.json()
        assert "exceed 100" in data["detail"]
    
    @pytest.mark.asyncio
    async def test_get_dataset_metadata(self, client: AsyncClient, sample_metadata_batch):
        """Test getting all metadata for a dataset"""
        dataset_id = "test_dataset_specific"
        
        # Create records with specific dataset ID
        for i, metadata in enumerate(sample_metadata_batch):
            metadata_copy = metadata.copy()
            metadata_copy["dataset_id"] = dataset_id
            await client.post("/api/v1/metadata/", json=metadata_copy)
        
        # Get dataset metadata
        response = await client.get(f"/api/v1/metadata/dataset/{dataset_id}")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["total_count"] == len(sample_metadata_batch)
        assert len(data["results"]) == len(sample_metadata_batch)
        
        # All results should belong to the same dataset
        for result in data["results"]:
            assert result["dataset_id"] == dataset_id
    
    @pytest.mark.asyncio
    async def test_get_tag_statistics(self, client: AsyncClient, sample_metadata_batch):
        """Test getting tag statistics"""
        # Create records
        for metadata in sample_metadata_batch:
            await client.post("/api/v1/metadata/", json=metadata)
        
        # Get global statistics
        response = await client.get("/api/v1/metadata/stats/tags")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "tag_keys" in data
        assert "tag_values" in data
        
        # Should have common tags
        assert "driving_condition" in data["tag_keys"]
        assert "location" in data["tag_keys"]
    
    @pytest.mark.asyncio
    async def test_validate_metadata_endpoint(self, client: AsyncClient, sample_metadata):
        """Test manual metadata validation endpoint"""
        # Create a record
        create_response = await client.post("/api/v1/metadata/", json=sample_metadata)
        created_data = create_response.json()
        metadata_id = created_data["id"]
        
        # Trigger validation
        response = await client.post(f"/api/v1/metadata/{metadata_id}/validate")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "metadata_id" in data
        assert "overall_score" in data
        assert "is_valid" in data
        assert "completeness_score" in data
        assert "accuracy_score" in data
        assert "consistency_score" in data
        assert "timeliness_score" in data
        
        # Scores should be between 0 and 1
        assert 0.0 <= data["overall_score"] <= 1.0
        assert 0.0 <= data["completeness_score"] <= 1.0
        assert 0.0 <= data["accuracy_score"] <= 1.0


class TestQualityAPI:
    """Test quality and validation API endpoints"""
    
    @pytest.mark.asyncio
    async def test_get_quality_report(self, client: AsyncClient, sample_metadata_batch):
        """Test getting quality report for a dataset"""
        dataset_id = "test_quality_dataset"
        
        # Create records and trigger validation
        for metadata in sample_metadata_batch:
            metadata_copy = metadata.copy()
            metadata_copy["dataset_id"] = dataset_id
            create_response = await client.post("/api/v1/metadata/", json=metadata_copy)
            created_data = create_response.json()
            
            # Trigger validation for each record
            await client.post(f"/api/v1/metadata/{created_data['id']}/validate")
        
        # Get quality report
        response = await client.get(f"/api/v1/quality/report/{dataset_id}")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["dataset_id"] == dataset_id
        assert "quality_summary" in data
        assert "validation_summary" in data
        assert "recommendations" in data
    
    @pytest.mark.asyncio
    async def test_validate_dataset(self, client: AsyncClient, sample_metadata_batch):
        """Test dataset validation endpoint"""
        dataset_id = "test_validation_dataset"
        
        # Create records
        for metadata in sample_metadata_batch:
            metadata_copy = metadata.copy()
            metadata_copy["dataset_id"] = dataset_id
            await client.post("/api/v1/metadata/", json=metadata_copy)
        
        # Trigger dataset validation
        response = await client.post(f"/api/v1/quality/validate/dataset/{dataset_id}")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "message" in data
        assert "status" in data
        assert data["status"] == "processing"
    
    @pytest.mark.asyncio
    async def test_get_quality_summary(self, client: AsyncClient, sample_metadata):
        """Test getting quality summary for a dataset"""
        dataset_id = "test_summary_dataset"
        
        # Create a record and validate it
        metadata_copy = sample_metadata.copy()
        metadata_copy["dataset_id"] = dataset_id
        create_response = await client.post("/api/v1/metadata/", json=metadata_copy)
        created_data = create_response.json()
        
        # Trigger validation
        await client.post(f"/api/v1/metadata/{created_data['id']}/validate")
        
        # Get quality summary
        response = await client.get(f"/api/v1/quality/summary/{dataset_id}")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["dataset_id"] == dataset_id
        assert "total_checks" in data
        assert "valid_checks" in data
        assert "quality_scores" in data
        assert "metric_averages" in data
    
    @pytest.mark.asyncio
    async def test_get_validation_rules(self, client: AsyncClient):
        """Test getting validation rules"""
        response = await client.get("/api/v1/quality/rules")
        
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        # Should have some default rules
        assert len(data) >= 0
    
    @pytest.mark.asyncio
    async def test_create_validation_rule(self, client: AsyncClient):
        """Test creating a custom validation rule"""
        rule_data = {
            "name": "test_custom_rule",
            "description": "Test custom validation rule",
            "rule_type": "range",
            "rule_config": {
                "ranges": {
                    "sensor_data.custom_field": {"min": 0, "max": 100}
                }
            },
            "severity": "warning",
            "is_active": True,
            "applies_to_tags": {}
        }
        
        response = await client.post("/api/v1/quality/rules", json=rule_data)
        
        assert response.status_code == 201
        data = response.json()
        
        assert data["name"] == rule_data["name"]
        assert data["rule_type"] == rule_data["rule_type"]
        assert data["severity"] == rule_data["severity"]
        assert data["is_active"] == rule_data["is_active"]


class TestHealthAndRoot:
    """Test health check and root endpoints"""
    
    @pytest.mark.asyncio
    async def test_health_check(self, client: AsyncClient):
        """Test health check endpoint"""
        response = await client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data
        assert "service" in data
    
    @pytest.mark.asyncio
    async def test_root_endpoint(self, client: AsyncClient):
        """Test root endpoint"""
        response = await client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "message" in data
        assert "version" in data
        assert "docs_url" in data
        assert "api_url" in data
    
    @pytest.mark.asyncio
    async def test_openapi_docs(self, client: AsyncClient):
        """Test OpenAPI documentation endpoint"""
        response = await client.get("/docs")
        
        assert response.status_code == 200
        # Should return HTML content
        assert "text/html" in response.headers.get("content-type", "")
    
    @pytest.mark.asyncio
    async def test_404_handling(self, client: AsyncClient):
        """Test 404 error handling"""
        response = await client.get("/nonexistent/endpoint")
        
        assert response.status_code == 404
        data = response.json()
        
        assert "error" in data
        assert "message" in data
        assert "timestamp" in data
