#!/bin/bash

# Budget Automation System Deployment Script
# For Hetzner server deployment as specified in proposal

echo "🚀 Budget Automation System Deployment"
echo "======================================="

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

# Check if running as root (needed for some operations)
if [[ $EUID -eq 0 ]]; then
   print_warning "Running as root. This is acceptable for initial setup but consider using a dedicated user for production."
fi

# Step 1: System update and basic tools
print_step "1. Updating system and installing basic tools..."
apt-get update -y
apt-get upgrade -y
apt-get install -y curl wget git htop nano vim unzip

# Step 2: Install Docker and Docker Compose
print_step "2. Installing Docker and Docker Compose..."

# Install Docker
if ! command -v docker &> /dev/null; then
    print_status "Installing Docker..."
    curl -fsSL https://get.docker.com -o get-docker.sh
    sh get-docker.sh
    usermod -aG docker $USER
    rm get-docker.sh
else
    print_status "Docker already installed"
fi

# Install Docker Compose
if ! command -v docker-compose &> /dev/null; then
    print_status "Installing Docker Compose..."
    curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    chmod +x /usr/local/bin/docker-compose
else
    print_status "Docker Compose already installed"
fi

# Step 3: Create application directory structure
print_step "3. Creating application directory..."
APP_DIR="/opt/budget-automation"
mkdir -p $APP_DIR
cd $APP_DIR

# Create necessary directories
mkdir -p uploads processed logs ssl

# Set proper permissions
chmod 755 uploads processed logs
chmod 700 ssl

# Step 4: Setup firewall (UFW)
print_step "4. Configuring firewall..."
if command -v ufw &> /dev/null; then
    ufw --force enable
    ufw allow ssh
    ufw allow 80/tcp
    ufw allow 443/tcp
    ufw allow 8000/tcp
    print_status "Firewall configured"
else
    print_warning "UFW not available, please configure firewall manually"
fi

# Step 5: Environment configuration
print_step "5. Setting up environment configuration..."

if [ ! -f ".env" ]; then
    print_status "Creating .env file from template..."
    cat > .env << EOL
# Budget Automation System Configuration
DEBUG=false
LOG_LEVEL=INFO
LOG_FILE=logs/budget_system.log

# Database
DATABASE_URL=sqlite:///./budget_system.db

# Email Configuration - CONFIGURE THESE
EMAIL_HOST=imap.gmail.com
EMAIL_PORT=993
EMAIL_USERNAME=
EMAIL_PASSWORD=
EMAIL_USE_TLS=true

# SMTP Configuration - CONFIGURE THESE
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=

# Cost Rules (USD) - CLIENT TO PROVIDE ACTUAL VALUES
ALUMINUM_COST_PER_M2=50.0
GLASS_COST_PER_M2=30.0
HARDWARE_BASE_COST=400.0
LABOR_COST_MULTIPLIER=1.2

# File Processing
UPLOAD_DIR=./uploads
PROCESSED_DIR=./processed

EOL

    print_warning "Please edit .env file with your actual email credentials and cost rules!"
    print_warning "Email configuration is required for the system to work."
else
    print_status ".env file already exists"
fi

# Step 6: Install system service (systemd)
print_step "6. Creating systemd service..."

cat > /etc/systemd/system/budget-automation.service << EOL
[Unit]
Description=Budget Automation System
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=$APP_DIR
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
EOL

# Enable service
systemctl daemon-reload
systemctl enable budget-automation.service

print_status "Systemd service created and enabled"

# Step 7: Setup log rotation
print_step "7. Setting up log rotation..."

cat > /etc/logrotate.d/budget-automation << EOL
$APP_DIR/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    copytruncate
}
EOL

print_status "Log rotation configured"

# Step 8: Setup backup script (optional)
print_step "8. Creating backup script..."

cat > $APP_DIR/backup.sh << 'EOL'
#!/bin/bash

# Budget system backup script
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/opt/backups/budget-automation"
APP_DIR="/opt/budget-automation"

mkdir -p $BACKUP_DIR

# Backup database
cp $APP_DIR/budget_system.db $BACKUP_DIR/budget_system_$DATE.db

# Backup processed files (last 30 days)
find $APP_DIR/processed -name "*.pdf" -mtime -30 | tar -czf $BACKUP_DIR/processed_files_$DATE.tar.gz -T -

# Backup configuration
cp $APP_DIR/.env $BACKUP_DIR/config_$DATE.env

