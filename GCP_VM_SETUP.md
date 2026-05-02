# Google Cloud VM Setup Guide - Insurance Policy Advisor

Deploy the Insurance Policy Advisor application to your Google Cloud VM at **34.134.74.217**

## 📋 Quick Setup (5 minutes)

### 1️⃣ Connect to Your VM

```bash
ssh username@34.134.74.217
```

### 2️⃣ Run Auto-Setup Script

```bash
# Clone repository
git clone -b feat/intent-based-chat https://github.com/velagvk/insurance_updated_chatbot.git
cd insurance_updated_chatbot

# Make setup script executable and run
chmod +x deploy/setup_vm.sh
./deploy/setup_vm.sh
```

### 3️⃣ Configure API Key

```bash
nano .env
```

Add your Google API Key:
```
GOOGLE_API_KEY=your_actual_google_api_key_here
DATABASE_PATH=./policies.db
```

### 4️⃣ Upload Database (from local machine)

```bash
scp policies.db username@34.134.74.217:~/insurance-app/
```

### 5️⃣ Restart Backend

```bash
sudo systemctl restart insurance-backend
```

### 6️⃣ Open Firewall Port

In Google Cloud Console:
- Go to **VPC Network** → **Firewall**
- Create rule: Name=`allow-http`, Targets=All, Source=`0.0.0.0/0`, Ports=`tcp:80`

Or using gcloud CLI:
```bash
gcloud compute firewall-rules create allow-http --allow tcp:80 --source-ranges 0.0.0.0/0
```

### 7️⃣ Access Application

Open: **http://34.134.74.217**

---

## 🏗️ Manual Setup (if auto-setup fails)

### Prerequisites Installation

```bash
# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install Node.js 18+
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs

# Install other dependencies
sudo apt-get install -y python3 python3-venv python3-pip nginx git build-essential
```

### Backend Setup

```bash
# Clone and setup
cd ~
git clone -b feat/intent-based-chat https://github.com/velagvk/insurance_updated_chatbot.git insurance-app
cd insurance-app

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Create .env file
cat > .env << 'EOF'
GOOGLE_API_KEY=your_api_key_here
DATABASE_PATH=./policies.db
EOF
```

### Frontend Build

```bash
cd ~/insurance-app/ui
npm install
npm run build
```

### Systemd Service

Create `/etc/systemd/system/insurance-backend.service`:

```ini
[Unit]
Description=Insurance Policy Advisor Backend
After=network.target

[Service]
Type=simple
User=YOUR_USERNAME
WorkingDirectory=/home/YOUR_USERNAME/insurance-app
Environment="PATH=/home/YOUR_USERNAME/insurance-app/venv/bin"
ExecStart=/home/YOUR_USERNAME/insurance-app/venv/bin/python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000 --workers 2
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Replace `YOUR_USERNAME` with your actual username.

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable insurance-backend
sudo systemctl start insurance-backend
```

### Nginx Configuration

Create `/etc/nginx/sites-available/insurance-app`:

```nginx
server {
    listen 80;
    server_name _;
    client_max_body_size 50M;

    # Frontend
    location / {
        root /home/YOUR_USERNAME/insurance-app/ui/build;
        try_files $uri $uri/ /index.html;

        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
    }

    # Backend API
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        proxy_connect_timeout 600;
        proxy_send_timeout 600;
        proxy_read_timeout 600;
    }

    location /health {
        proxy_pass http://127.0.0.1:8000/health;
        access_log off;
    }
}
```

Enable the site:
```bash
sudo ln -s /etc/nginx/sites-available/insurance-app /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl restart nginx
```

---

##  Common Commands

### View Logs
```bash
# Backend logs
sudo journalctl -u insurance-backend -f

# Nginx error logs
sudo tail -f /var/log/nginx/error.log

# Nginx access logs
sudo tail -f /var/log/nginx/access.log
```

### Restart Services
```bash
# Restart backend
sudo systemctl restart insurance-backend

# Reload nginx (without dropping connections)
sudo systemctl reload nginx

# Restart nginx
sudo systemctl restart nginx
```

