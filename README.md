# DataEngine - Multimodal Data Quality & Tagging Service

A production-ready backend service for enforcing data quality and managing metadata/labels for multimodal datasets, specifically designed for autonomous vehicle data pipelines.

## 🚀 Features

- **RESTful API** for metadata upload, querying, and management
- **Data Quality Validation** with configurable rules and automatic flagging
- **Flexible Tagging System** supporting complex queries (e.g., `driving_condition=rain AND location=sunnyvale`)
- **CLI Tool** for batch operations and administrative tasks
- **PostgreSQL Integration** with optimized schema for metadata storage
- **Docker Support** for easy deployment and scaling
- **Comprehensive Testing** with unit and integration tests

## 🏗️ Architecture

```
DataEngine/
├── backend/              # FastAPI backend service
│   ├── app/
│   │   ├── api/         # API endpoints
│   │   ├── core/        # Configuration and security
│   │   ├── db/          # Database models and operations
│   │   ├── services/    # Business logic
│   │   └── validation/  # Data quality rules
├── cli/                 # Command-line interface
├── docker/              # Docker configuration
├── tests/               # Test suites
└── docs/                # Documentation
```

## 🛠️ Technology Stack

- **Backend**: Python 3.11+ with FastAPI
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Validation**: Pydantic + Custom validation rules
- **CLI**: Typer
- **Containerization**: Docker & Docker Compose
- **Testing**: pytest with async support

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- PostgreSQL (or use Docker setup)

### 1. Clone and Setup

```bash
git clone <repository-url>
cd DataEngine
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Start with Docker (Recommended)

```bash
docker-compose up -d
```

This starts:
- FastAPI backend on `http://localhost:8000`
- PostgreSQL database on `localhost:5432`
- Automatic database migrations

### 3. Manual Setup

```bash
# Set environment variables
export DATABASE_URL="postgresql://dataengine:password@localhost:5432/dataengine"
export SECRET_KEY="your-secret-key-here"

# Start PostgreSQL (if not using Docker)
# Run migrations
alembic upgrade head

# Start the backend
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

## 📖 API Usage

### Upload Metadata

```bash
curl -X POST "http://localhost:8000/api/v1/metadata" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": "dataset_001",
    "file_path": "/data/sensors/lidar_001.pcd",
    "tags": {
      "driving_condition": "rain",
      "location": "sunnyvale",
      "weather": "cloudy",
      "time_of_day": "evening"
    },
    "sensor_data": {
      "lidar_points": 150000,
      "camera_resolution": "1920x1080",
      "gps_accuracy": 2.5
    }
  }'
```

### Query by Tags

```bash
# Simple tag query
curl "http://localhost:8000/api/v1/metadata/search?tags=driving_condition:rain"

# Complex query
curl "http://localhost:8000/api/v1/metadata/search?tags=driving_condition:rain,location:sunnyvale&limit=10"
```

### Get Data Quality Report

```bash
curl "http://localhost:8000/api/v1/quality/report/dataset_001"
```

## 🖥️ CLI Usage

```bash
# Install CLI
pip install -e .

# Upload metadata from JSON file
dataengine upload --file metadata.json

# Query metadata
dataengine query --tags "driving_condition=rain" --output csv

# Run quality checks
dataengine validate --dataset dataset_001

# Generate quality report
dataengine report --dataset dataset_001 --format html
```

## 🔧 Configuration

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/dataengine

# API Settings
SECRET_KEY=your-secret-key-here
API_V1_STR=/api/v1
PROJECT_NAME=DataEngine

# Quality Rules
ENABLE_AUTO_VALIDATION=true
MAX_FILE_SIZE_MB=1000
REQUIRED_TAGS=driving_condition,location
```

### Custom Validation Rules

Create custom validation rules in `backend/app/validation/rules.py`:

```python
from backend.app.validation.base import ValidationRule

class CustomSensorRule(ValidationRule):
    def validate(self, metadata: dict) -> ValidationResult:
        sensor_data = metadata.get('sensor_data', {})
        if sensor_data.get('lidar_points', 0) < 10000:
            return ValidationResult(
                is_valid=False,
                message="Insufficient LiDAR points",
                severity="error"
            )
        return ValidationResult(is_valid=True)
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=backend --cov-report=html

# Run specific test categories
pytest tests/unit/
pytest tests/integration/
```

## 📊 Data Quality Features

### Automatic Validation Rules

- **Schema Validation**: Ensures required fields are present
- **Data Type Validation**: Validates sensor readings are numeric
- **Range Validation**: Checks values are within expected ranges
- **Completeness Checks**: Flags missing critical metadata
- **Consistency Validation**: Cross-field validation rules

### Quality Metrics

- **Completeness Score**: Percentage of required fields populated
- **Accuracy Score**: Based on validation rule compliance
- **Consistency Score**: Cross-record consistency metrics
- **Timeliness Score**: Data freshness indicators

## 🔍 Advanced Querying

### Tag-based Queries

```python
# Python SDK example
from dataengine_client import DataEngineClient

client = DataEngineClient("http://localhost:8000")

# Complex query with multiple conditions
results = client.search_metadata(
    tags={
        "driving_condition": ["rain", "snow"],
        "location": "sunnyvale",
        "time_of_day": "night"
    },
    quality_threshold=0.8,
    limit=100
)
```

### SQL-like Queries

```bash
# Using CLI with advanced filters
dataengine query \
  --where "sensor_data.lidar_points > 100000" \
  --tags "weather=rain" \
  --order-by "created_at DESC" \
  --limit 50
```

## 🚀 Deployment

### Production Deployment

```bash
# Build production image
docker build -f docker/Dockerfile.prod -t dataengine:latest .

# Deploy with docker-compose
docker-compose -f docker-compose.prod.yml up -d
```

### Kubernetes Deployment

```bash
# Apply Kubernetes manifests
kubectl apply -f k8s/
```

## 📈 Monitoring & Observability

- **Health Checks**: `/health` endpoint for service monitoring
- **Metrics**: Prometheus metrics for API performance
- **Logging**: Structured JSON logging with correlation IDs
- **Tracing**: OpenTelemetry integration for distributed tracing

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

- **Documentation**: [Full API Documentation](http://localhost:8000/docs)
- **Issues**: [GitHub Issues](https://github.com/your-username/DataEngine/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-username/DataEngine/discussions)
