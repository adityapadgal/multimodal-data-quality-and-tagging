# DataEngine Deployment Guide

## Overview

This guide covers deploying DataEngine in various environments, from local development to production Kubernetes clusters.

## Quick Start (Docker Compose)

### Development Deployment

```bash
# Clone the repository
git clone <repository-url>
cd DataEngine

# Start services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f backend
```

Services will be available at:
- Backend API: http://localhost:8000
- Database: localhost:5432
- Redis: localhost:6379

### Production Deployment

```bash
# Set environment variables
export DB_PASSWORD=your_secure_password
export SECRET_KEY=your_secret_key

# Start production services
docker-compose -f docker-compose.prod.yml up -d

# Check health
curl http://localhost:8000/health
```

## Environment Configuration

### Environment Variables

Create a `.env` file (copy from `env.example`):

```bash
# Database
DATABASE_URL=postgresql://dataengine:password@localhost:5432/dataengine

# API Security
SECRET_KEY=your-secret-key-here-change-in-production

# Data Quality Settings
ENABLE_AUTO_VALIDATION=true
MAX_FILE_SIZE_MB=1000
REQUIRED_TAGS=driving_condition,location

# Performance
LOG_LEVEL=INFO
```

### Production Environment Variables

```bash
# Required for production
DB_PASSWORD=secure_password_change_me
SECRET_KEY=production-secret-key-change-me

# Optional optimizations
BACKEND_CORS_ORIGINS=["https://your-domain.com"]
MIN_COMPLETENESS_SCORE=0.8
MIN_ACCURACY_SCORE=0.9
```

## Database Setup

### PostgreSQL Configuration

#### Local Development

```bash
# Install PostgreSQL
brew install postgresql  # macOS
sudo apt-get install postgresql  # Ubuntu

# Create database
createdb dataengine

# Run migrations
alembic upgrade head
```

#### Production PostgreSQL

```bash
# Create production database
sudo -u postgres createdb dataengine
sudo -u postgres createuser dataengine

# Set password
sudo -u postgres psql -c "ALTER USER dataengine PASSWORD 'secure_password';"

# Grant permissions
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE dataengine TO dataengine;"
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1

# Check current version
alembic current
```

## Docker Deployment

### Building Images

```bash
# Development image
docker build -f docker/Dockerfile -t dataengine:dev .

# Production image
docker build -f docker/Dockerfile.prod -t dataengine:prod .

# Multi-stage build with caching
docker build --target builder -t dataengine:builder .
docker build --cache-from dataengine:builder -t dataengine:prod .
```

### Docker Compose Profiles

```yaml
# docker-compose.override.yml for development
version: '3.8'
services:
  backend:
    volumes:
      - ./backend:/app/backend
      - ./tests:/app/tests
    environment:
      - LOG_LEVEL=DEBUG
```

### Health Checks

All services include health checks:

```bash
# Check service health
docker-compose ps

# Manual health check
curl -f http://localhost:8000/health
```

## Kubernetes Deployment

### Prerequisites

- Kubernetes cluster (1.20+)
- kubectl configured
- Helm 3.x (optional)

### Kubernetes Manifests

#### Namespace

```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: dataengine
```

#### ConfigMap

```yaml
# k8s/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: dataengine-config
  namespace: dataengine
data:
  API_V1_STR: "/api/v1"
  PROJECT_NAME: "DataEngine"
  ENABLE_AUTO_VALIDATION: "true"
  LOG_LEVEL: "INFO"
```

#### Secret

```yaml
# k8s/secret.yaml
apiVersion: v1
kind: Secret
metadata:
  name: dataengine-secrets
  namespace: dataengine
type: Opaque
data:
  SECRET_KEY: <base64-encoded-secret>
  DB_PASSWORD: <base64-encoded-password>
```

#### PostgreSQL Deployment

