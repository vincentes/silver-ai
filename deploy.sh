#!/bin/bash
# Deployment script for Hetzner Cloud Server

echo "=== BUDGET AUTOMATION SYSTEM DEPLOYMENT ==="
echo "Deploying to Hetzner Cloud Server..."

# Set deployment variables
SERVER_IP=${1:-"your-server-ip"}
SERVER_USER=${2:-"root"}
APP_DIR="/opt/budget-automation"

echo "Server: $SERVER_USER@$SERVER_IP"
echo "App Directory: $APP_DIR"

# Create deployment package
echo "📦 Creating deployment package..."
tar -czf budget-automation.tar.gz \
    app/ \
    requirements.txt \
    Dockerfile \
    docker-compose.yml \
    .env.example \
    README.md

# Upload to server
echo "📤 Uploading to server..."
scp budget-automation.tar.gz $SERVER_USER@$SERVER_IP:/tmp/

# Deploy on server
echo "🚀 Deploying on server..."
ssh $SERVER_USER@$SERVER_IP << 'EOF'
# Update system
apt update
apt install -y docker.io docker-compose python3 python3-pip nginx

# Create app directory
mkdir -p /opt/budget-automation
cd /opt/budget-automation

# Extract application
tar -xzf /tmp/budget-automation.tar.gz
rm /tmp/budget-automation.tar.gz

# Copy environment file
cp .env.example .env
echo "⚠️  IMPORTANT: Edit /opt/budget-automation/.env with your API credentials"

# Build and start containers
docker-compose build
docker-compose up -d

# Setup nginx reverse proxy
cat > /etc/nginx/sites-available/budget-automation << 'NGINX_EOF'
server {
    listen 80;
    server_name your-domain.com;  # Configure your domain
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
NGINX_EOF

# Enable site
ln -sf /etc/nginx/sites-available/budget-automation /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx

# Setup SSL with Let's Encrypt (optional)
echo "📋 To setup SSL:"
echo "  apt install certbot python3-certbot-nginx"
echo "  certbot --nginx -d your-domain.com"

echo "✅ Deployment complete!"
echo "🌐 Service accessible at: http://$HOSTNAME"
echo "📊 Health check: curl http://localhost:8000/"
echo "📝 Logs: docker-compose logs -f"
EOF

echo ""
echo "=== DEPLOYMENT COMPLETE ==="
echo ""
echo "📋 NEXT STEPS:"
echo "1. Configure .env file with API credentials on server"
echo "2. Update domain name in nginx configuration"
echo "3. Setup SSL certificate with Let's Encrypt"
echo "4. Configure Zapier webhooks to point to your server"
echo "5. Test with sample emails"
echo ""
echo "📊 MONITORING:"
echo "- Health check: https://your-domain.com/"
echo "- API docs: https://your-domain.com/docs"
echo "- Logs: ssh $SERVER_USER@$SERVER_IP 'cd $APP_DIR && docker-compose logs -f'"
echo ""
echo "🔧 MAINTENANCE:"
echo "- Update cost rules: POST /update-cost-rules"
echo "- View current rules: GET /cost-rules"
echo "- Process manual email: POST /process-email"

# Clean up local deployment package
rm -f budget-automation.tar.gz

echo "🎉 Ready for production!"