-- Initialize database extensions and roles
-- This runs on first container startup

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable pgcrypto for password hashing
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create read-only role for analytics
CREATE ROLE cite_readonly;
GRANT CONNECT ON DATABASE cite_dropoff TO cite_readonly;
GRANT USAGE ON SCHEMA public TO cite_readonly;

-- Note: Actual tables are created via Alembic migrations
-- This file only sets up extensions and roles
