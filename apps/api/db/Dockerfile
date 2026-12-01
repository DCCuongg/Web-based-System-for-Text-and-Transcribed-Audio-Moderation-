FROM postgres:16-alpine

LABEL maintainer="AI Content Moderation System"
LABEL description="PostgreSQL 16 with pgcrypto, schema initialization, triggers, and bcrypt seed accounts"

# Sao chép các script SQL theo thứ tự thực thi của PostgreSQL entrypoint
COPY initdb/01_init.sql /docker-entrypoint-initdb.d/01_init.sql
COPY initdb/02_seed.sql /docker-entrypoint-initdb.d/02_seed.sql

RUN chmod 644 /docker-entrypoint-initdb.d/*.sql