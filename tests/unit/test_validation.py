import pytest
from backend.app.validation.base import ValidationEngine, ValidationSeverity
from backend.app.validation.rules import (
    SchemaValidationRule,
    RangeValidationRule,
    CompletenessValidationRule,
    LidarValidationRule,
    CameraValidationRule,
    GPSValidationRule,
    FileValidationRule,
    ConsistencyValidationRule
)


class TestValidationRules:
    """Test individual validation rules"""
    
    @pytest.mark.asyncio
    async def test_schema_validation_rule(self):
        """Test schema validation rule"""
        rule = SchemaValidationRule(
            name="test_schema",
            config={"required_fields": ["dataset_id", "file_path", "tags"]},
            severity=ValidationSeverity.ERROR
        )
        
        # Valid metadata
        valid_metadata = {
            "dataset_id": "test_001",
            "file_path": "/data/test.pcd",
            "tags": {"location": "test"}
        }
        
        results = await rule.validate(valid_metadata)
        assert len(results) == 0  # No validation errors
        
        # Invalid metadata - missing required field
        invalid_metadata = {
            "dataset_id": "test_001",
            # Missing file_path and tags
        }
        
        results = await rule.validate(invalid_metadata)
        assert len(results) == 2  # Two missing fields
        assert all(not r.is_valid for r in results)
        assert all(r.severity == ValidationSeverity.ERROR for r in results)
    
    @pytest.mark.asyncio
    async def test_range_validation_rule(self):
        """Test range validation rule"""
        rule = RangeValidationRule(
            name="test_range",
            config={
                "ranges": {
                    "sensor_data.lidar_points": {"min": 10000, "max": 2000000},
                    "sensor_data.gps_accuracy": {"min": 0, "max": 10}
                }
            }
        )
        
        # Valid metadata
        valid_metadata = {
            "sensor_data": {
                "lidar_points": 150000,
                "gps_accuracy": 2.5
            }
        }
        
        results = await rule.validate(valid_metadata)
        assert len(results) == 0
        
        # Invalid metadata - values out of range
        invalid_metadata = {
            "sensor_data": {
                "lidar_points": 5000,  # Below minimum
                "gps_accuracy": 15.0   # Above maximum
            }
        }
        
        results = await rule.validate(invalid_metadata)
        assert len(results) == 2
        assert all(not r.is_valid for r in results)
    
    @pytest.mark.asyncio
    async def test_completeness_validation_rule(self):
        """Test completeness validation rule"""
        rule = CompletenessValidationRule(
            name="test_completeness",
            config={
                "required_tags": ["driving_condition", "location"],
                "required_sensors": ["lidar_points"]
            }
        )
        
        # Valid metadata
        valid_metadata = {
            "tags": {
                "driving_condition": "rain",
                "location": "sunnyvale"
            },
            "sensor_data": {
                "lidar_points": 150000
            }
        }
        
        results = await rule.validate(valid_metadata)
        assert len(results) == 0
        
        # Invalid metadata - missing required tags and sensors
        invalid_metadata = {
            "tags": {
                "optional_tag": "value"
            },
            "sensor_data": {}
        }
        
        results = await rule.validate(invalid_metadata)
        assert len(results) == 3  # Two missing tags + one missing sensor
    
    @pytest.mark.asyncio
    async def test_lidar_validation_rule(self):
        """Test LiDAR-specific validation rule"""
        rule = LidarValidationRule(
            name="test_lidar",
            config={
                "min_points": 10000,
                "max_points": 2000000
            }
        )
        
        # Valid LiDAR data
        valid_metadata = {
            "sensor_data": {
                "lidar_points": 150000
            }
        }
        
        results = await rule.validate(valid_metadata)
        assert len(results) == 0
        
        # Invalid LiDAR data
        invalid_metadata = {
            "sensor_data": {
                "lidar_points": 5000  # Below minimum
            }
        }
        
        results = await rule.validate(invalid_metadata)
        assert len(results) == 1
        assert not results[0].is_valid
        assert "below minimum threshold" in results[0].message
    
    @pytest.mark.asyncio
    async def test_camera_validation_rule(self):
        """Test camera-specific validation rule"""
        rule = CameraValidationRule(
            name="test_camera",
            config={
                "min_width": 640,
                "min_height": 480
            }
        )
        
        # Valid camera data
        valid_metadata = {
            "sensor_data": {
                "camera_resolution": "1920x1080"
            }
        }
        
        results = await rule.validate(valid_metadata)
        assert len(results) == 0
        
        # Invalid camera data - wrong format
        invalid_metadata = {
            "sensor_data": {
                "camera_resolution": "invalid_format"
            }
        }
        
        results = await rule.validate(invalid_metadata)
        assert len(results) == 1
        assert not results[0].is_valid
        assert "not in valid format" in results[0].message
    
    @pytest.mark.asyncio
    async def test_gps_validation_rule(self):
        """Test GPS-specific validation rule"""
        rule = GPSValidationRule(
            name="test_gps",
            config={
                "max_accuracy_meters": 10.0
            }
        )
        
        # Valid GPS data
        valid_metadata = {
            "sensor_data": {
                "gps_accuracy": 2.5
            }
        }
        
        results = await rule.validate(valid_metadata)
        assert len(results) == 0
        
        # Invalid GPS data - poor accuracy
        invalid_metadata = {
            "sensor_data": {
                "gps_accuracy": 15.0
            }
        }
        
        results = await rule.validate(invalid_metadata)
        assert len(results) == 1
        assert not results[0].is_valid
        assert results[0].severity == ValidationSeverity.WARNING  # GPS accuracy is usually a warning
    
    @pytest.mark.asyncio
    async def test_file_validation_rule(self):
        """Test file-specific validation rule"""
        rule = FileValidationRule(
            name="test_file",
            config={
                "allowed_extensions": ["pcd", "las", "ply"],
                "max_size_bytes": 1024 * 1024 * 1024  # 1GB
            }
        )
        
        # Valid file data
        valid_metadata = {
            "file_path": "/data/test.pcd",
            "file_size_bytes": 1024000
        }
        
        results = await rule.validate(valid_metadata)
        assert len(results) == 0
        
        # Invalid file data - wrong extension
        invalid_metadata = {
            "file_path": "/data/test.xyz",
            "file_size_bytes": 1024000
        }
        
        results = await rule.validate(invalid_metadata)
        assert len(results) == 1
        assert not results[0].is_valid
        assert "not allowed" in results[0].message


