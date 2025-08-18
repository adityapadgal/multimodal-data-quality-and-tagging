from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text, JSON, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
import uuid

Base = declarative_base()


class DatasetMetadata(Base):
    """
    Main table for storing dataset metadata and tags
    """
    __tablename__ = "dataset_metadata"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(String(255), nullable=False, index=True)
    file_path = Column(Text, nullable=False)
    file_size_bytes = Column(Integer)
    file_type = Column(String(50))
    
    # Flexible tagging system using JSONB for efficient querying
    tags = Column(JSONB, nullable=False, default={})
    
    # Sensor and technical metadata
    sensor_data = Column(JSONB, default={})
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Data source information
    source_system = Column(String(100))
    ingestion_batch_id = Column(String(255))
    
    # Indexes for efficient querying
    __table_args__ = (
        Index('idx_dataset_metadata_tags_gin', 'tags', postgresql_using='gin'),
        Index('idx_dataset_metadata_sensor_gin', 'sensor_data', postgresql_using='gin'),
        Index('idx_dataset_metadata_created_at', 'created_at'),
        Index('idx_dataset_metadata_dataset_id_created', 'dataset_id', 'created_at'),
    )


class QualityCheck(Base):
    """
    Store results of data quality validation checks
    """
    __tablename__ = "quality_checks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    metadata_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Quality metrics
    completeness_score = Column(Float, nullable=False)
    accuracy_score = Column(Float, nullable=False)
    consistency_score = Column(Float, nullable=False)
    timeliness_score = Column(Float, nullable=False)
    overall_score = Column(Float, nullable=False)
    
    # Validation results
    is_valid = Column(Boolean, nullable=False, default=True)
    validation_errors = Column(JSONB, default=[])
    validation_warnings = Column(JSONB, default=[])
    
    # Rule execution details
    rules_executed = Column(JSONB, default=[])
    execution_time_ms = Column(Integer)
    
    # Timestamps
    checked_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Indexes
    __table_args__ = (
        Index('idx_quality_checks_metadata_id', 'metadata_id'),
        Index('idx_quality_checks_overall_score', 'overall_score'),
        Index('idx_quality_checks_is_valid', 'is_valid'),
        Index('idx_quality_checks_checked_at', 'checked_at'),
    )


class ValidationRule(Base):
    """
    Store configurable validation rules
    """
    __tablename__ = "validation_rules"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, unique=True)
    description = Column(Text)
    
    # Rule configuration
    rule_type = Column(String(50), nullable=False)  # schema, range, completeness, custom
    rule_config = Column(JSONB, nullable=False)
    
    # Rule metadata
    severity = Column(String(20), nullable=False, default='error')  # error, warning, info
    is_active = Column(Boolean, nullable=False, default=True)
    applies_to_tags = Column(JSONB, default={})  # Which tag combinations this rule applies to
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Indexes
    __table_args__ = (
        Index('idx_validation_rules_type_active', 'rule_type', 'is_active'),
        Index('idx_validation_rules_applies_to_gin', 'applies_to_tags', postgresql_using='gin'),
    )


class DatasetSummary(Base):
    """
    Aggregated statistics and summaries for datasets
    """
    __tablename__ = "dataset_summaries"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(String(255), nullable=False, unique=True, index=True)
    
    # Counts and statistics
    total_records = Column(Integer, nullable=False, default=0)
    total_size_bytes = Column(Integer, nullable=False, default=0)
    
    # Quality statistics
    avg_completeness_score = Column(Float)
    avg_accuracy_score = Column(Float)
    avg_consistency_score = Column(Float)
    avg_overall_score = Column(Float)
    
    # Tag statistics
    unique_tag_combinations = Column(Integer, default=0)
    most_common_tags = Column(JSONB, default={})
    
    # Time range
    earliest_record = Column(DateTime(timezone=True))
    latest_record = Column(DateTime(timezone=True))
    
    # Summary metadata
    last_updated = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Indexes
    __table_args__ = (
        Index('idx_dataset_summaries_dataset_id', 'dataset_id'),
        Index('idx_dataset_summaries_avg_score', 'avg_overall_score'),
        Index('idx_dataset_summaries_last_updated', 'last_updated'),
    )


class AuditLog(Base):
    """
    Audit trail for all operations
    """
    __tablename__ = "audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Operation details
    operation = Column(String(100), nullable=False)  # create, update, delete, validate
    resource_type = Column(String(50), nullable=False)  # metadata, rule, etc.
    resource_id = Column(UUID(as_uuid=True))
    
    # User/system information
    user_id = Column(String(255))
    source_ip = Column(String(45))
    user_agent = Column(String(500))
    
    # Operation details
    changes = Column(JSONB, default={})
    success = Column(Boolean, nullable=False, default=True)
    error_message = Column(Text)
    
    # Timestamp
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Indexes
    __table_args__ = (
        Index('idx_audit_logs_timestamp', 'timestamp'),
        Index('idx_audit_logs_operation', 'operation'),
        Index('idx_audit_logs_resource', 'resource_type', 'resource_id'),
    )
