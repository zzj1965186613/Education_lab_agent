# Database Migrations

This directory contains reviewable PostgreSQL migration files for the database schema baseline.

TASK-111 adds SQL only. It does not connect to PostgreSQL, create a database, run migrations, introduce SQLAlchemy, or implement repository persistence.

`001_initial_schema.sql` is the initial schema contract for future persistence work.

