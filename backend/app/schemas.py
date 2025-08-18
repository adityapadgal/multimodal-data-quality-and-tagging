from pydantic import BaseModel, Field, validator
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from uuid import UUID
import json


class MetadataCreate(BaseModel):
    """Schema for creating new metadata records"""
    dataset_id: str = Field(..., min_length=1, max_length=255)
    file_path: str = Field(..., min_length=1)
    file_size_bytes: Optional[int] = Field(None, ge=0)
    file_type: Optional[str] = Field(None, max_length=50)
    tags: Dict[str, Any] = Field(default_factory=dict)
    sensor_data: Dict[str, Any] = Field(default_factory=dict)
    source_system: Optional[str] = Field(None, max_length=100)
    ingestion_batch_id: Optional[str] = Field(None, max_length=255)
    
    @validator('tags')
    def validate_tags(cls, v):
        if not isinstance(v, dict):
            raise ValueError('Tags must be a dictionary')
        return v
    
    @validator('sensor_data')
    def validate_sensor_data(cls, v):
        if not isinstance(v, dict):
            raise ValueError('Sensor data must be a dictionary')
        return v


class MetadataUpdate(BaseModel):
    """Schema for updating metadata records"""
    file_path: Optional[str] = None
    file_size_bytes: Optional[int] = Field(None, ge=0)
    file_type: Optional[str] = Field(None, max_length=50)
    tags: Optional[Dict[str, Any]] = None
    sensor_data: Optional[Dict[str, Any]] = None
    source_system: Optional[str] = Field(None, max_length=100)
    ingestion_batch_id: Optional[str] = Field(None, max_length=255)


class MetadataResponse(BaseModel):
    """Schema for metadata responses"""
    id: UUID
    dataset_id: str
    file_path: str
    file_size_bytes: Optional[int]
    file_type: Optional[str]
    tags: Dict[str, Any]
    sensor_data: Dict[str, Any]
    source_system: Optional[str]
    ingestion_batch_id: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class QualityCheckResponse(BaseModel):
    """Schema for quality check responses"""
    id: UUID
    metadata_id: UUID
    completeness_score: float
    accuracy_score: float
    consistency_score: float
    timeliness_score: float
    overall_score: float
    is_valid: bool
    validation_errors: List[Dict[str, Any]]
    validation_warnings: List[Dict[str, Any]]
    rules_executed: List[str]
    execution_time_ms: int
    checked_at: datetime
    
    class Config:
        from_attributes = True


class ValidationRuleCreate(BaseModel):
    """Schema for creating validation rules"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    rule_type: str = Field(..., regex=r'^(schema|range|completeness|custom)$')
    rule_config: Dict[str, Any]
    severity: str = Field(default='error', regex=r'^(error|warning|info)$')
    is_active: bool = Field(default=True)
    applies_to_tags: Dict[str, Any] = Field(default_factory=dict)


class ValidationRuleResponse(BaseModel):
    """Schema for validation rule responses"""
    id: UUID
    name: str
    description: Optional[str]
    rule_type: str
    rule_config: Dict[str, Any]
    severity: str
    is_active: bool
    applies_to_tags: Dict[str, Any]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class DatasetSummaryResponse(BaseModel):
    """Schema for dataset summary responses"""
    id: UUID
    dataset_id: str
    total_records: int
    total_size_bytes: int
    avg_completeness_score: Optional[float]
    avg_accuracy_score: Optional[float]
    avg_consistency_score: Optional[float]
    avg_overall_score: Optional[float]
    unique_tag_combinations: int
    most_common_tags: Dict[str, Any]
    earliest_record: Optional[datetime]
    latest_record: Optional[datetime]
    last_updated: datetime
    
    class Config:
        from_attributes = True


class SearchQuery(BaseModel):
    """Schema for search queries"""
    tags: Optional[Dict[str, Union[str, List[str]]]] = Field(default_factory=dict)
    sensor_filters: Optional[Dict[str, Any]] = Field(default_factory=dict)
    quality_threshold: Optional[float] = Field(None, ge=0.0, le=1.0)
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)
    order_by: str = Field(default='created_at')
    order_direction: str = Field(default='desc', regex=r'^(asc|desc)$')


class SearchResponse(BaseModel):
    """Schema for search responses"""
    results: List[MetadataResponse]
    total_count: int
    limit: int
    offset: int
    has_more: bool


class QualityReportResponse(BaseModel):
    """Schema for quality report responses"""
    dataset_id: str
    total_records: int
    quality_summary: Dict[str, float]
    validation_summary: Dict[str, int]
    tag_distribution: Dict[str, int]
    quality_trends: List[Dict[str, Any]]
    recommendations: List[str]
    generated_at: datetime


class HealthResponse(BaseModel):
    """Schema for health check responses"""
    status: str
    timestamp: datetime
    version: str
    database_status: str
    cache_status: Optional[str] = None


class ErrorResponse(BaseModel):
    """Schema for error responses"""
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime
