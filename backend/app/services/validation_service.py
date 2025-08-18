from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Dict, Any, List, Optional, Tuple
from uuid import UUID
import time

from backend.app.db.models import QualityCheck, ValidationRule as DBValidationRule, DatasetMetadata
from backend.app.validation.base import ValidationEngine, ValidationResult, QualityMetrics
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


class ValidationService:
    """Service for managing data validation and quality checks"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.engine = ValidationEngine()
        self._initialize_default_rules()
    
    def _initialize_default_rules(self):
        """Initialize default validation rules"""
        
        # Schema validation
        schema_rule = SchemaValidationRule(
            name="required_fields",
            config={
                "required_fields": ["dataset_id", "file_path", "tags"]
            }
        )
        self.engine.add_rule(schema_rule)
        
        # Completeness validation
        completeness_rule = CompletenessValidationRule(
            name="required_tags",
            config={
                "required_tags": ["driving_condition", "location"],
                "required_sensors": ["lidar_points"]
            }
        )
        self.engine.add_rule(completeness_rule)
        
        # LiDAR validation
        lidar_rule = LidarValidationRule(
            name="lidar_validation",
            config={
                "min_points": 10000,
                "max_points": 2000000
            }
        )
        self.engine.add_rule(lidar_rule)
        
        # Camera validation
        camera_rule = CameraValidationRule(
            name="camera_validation",
            config={
                "min_width": 640,
                "min_height": 480
            }
        )
        self.engine.add_rule(camera_rule)
        
        # GPS validation
        gps_rule = GPSValidationRule(
            name="gps_validation",
            config={
                "max_accuracy_meters": 10.0
            }
        )
        self.engine.add_rule(gps_rule)
        
        # File validation
        file_rule = FileValidationRule(
            name="file_validation",
            config={
                "allowed_extensions": ["pcd", "las", "ply", "jpg", "png", "mp4", "avi"],
                "max_size_bytes": 1024 * 1024 * 1024  # 1GB
            }
        )
        self.engine.add_rule(file_rule)
        
        # Range validation for sensor data
        range_rule = RangeValidationRule(
            name="sensor_ranges",
            config={
                "ranges": {
                    "sensor_data.gps_accuracy": {"min": 0, "max": 50},
                    "sensor_data.speed_kmh": {"min": 0, "max": 200},
                    "sensor_data.temperature_c": {"min": -40, "max": 60},
                    "sensor_data.humidity_percent": {"min": 0, "max": 100}
                }
            }
        )
        self.engine.add_rule(range_rule)
        
        # Consistency validation
        consistency_rule = ConsistencyValidationRule(
            name="consistency_validation",
            config={}
        )
        self.engine.add_rule(consistency_rule)
    
    async def validate_metadata(self, metadata_id: UUID) -> Optional[QualityCheck]:
        """Validate metadata and store quality check results"""
        
        # Get metadata record
        result = await self.db.execute(
            select(DatasetMetadata).where(DatasetMetadata.id == metadata_id)
        )
        metadata_record = result.scalar_one_or_none()
        
        if not metadata_record:
            return None
        
        # Convert to dictionary for validation
        metadata_dict = {
            "dataset_id": metadata_record.dataset_id,
            "file_path": metadata_record.file_path,
            "file_size_bytes": metadata_record.file_size_bytes,
            "file_type": metadata_record.file_type,
            "tags": metadata_record.tags or {},
            "sensor_data": metadata_record.sensor_data or {},
            "source_system": metadata_record.source_system,
            "ingestion_batch_id": metadata_record.ingestion_batch_id
        }
        
        # Run validation
        start_time = time.time()
        validation_results, quality_metrics, rules_executed = await self.engine.validate(metadata_dict)
        execution_time = int((time.time() - start_time) * 1000)  # Convert to milliseconds
        
        # Separate errors and warnings
        errors = [r.dict() for r in validation_results if not r.is_valid and r.severity.value == "error"]
        warnings = [r.dict() for r in validation_results if not r.is_valid and r.severity.value == "warning"]
        
        # Determine overall validity
        is_valid = len(errors) == 0
        
        # Create quality check record
        quality_check = QualityCheck(
            metadata_id=metadata_id,
            completeness_score=quality_metrics.completeness_score,
            accuracy_score=quality_metrics.accuracy_score,
            consistency_score=quality_metrics.consistency_score,
            timeliness_score=quality_metrics.timeliness_score,
            overall_score=quality_metrics.overall_score,
            is_valid=is_valid,
            validation_errors=errors,
            validation_warnings=warnings,
            rules_executed=rules_executed,
            execution_time_ms=execution_time
        )
        
        self.db.add(quality_check)
        await self.db.commit()
        await self.db.refresh(quality_check)
        
        return quality_check
    
    async def batch_validate_dataset(self, dataset_id: str) -> Dict[str, Any]:
        """Validate all metadata records in a dataset"""
        
        # Get all metadata for the dataset
        result = await self.db.execute(
            select(DatasetMetadata).where(DatasetMetadata.dataset_id == dataset_id)
        )
        metadata_records = result.scalars().all()
        
        validation_summary = {
            "dataset_id": dataset_id,
            "total_records": len(metadata_records),
            "validated_records": 0,
            "valid_records": 0,
            "invalid_records": 0,
            "avg_quality_score": 0.0,
            "validation_errors": [],
            "validation_warnings": []
        }
        
        if not metadata_records:
            return validation_summary
        
        total_quality_score = 0.0
        all_errors = []
        all_warnings = []
        
        # Validate each record
        for metadata_record in metadata_records:
            quality_check = await self.validate_metadata(metadata_record.id)
            
            if quality_check:
                validation_summary["validated_records"] += 1
                total_quality_score += quality_check.overall_score
                
                if quality_check.is_valid:
                    validation_summary["valid_records"] += 1
                else:
                    validation_summary["invalid_records"] += 1
                
                all_errors.extend(quality_check.validation_errors)
                all_warnings.extend(quality_check.validation_warnings)
        
        # Calculate averages
        if validation_summary["validated_records"] > 0:
            validation_summary["avg_quality_score"] = total_quality_score / validation_summary["validated_records"]
        
        validation_summary["validation_errors"] = all_errors
        validation_summary["validation_warnings"] = all_warnings
        
        return validation_summary
    
    async def get_quality_report(self, dataset_id: str) -> Dict[str, Any]:
        """Generate a comprehensive quality report for a dataset"""
        
        # Get quality checks for the dataset
        result = await self.db.execute(
            select(QualityCheck)
            .join(DatasetMetadata, QualityCheck.metadata_id == DatasetMetadata.id)
            .where(DatasetMetadata.dataset_id == dataset_id)
            .order_by(QualityCheck.checked_at.desc())
        )
        quality_checks = result.scalars().all()
        
        if not quality_checks:
            return {
                "dataset_id": dataset_id,
                "total_records": 0,
                "message": "No quality checks found for this dataset"
            }
        
        # Calculate summary statistics
        total_records = len(quality_checks)
        valid_records = sum(1 for qc in quality_checks if qc.is_valid)
        
        avg_completeness = sum(qc.completeness_score for qc in quality_checks) / total_records
        avg_accuracy = sum(qc.accuracy_score for qc in quality_checks) / total_records
        avg_consistency = sum(qc.consistency_score for qc in quality_checks) / total_records
        avg_timeliness = sum(qc.timeliness_score for qc in quality_checks) / total_records
        avg_overall = sum(qc.overall_score for qc in quality_checks) / total_records
        
        # Collect all errors and warnings
        all_errors = []
        all_warnings = []
        error_counts = {}
        warning_counts = {}
        
        for qc in quality_checks:
            all_errors.extend(qc.validation_errors)
            all_warnings.extend(qc.validation_warnings)
            
            # Count error types
            for error in qc.validation_errors:
                rule_name = error.get('rule_name', 'unknown')
                error_counts[rule_name] = error_counts.get(rule_name, 0) + 1
            
            # Count warning types
            for warning in qc.validation_warnings:
                rule_name = warning.get('rule_name', 'unknown')
                warning_counts[rule_name] = warning_counts.get(rule_name, 0) + 1
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            avg_completeness, avg_accuracy, avg_consistency, 
            error_counts, warning_counts
        )
        
        return {
            "dataset_id": dataset_id,
            "total_records": total_records,
            "quality_summary": {
                "valid_records": valid_records,
                "invalid_records": total_records - valid_records,
                "validity_rate": valid_records / total_records,
                "avg_completeness_score": round(avg_completeness, 3),
                "avg_accuracy_score": round(avg_accuracy, 3),
                "avg_consistency_score": round(avg_consistency, 3),
                "avg_timeliness_score": round(avg_timeliness, 3),
                "avg_overall_score": round(avg_overall, 3)
            },
            "validation_summary": {
                "total_errors": len(all_errors),
                "total_warnings": len(all_warnings),
                "error_types": dict(sorted(error_counts.items(), key=lambda x: x[1], reverse=True)),
                "warning_types": dict(sorted(warning_counts.items(), key=lambda x: x[1], reverse=True))
            },
            "recommendations": recommendations,
            "generated_at": time.time()
        }
    
    def _generate_recommendations(self, completeness: float, accuracy: float, 
                                consistency: float, error_counts: Dict[str, int], 
                                warning_counts: Dict[str, int]) -> List[str]:
        """Generate recommendations based on quality metrics"""
        recommendations = []
        
        if completeness < 0.7:
            recommendations.append("Improve data completeness by ensuring all required fields are populated")
        
        if accuracy < 0.8:
            recommendations.append("Review data validation rules and fix common validation errors")
        
        if consistency < 0.7:
            recommendations.append("Implement cross-field validation to improve data consistency")
        
        # Specific recommendations based on error types
        if "lidar_validation" in error_counts and error_counts["lidar_validation"] > 0:
            recommendations.append("Review LiDAR sensor configuration and point cloud quality")
        
        if "camera_validation" in error_counts and error_counts["camera_validation"] > 0:
            recommendations.append("Check camera settings and resolution requirements")
        
        if "gps_validation" in error_counts and error_counts["gps_validation"] > 0:
            recommendations.append("Improve GPS accuracy or review positioning requirements")
        
        if "required_tags" in error_counts and error_counts["required_tags"] > 0:
            recommendations.append("Ensure all required tags are properly set during data ingestion")
        
        if not recommendations:
            recommendations.append("Data quality is good. Continue monitoring for consistency.")
        
        return recommendations
    
    async def create_custom_rule(self, rule_data: Dict[str, Any]) -> DBValidationRule:
        """Create a custom validation rule"""
        db_rule = DBValidationRule(
            name=rule_data["name"],
            description=rule_data.get("description"),
            rule_type=rule_data["rule_type"],
            rule_config=rule_data["rule_config"],
            severity=rule_data.get("severity", "error"),
            is_active=rule_data.get("is_active", True),
            applies_to_tags=rule_data.get("applies_to_tags", {})
        )
        
        self.db.add(db_rule)
        await self.db.commit()
        await self.db.refresh(db_rule)
        
        return db_rule
    
    async def get_validation_rules(self) -> List[DBValidationRule]:
        """Get all validation rules"""
        result = await self.db.execute(
            select(DBValidationRule).where(DBValidationRule.is_active == True)
        )
        return list(result.scalars().all())
