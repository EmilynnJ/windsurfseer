@echo off
REM Fly.io Local Development Script for Soulseer Platform (Windows)
REM This script sets up local development environment mimicking Fly.io

echo 🏠 Setting up local development environment for Soulseer...

REM Check if Docker is installed
where docker >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo ❌ Docker not found. Please install Docker first.
    pause
    exit /b 1
)

REM Check if Docker Compose is installed
where docker-compose >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo ❌ Docker Compose not found. Please install Docker Compose first.
    pause
    exit /b 1
)

REM Create docker-compose.yml for local development
echo Creating docker-compose.local.yml...
(
echo version: '3.8'
echo.
echo services:
echo   postgres:
echo     image: postgres:15
echo     environment:
echo       POSTGRES_DB: soulseer
echo       POSTGRES_USER: postgres
echo       POSTGRES_PASSWORD: postgres
echo     ports:
echo       - "5432:5432"
echo     volumes:
echo       - postgres_data:/var/lib/postgresql/data
echo     healthcheck:
echo       test: ["CMD-SHELL", "pg_isready -U postgres"]
echo       interval: 10s
echo       timeout: 5s
echo       retries: 5
echo.
echo   redis:
echo     image: redis:7-alpine
echo     ports:
echo       - "6379:6379"
echo     volumes:
echo       - redis_data:/data
echo     healthcheck:
echo       test: ["CMD", "redis-cli", "ping"]
echo       interval: 10s
echo       timeout: 5s
echo       retries: 5
echo.
echo   web:
echo     build:
echo       context: .
echo       dockerfile: fly.dockerfile
echo     ports:
echo       - "8000:8000"
echo     environment:
echo       - DJANGO_SETTINGS_MODULE=soulseer.settings.fly
echo       - DATABASE_URL=postgresql://postgres:postgres@postgres:5432/soulseer
echo       - REDIS_URL=redis://redis:6379/0
echo       - DJANGO_SECRET_KEY=local-development-secret-key-change-in-production
echo       - DJANGO_DEBUG=True
echo     depends_on:
echo       postgres:
echo         condition: service_healthy
echo       redis:
echo         condition: service_healthy
echo     volumes:
echo       - ./media:/app/media
echo       - ./logs:/app/logs
echo     command: >
echo       sh -c "
echo         python manage.py migrate ^
echo         && python manage.py collectstatic --noinput ^
echo         && python manage.py runserver 0.0.0.0:8000
echo       "
echo.
echo   worker:
echo     build:
echo       context: .
echo       dockerfile: fly.worker.dockerfile
echo     environment:
echo       - DJANGO_SETTINGS_MODULE=soulseer.settings.fly
echo       - DATABASE_URL=postgresql://postgres:postgres@postgres:5432/soulseer
echo       - REDIS_URL=redis://redis:6379/0
echo       - DJANGO_SECRET_KEY=local-development-secret-key-change-in-production
echo     depends_on:
echo       postgres:
echo         condition: service_healthy
echo       redis:
echo         condition: service_healthy
echo     volumes:
echo       - ./logs:/app/logs
echo.
echo   beat:
echo     build:
echo       context: .
echo       dockerfile: fly.beat.dockerfile
echo     environment:
echo       - DJANGO_SETTINGS_MODULE=soulseer.settings.fly
echo       - DATABASE_URL=postgresql://postgres:postgres@postgres:5432/soulseer
echo       - REDIS_URL=redis://redis:6379/0
echo       - DJANGO_SECRET_KEY=local-development-secret-key-change-in-production
echo     depends_on:
echo       postgres:
echo         condition: service_healthy
echo       redis:
echo         condition: service_healthy
echo     volumes:
echo       - ./logs:/app/logs
echo.
echo volumes:
echo   postgres_data:
echo   redis_data:
) > docker-compose.local.yml

REM Create .env.local file for local development
echo Creating .env.local...
(
echo # Local Development Environment Variables
echo DJANGO_SETTINGS_MODULE=soulseer.settings.fly
echo DJANGO_DEBUG=True
echo DJANGO_SECRET_KEY=local-development-secret-key-change-in-production
echo DATABASE_URL=postgresql://postgres:postgres@localhost:5432/soulseer
echo REDIS_URL=redis://localhost:6379/0
echo.
echo # Auth0 ^(use your development credentials^)
echo AUTH0_DOMAIN=your-auth0-domain.auth0.com
echo AUTH0_CLIENT_ID=your-auth0-client-id
echo AUTH0_CLIENT_SECRET=your-auth0-client-secret
echo.
echo # Stripe ^(use your test keys^)
echo STRIPE_PUBLISHABLE_KEY=pk_test_your-key
echo STRIPE_SECRET_KEY=sk_test_your-key
echo STRIPE_WEBHOOK_SECRET=whsec_your-secret
echo.
echo # Agora ^(use your development credentials^)
echo AGORA_APP_ID=your-agora-app-id
echo AGORA_APP_CERTIFICATE=your-agora-certificate
echo.
echo # AWS S3 ^(use your development bucket^)
echo AWS_ACCESS_KEY_ID=your-aws-access-key
echo AWS_SECRET_ACCESS_KEY=your-aws-secret-key
echo AWS_STORAGE_BUCKET_NAME=soulseer-media-dev
echo.
echo # Sentry ^(optional^)
echo SENTRY_DSN=your-sentry-dsn
echo.
echo # Email ^(use development settings^)
echo EMAIL_HOST=localhost
echo EMAIL_PORT=1025
echo EMAIL_HOST_USER=
echo EMAIL_HOST_PASSWORD=
echo DEFAULT_FROM_EMAIL=noreply@localhost
) > .env.local

echo 📋 Created local development configuration files:
echo   - docker-compose.local.yml
echo   - .env.local

echo 🚀 Starting local development environment...

REM Start services
docker-compose -f docker-compose.local.yml up -d

echo ⏳ Waiting for services to be ready...
timeout /t 30 /nobreak

REM Check if services are running
echo 🔍 Checking service status...
docker-compose -f docker-compose.local.yml ps

REM Run initial setup
echo 🔧 Running initial setup...
docker-compose -f docker-compose.local.yml exec web python manage.py migrate
docker-compose -f docker-compose.local.yml exec web python manage.py collectstatic --noinput

echo ✅ Local development environment is ready!
echo.
echo 🌐 Services:
echo   Web App: http://localhost:8000
echo   PostgreSQL: localhost:5432
echo   Redis: localhost:6379
echo.
echo 📊 Management Commands:
echo   View logs: docker-compose -f docker-compose.local.yml logs -f
echo   Stop services: docker-compose -f docker-compose.local.yml down
echo   Restart services: docker-compose -f docker-compose.local.yml restart
echo.
echo 🔧 Development Commands:
echo   Run migrations: docker-compose -f docker-compose.local.yml exec web python manage.py migrate
echo   Create superuser: docker-compose -f docker-compose.local.yml exec web python manage.py createsuperuser
echo   Django shell: docker-compose -f docker-compose.local.yml exec web python manage.py shell
echo   Collect static: docker-compose -f docker-compose.local.yml exec web python manage.py collectstatic
echo.
echo 📝 Important Notes:
echo 1. Update .env.local with your actual development credentials
echo 2. The database will be reset when you run 'docker-compose down'
echo 3. Media files are stored in ./media directory
echo 4. Logs are stored in ./logs directory
echo 5. Use Ctrl+C to stop all services

pause