```yaml
# k8s/postgres.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: postgres
  namespace: dataengine
spec:
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
      - name: postgres
        image: postgres:15-alpine
        env:
        - name: POSTGRES_DB
          value: dataengine
        - name: POSTGRES_USER
          value: dataengine
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: dataengine-secrets
              key: DB_PASSWORD
        ports:
        - containerPort: 5432
        volumeMounts:
        - name: postgres-storage
          mountPath: /var/lib/postgresql/data
      volumes:
      - name: postgres-storage
        persistentVolumeClaim:
          claimName: postgres-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: postgres
  namespace: dataengine
spec:
  selector:
    app: postgres
  ports:
  - port: 5432
    targetPort: 5432
```

#### DataEngine Backend Deployment

```yaml
# k8s/backend.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: dataengine-backend
  namespace: dataengine
spec:
  replicas: 3
  selector:
    matchLabels:
      app: dataengine-backend
  template:
    metadata:
      labels:
        app: dataengine-backend
    spec:
      containers:
      - name: backend
        image: dataengine:prod
        env:
        - name: DATABASE_URL
          value: "postgresql://dataengine:$(DB_PASSWORD)@postgres:5432/dataengine"
        - name: SECRET_KEY
          valueFrom:
            secretKeyRef:
              name: dataengine-secrets
              key: SECRET_KEY
        - name: DB_PASSWORD
          valueFrom:
            secretKeyRef:
              name: dataengine-secrets
              key: DB_PASSWORD
        envFrom:
        - configMapRef:
            name: dataengine-config
        ports:
        - containerPort: 8000
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
---
apiVersion: v1
kind: Service
metadata:
  name: dataengine-backend
  namespace: dataengine
spec:
  selector:
    app: dataengine-backend
  ports:
  - port: 80
    targetPort: 8000
```

#### Ingress

```yaml
# k8s/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: dataengine-ingress
  namespace: dataengine
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/rate-limit: "100"
spec:
  tls:
  - hosts:
    - api.dataengine.com
    secretName: dataengine-tls
  rules:
  - host: api.dataengine.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: dataengine-backend
            port:
              number: 80
```

### Deployment Commands

```bash
# Create namespace
kubectl apply -f k8s/namespace.yaml

# Create secrets (encode values first)
echo -n "your-secret-key" | base64
kubectl apply -f k8s/secret.yaml

# Deploy services
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/postgres.yaml
kubectl apply -f k8s/backend.yaml
kubectl apply -f k8s/ingress.yaml

# Check deployment
kubectl get pods -n dataengine
kubectl logs -f deployment/dataengine-backend -n dataengine
```

### Helm Chart (Optional)

```bash
# Create Helm chart
helm create dataengine-chart

# Install with custom values
helm install dataengine ./dataengine-chart \
  --namespace dataengine \
  --create-namespace \
  --set image.tag=prod \
  --set database.password=secure_password
```

## Load Balancing and Scaling

### Horizontal Pod Autoscaler

```yaml
# k8s/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: dataengine-hpa
  namespace: dataengine
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: dataengine-backend
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

### NGINX Load Balancer

```nginx
# nginx-lb.conf
upstream dataengine_backend {
    least_conn;
    server backend1:8000 max_fails=3 fail_timeout=30s;
    server backend2:8000 max_fails=3 fail_timeout=30s;
    server backend3:8000 max_fails=3 fail_timeout=30s;
}

server {
    listen 80;
    server_name api.dataengine.com;
    
    location / {
        proxy_pass http://dataengine_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        
        # Health check
        proxy_next_upstream error timeout invalid_header http_500 http_502 http_503;
    }
}
```

## Monitoring and Observability

### Prometheus Metrics

```yaml
# k8s/servicemonitor.yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: dataengine-metrics
  namespace: dataengine
spec:
  selector:
    matchLabels:
      app: dataengine-backend
  endpoints:
  - port: http
    path: /metrics
```

### Logging

```yaml
# k8s/logging.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: fluent-bit-config
  namespace: dataengine
