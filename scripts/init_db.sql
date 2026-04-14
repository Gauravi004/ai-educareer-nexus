-- AI EduCareer Nexus — Database Initialization
-- This script runs on first PostgreSQL startup via docker-entrypoint-initdb.d

-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For text search

-- Create application user with limited privileges
-- (actual tables created by SQLAlchemy / Alembic on app startup)

-- Indexes that aren't auto-created by ORM
-- (added after alembic migrations run)

COMMENT ON DATABASE nexus_db IS 'AI EduCareer Nexus — Main Application Database';
