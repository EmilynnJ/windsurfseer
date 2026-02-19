#!/bin/bash

# Fly.io Monitoring Script for Soulseer Platform
# This script provides comprehensive monitoring and health checks

APP_NAME="soulseer"
WORKER_APP="${APP_NAME}-worker"
BEAT_APP="${APP_NAME}-beat"

echo "📊 Monitoring Soulseer on Fly.io..."

# Function to check app status
check_app_status() {
    local app_name=$1
    echo "🔍 Checking $app_name status..."
    
    # Get app status
    if fly status -a "$app_name" > /dev/null 2>&1; then
        echo "✅ $app_name is running"
        
        # Get machine details
        echo "📋 Machine details:"
        fly machines list -a "$app_name" --json | jq -r '.[] | "  \(.id): \(.state) - \(.region) - \(.image_ref)"'
        
        # Get recent logs
        echo "📝 Recent logs (last 10 lines):"
        fly logs -a "$app_name" --limit 10
        
    else
        echo "❌ $app_name is not running or doesn't exist"
    fi
    echo ""
}

# Function to check resource usage
check_resource_usage() {
    echo "💰 Resource Usage:"
    
    # Check current month's usage
    echo "📈 Current month usage:"
    fly usage --app "$APP_NAME" || echo "Usage data not available"
    echo ""
}

# Function to check database health
check_database_health() {
    echo "🗄️  Database Health Check:"
    
    DB_NAME="${APP_NAME}-db"
    
    # Check database status
    if fly postgres status --app "$DB_NAME" > /dev/null 2>&1; then
        echo "✅ Database is running"
        
        # Get database info
        echo "📋 Database info:"
        fly postgres info --app "$DB_NAME"
        
        # Check connection
        echo "🔗 Testing database connection..."
        DB_URL=$(fly postgres connection-string --app "$DB_NAME")
        if echo "$DB_URL" | psql "$DB_URL" -c "SELECT 1;" > /dev/null 2>&1; then
            echo "✅ Database connection successful"
        else
            echo "❌ Database connection failed"
        fi
    else
        echo "❌ Database is not running"
    fi
    echo ""
}

# Function to check Redis health
check_redis_health() {
    echo "🔴 Redis Health Check:"
    
    REDIS_NAME="${APP_NAME}-redis"
    
    # Check Redis status
    if fly redis status --app "$REDIS_NAME" > /dev/null 2>&1; then
        echo "✅ Redis is running"
        
        # Get Redis info
        echo "📋 Redis info:"
        fly redis info --app "$REDIS_NAME"
        
        # Test Redis connection
        echo "🔗 Testing Redis connection..."
        REDIS_URL=$(fly redis connect --app "$REDIS_NAME" --url)
        if redis-cli -u "$REDIS_URL" ping > /dev/null 2>&1; then
            echo "✅ Redis connection successful"
        else
            echo "❌ Redis connection failed"
        fi
    else
        echo "❌ Redis is not running"
    fi
    echo ""
}

# Function to check application health
check_app_health() {
    echo "🏥 Application Health Check:"
    
    # Check main app
    if curl -f -s "https://$APP_NAME.fly.dev/health/" > /dev/null; then
        echo "✅ Main app health check passed"
    else
        echo "❌ Main app health check failed"
    fi
    
    # Check worker app
    if curl -f -s "https://$WORKER_APP.fly.dev/health/" > /dev/null; then
        echo "✅ Worker app health check passed"
    else
        echo "❌ Worker app health check failed"
    fi
    
    # Check beat app
    if curl -f -s "https://$BEAT_APP.fly.dev/health/" > /dev/null; then
        echo "✅ Beat app health check passed"
    else
        echo "❌ Beat app health check failed"
    fi
    echo ""
}

# Function to check SSL certificates
check_ssl_certificates() {
    echo "🔒 SSL Certificate Check:"
    
    DOMAIN="$APP_NAME.fly.dev"
    
    if openssl s_client -connect "$DOMAIN:443" -servername "$DOMAIN" < /dev/null 2>/dev/null | grep -q "Verify return code: 0"; then
        echo "✅ SSL certificate is valid for $DOMAIN"
        
        # Get certificate details
        echo "📋 Certificate details:"
        echo | openssl s_client -connect "$DOMAIN:443" -servername "$DOMAIN" 2>/dev/null | openssl x509 -noout -dates
    else
        echo "❌ SSL certificate is invalid or expired for $DOMAIN"
    fi
    echo ""
}

# Function to check performance metrics
check_performance_metrics() {
    echo "📈 Performance Metrics:"
    
    # Get response times
    echo "⏱️  Response times:"
    
    for endpoint in "/" "/health/" "/api/auth/readers/"; do
        start_time=$(date +%s%N)
        if curl -f -s "https://$APP_NAME.fly.dev$endpoint" > /dev/null; then
            end_time=$(date +%s%N)
            response_time=$(( (end_time - start_time) / 1000000 ))
            echo "  $endpoint: ${response_time}ms"
        else
            echo "  $endpoint: Failed"
        fi
    done
    
    echo ""
}

# Function to check error rates
check_error_rates() {
    echo "🚨 Error Rate Analysis:"
    
    # Get recent logs and analyze errors
    echo "📝 Analyzing recent logs for errors..."
    
    # Get last 100 lines of logs
    error_count=$(fly logs -a "$APP_NAME" --limit 100 2>/dev/null | grep -i "error\|exception\|failed" | wc -l)
    total_lines=100
    
    if [ "$error_count" -gt 0 ]; then
        error_rate=$(( error_count * 100 / total_lines ))
        echo "📊 Error rate: ${error_rate}% ($error_count errors in last 100 log lines)"
        
        if [ "$error_rate" -gt 5 ]; then
            echo "⚠️  High error rate detected!"
        fi
    else
        echo "✅ No errors detected in recent logs"
    fi
    echo ""
}

# Function to generate monitoring report
generate_report() {
    echo "📊 Generating monitoring report..."
    
    REPORT_FILE="./monitoring_report_$(date +%Y%m%d_%H%M%S).txt"
    
    {
        echo "Soulseer Fly.io Monitoring Report"
        echo "Generated: $(date)"
        echo "================================"
        echo ""
        
        echo "Application Status:"
        fly status -a "$APP_NAME"
        echo ""
        
        echo "Resource Usage:"
        fly usage --app "$APP_NAME"
        echo ""
        
        echo "Recent Errors:"
        fly logs -a "$APP_NAME" --limit 20 | grep -i "error\|exception\|failed" || echo "No recent errors"
        
    } > "$REPORT_FILE"
    
    echo "📄 Report saved to: $REPORT_FILE"
}

# Main monitoring execution
echo "🚀 Starting comprehensive monitoring..."
echo ""

# Run all checks
check_app_status "$APP_NAME"
check_app_status "$WORKER_APP"
check_app_status "$BEAT_APP"

check_resource_usage
check_database_health
check_redis_health
check_app_health
check_ssl_certificates
check_performance_metrics
check_error_rates

generate_report

echo "✅ Monitoring complete!"
echo ""
echo "🔄 Continuous monitoring commands:"
echo "  Watch logs: fly logs -a $APP_NAME -f"
echo "  Watch worker logs: fly logs -a $WORKER_APP -f"
echo "  Real-time status: watch -n 30 'fly status -a $APP_NAME'"
echo ""
echo "📊 Advanced monitoring:"
echo "  Set up Grafana dashboards"
echo "  Configure Sentry alerts"
echo "  Use Fly.io metrics: fly metrics -a $APP_NAME"