data:
  fluent-bit.conf: |
    [INPUT]
        Name tail
        Path /var/log/containers/*dataengine*.log
        Parser docker
        Tag kube.*
    
    [OUTPUT]
        Name elasticsearch
        Match kube.*
        Host elasticsearch.logging.svc.cluster.local
        Port 9200
        Index dataengine-logs
```

### Health Monitoring

```bash
# Health check script
#!/bin/bash
HEALTH_URL="http://localhost:8000/health"
RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" $HEALTH_URL)

if [ $RESPONSE -eq 200 ]; then
    echo "Service is healthy"
    exit 0
else
    echo "Service is unhealthy (HTTP $RESPONSE)"
    exit 1
fi
```

## Security Considerations

### SSL/TLS Configuration

```bash
# Generate self-signed certificate for development
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

# Use Let's Encrypt for production
certbot certonly --nginx -d api.dataengine.com
```

### Network Security

```yaml
# k8s/networkpolicy.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: dataengine-netpol
  namespace: dataengine
spec:
  podSelector:
    matchLabels:
      app: dataengine-backend
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: ingress-nginx
    ports:
    - protocol: TCP
      port: 8000
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: postgres
    ports:
    - protocol: TCP
      port: 5432
```

### Secret Management

```bash
# Use external secret management
kubectl create secret generic dataengine-secrets \
  --from-literal=SECRET_KEY="$(openssl rand -base64 32)" \
  --from-literal=DB_PASSWORD="$(openssl rand -base64 32)"

# Or use sealed-secrets
echo -n "secret-value" | kubectl create secret generic mysecret --dry-run=client --from-file=key=/dev/stdin -o yaml | kubeseal -o yaml
```

## Performance Optimization

### Database Optimization

```sql
-- Create indexes for better query performance
CREATE INDEX CONCURRENTLY idx_metadata_tags_gin ON dataset_metadata USING gin(tags);
CREATE INDEX CONCURRENTLY idx_metadata_created_at ON dataset_metadata(created_at);
CREATE INDEX CONCURRENTLY idx_quality_checks_score ON quality_checks(overall_score);

-- Analyze tables
ANALYZE dataset_metadata;
ANALYZE quality_checks;
```

### Application Optimization

```python
# Use connection pooling
DATABASE_URL = "postgresql+asyncpg://user:pass@host/db?pool_size=20&max_overflow=30"

# Enable query result caching
REDIS_URL = "redis://localhost:6379/0"
```

### Resource Limits

```yaml
resources:
  requests:
    memory: "512Mi"
    cpu: "500m"
  limits:
    memory: "1Gi"
    cpu: "1000m"
```

## Backup and Recovery

### Database Backup

```bash
# Automated backup script
#!/bin/bash
BACKUP_DIR="/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/dataengine_backup_$DATE.sql"

pg_dump -h localhost -U dataengine -d dataengine > $BACKUP_FILE
gzip $BACKUP_FILE

# Keep only last 7 days of backups
find $BACKUP_DIR -name "*.sql.gz" -mtime +7 -delete
```

### Kubernetes Backup

```bash
# Backup using Velero
velero backup create dataengine-backup --include-namespaces dataengine

# Restore from backup
velero restore create --from-backup dataengine-backup
```

## Troubleshooting

### Common Issues

1. **Database Connection Issues**
   ```bash
   # Check database connectivity
   kubectl exec -it deployment/dataengine-backend -n dataengine -- psql $DATABASE_URL -c "SELECT 1"
   ```

2. **High Memory Usage**
   ```bash
   # Check memory usage
   kubectl top pods -n dataengine
   
   # Adjust memory limits
   kubectl patch deployment dataengine-backend -n dataengine -p '{"spec":{"template":{"spec":{"containers":[{"name":"backend","resources":{"limits":{"memory":"1Gi"}}}]}}}}'
   ```

3. **Slow API Responses**
   ```bash
   # Check database performance
   kubectl logs deployment/postgres -n dataengine | grep "slow query"
   
   # Monitor API metrics
   curl http://localhost:8000/metrics
   ```

### Debugging Commands

```bash
# View application logs
kubectl logs -f deployment/dataengine-backend -n dataengine

# Execute commands in container
kubectl exec -it deployment/dataengine-backend -n dataengine -- bash

# Port forward for local debugging
kubectl port-forward service/dataengine-backend 8000:80 -n dataengine

# Check resource usage
kubectl describe pod <pod-name> -n dataengine
```
