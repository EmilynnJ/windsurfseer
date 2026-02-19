# Fly.io Deployment Guide for Soulseer Platform

This guide provides comprehensive instructions for deploying the Soulseer platform to Fly.io, a modern cloud platform for running applications globally close to users.

## 🚀 Quick Start

### Prerequisites

1. **Fly.io Account**: Sign up at [fly.io](https://fly.io)
2. **Fly CLI**: Install the Fly CLI
   ```bash
   curl -L https://fly.io/install.sh | sh
   ```
3. **Authentication**: Login to Fly.io
   ```bash
   fly auth login
   ```

### One-Click Deployment

Run the automated deployment script:

**Linux/macOS:**
```bash
chmod +x scripts/fly-deploy.sh
./scripts/fly-deploy.sh
```

**Windows:**
```cmd
scripts\fly-deploy.bat
```

## 📋 Manual Deployment Steps

### 1. Initialize Fly.io Application

```bash
# Create new Fly.io app
fly launch --name soulseer --region ord

# Or use existing app
fly apps create soulseer --region ord
```

### 2. Set Up Database

```bash
# Create PostgreSQL database
fly postgres create --name soulseer-db --region ord --vm-size shared-cpu-1x --volume-size 10

# Get connection string
fly postgres connection-string --app soulseer-db
```

### 3. Set Up Redis

```bash
# Create Redis instance
fly redis create --name soulseer-redis --region ord --vm-size shared-cpu-1x

# Get Redis URL
fly redis connect --app soulseer-redis --url
```

### 4. Configure Environment Secrets

```bash
# Database configuration
fly secrets set -a soulseer \
  DATABASE_URL="postgresql://user:pass@host:5432/dbname" \
  REDIS_URL="redis://host:6379/0"

# Django configuration
fly secrets set -a soulseer \
  DJANGO_SECRET_KEY="your-secret-key-here" \
  DJANGO_SETTINGS_MODULE="soulseer.settings.production"

# Auth0 configuration
fly secrets set -a soulseer \
  AUTH0_DOMAIN="your-domain.auth0.com" \
  AUTH0_CLIENT_ID="your-client-id" \
  AUTH0_CLIENT_SECRET="your-client-secret"

# Stripe configuration
fly secrets set -a soulseer \
  STRIPE_PUBLISHABLE_KEY="pk_live_your-key" \
  STRIPE_SECRET_KEY="sk_live_your-key" \
  STRIPE_WEBHOOK_SECRET="whsec_your-secret"

# Agora configuration
fly secrets set -a soulseer \
  AGORA_APP_ID="your-agora-app-id" \
  AGORA_APP_CERTIFICATE="your-agora-cert"

# AWS S3 configuration
fly secrets set -a soulseer \
  AWS_ACCESS_KEY_ID="your-access-key" \
  AWS_SECRET_ACCESS_KEY="your-secret-key" \
  AWS_STORAGE_BUCKET_NAME="soulseer-media"

# Sentry configuration
fly secrets set -a soulseer \
  SENTRY_DSN="your-sentry-dsn"
```

### 5. Deploy Web Application

```bash
# Deploy main web app
fly deploy --config fly.toml --dockerfile fly.dockerfile

# Deploy Celery worker
fly deploy --config fly.toml --dockerfile fly.worker.dockerfile --app soulseer-worker

# Deploy Celery beat scheduler
fly deploy --config fly.toml --dockerfile fly.beat.dockerfile --app soulseer-beat
```

### 6. Run Database Migrations

```bash
# SSH into the app and run migrations
fly ssh console -a soulseer -c "python manage.py migrate"

# Create superuser (optional)
fly ssh console -a soulseer -c "python manage.py createsuperuser"
```

### 7. Scale Applications

```bash
# Scale web app
fly scale count web=2 --app soulseer

# Scale worker
fly scale count worker=1 --app soulseer-worker

# Scale beat scheduler
fly scale count beat=1 --app soulseer-beat
```

## 🔧 Configuration Files

### fly.toml
Main Fly.io configuration file defining:
- App name and region
- Build configuration
- Service definitions
- Health checks
- Static file serving
- Volume mounts

### Dockerfiles
- `fly.dockerfile`: Main web application with Gunicorn
- `fly.worker.dockerfile`: Celery worker for background tasks
- `fly.beat.dockerfile`: Celery beat scheduler for periodic tasks

## 📊 Monitoring and Management

### View Logs
```bash
# Web app logs
fly logs -a soulseer

# Worker logs
fly logs -a soulseer-worker

# Beat logs
fly logs -a soulseer-beat
```

### Check Status
```bash
# App status
fly status -a soulseer

# Machine status
fly machines list -a soulseer
```

### Scale Resources
```bash
# Scale up web instances
fly scale count web=3 --app soulseer

# Scale up memory
fly scale memory 512 --app soulseer

# Scale up CPU
fly scale vm shared-cpu-2x --app soulseer
```

## 🌐 Custom Domain

### Add Custom Domain
```bash
# Add domain
fly domains add yourdomain.com -a soulseer

# Add SSL certificate
fly certs add yourdomain.com -a soulseer
```

### Configure DNS
1. Go to your DNS provider
2. Add CNAME record: `yourdomain.com → your-app.fly.dev`
3. Add A record: `www.yourdomain.com → your-app.fly.dev`

## 🔒 Security Best Practices

### 1. Environment Variables
- Never commit secrets to git
- Use Fly secrets for all sensitive data
- Rotate keys regularly

### 2. Network Security
- Use HTTPS for all traffic
- Configure firewall rules if needed
- Enable security headers

### 3. Database Security
- Use strong database passwords
- Enable SSL connections
- Regular backups

## 💰 Cost Optimization

### Free Tier Usage
- Fly.io offers generous free tier
- Shared CPU-1x instances are free up to certain limits
- 3 shared-cpu-1x machines x 256MB RAM free

### Cost-Saving Tips
1. **Right-size instances**: Don't over-provision
2. **Use shared CPUs**: For non-critical workloads
3. **Monitor usage**: Track resource consumption
4. **Scale down**: During low traffic periods

### Estimated Monthly Costs
- **Web App**: $5-15/month (shared CPU)
- **Database**: $10-25/month (PostgreSQL)
- **Redis**: $5-10/month (Redis)
- **Worker**: $5-10/month (shared CPU)
- **Total**: ~$25-60/month for production setup

## 🔄 Continuous Deployment

### GitHub Actions
```yaml
name: Deploy to Fly.io
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: superfly/flyctl-actions/setup-flyctl@master
      - run: flyctl deploy --app soulseer
        env:
          FLY_API_TOKEN: ${{ secrets.FLY_API_TOKEN }}
```

### Manual Redeploy
```bash
# Redeploy with latest code
fly deploy --config fly.toml --dockerfile fly.dockerfile

# Redeploy specific service
fly deploy --config fly.toml --dockerfile fly.worker.dockerfile --app soulseer-worker
```

## 🐛 Troubleshooting

### Common Issues

1. **Database Connection Errors**
   - Check DATABASE_URL secret
   - Verify database is running
   - Check network connectivity

2. **Static Files Not Loading**
   - Run collectstatic command
   - Check volume mounts
   - Verify static file serving

3. **Worker Not Processing Tasks**
   - Check Redis connection
   - Verify Celery configuration
   - Check worker logs

4. **Memory Issues**
   - Scale up memory allocation
   - Optimize Django settings
   - Monitor memory usage

### Debug Commands
```bash
# SSH into app for debugging
fly ssh console -a soulseer

# Check environment variables
fly ssh console -a soulseer -c "env"

# Check running processes
fly ssh console -a soulseer -c "ps aux"

# Test database connection
fly ssh console -a soulseer -c "python manage.py dbshell"
```

## 📈 Performance Optimization

### Database Optimization
- Use connection pooling
- Optimize queries
- Add database indexes
- Enable query caching

### Application Optimization
- Enable Django caching
- Use CDN for static files
- Optimize image sizes
- Enable compression

### Fly.io Optimization
- Use multiple regions for global distribution
- Enable auto-scaling
- Use Fly.io's built-in CDN
- Optimize machine sizes

## 🔄 Backup and Recovery

### Database Backups
```bash
# Create backup
fly postgres backups create --app soulseer-db

# List backups
fly postgres backups list --app soulseer-db

# Restore backup
fly postgres backups restore --app soulseer-db backup_id
```

### Application Backups
- Regular code commits to git
- Backup media files to S3
- Document configuration changes

## 📞 Support

### Fly.io Support
- [Fly.io Docs](https://fly.io/docs/)
- [Fly.io Community](https://community.fly.io/)
- [Fly.io Status](https://status.fly.io/)

### Soulseer Support
- Check application logs
- Review configuration files
- Monitor resource usage
- Test all functionality

## 🎯 Production Checklist

Before going live with Soulseer on Fly.io:

- [ ] All environment secrets configured
- [ ] Database migrations completed
- [ ] Static files collected and serving
- [ ] SSL certificates configured
- [ ] Custom domain configured
- [ ] Monitoring and logging set up
- [ ] Backup strategy implemented
- [ ] Security measures in place
- [ ] Performance optimized
- [ ] Error handling tested
- [ ] Load testing completed
- [ ] Documentation updated

Once all items are checked, your Soulseer platform is ready for production on Fly.io! 🚀