# Clean old backups (keep 7 days)
find $BACKUP_DIR -name "*.db" -mtime +7 -delete
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete
find $BACKUP_DIR -name "*.env" -mtime +7 -delete

echo "Backup completed: $DATE"
EOL

chmod +x $APP_DIR/backup.sh

# Add to crontab for daily backups
(crontab -l 2>/dev/null; echo "0 2 * * * $APP_DIR/backup.sh") | crontab -

print_status "Backup script created and scheduled"

# Step 9: Create monitoring script
print_step "9. Setting up monitoring..."

cat > $APP_DIR/monitor.sh << 'EOL'
#!/bin/bash

# Simple monitoring script for Budget Automation System
LOG_FILE="/opt/budget-automation/logs/monitor.log"
APP_URL="http://localhost:8000/health"

# Check if application is responding
if curl -f -s $APP_URL > /dev/null; then
    echo "$(date): Budget system is healthy" >> $LOG_FILE
else
    echo "$(date): Budget system is DOWN - attempting restart" >> $LOG_FILE
    systemctl restart budget-automation.service
    
    # Wait and check again
    sleep 30
    if curl -f -s $APP_URL > /dev/null; then
        echo "$(date): Budget system restarted successfully" >> $LOG_FILE
    else
        echo "$(date): Budget system restart FAILED - manual intervention required" >> $LOG_FILE
    fi
fi
EOL

chmod +x $APP_DIR/monitor.sh

# Add to crontab for monitoring every 5 minutes
(crontab -l 2>/dev/null; echo "*/5 * * * * $APP_DIR/monitor.sh") | crontab -

print_status "Monitoring script created and scheduled"

# Step 10: Final instructions
print_step "10. Deployment Summary"

echo ""
echo "🎉 Budget Automation System deployment completed!"
echo ""
echo "📝 Next Steps:"
echo "   1. Edit $APP_DIR/.env with your email credentials"
echo "   2. Review and adjust cost rules in .env file"
echo "   3. Start the system: systemctl start budget-automation"
echo "   4. Check status: systemctl status budget-automation"
echo "   5. View logs: journalctl -u budget-automation -f"
echo ""
echo "🌐 Access Points:"
echo "   📊 Web Interface: http://$(curl -s ifconfig.me):8000"
echo "   📚 API Documentation: http://$(curl -s ifconfig.me):8000/docs"
echo "   ❤️  Health Check: http://$(curl -s ifconfig.me):8000/health"
echo ""
echo "📁 Important Directories:"
echo "   🏠 Application: $APP_DIR"
echo "   📤 Uploads: $APP_DIR/uploads"
echo "   📋 Processed: $APP_DIR/processed"
echo "   📜 Logs: $APP_DIR/logs"
echo ""
echo "🔧 Management Commands:"
echo "   systemctl start budget-automation    # Start system"
echo "   systemctl stop budget-automation     # Stop system"
echo "   systemctl restart budget-automation  # Restart system"
echo "   systemctl status budget-automation   # Check status"
echo "   docker-compose logs -f              # View application logs"
echo ""
echo "💾 Estimated monthly cost on Hetzner: ~$7-15 USD"
echo "   (depends on server size - CPX11 should be sufficient)"
echo ""

# Save deployment info
cat > $APP_DIR/deployment_info.txt << EOL
Budget Automation System Deployment
===================================
Deployment Date: $(date)
Server IP: $(curl -s ifconfig.me)
Application Directory: $APP_DIR
Version: 1.0.0

Access URLs:
- Web Interface: http://$(curl -s ifconfig.me):8000
- API Docs: http://$(curl -s ifconfig.me):8000/docs
- Health Check: http://$(curl -s ifconfig.me):8000/health

Configuration:
- Email processing: Check .env file for credentials
- Cost rules: Configured in .env file
- Backup: Daily at 2 AM
- Monitoring: Every 5 minutes

System Services:
- Main application: budget-automation.service
- Logs: journalctl -u budget-automation
- Configuration: $APP_DIR/.env

EOL

print_status "Deployment information saved to: $APP_DIR/deployment_info.txt"

echo ""
echo "⚠️  IMPORTANT CONFIGURATION REQUIRED:"
echo "   Edit $APP_DIR/.env and configure:"
echo "   - EMAIL_USERNAME and EMAIL_PASSWORD"
echo "   - SMTP_USERNAME and SMTP_PASSWORD" 
echo "   - Cost calculation rules (client-specific)"
echo ""
echo "Then start the system with: systemctl start budget-automation"

exit 0