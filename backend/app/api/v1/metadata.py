from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional, Dict, Any
from uuid import UUID

from backend.app.db.database import get_db
from backend.app.services.metadata_service import MetadataService
from backend.app.services.validation_service import ValidationService
from backend.app.schemas import (
    MetadataCreate, MetadataUpdate, MetadataResponse, 
    SearchQuery, SearchResponse, QualityCheckResponse
)

router = APIRouter()


@router.post("/", response_model=MetadataResponse, status_code=201)
async def create_metadata(
    metadata: MetadataCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Create new metadata record with automatic quality validation"""
    service = MetadataService(db)
    
    try:
        # Create metadata record
        db_metadata = await service.create_metadata(metadata)
        
        # Schedule quality validation in background
        validation_service = ValidationService(db)
        background_tasks.add_task(
            validation_service.validate_metadata, 
            db_metadata.id
        )
        
        return db_metadata
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{metadata_id}", response_model=MetadataResponse)
async def get_metadata(
    metadata_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get metadata record by ID"""
    service = MetadataService(db)
    
    metadata = await service.get_metadata(metadata_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="Metadata not found")
    
    return metadata


@router.put("/{metadata_id}", response_model=MetadataResponse)
async def update_metadata(
    metadata_id: UUID,
    update_data: MetadataUpdate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Update metadata record"""
    service = MetadataService(db)
    
    metadata = await service.update_metadata(metadata_id, update_data)
    if not metadata:
        raise HTTPException(status_code=404, detail="Metadata not found")
    
    # Schedule quality re-validation in background
    validation_service = ValidationService(db)
    background_tasks.add_task(
        validation_service.validate_metadata, 
        metadata_id
    )
    
    return metadata


@router.delete("/{metadata_id}", status_code=204)
async def delete_metadata(
    metadata_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Delete metadata record"""
    service = MetadataService(db)
    
    success = await service.delete_metadata(metadata_id)
    if not success:
        raise HTTPException(status_code=404, detail="Metadata not found")


@router.post("/search", response_model=SearchResponse)
async def search_metadata(
    query: SearchQuery,
    db: AsyncSession = Depends(get_db)
):
    """Search metadata with complex filtering"""
    service = MetadataService(db)
    
    try:
        results, total_count = await service.search_metadata(query)
        
        return SearchResponse(
            results=results,
            total_count=total_count,
            limit=query.limit,
            offset=query.offset,
            has_more=(query.offset + len(results)) < total_count
        )
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/search/simple")
async def search_metadata_simple(
    tags: Optional[str] = Query(None, description="Comma-separated tag filters (key:value,key2:value2)"),
    dataset_id: Optional[str] = Query(None, description="Filter by dataset ID"),
    quality_threshold: Optional[float] = Query(None, ge=0.0, le=1.0, description="Minimum quality score"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: AsyncSession = Depends(get_db)
):
    """Simple search endpoint with query parameters"""
    service = MetadataService(db)
    
    # Parse tags parameter
    tag_filters = {}
    if tags:
        try:
            for tag_pair in tags.split(','):
                if ':' in tag_pair:
                    key, value = tag_pair.split(':', 1)
                    tag_filters[key.strip()] = value.strip()
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid tags format. Use 'key:value,key2:value2'")
    
    # Build search query
    search_query = SearchQuery(
        tags=tag_filters,
        quality_threshold=quality_threshold,
        limit=limit,
        offset=offset
    )
    
    # Add dataset filter if provided
    if dataset_id:
        # For simple search, we'll modify the service call
        results, total_count = await service.get_dataset_metadata(dataset_id, limit, offset)
    else:
        results, total_count = await service.search_metadata(search_query)
    
    return SearchResponse(
        results=results,
        total_count=total_count,
        limit=limit,
        offset=offset,
        has_more=(offset + len(results)) < total_count
    )


@router.get("/dataset/{dataset_id}")
async def get_dataset_metadata(
    dataset_id: str,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """Get all metadata for a specific dataset"""
    service = MetadataService(db)
    
    results, total_count = await service.get_dataset_metadata(dataset_id, limit, offset)
    
    return SearchResponse(
        results=results,
        total_count=total_count,
        limit=limit,
        offset=offset,
        has_more=(offset + len(results)) < total_count
    )


@router.get("/stats/tags")
async def get_tag_statistics(
    dataset_id: Optional[str] = Query(None, description="Filter by dataset ID"),
    db: AsyncSession = Depends(get_db)
):
    """Get statistics about tag usage"""
    service = MetadataService(db)
    
    stats = await service.get_tag_statistics(dataset_id)
    return stats


@router.post("/batch", response_model=List[MetadataResponse])
async def create_metadata_batch(
    metadata_list: List[MetadataCreate],
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Create multiple metadata records in batch"""
    if len(metadata_list) > 100:
        raise HTTPException(status_code=400, detail="Batch size cannot exceed 100 records")
    
    service = MetadataService(db)
    validation_service = ValidationService(db)
    created_records = []
    
    try:
        for metadata in metadata_list:
            db_metadata = await service.create_metadata(metadata)
            created_records.append(db_metadata)
            
            # Schedule quality validation in background
            background_tasks.add_task(
                validation_service.validate_metadata, 
                db_metadata.id
            )
        
        return created_records
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Batch creation failed: {str(e)}")


@router.get("/{metadata_id}/quality", response_model=QualityCheckResponse)
async def get_metadata_quality(
    metadata_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get latest quality check results for metadata"""
    from sqlalchemy import select
    from backend.app.db.models import QualityCheck
    
    # Get the latest quality check for this metadata
    result = await db.execute(
        select(QualityCheck)
        .where(QualityCheck.metadata_id == metadata_id)
        .order_by(QualityCheck.checked_at.desc())
        .limit(1)
    )
    
    quality_check = result.scalar_one_or_none()
    if not quality_check:
        raise HTTPException(status_code=404, detail="No quality check found for this metadata")
    
    return quality_check


@router.post("/{metadata_id}/validate", response_model=QualityCheckResponse)
async def validate_metadata(
    metadata_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Manually trigger validation for specific metadata"""
    validation_service = ValidationService(db)
    
    quality_check = await validation_service.validate_metadata(metadata_id)
    if not quality_check:
        raise HTTPException(status_code=404, detail="Metadata not found")
    
    return quality_check
