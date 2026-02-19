@echo off
REM Fly.io Deployment Script for Soulseer Platform (Windows)
REM This script handles complete deployment process to Fly.io

echo 🚀 Starting Fly.io deployment for Soulseer...

REM Check if Fly CLI is installed
where fly >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo ❌ Fly CLI not found. Please install it first:
    echo curl -L https://fly.io/install.sh ^| sh
    pause
    exit /b 1
)

REM Check if user is logged in to Fly
fly auth whoami >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo ❌ Not logged in to Fly. Please run: fly auth login
    pause
    exit /b 1
)

REM Set app name
set APP_NAME=soulseer
set REGION=ord

echo 📋 Deployment Configuration:
echo   App: %APP_NAME%
echo   Region: %REGION%
echo   Primary Region: %REGION%

REM Create PostgreSQL database
echo 🗄️  Creating PostgreSQL database...
fly postgres create --name "%APP_NAME%-db" --region "%REGION%" --vm-size "shared-cpu-1x" --volume-size 10 --initial-cluster-size 1
if %ERRORLEVEL% neq 0 (
    echo Database might already exist, continuing...
)

REM Get database connection URL
for /f "delims=" %%i in ('fly postgres connection-string --app "%APP_NAME%-db"') do set DB_URL=%%i
echo 🔗 Database URL: %DB_URL%

REM Create Redis instance
echo 🔴 Creating Redis instance...
fly redis create --name "%APP_NAME%-redis" --region "%REGION%" --vm-size "shared-cpu-1x" --volume-size 1
if %ERRORLEVEL% neq 0 (
    echo Redis might already exist, continuing...
)

REM Get Redis connection URL
for /f "delims=" %%i in ('fly redis connect --app "%APP_NAME%-redis" --url') do set REDIS_URL=%%i
echo 🔗 Redis URL: %REDIS_URL%

REM Set secrets
echo 🔐 Setting environment secrets...

REM Database configuration
fly secrets set -a "%APP_NAME%" DATABASE_URL="%DB_URL%" REDIS_URL="%REDIS_URL%"

REM Generate Django secret key
python -c "import secrets; print('DJANGO_SECRET_KEY=' + secrets.token_urlsafe(50))" > temp_secret.txt
set /p DJANGO_SECRET_KEY=<temp_secret.txt
del temp_secret.txt

fly secrets set -a "%APP_NAME%" DJANGO_SECRET_KEY="%DJANGO_SECRET_KEY%"

REM Set production secrets (you'll need to provide these)
echo ⚠️  Please set the following secrets manually:
echo   AUTH0_DOMAIN: your-auth0-domain.auth0.com
echo   AUTH0_CLIENT_ID: your-auth0-client-id
echo   AUTH0_CLIENT_SECRET: your-auth0-client-secret
echo   STRIPE_PUBLISHABLE_KEY: pk_live_...
echo   STRIPE_SECRET_KEY: sk_live_...
echo   STRIPE_WEBHOOK_SECRET: whsec_...
echo   AGORA_APP_ID: your-agora-app-id
echo   AGORA_APP_CERTIFICATE: your-agora-certificate
echo   AWS_ACCESS_KEY_ID: your-aws-access-key
echo   AWS_SECRET_ACCESS_KEY: your-aws-secret-key
echo   AWS_STORAGE_BUCKET_NAME: soulseer-media
echo   SENTRY_DSN: your-sentry-dsn

REM Deploy main web app
echo 🌐 Deploying web application...
fly deploy --config fly.toml --dockerfile fly.dockerfile --app "%APP_NAME%"

REM Deploy Celery worker
echo 👷 Deploying Celery worker...
fly deploy --config fly.toml --dockerfile fly.worker.dockerfile --app "%APP_NAME%-worker" --env "CELERY_WORKER=1" --env "DATABASE_URL=%DB_URL%" --env "REDIS_URL=%REDIS_URL%" --env "DJANGO_SECRET_KEY=%DJANGO_SECRET_KEY%"

REM Deploy Celery beat scheduler
echo ⏰ Deploying Celery beat scheduler...
fly deploy --config fly.toml --dockerfile fly.beat.dockerfile --app "%APP_NAME%-beat" --env "CELERY_BEAT=1" --env "DATABASE_URL=%DB_URL%" --env "REDIS_URL=%REDIS_URL%" --env "DJANGO_SECRET_KEY=%DJANGO_SECRET_KEY%"

REM Run database migrations
echo 🗃️  Running database migrations...
fly ssh console -a "%APP_NAME%" -c "python manage.py migrate"

REM Create static volume
echo 📁 Creating static files volume...
fly volumes create static_data --size 1 --region "%REGION%" --app "%APP_NAME%"
if %ERRORLEVEL% neq 0 (
    echo Volume might already exist, continuing...
)

REM Scale application
echo 📊 Scaling application...
fly scale count web=1 --app "%APP_NAME%"
fly scale count worker=1 --app "%APP_NAME%-worker"
fly scale count beat=1 --app "%APP_NAME%-beat"

REM Open application
echo 🌍 Opening application...
fly open -a "%APP_NAME%"

echo ✅ Deployment complete!
echo.
echo 📝 Next steps:
echo 1. Set your production secrets using: fly secrets set -a %APP_NAME% SECRET=value
echo 2. Configure your custom domain: fly domains add yourdomain.com -a %APP_NAME%
echo 3. Set up monitoring: fly logs -a %APP_NAME%
echo 4. Check application health: fly status -a %APP_NAME%
echo.
echo 🔗 Application URLs:
echo   Main App: https://%APP_NAME%.fly.dev
echo   Worker: https://%APP_NAME%-worker.fly.dev
echo   Beat: https://%APP_NAME%-beat.fly.dev
echo.
echo 📊 Monitoring commands:
echo   Logs: fly logs -a %APP_NAME%
echo   Status: fly status -a %APP_NAME%
echo   Metrics: fly metrics -a %APP_NAME%

pause
