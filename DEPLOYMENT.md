# Soulseer Deployment Guide

This guide covers deployment to Netlify, Vercel, Heroku, and Render.

## Environment Variables

Copy `.env.example` to `.env` and configure the following:

### Required Variables
- `SECRET_KEY` - Django secret key
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `AUTH0_DOMAIN` - Auth0 domain
- `AUTH0_CLIENT_ID` - Auth0 client ID
- `AUTH0_CLIENT_SECRET` - Auth0 client secret
- `AUTH0_API_AUDIENCE` - Auth0 API audience
- `AUTH0_CALLBACK_URL` - Auth0 callback URL
- `AUTH0_LOGOUT_URL` - Auth0 logout URL
- `STRIPE_PUBLISHABLE_KEY` - Stripe publishable key
- `STRIPE_SECRET_KEY` - Stripe secret key
- `STRIPE_WEBHOOK_SECRET` - Stripe webhook secret
- `STRIPE_CONNECT_CLIENT_ID` - Stripe Connect client ID
- `AGORA_APP_ID` - Agora app ID
- `AGORA_APP_CERTIFICATE` - Agora app certificate

### Optional Variables
- `USE_S3` - Enable S3 storage (True/False)
- `AWS_ACCESS_KEY_ID` - AWS access key
- `AWS_SECRET_ACCESS_KEY` - AWS secret key
- `AWS_STORAGE_BUCKET_NAME` - S3 bucket name
- `AWS_S3_ENDPOINT_URL` - S3 endpoint URL
- `SENTRY_DSN` - Sentry error tracking DSN

## Platform-Specific Instructions

### Netlify Deployment

1. **Install Netlify CLI**
   ```bash
   npm install -g netlify-cli
   ```

2. **Build and Deploy**
   ```bash
   netlify deploy --prod
   ```

3. **Configure Functions**
   - Create `netlify/functions` directory
   - Netlify will handle Django through serverless functions

4. **Environment Variables**
   - Set in Netlify dashboard under Site settings > Environment variables

### Vercel Deployment

1. **Install Vercel CLI**
   ```bash
   npm install -g vercel
   ```

2. **Deploy**
   ```bash
   vercel --prod
   ```

3. **Configuration**
   - `vercel.json` handles routing and build settings
   - Environment variables set in Vercel dashboard

### Heroku Deployment

1. **Install Heroku CLI**
   ```bash
   npm install -g heroku
   ```

2. **Create App**
   ```bash
   heroku create your-app-name
   ```

3. **Add Addons**
   ```bash
   heroku addons:create heroku-postgresql:hobby-dev
   heroku addons:create heroku-redis:hobby-dev
   ```

4. **Set Environment Variables**
   ```bash
   heroku config:set DJANGO_SETTINGS_MODULE=soulseer.settings.production
   heroku config:set SECRET_KEY=$(python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')
   ```

5. **Deploy**
   ```bash
   git push heroku main
   heroku run python manage.py migrate
   heroku run python manage.py collectstatic --noinput
   heroku run python manage.py createsuperuser
   ```

### Render Deployment

1. **Create Render Account**
   - Sign up at [render.com](https://render.com)

2. **Connect Repository**
   - Connect your Git repository

3. **Configure Services**
   - Use `render.yaml` for automatic service configuration
   - Web service for Django app
   - Worker service for Celery
   - PostgreSQL database
   - Redis instance

4. **Deploy**
   - Push to trigger automatic deployment

## Post-Deployment Setup

1. **Run Migrations**
   ```bash
   python manage.py migrate
   ```

2. **Create Superuser**
   ```bash
   python manage.py createsuperuser
   ```

3. **Collect Static Files**
   ```bash
   python manage.py collectstatic --noinput
   ```

4. **Test Authentication**
   - Visit `/admin` to access Django admin
   - Test Auth0 login flow

5. **Configure Stripe Webhooks**
   - Set webhook endpoint in Stripe dashboard
   - Use `/api/stripe/webhook/` (create this endpoint)

6. **Test Real-time Features**
   - Verify Agora integration
   - Test session creation and management

## Monitoring and Maintenance

### Logs
- **Heroku**: `heroku logs --tail`
- **Render**: Available in Render dashboard
- **Vercel**: Available in Vercel dashboard
- **Netlify**: Available in Netlify dashboard

### Database Backups
- **Heroku**: Automatic with PostgreSQL addon
- **Render**: Configure in database settings
- **Self-hosted**: Set up automated backups

### Performance Monitoring
- Configure Sentry for error tracking
- Monitor Redis performance
- Track Stripe webhook processing

## Troubleshooting

### Common Issues

1. **Static Files Not Loading**
   - Ensure `collectstatic` was run
   - Check static file serving configuration

2. **Database Connection Errors**
   - Verify `DATABASE_URL` is correct
   - Check database is running and accessible

3. **Auth0 Callback Issues**
   - Verify callback URL matches Auth0 configuration
   - Check environment variables are set correctly

4. **Celery Worker Issues**
   - Ensure Redis is accessible
   - Check worker logs for errors

5. **Stripe Webhook Failures**
   - Verify webhook URL is accessible
   - Check webhook secret matches

### Debug Mode

Enable debug mode temporarily:
```python
DEBUG = True
```

Remember to disable in production!

## Security Considerations

1. **Environment Variables**
   - Never commit `.env` file
   - Use strong, unique secrets
   - Rotate keys regularly

2. **Database Security**
   - Use SSL connections
   - Limit database access
   - Regular backups

3. **API Security**
   - Enable CORS properly
   - Validate all inputs
   - Rate limiting

4. **File Uploads**
   - Validate file types
   - Size limits
   - Virus scanning

## Scaling

### Horizontal Scaling
- Add more web dynos/workers
- Load balancer configuration
- Database read replicas

### Vertical Scaling
- Increase dyno/worker size
- Database tier upgrades
- Memory optimization

### Caching
- Redis for session storage
- Database query caching
- CDN for static assets
