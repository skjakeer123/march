# Deployment Fix Commands for Your Server

## Step 1: Resolve Git Divergent Branches

Run these commands on your Google Cloud VM:

```bash
cd /home/gandhivijayg54/insurance-app

# Check what branch you're currently on
git branch

# Stash any local changes (if you have uncommitted work)
git stash

# Force pull the latest code (this will overwrite local changes)
git fetch origin ui-modernization-with-libraries
git reset --hard origin/ui-modernization-with-libraries

# OR if you want to keep local changes, merge them
# git pull origin ui-modernization-with-libraries --no-rebase
```

## Step 2: Rebuild and Deploy Frontend

```bash
cd /home/gandhivijayg54/insurance-app/ui

# Install dependencies
npm install

# Build the production bundle
npm run build

# Copy to web server directory
sudo cp -r build/* /var/www/polysee/

# Verify files were copied
ls -la /var/www/polysee/
```

## Step 3: Restart Backend and Nginx

```bash
# Restart the backend service
sudo systemctl restart insurance-backend

# Check backend status
sudo systemctl status insurance-backend

# Reload Nginx
sudo systemctl reload nginx

# Check Nginx status
sudo systemctl status nginx
```

## Step 4: Verify Deployment

```bash
# Check if the new files are being served
curl -I https://polysee.in

# Check the sitemap is accessible
curl https://polysee.in/sitemap.xml

# Check robots.txt
curl https://polysee.in/robots.txt
```

## Step 5: Clear Browser Cache

After deployment, clear your browser cache or open in incognito mode to see the changes:
- Press `Ctrl+Shift+R` (Windows/Linux) or `Cmd+Shift+R` (Mac) to hard refresh

---

## If You Still See the Old Cloud Run URL in Browser Console:

The issue is likely a cached environment variable. Check and remove it:

```bash
# Check for .env file in ui directory
cat /home/gandhivijayg54/insurance-app/ui/.env

# If it exists and has REACT_APP_API_URL, remove or comment it out
nano /home/gandhivijayg54/insurance-app/ui/.env

# Then rebuild
cd /home/gandhivijayg54/insurance-app/ui
npm run build
sudo cp -r build/* /var/www/polysee/
```

---

## Troubleshooting

### If backend isn't starting:
```bash
sudo journalctl -u insurance-backend -f
```

### If Nginx has issues:
```bash
sudo nginx -t
sudo tail -f /var/log/nginx/polysee.error.log
```

### Check what's actually in the build:
```bash
grep -r "insurance-backend-649910619056" /var/www/polysee/static/js/
```

If this shows the old URL, it means the build still has the environment variable baked in.