### Check Status
```bash
# Backend status
sudo systemctl status insurance-backend

# Nginx status
sudo systemctl status nginx

# Test health endpoint
curl http://localhost/health
```

### Update Application
```bash
cd ~/insurance-app
git pull origin feat/intent-based-chat
source venv/bin/activate
pip install -r requirements.txt
cd ui && npm install && npm run build && cd ..
sudo systemctl restart insurance-backend
sudo systemctl reload nginx
```

---

## 🔧 Troubleshooting

### Backend won't start

```bash
# Check logs for errors
sudo journalctl -u insurance-backend -n 50

# Test manually
cd ~/insurance-app
source venv/bin/activate
python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000

# Check if port 8000 is already in use
sudo lsof -i :8000
```

### Frontend shows blank page

```bash
# Rebuild frontend
cd ~/insurance-app/ui
npm run build

# Check nginx configuration
sudo nginx -t

# Verify build files exist
ls -la ~/insurance-app/ui/build/
```

### API returns 502 Bad Gateway

```bash
# Check if backend is running
sudo systemctl status insurance-backend

# Test backend directly
curl http://127.0.0.1:8000/health

# Check nginx proxy settings
sudo nginx -t
```

### Database errors

```bash
# Verify database exists
ls -la ~/insurance-app/policies.db

# Check database permissions
chmod 644 ~/insurance-app/policies.db

# Verify .env configuration
cat ~/insurance-app/.env
```

---

## 🔐 Security (Recommended)

### Enable HTTPS with Let's Encrypt

```bash
sudo apt-get install certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com
```

### Enable UFW Firewall

```bash
sudo ufw allow 22/tcp   # SSH
sudo ufw allow 80/tcp   # HTTP
sudo ufw allow 443/tcp  # HTTPS (if using SSL)
sudo ufw enable
```

### Secure Environment File

```bash
chmod 600 ~/insurance-app/.env
```

---

## 📊 Monitoring

### Check Application Health

```bash
curl http://34.134.74.217/health
```

### Monitor Resource Usage

```bash
# Install htop if not available
sudo apt-get install htop

# Monitor CPU/Memory
htop

# Check disk space
df -h

# Check backend process
ps aux | grep uvicorn
```

### Set Up Log Rotation

Create `/etc/logrotate.d/insurance-app`:

```
/home/YOUR_USERNAME/insurance-app/*.log {
    daily
    rotate 7
    compress
    delaycompress
    notifempty
    create 0640 YOUR_USERNAME YOUR_USERNAME
    sharedscripts
    postrotate
        systemctl reload insurance-backend
    endscript
}
```

---

## 🚀 Performance Tuning

### Increase Backend Workers

Edit `/etc/systemd/system/insurance-backend.service`:

```ini
ExecStart=/home/YOUR_USERNAME/insurance-app/venv/bin/python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000 --workers 4
```

Then:
```bash
sudo systemctl daemon-reload
sudo systemctl restart insurance-backend
```

### Enable Nginx Caching

Add to nginx config:

```nginx
proxy_cache_path /var/cache/nginx levels=1:2 keys_zone=api_cache:10m max_size=100m;

location /api/ {
    proxy_cache api_cache;
    proxy_cache_valid 200 5m;
    # ... rest of config
}
```

---

## 📦 Backup

### Automated Daily Backup

```bash
# Create backup script
cat > ~/backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR=~/backups
mkdir -p $BACKUP_DIR
cp ~/insurance-app/policies.db $BACKUP_DIR/policies-$(date +%Y%m%d).db
find $BACKUP_DIR -name "policies-*.db" -mtime +7 -delete
EOF

chmod +x ~/backup.sh

# Add to crontab (runs daily at 2 AM)
(crontab -l 2>/dev/null; echo "0 2 * * * ~/backup.sh") | crontab -
```

---

## 📱 Access URLs

- **Application**: http://34.134.74.217
- **Health Check**: http://34.134.74.217/health
- **API Endpoint**: http://34.134.74.217/api

---

## 📚 Additional Resources

- **Repository**: https://github.com/velagvk/insurance_updated_chatbot
- **Branch**: feat/intent-based-chat

For issues or questions, check the logs or create a GitHub issue.
