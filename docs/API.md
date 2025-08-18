# DataEngine API Documentation

## Overview

The DataEngine API provides comprehensive endpoints for managing multimodal dataset metadata, enforcing data quality, and querying tagged data. This RESTful API is designed specifically for autonomous vehicle data pipelines but can be adapted for other multimodal datasets.

## Base URL

```
http://localhost:8000/api/v1
```

## Authentication

Currently, the API does not require authentication for development. In production, implement appropriate authentication mechanisms.

## API Endpoints

### Metadata Management

#### Create Metadata Record

```http
POST /metadata/
```

Create a new metadata record with automatic quality validation.

**Request Body:**
```json
{
  "dataset_id": "dataset_001",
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
    "speed_kmh": 45.0
  },
  "source_system": "vehicle_001",
  "ingestion_batch_id": "batch_20231201_001"
}
```

**Response (201 Created):**
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "dataset_id": "dataset_001",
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
    "speed_kmh": 45.0
  },
  "source_system": "vehicle_001",
  "ingestion_batch_id": "batch_20231201_001",
  "created_at": "2023-12-01T10:30:00Z",
  "updated_at": null
}
```

#### Get Metadata Record

```http
GET /metadata/{metadata_id}
```

Retrieve a specific metadata record by ID.

**Response (200 OK):**
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "dataset_id": "dataset_001",
  "file_path": "/data/sensors/lidar_001.pcd",
  "tags": {...},
  "sensor_data": {...},
  "created_at": "2023-12-01T10:30:00Z",
  "updated_at": null
}
```

#### Update Metadata Record

```http
PUT /metadata/{metadata_id}
```

Update an existing metadata record. Only provided fields will be updated.

**Request Body:**
```json
{
  "tags": {
    "driving_condition": "sunny",
    "new_tag": "new_value"
  }
}
```

#### Delete Metadata Record

```http
DELETE /metadata/{metadata_id}
```

Delete a metadata record.

**Response:** 204 No Content

#### Batch Create Metadata

```http
POST /metadata/batch
```

Create multiple metadata records in a single request (max 100 records).

**Request Body:**
```json
[
  {
    "dataset_id": "dataset_001",
    "file_path": "/data/file1.pcd",
    "tags": {...}
  },
  {
    "dataset_id": "dataset_001",
    "file_path": "/data/file2.pcd",
    "tags": {...}
  }
]
```

### Search and Query

#### Simple Search

```http
GET /metadata/search/simple?tags=driving_condition:rain&limit=10
```

Simple search with query parameters.

**Query Parameters:**
- `tags` (string): Comma-separated tag filters (key:value,key2:value2)
- `dataset_id` (string): Filter by dataset ID
- `quality_threshold` (float): Minimum quality score (0.0-1.0)
- `limit` (int): Maximum results (1-1000, default: 100)
- `offset` (int): Results to skip (default: 0)

#### Advanced Search

```http
POST /metadata/search
```

Advanced search with complex filtering.

**Request Body:**
```json
{
  "tags": {
    "driving_condition": ["rain", "snow"],
    "location": "sunnyvale"
  },
  "sensor_filters": {
    "lidar_points": {"min": 100000, "max": 2000000},
    "gps_accuracy": {"max": 5.0}
  },
  "quality_threshold": 0.8,
  "date_from": "2023-12-01T00:00:00Z",
  "date_to": "2023-12-31T23:59:59Z",
  "limit": 50,
  "offset": 0,
  "order_by": "created_at",
  "order_direction": "desc"
}
```

**Response:**
```json
{
  "results": [...],
  "total_count": 150,
  "limit": 50,
  "offset": 0,
  "has_more": true
}
```

#### Get Dataset Metadata

```http
GET /metadata/dataset/{dataset_id}?limit=100&offset=0
```

Get all metadata records for a specific dataset.

#### Get Tag Statistics

```http
GET /metadata/stats/tags?dataset_id=dataset_001
```

Get statistics about tag usage.

**Response:**
```json
{
  "tag_keys": {
    "driving_condition": 150,
    "location": 150,
    "weather": 145
  },
  "tag_values": {
    "driving_condition:sunny": 75,
    "driving_condition:rain": 45,
    "location:sunnyvale": 60
  }
}
```

### Quality Management

#### Get Quality Report

```http
GET /quality/report/{dataset_id}
```

Get comprehensive quality report for a dataset.

