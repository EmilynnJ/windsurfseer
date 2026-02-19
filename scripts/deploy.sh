#!/bin/bash

# Soulseer Deployment Script
# Usage: ./scripts/deploy.sh [platform] [environment]

PLATFORM=${1:-heroku}
ENVIRONMENT=${2:-production}

echo "Deploying Soulseer to $PLATFORM in $ENVIRONMENT environment..."

# Check if required tools are installed
check_tool() {
    if ! command -v $1 &> /dev/null; then
        echo "Error: $1 is not installed"
        exit 1
    fi
}

# Pre-deployment checks
pre_deploy() {
    echo "Running pre-deployment checks..."
    
    # Check Python version
    python --version
    
    # Check if requirements are met
    pip check
    
    # Run tests
    python manage.py test
    
    # Collect static files
    python manage.py collectstatic --noinput
    
    echo "Pre-deployment checks completed."
}

# Deploy to Heroku
deploy_heroku() {
    check_tool "heroku"
    
    echo "Deploying to Heroku..."
    
    # Check if app exists
    if ! heroku apps:info --app soulseer-$ENVIRONMENT; then
        heroku create soulseer-$ENVIRONMENT
    fi
    
    # Add required addons
    heroku addons:create heroku-postgresql:hobby-dev --app soulseer-$ENVIRONMENT
    heroku addons:create heroku-redis:hobby-dev --app soulseer-$ENVIRONMENT
    
    # Set environment variables
    heroku config:set DJANGO_SETTINGS_MODULE=soulseer.settings.production --app soulseer-$ENVIRONMENT
    heroku config:set SECRET_KEY=$(python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())') --app soulseer-$ENVIRONMENT
    
    # Push to Heroku
    git push heroku main
    
    # Run migrations
    heroku run python manage.py migrate --app soulseer-$ENVIRONMENT
    
    # Create superuser if needed
    heroku run python manage.py shell --app soulseer-$ENVIRONMENT << EOF
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(is_superuser=True).exists():
    User.objects.create_superuser('admin@soulseer.com', 'admin123', 'Admin')
EOF
    
    echo "Heroku deployment completed!"
}

# Deploy to Vercel
deploy_vercel() {
    check_tool "vercel"
    
    echo "Deploying to Vercel..."
    
    # Install dependencies
    vercel install
    
    # Deploy
    vercel --prod
    
    echo "Vercel deployment completed!"
}

# Deploy to Netlify
deploy_netlify() {
    check_tool "netlify"
    
    echo "Deploying to Netlify..."
    
    # Install dependencies
    pip install -r requirements.txt
    
    # Build
    python manage.py collectstatic --noinput
    
    # Deploy
    netlify deploy --prod --dir=staticfiles
    
    echo "Netlify deployment completed!"
}

# Deploy to Render
deploy_render() {
    echo "Deploying to Render..."
    
    # Render uses git-based deployment
    # Just push to trigger deployment
    git push origin main
    
    echo "Render deployment triggered!"
}

# Main deployment logic
case $PLATFORM in
    heroku)
        pre_deploy
        deploy_heroku
        ;;
    vercel)
        pre_deploy
        deploy_vercel
        ;;
    netlify)
        pre_deploy
        deploy_netlify
        ;;
    render)
        pre_deploy
        deploy_render
        ;;
    *)
        echo "Usage: $0 [heroku|vercel|netlify|render] [production|staging]"
        exit 1
        ;;
esac

echo "Deployment to $PLATFORM completed successfully!"
echo "Don't forget to:"
echo "1. Set up environment variables in the platform dashboard"
echo "2. Configure Stripe webhooks"
echo "3. Test the application"
echo "4. Set up monitoring and alerts"
