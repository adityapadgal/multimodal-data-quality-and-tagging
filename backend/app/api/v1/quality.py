from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional, Dict, Any
from uuid import UUID

from backend.app.db.database import get_db
from backend.app.services.validation_service import ValidationService
from backend.app.schemas import (
    ValidationRuleCreate, ValidationRuleResponse, 
    QualityReportResponse, QualityCheckResponse
)

router = APIRouter()


@router.get("/report/{dataset_id}")
async def get_quality_report(
    dataset_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get comprehensive quality report for a dataset"""
    service = ValidationService(db)
    
    try:
        report = await service.get_quality_report(dataset_id)
        return report
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/validate/dataset/{dataset_id}")
async def validate_dataset(
    dataset_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Trigger validation for all metadata in a dataset"""
    service = ValidationService(db)
    
    # Run validation in background for better performance
    background_tasks.add_task(
        service.batch_validate_dataset,
        dataset_id
    )
    
    return {
        "message": f"Validation started for dataset {dataset_id}",
        "status": "processing"
    }


@router.get("/rules", response_model=List[ValidationRuleResponse])
async def get_validation_rules(
    db: AsyncSession = Depends(get_db)
):
    """Get all active validation rules"""
    service = ValidationService(db)
    
    rules = await service.get_validation_rules()
    return rules


@router.post("/rules", response_model=ValidationRuleResponse, status_code=201)
async def create_validation_rule(
    rule: ValidationRuleCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new validation rule"""
    service = ValidationService(db)
    
    try:
        db_rule = await service.create_custom_rule(rule.dict())
        return db_rule
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/checks/{metadata_id}")
async def get_quality_checks(
    metadata_id: UUID,
    limit: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """Get quality check history for specific metadata"""
    from sqlalchemy import select
    from backend.app.db.models import QualityCheck
    
    result = await db.execute(
        select(QualityCheck)
        .where(QualityCheck.metadata_id == metadata_id)
        .order_by(QualityCheck.checked_at.desc())
        .limit(limit)
    )
    
    checks = result.scalars().all()
    return list(checks)


@router.get("/summary/{dataset_id}")
async def get_quality_summary(
    dataset_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get quality summary statistics for a dataset"""
    from sqlalchemy import select, func
    from backend.app.db.models import QualityCheck, DatasetMetadata
    
    # Get quality statistics
    result = await db.execute(
        select(
            func.count(QualityCheck.id).label('total_checks'),
            func.sum(func.cast(QualityCheck.is_valid, db.Integer)).label('valid_checks'),
            func.avg(QualityCheck.overall_score).label('avg_score'),
            func.min(QualityCheck.overall_score).label('min_score'),
            func.max(QualityCheck.overall_score).label('max_score'),
            func.avg(QualityCheck.completeness_score).label('avg_completeness'),
            func.avg(QualityCheck.accuracy_score).label('avg_accuracy'),
            func.avg(QualityCheck.consistency_score).label('avg_consistency'),
            func.avg(QualityCheck.timeliness_score).label('avg_timeliness')
        )
        .select_from(
            QualityCheck.join(DatasetMetadata, QualityCheck.metadata_id == DatasetMetadata.id)
        )
        .where(DatasetMetadata.dataset_id == dataset_id)
    )
    
    stats = result.first()
    
    if not stats or stats.total_checks == 0:
        return {
            "dataset_id": dataset_id,
            "message": "No quality checks found for this dataset"
        }
    
    return {
        "dataset_id": dataset_id,
        "total_checks": stats.total_checks,
        "valid_checks": stats.valid_checks or 0,
        "invalid_checks": (stats.total_checks or 0) - (stats.valid_checks or 0),
        "validity_rate": (stats.valid_checks or 0) / stats.total_checks,
        "quality_scores": {
            "average": round(stats.avg_score or 0, 3),
            "minimum": round(stats.min_score or 0, 3),
            "maximum": round(stats.max_score or 0, 3)
        },
        "metric_averages": {
            "completeness": round(stats.avg_completeness or 0, 3),
            "accuracy": round(stats.avg_accuracy or 0, 3),
            "consistency": round(stats.avg_consistency or 0, 3),
            "timeliness": round(stats.avg_timeliness or 0, 3)
        }
    }


@router.get("/trends/{dataset_id}")
async def get_quality_trends(
    dataset_id: str,
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    db: AsyncSession = Depends(get_db)
):
    """Get quality trends over time for a dataset"""
    from sqlalchemy import select, func, text
    from backend.app.db.models import QualityCheck, DatasetMetadata
    from datetime import datetime, timedelta
    
    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Get daily quality trends
    result = await db.execute(
        select(
            func.date(QualityCheck.checked_at).label('date'),
            func.count(QualityCheck.id).label('total_checks'),
            func.avg(QualityCheck.overall_score).label('avg_score'),
            func.sum(func.cast(QualityCheck.is_valid, db.Integer)).label('valid_checks')
        )
        .select_from(
            QualityCheck.join(DatasetMetadata, QualityCheck.metadata_id == DatasetMetadata.id)
        )
        .where(
            DatasetMetadata.dataset_id == dataset_id,
            QualityCheck.checked_at >= start_date,
            QualityCheck.checked_at <= end_date
        )
        .group_by(func.date(QualityCheck.checked_at))
        .order_by(func.date(QualityCheck.checked_at))
    )
    
    trends = []
    for row in result:
        trends.append({
            "date": row.date.isoformat(),
            "total_checks": row.total_checks,
            "valid_checks": row.valid_checks or 0,
            "validity_rate": (row.valid_checks or 0) / row.total_checks,
            "avg_quality_score": round(row.avg_score or 0, 3)
        })
    
    return {
        "dataset_id": dataset_id,
        "period_days": days,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "trends": trends
    }


@router.get("/issues/{dataset_id}")
async def get_quality_issues(
    dataset_id: str,
    severity: Optional[str] = Query(None, regex="^(error|warning|info)$"),
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db)
):
    """Get quality issues (errors and warnings) for a dataset"""
    from sqlalchemy import select, text
    from backend.app.db.models import QualityCheck, DatasetMetadata
    
    # Get recent quality checks with issues
    result = await db.execute(
        select(QualityCheck)
        .join(DatasetMetadata, QualityCheck.metadata_id == DatasetMetadata.id)
        .where(
            DatasetMetadata.dataset_id == dataset_id,
            QualityCheck.is_valid == False
        )
        .order_by(QualityCheck.checked_at.desc())
        .limit(limit)
    )
    
    quality_checks = result.scalars().all()
    
    # Aggregate issues
    issues = []
    error_counts = {}
    warning_counts = {}
    
    for qc in quality_checks:
        # Process errors
        for error in qc.validation_errors:
            if severity is None or error.get('severity') == severity:
                issues.append({
                    "type": "error",
                    "metadata_id": str(qc.metadata_id),
                    "message": error.get('message'),
                    "field_path": error.get('field_path'),
                    "rule_name": error.get('rule_name'),
                    "checked_at": qc.checked_at.isoformat()
                })
                
                rule_name = error.get('rule_name', 'unknown')
                error_counts[rule_name] = error_counts.get(rule_name, 0) + 1
        
        # Process warnings
        for warning in qc.validation_warnings:
            if severity is None or warning.get('severity') == severity:
                issues.append({
                    "type": "warning",
                    "metadata_id": str(qc.metadata_id),
                    "message": warning.get('message'),
                    "field_path": warning.get('field_path'),
                    "rule_name": warning.get('rule_name'),
                    "checked_at": qc.checked_at.isoformat()
                })
                
                rule_name = warning.get('rule_name', 'unknown')
                warning_counts[rule_name] = warning_counts.get(rule_name, 0) + 1
    
    return {
        "dataset_id": dataset_id,
        "total_issues": len(issues),
        "issues": issues[:limit],  # Ensure we don't exceed limit
        "issue_counts": {
            "errors_by_rule": dict(sorted(error_counts.items(), key=lambda x: x[1], reverse=True)),
            "warnings_by_rule": dict(sorted(warning_counts.items(), key=lambda x: x[1], reverse=True))
        }
    }
