# Soulseer on Fly.io - Complete Deployment Guide

## 🚀 Quick Start

### Prerequisites
- [Fly.io Account](https://fly.io)
- [Fly CLI](https://fly.io/docs/hello-world/install-flyctl/)
- [Docker](https://www.docker.com/)
- [Git](https://git-scm.com/)

### One-Click Deployment

**Linux/macOS:**
```bash
chmod +x scripts/fly-deploy.sh
./scripts/fly-deploy.sh
```

**Windows:**
```cmd
scripts\fly-deploy.bat
```

## 📋 Deployment Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Fly.io Global Network                │
├─────────────────────────────────────────────────────────────┤
│  soulseer.fly.dev (Web App)                        │
│  ├── Django Application (Gunicorn)                    │
│  ├── Static Files (Whitenoise)                      │
│  └── Health Checks                                   │
├─────────────────────────────────────────────────────────────┤
│  soulseer-worker.fly.dev (Celery Worker)             │
│  ├── Background Tasks                                 │
│  ├── Session Billing                                  │
│  └── Email Notifications                             │
├─────────────────────────────────────────────────────────────┤
│  soulseer-beat.fly.dev (Celery Beat)               │
│  ├── Scheduled Tasks                                  │
│  ├── Database Cleanup                                 │
│  └── Payout Processing                              │
├─────────────────────────────────────────────────────────────┤
│  soulseer-db (PostgreSQL)                           │
│  ├── User Data                                       │
│  ├── Sessions                                        │
│  ├── Wallet Transactions                              │
│  └── Message History                                 │
├─────────────────────────────────────────────────────────────┤
│  soulseer-redis (Redis)                             │
│  ├── Session Cache                                    │
│  ├── Celery Queue                                    │
│  └── Real-time Data                                 │
└─────────────────────────────────────────────────────────────┘
```

## 🔧 Configuration Files

### Core Files
- `fly.toml` - Main Fly.io configuration
- `fly.dockerfile` - Web application container
- `fly.worker.dockerfile` - Celery worker container
- `fly.beat.dockerfile` - Celery beat container
- `soulseer/settings/fly.py` - Fly.io specific settings

### Environment Variables
```bash
# Database
DATABASE_URL=postgresql://user:pass@host:5432/db

# Cache/Queue
REDIS_URL=redis://host:6379/0

# Django
DJANGO_SETTINGS_MODULE=soulseer.settings.fly
DJANGO_SECRET_KEY=your-secret-key

# Authentication
AUTH0_DOMAIN=your-domain.auth0.com
AUTH0_CLIENT_ID=your-client-id
AUTH0_CLIENT_SECRET=your-client-secret

# Payments
STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...

# Real-time Media
AGORA_APP_ID=your-agora-app-id
AGORA_APP_CERTIFICATE=your-agora-cert

# Storage
AWS_ACCESS_KEY_ID=your-aws-key
AWS_SECRET_ACCESS_KEY=your-aws-secret
AWS_STORAGE_BUCKET_NAME=soulseer-media

# Monitoring
SENTRY_DSN=your-sentry-dsn
```

## 🚀 Deployment Commands

### Initial Setup
```bash
# Login to Fly.io
fly auth login

# Create app
fly launch --name soulseer --region ord

# Set up database
fly postgres create --name soulseer-db --region ord

# Set up Redis
fly redis create --name soulseer-redis --region ord

# Set secrets
fly secrets set -a soulseer DATABASE_URL="your-db-url"
fly secrets set -a soulseer REDIS_URL="your-redis-url"
fly secrets set -a soulseer DJANGO_SECRET_KEY="your-secret"
```

### Deploy Services
```bash
# Deploy web app
fly deploy --config fly.toml --dockerfile fly.dockerfile

# Deploy worker
fly deploy --config fly.toml --dockerfile fly.worker.dockerfile --app soulseer-worker

# Deploy beat
fly deploy --config fly.toml --dockerfile fly.beat.dockerfile --app soulseer-beat
```

### Database Operations
```bash
# Run migrations
fly ssh console -a soulseer -c "python manage.py migrate"

# Create superuser
fly ssh console -a soulseer -c "python manage.py createsuperuser"

# Database shell
fly ssh console -a soulseer -c "python manage.py dbshell"
```

## 📊 Monitoring & Management

### Health Checks
```bash
# Check app status
fly status -a soulseer

# Check machines
fly machines list -a soulseer

# View logs
fly logs -a soulseer

# Monitor resources
fly usage --app soulseer
```

### Scaling
```bash
# Scale web instances
fly scale count web=2 --app soulseer

# Scale memory
fly scale memory 512 --app soulseer

# Scale CPU
fly scale vm shared-cpu-2x --app soulseer
```

### Backups
```bash
# Create backup
./scripts/fly-backup.sh

# Manual database backup
fly postgres backups create --app soulseer-db

# List backups
fly postgres backups list --app soulseer-db
```

## 🏠 Local Development

### Setup Local Environment
```bash
# Linux/macOS
./scripts/fly-local.sh

# Windows
scripts\fly-local.bat
```

### Local Services
- Web App: http://localhost:8000
- PostgreSQL: localhost:5432
- Redis: localhost:6379

### Local Commands
```bash
# View logs
docker-compose -f docker-compose.local.yml logs -f

# Stop services
docker-compose -f docker-compose.local.yml down

# Run migrations
docker-compose -f docker-compose.local.yml exec web python manage.py migrate
```

## 🔒 Security

### SSL/TLS
- Automatic SSL certificates from Fly.io
- HTTPS enforcement
- HSTS headers

### Secrets Management
```bash
# Set secrets
fly secrets set -a soulseer SECRET_NAME="secret_value"

# List secrets
fly secrets list -a soulseer

# Remove secrets
fly secrets remove -a soulseer SECRET_NAME
```

### Network Security
- Private network between services
- Firewall rules
- DDoS protection

## 💰 Cost Management

### Pricing Tiers
- **Shared CPU-1x**: Free tier (up to limits)
- **Shared CPU-2x**: ~$10/month
- **Dedicated CPU**: ~$30-100/month

### Cost Optimization
```bash
# Monitor usage
fly usage --app soulseer

# Scale down during off-hours
fly scale count web=1 --app soulseer

# Use shared CPUs for non-critical services
fly scale vm shared-cpu-1x --app soulseer-worker
```

## 🔄 CI/CD Integration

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

### Automated Deployment
```bash
# Deploy on merge
git push origin main

# Deploy specific branch
git push origin develop
```

## 🌐 Custom Domain

### Domain Setup
```bash
# Add domain
fly domains add soulseer.com -a soulseer

# Configure DNS
# CNAME: soulseer.com → soulseer.fly.dev
# A: www.soulseer.com → soulseer.fly.dev
```

### SSL Certificate
```bash
# Add SSL certificate
fly certs add soulseer.com -a soulseer

# Verify certificate
fly certs list -a soulseer
```

## 🐛 Troubleshooting

### Common Issues

1. **Database Connection Failed**
   ```bash
   # Check database status
   fly postgres status --app soulseer-db
   
   # Check connection string
   fly postgres connection-string --app soulseer-db
   ```

2. **Static Files Not Loading**
   ```bash
   # Recollect static files
   fly ssh console -a soulseer -c "python manage.py collectstatic --noinput"
   
   # Check static file serving
   curl -I https://soulseer.fly.dev/static/css/style.css
   ```

3. **Worker Not Processing Tasks**
   ```bash
   # Check worker logs
   fly logs -a soulseer-worker
   
   # Check Redis connection
   fly redis connect --app soulseer-redis
   ```

4. **Memory Issues**
   ```bash
   # Scale up memory
   fly scale memory 1024 --app soulseer
   
   # Monitor memory usage
   fly machines list -a soulseer
   ```

### Debug Commands
```bash
# SSH into app
fly ssh console -a soulseer

# Check environment
fly ssh console -a soulseer -c "env"

# Check processes
fly ssh console -a soulseer -c "ps aux"

# Test database
fly ssh console -a soulseer -c "python manage.py dbshell"
```

## 📈 Performance Optimization

### Database Optimization
- Connection pooling
- Query optimization
- Indexing strategy

### Application Optimization
- Caching strategy
- Static file optimization
- CDN integration

### Fly.io Optimization
- Multi-region deployment
- Auto-scaling
- Load balancing

## 📞 Support Resources

### Documentation
- [Fly.io Docs](https://fly.io/docs/)
- [Django Docs](https://docs.djangoproject.com/)
- [Soulseer Wiki](https://github.com/your-repo/soulseer/wiki)

### Community
- [Fly.io Community](https://community.fly.io/)
- [Django Community](https://www.djangoproject.com/community/)
- [Stack Overflow](https://stackoverflow.com/questions/tagged/django+fly.io)

### Monitoring
- [Fly.io Metrics](https://fly.io/docs/reference/metrics/)
- [Sentry Error Tracking](https://sentry.io/)
- [Custom Dashboards](https://grafana.com/)

## 🎯 Production Checklist

### Pre-Deployment
- [ ] All secrets configured
- [ ] Database migrations tested
- [ ] Static files optimized
- [ ] Environment variables set
- [ ] SSL certificates ready
- [ ] Monitoring configured
- [ ] Backup strategy planned

### Post-Deployment
- [ ] Health checks passing
- [ ] Database connected
- [ ] Redis connected
- [ ] Static files serving
- [ ] SSL certificates valid
- [ ] Monitoring active
- [ ] Logs collecting
- [ ] Performance metrics available

### Ongoing Maintenance
- [ ] Regular backups
- [ ] Security updates
- [ ] Performance monitoring
- [ ] Cost optimization
- [ ] Log analysis
- [ ] Error tracking

---

## 🚀 Ready for Production!

Your Soulseer platform is now fully configured for Fly.io deployment with:

✅ **Complete Infrastructure Setup**
✅ **Automated Deployment Scripts**
✅ **Monitoring & Backup Solutions**
✅ **Security Best Practices**
✅ **Performance Optimization**
✅ **Cost Management Tools**

Deploy to production and start your spiritual guidance platform! 🎉