class TestValidationEngine:
    """Test the validation engine"""
    
    @pytest.mark.asyncio
    async def test_validation_engine_basic(self):
        """Test basic validation engine functionality"""
        engine = ValidationEngine()
        
        # Add a simple rule
        rule = SchemaValidationRule(
            name="test_rule",
            config={"required_fields": ["dataset_id"]},
            severity=ValidationSeverity.ERROR
        )
        engine.add_rule(rule)
        
        # Valid metadata
        valid_metadata = {"dataset_id": "test_001"}
        results, metrics, rules_executed = await engine.validate(valid_metadata)
        
        assert len(results) == 0
        assert "test_rule" in rules_executed
        assert metrics.overall_score > 0.8  # Should have high quality score
    
    @pytest.mark.asyncio
    async def test_validation_engine_multiple_rules(self):
        """Test validation engine with multiple rules"""
        engine = ValidationEngine()
        
        # Add multiple rules
        schema_rule = SchemaValidationRule(
            name="schema_rule",
            config={"required_fields": ["dataset_id", "file_path"]},
            severity=ValidationSeverity.ERROR
        )
        
        range_rule = RangeValidationRule(
            name="range_rule",
            config={
                "ranges": {
                    "sensor_data.lidar_points": {"min": 10000, "max": 2000000}
                }
            }
        )
        
        engine.add_rule(schema_rule)
        engine.add_rule(range_rule)
        
        # Test with metadata that fails multiple rules
        invalid_metadata = {
            "dataset_id": "test_001",
            # Missing file_path
            "sensor_data": {
                "lidar_points": 5000  # Below minimum
            }
        }
        
        results, metrics, rules_executed = await engine.validate(invalid_metadata)
        
        assert len(results) == 2  # Two validation failures
        assert len(rules_executed) == 2
        assert metrics.overall_score < 0.5  # Should have low quality score
    
    @pytest.mark.asyncio
    async def test_quality_metrics_calculation(self):
        """Test quality metrics calculation"""
        engine = ValidationEngine()
        
        # Add rules that will generate different types of issues
        schema_rule = SchemaValidationRule(
            name="schema_rule",
            config={"required_fields": ["dataset_id", "file_path", "tags"]},
            severity=ValidationSeverity.ERROR
        )
        
        gps_rule = GPSValidationRule(
            name="gps_rule",
            config={"max_accuracy_meters": 5.0}
        )
        
        engine.add_rule(schema_rule)
        engine.add_rule(gps_rule)
        
        # Test with partially valid metadata
        metadata = {
            "dataset_id": "test_001",
            "file_path": "/data/test.pcd",
            # Missing tags (error)
            "sensor_data": {
                "gps_accuracy": 8.0  # Warning level issue
            }
        }
        
        results, metrics, rules_executed = await engine.validate(metadata)
        
        # Should have one error and one warning
        errors = [r for r in results if not r.is_valid and r.severity == ValidationSeverity.ERROR]
        warnings = [r for r in results if not r.is_valid and r.severity == ValidationSeverity.WARNING]
        
        assert len(errors) == 1
        assert len(warnings) == 1
        
        # Quality scores should reflect the issues
        assert 0.0 <= metrics.completeness_score <= 1.0
        assert 0.0 <= metrics.accuracy_score <= 1.0
        assert 0.0 <= metrics.consistency_score <= 1.0
        assert 0.0 <= metrics.timeliness_score <= 1.0
        assert 0.0 <= metrics.overall_score <= 1.0
    
    @pytest.mark.asyncio
    async def test_rule_management(self):
        """Test adding and removing rules"""
        engine = ValidationEngine()
        
        # Initially no rules
        assert len(engine.rules) == 0
        
        # Add a rule
        rule = SchemaValidationRule(
            name="test_rule",
            config={"required_fields": ["dataset_id"]},
            severity=ValidationSeverity.ERROR
        )
        engine.add_rule(rule)
        assert len(engine.rules) == 1
        
        # Remove the rule
        engine.remove_rule("test_rule")
        assert len(engine.rules) == 0
        
        # Try to remove non-existent rule (should not error)
        engine.remove_rule("non_existent_rule")
        assert len(engine.rules) == 0