**Response:**
```json
{
  "dataset_id": "dataset_001",
  "total_records": 150,
  "quality_summary": {
    "valid_records": 135,
    "invalid_records": 15,
    "validity_rate": 0.9,
    "avg_completeness_score": 0.85,
    "avg_accuracy_score": 0.92,
    "avg_consistency_score": 0.88,
    "avg_timeliness_score": 0.95,
    "avg_overall_score": 0.90
  },
  "validation_summary": {
    "total_errors": 25,
    "total_warnings": 10,
    "error_types": {
      "required_tags": 15,
      "lidar_validation": 8,
      "file_validation": 2
    },
    "warning_types": {
      "gps_validation": 6,
      "camera_validation": 4
    }
  },
  "recommendations": [
    "Ensure all required tags are properly set during data ingestion",
    "Review LiDAR sensor configuration and point cloud quality"
  ],
  "generated_at": 1701432000
}
```

#### Validate Dataset

```http
POST /quality/validate/dataset/{dataset_id}
```

Trigger validation for all metadata in a dataset.

**Response:**
```json
{
  "message": "Validation started for dataset dataset_001",
  "status": "processing"
}
```

#### Get Quality Summary

```http
GET /quality/summary/{dataset_id}
```

Get quality summary statistics for a dataset.

#### Get Quality Trends

```http
GET /quality/trends/{dataset_id}?days=30
```

Get quality trends over time.

#### Get Quality Issues

```http
GET /quality/issues/{dataset_id}?severity=error&limit=50
```

Get quality issues (errors and warnings) for a dataset.

#### Manual Validation

```http
POST /metadata/{metadata_id}/validate
```

Manually trigger validation for specific metadata.

#### Get Quality Check History

```http
GET /metadata/{metadata_id}/quality
```

Get latest quality check results for metadata.

### Validation Rules

#### Get Validation Rules

```http
GET /quality/rules
```

Get all active validation rules.

#### Create Validation Rule

```http
POST /quality/rules
```

Create a custom validation rule.

**Request Body:**
```json
{
  "name": "custom_sensor_rule",
  "description": "Custom validation for sensor data",
  "rule_type": "range",
  "rule_config": {
    "ranges": {
      "sensor_data.custom_field": {"min": 0, "max": 100}
    }
  },
  "severity": "warning",
  "is_active": true,
  "applies_to_tags": {
    "sensor_type": "custom"
  }
}
```

## Error Handling

The API uses standard HTTP status codes and returns error details in JSON format:

```json
{
  "error": "Validation Error",
  "message": "Request validation failed",
  "details": [...],
  "timestamp": "2023-12-01T10:30:00Z"
}
```

### Common Status Codes

- `200 OK` - Request successful
- `201 Created` - Resource created successfully
- `204 No Content` - Resource deleted successfully
- `400 Bad Request` - Invalid request data
- `404 Not Found` - Resource not found
- `422 Unprocessable Entity` - Validation error
- `500 Internal Server Error` - Server error

## Rate Limiting

The API implements rate limiting to prevent abuse:

- General API endpoints: 10 requests/second
- Upload endpoints: 2 requests/second
- Burst allowance: 20 requests for general, 5 for uploads

## Data Validation

All metadata is automatically validated against configurable rules:

### Built-in Validation Rules

1. **Schema Validation**: Required fields presence
2. **Range Validation**: Numeric values within expected ranges
3. **Completeness Validation**: Required tags and sensor data
4. **LiDAR Validation**: Point cloud quality checks
5. **Camera Validation**: Resolution and format validation
6. **GPS Validation**: Accuracy thresholds
7. **File Validation**: File type and size validation
8. **Consistency Validation**: Cross-field consistency checks

### Quality Metrics

Each record receives quality scores (0.0-1.0):

- **Completeness Score**: Based on required fields presence
- **Accuracy Score**: Based on validation rule compliance
- **Consistency Score**: Cross-field validation results
- **Timeliness Score**: Data freshness indicators
- **Overall Score**: Weighted average of all metrics

## Examples

### Upload Autonomous Vehicle Data

```bash
curl -X POST "http://localhost:8000/api/v1/metadata/" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": "av_highway_001",
    "file_path": "/data/lidar/highway_001.pcd",
    "tags": {
      "driving_condition": "sunny",
      "location": "highway_101",
      "speed_zone": "65mph",
      "traffic_density": "medium"
    },
    "sensor_data": {
      "lidar_points": 1500000,
      "camera_resolution": "3840x2160",
      "gps_accuracy": 1.2,
      "speed_kmh": 105.0
    }
  }'
```

### Query Rainy Weather Data

```bash
curl "http://localhost:8000/api/v1/metadata/search/simple?tags=driving_condition:rain,weather:rainy&limit=20"
```

### Get Quality Report

```bash
curl "http://localhost:8000/api/v1/quality/report/av_highway_001"
```

## SDK and Client Libraries

Consider using the provided CLI tool for easier interaction:

```bash
# Install CLI
pip install -e .

# Upload data
dataengine upload --file metadata.json

# Query data
dataengine query --tags "driving_condition=rain" --output json

# Generate report
dataengine report av_highway_001 --format html --file report.html
```
