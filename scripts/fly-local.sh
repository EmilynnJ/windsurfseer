#!/bin/bash

# Fly.io Local Development Script for Soulseer Platform
# This script sets up local development environment mimicking Fly.io

set -e

echo "🏠 Setting up local development environment for Soulseer..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose not found. Please install Docker Compose first."
    exit 1
fi

# Create docker-compose.yml for local development
cat > docker-compose.local.yml << EOF
version: '3.8'

services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: soulseer
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  web:
    build:
      context: .
      dockerfile: fly.dockerfile
    ports:
      - "8000:8000"
    environment:
      - DJANGO_SETTINGS_MODULE=soulseer.settings.fly
      - DATABASE_URL=postgresql://postgres:postgres@postgres:5432/soulseer
      - REDIS_URL=redis://redis:6379/0
      - DJANGO_SECRET_KEY=local-development-secret-key-change-in-production
      - DJANGO_DEBUG=True
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    volumes:
      - ./media:/app/media
      - ./logs:/app/logs
    command: >
      sh -c "
        python manage.py migrate &&
        python manage.py collectstatic --noinput &&
        python manage.py runserver 0.0.0.0:8000
      "

  worker:
    build:
      context: .
      dockerfile: fly.worker.dockerfile
    environment:
      - DJANGO_SETTINGS_MODULE=soulseer.settings.fly
      - DATABASE_URL=postgresql://postgres:postgres@postgres:5432/soulseer
      - REDIS_URL=redis://redis:6379/0
      - DJANGO_SECRET_KEY=local-development-secret-key-change-in-production
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    volumes:
      - ./logs:/app/logs

  beat:
    build:
      context: .
      dockerfile: fly.beat.dockerfile
    environment:
      - DJANGO_SETTINGS_MODULE=soulseer.settings.fly
      - DATABASE_URL=postgresql://postgres:postgres@postgres:5432/soulseer
      - REDIS_URL=redis://redis:6379/0
      - DJANGO_SECRET_KEY=local-development-secret-key-change-in-production
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    volumes:
      - ./logs:/app/logs

volumes:
  postgres_data:
  redis_data:
EOF

# Create .env.local file for local development
cat > .env.local << EOF
# Local Development Environment Variables
DJANGO_SETTINGS_MODULE=soulseer.settings.fly
DJANGO_DEBUG=True
DJANGO_SECRET_KEY=local-development-secret-key-change-in-production
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/soulseer
REDIS_URL=redis://localhost:6379/0

# Auth0 (use your development credentials)
AUTH0_DOMAIN=your-auth0-domain.auth0.com
AUTH0_CLIENT_ID=your-auth0-client-id
AUTH0_CLIENT_SECRET=your-auth0-client-secret

# Stripe (use your test keys)
STRIPE_PUBLISHABLE_KEY=pk_test_your-key
STRIPE_SECRET_KEY=sk_test_your-key
STRIPE_WEBHOOK_SECRET=whsec_your-secret

# Agora (use your development credentials)
AGORA_APP_ID=your-agora-app-id
AGORA_APP_CERTIFICATE=your-agora-certificate

# AWS S3 (use your development bucket)
AWS_ACCESS_KEY_ID=your-aws-access-key
AWS_SECRET_ACCESS_KEY=your-aws-secret-key
AWS_STORAGE_BUCKET_NAME=soulseer-media-dev

# Sentry (optional)
SENTRY_DSN=your-sentry-dsn

# Email (use development settings)
EMAIL_HOST=localhost
EMAIL_PORT=1025
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
DEFAULT_FROM_EMAIL=noreply@localhost
EOF

echo "📋 Created local development configuration files:"
echo "  - docker-compose.local.yml"
echo "  - .env.local"

echo "🚀 Starting local development environment..."

# Start services
docker-compose -f docker-compose.local.yml up -d

echo "⏳ Waiting for services to be ready..."
sleep 30

# Check if services are running
echo "🔍 Checking service status..."
docker-compose -f docker-compose.local.yml ps

# Run initial setup
echo "🔧 Running initial setup..."
docker-compose -f docker-compose.local.yml exec web python manage.py migrate
docker-compose -f docker-compose.local.yml exec web python manage.py collectstatic --noinput

# Create superuser (optional)
echo "👤 To create a superuser, run:"
echo "docker-compose -f docker-compose.local.yml exec web python manage.py createsuperuser"

echo "✅ Local development environment is ready!"
echo ""
echo "🌐 Services:"
echo "  Web App: http://localhost:8000"
echo "  PostgreSQL: localhost:5432"
echo "  Redis: localhost:6379"
echo ""
echo "📊 Management Commands:"
echo "  View logs: docker-compose -f docker-compose.local.yml logs -f"
echo "  Stop services: docker-compose -f docker-compose.local.yml down"
echo "  Restart services: docker-compose -f docker-compose.local.yml restart"
echo ""
echo "🔧 Development Commands:"
echo "  Run migrations: docker-compose -f docker-compose.local.yml exec web python manage.py migrate"
echo "  Create superuser: docker-compose -f docker-compose.local.yml exec web python manage.py createsuperuser"
echo "  Django shell: docker-compose -f docker-compose.local.yml exec web python manage.py shell"
echo "  Collect static: docker-compose -f docker-compose.local.yml exec web python manage.py collectstatic"
echo ""
echo "📝 Important Notes:"
echo "1. Update .env.local with your actual development credentials"
echo "2. The database will be reset when you run 'docker-compose down'"
echo "3. Media files are stored in ./media directory"
echo "4. Logs are stored in ./logs directory"
echo "5. Use Ctrl+C to stop all services"
