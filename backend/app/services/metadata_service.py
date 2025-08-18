from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, text
from sqlalchemy.orm import selectinload
from typing import List, Dict, Any, Optional, Tuple
from uuid import UUID
import json
from datetime import datetime

from backend.app.db.models import DatasetMetadata, QualityCheck, DatasetSummary
from backend.app.schemas import MetadataCreate, MetadataUpdate, SearchQuery


class MetadataService:
    """Service for managing dataset metadata operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_metadata(self, metadata: MetadataCreate) -> DatasetMetadata:
        """Create a new metadata record"""
        db_metadata = DatasetMetadata(
            dataset_id=metadata.dataset_id,
            file_path=metadata.file_path,
            file_size_bytes=metadata.file_size_bytes,
            file_type=metadata.file_type,
            tags=metadata.tags,
            sensor_data=metadata.sensor_data,
            source_system=metadata.source_system,
            ingestion_batch_id=metadata.ingestion_batch_id
        )
        
        self.db.add(db_metadata)
        await self.db.commit()
        await self.db.refresh(db_metadata)
        
        # Update dataset summary
        await self._update_dataset_summary(metadata.dataset_id)
        
        return db_metadata
    
    async def get_metadata(self, metadata_id: UUID) -> Optional[DatasetMetadata]:
        """Get metadata by ID"""
        result = await self.db.execute(
            select(DatasetMetadata).where(DatasetMetadata.id == metadata_id)
        )
        return result.scalar_one_or_none()
    
    async def update_metadata(self, metadata_id: UUID, update_data: MetadataUpdate) -> Optional[DatasetMetadata]:
        """Update metadata record"""
        result = await self.db.execute(
            select(DatasetMetadata).where(DatasetMetadata.id == metadata_id)
        )
        db_metadata = result.scalar_one_or_none()
        
        if not db_metadata:
            return None
        
        # Update fields that are provided
        update_dict = update_data.dict(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(db_metadata, field, value)
        
        await self.db.commit()
        await self.db.refresh(db_metadata)
        
        # Update dataset summary
        await self._update_dataset_summary(db_metadata.dataset_id)
        
        return db_metadata
    
    async def delete_metadata(self, metadata_id: UUID) -> bool:
        """Delete metadata record"""
        result = await self.db.execute(
            select(DatasetMetadata).where(DatasetMetadata.id == metadata_id)
        )
        db_metadata = result.scalar_one_or_none()
        
        if not db_metadata:
            return False
        
        dataset_id = db_metadata.dataset_id
        await self.db.delete(db_metadata)
        await self.db.commit()
        
        # Update dataset summary
        await self._update_dataset_summary(dataset_id)
        
        return True
    
    async def search_metadata(self, query: SearchQuery) -> Tuple[List[DatasetMetadata], int]:
        """Search metadata with complex filtering"""
        base_query = select(DatasetMetadata)
        count_query = select(func.count(DatasetMetadata.id))
        
        # Build WHERE conditions
        conditions = []
        
        # Tag filtering
        if query.tags:
            for key, value in query.tags.items():
                if isinstance(value, list):
                    # Multiple values for a tag (OR condition)
                    tag_conditions = []
                    for v in value:
                        tag_conditions.append(
                            DatasetMetadata.tags[key].astext == str(v)
                        )
                    conditions.append(or_(*tag_conditions))
                else:
                    # Single value
                    conditions.append(
                        DatasetMetadata.tags[key].astext == str(value)
                    )
        
        # Sensor data filtering
        if query.sensor_filters:
            for key, value in query.sensor_filters.items():
                if isinstance(value, dict):
                    # Range query: {"min": 100, "max": 200}
                    if "min" in value:
                        conditions.append(
                            DatasetMetadata.sensor_data[key].astext.cast(func.numeric) >= value["min"]
                        )
                    if "max" in value:
                        conditions.append(
                            DatasetMetadata.sensor_data[key].astext.cast(func.numeric) <= value["max"]
                        )
                else:
                    # Exact match
                    conditions.append(
                        DatasetMetadata.sensor_data[key].astext == str(value)
                    )
        
        # Date filtering
        if query.date_from:
            conditions.append(DatasetMetadata.created_at >= query.date_from)
        if query.date_to:
            conditions.append(DatasetMetadata.created_at <= query.date_to)
        
        # Quality threshold filtering
        if query.quality_threshold is not None:
            # Join with quality checks to filter by quality score
            quality_subquery = select(QualityCheck.metadata_id).where(
                QualityCheck.overall_score >= query.quality_threshold
            ).distinct()
            conditions.append(DatasetMetadata.id.in_(quality_subquery))
        
        # Apply conditions
        if conditions:
            base_query = base_query.where(and_(*conditions))
            count_query = count_query.where(and_(*conditions))
        
        # Get total count
        count_result = await self.db.execute(count_query)
        total_count = count_result.scalar()
        
        # Apply ordering
        if query.order_by == 'created_at':
            order_column = DatasetMetadata.created_at
        elif query.order_by == 'updated_at':
            order_column = DatasetMetadata.updated_at
        elif query.order_by == 'dataset_id':
            order_column = DatasetMetadata.dataset_id
        else:
            order_column = DatasetMetadata.created_at
        
        if query.order_direction == 'desc':
            order_column = order_column.desc()
        
        base_query = base_query.order_by(order_column)
        
        # Apply pagination
        base_query = base_query.offset(query.offset).limit(query.limit)
        
        # Execute query
        result = await self.db.execute(base_query)
        metadata_records = result.scalars().all()
        
        return list(metadata_records), total_count
    
    async def get_dataset_metadata(self, dataset_id: str, limit: int = 100, offset: int = 0) -> Tuple[List[DatasetMetadata], int]:
        """Get all metadata for a specific dataset"""
        base_query = select(DatasetMetadata).where(DatasetMetadata.dataset_id == dataset_id)
        count_query = select(func.count(DatasetMetadata.id)).where(DatasetMetadata.dataset_id == dataset_id)
        
        # Get total count
        count_result = await self.db.execute(count_query)
        total_count = count_result.scalar()
        
        # Apply pagination and ordering
        base_query = base_query.order_by(DatasetMetadata.created_at.desc()).offset(offset).limit(limit)
        
        result = await self.db.execute(base_query)
        metadata_records = result.scalars().all()
        
        return list(metadata_records), total_count
    
    async def get_tag_statistics(self, dataset_id: Optional[str] = None) -> Dict[str, Any]:
        """Get statistics about tag usage"""
        base_query = select(DatasetMetadata.tags)
        
        if dataset_id:
            base_query = base_query.where(DatasetMetadata.dataset_id == dataset_id)
        
        result = await self.db.execute(base_query)
        all_tags = result.scalars().all()
        
        # Aggregate tag statistics
        tag_counts = {}
        tag_value_counts = {}
        
        for tags in all_tags:
            if not tags:
                continue
                
            for key, value in tags.items():
                # Count tag keys
                tag_counts[key] = tag_counts.get(key, 0) + 1
                
                # Count tag key-value combinations
                tag_key = f"{key}:{value}"
                tag_value_counts[tag_key] = tag_value_counts.get(tag_key, 0) + 1
        
        return {
            "tag_keys": dict(sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)),
            "tag_values": dict(sorted(tag_value_counts.items(), key=lambda x: x[1], reverse=True)[:50])  # Top 50
        }
    
    async def _update_dataset_summary(self, dataset_id: str):
        """Update or create dataset summary statistics"""
        # Get current statistics
        metadata_stats = await self.db.execute(
            select(
                func.count(DatasetMetadata.id).label('total_records'),
                func.sum(DatasetMetadata.file_size_bytes).label('total_size'),
                func.min(DatasetMetadata.created_at).label('earliest'),
                func.max(DatasetMetadata.created_at).label('latest')
            ).where(DatasetMetadata.dataset_id == dataset_id)
        )
        stats = metadata_stats.first()
        
        # Get quality statistics
        quality_stats = await self.db.execute(
            select(
                func.avg(QualityCheck.completeness_score).label('avg_completeness'),
                func.avg(QualityCheck.accuracy_score).label('avg_accuracy'),
                func.avg(QualityCheck.consistency_score).label('avg_consistency'),
                func.avg(QualityCheck.overall_score).label('avg_overall')
            ).select_from(
                QualityCheck.join(DatasetMetadata, QualityCheck.metadata_id == DatasetMetadata.id)
            ).where(DatasetMetadata.dataset_id == dataset_id)
        )
        quality = quality_stats.first()
        
        # Get or create dataset summary
        summary_result = await self.db.execute(
            select(DatasetSummary).where(DatasetSummary.dataset_id == dataset_id)
        )
        summary = summary_result.scalar_one_or_none()
        
        if not summary:
            summary = DatasetSummary(dataset_id=dataset_id)
            self.db.add(summary)
        
        # Update summary fields
        summary.total_records = stats.total_records or 0
        summary.total_size_bytes = stats.total_size or 0
        summary.earliest_record = stats.earliest
        summary.latest_record = stats.latest
        summary.avg_completeness_score = quality.avg_completeness
        summary.avg_accuracy_score = quality.avg_accuracy
        summary.avg_consistency_score = quality.avg_consistency
        summary.avg_overall_score = quality.avg_overall
        
        await self.db.commit()
