@echo off
REM Soulseer Deployment Script for Windows
REM Usage: deploy.bat [platform] [environment]

set PLATFORM=%1
set ENVIRONMENT=%2

if "%PLATFORM%"=="" set PLATFORM=heroku
if "%ENVIRONMENT%"=="" set ENVIRONMENT=production

echo Deploying Soulseer to %PLATFORM% in %ENVIRONMENT% environment...

REM Pre-deployment checks
echo Running pre-deployment checks...

REM Check Python version
python --version

REM Install requirements
pip install -r requirements.txt

REM Run tests
python manage.py test

REM Collect static files
python manage.py collectstatic --noinput

echo Pre-deployment checks completed.

REM Deploy based on platform
if "%PLATFORM%"=="heroku" (
    echo Deploying to Heroku...
    
    REM Check if Heroku CLI is installed
    heroku version
    
    REM Push to Heroku
    git push heroku main
    
    REM Run migrations
    heroku run python manage.py migrate
    
    echo Heroku deployment completed!
    
) else if "%PLATFORM%"=="vercel" (
    echo Deploying to Vercel...
    
    REM Check if Vercel CLI is installed
    vercel --version
    
    REM Deploy
    vercel --prod
    
    echo Vercel deployment completed!
    
) else if "%PLATFORM%"=="netlify" (
    echo Deploying to Netlify...
    
    REM Check if Netlify CLI is installed
    netlify --version
    
    REM Deploy
    netlify deploy --prod --dir=staticfiles
    
    echo Netlify deployment completed!
    
) else if "%PLATFORM%"=="render" (
    echo Deploying to Render...
    
    REM Render uses git-based deployment
    git push origin main
    
    echo Render deployment triggered!
    
) else (
    echo Usage: %0 [heroku^|vercel^|netlify^|render] [production^|staging]
    exit /b 1
)

echo Deployment to %PLATFORM% completed successfully!
echo Don't forget to:
echo 1. Set up environment variables in the platform dashboard
echo 2. Configure Stripe webhooks
echo 3. Test the application
echo 4. Set up monitoring and alerts

pause
