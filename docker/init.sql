-- Initialize DataEngine database
CREATE DATABASE IF NOT EXISTS dataengine;

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create indexes for better performance
-- These will be created by Alembic migrations, but having them here as reference
