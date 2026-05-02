# Google Cloud VM Deployment Guide

This guide provides step-by-step instructions for deploying the Insurance Application to a Google Cloud Virtual Machine.

## 🚀 Prerequisites

1.  **Google Cloud Platform (GCP) Account**: Ensure you have a GCP account with billing enabled.
2.  **`gcloud` CLI**: Install and authenticate the [Google Cloud CLI](https://cloud.google.com/sdk/docs/install) on your local machine. If you don't have it installed, run the following command in your terminal, then follow the on-screen instructions:
    
    ```bash
    curl https://sdk.cloud.google.com | bash
    exec -l $SHELL
    gcloud init
    ```
3.  **Git Repository**: Your project code should be available in a Git repository (e.g., GitHub, GitLab, Google Cloud Source Repositories).

---

## 1. Create and Configure the VM Instance

### a. Create the VM

1.  Open the Google Cloud Console and navigate to **Compute Engine > VM instances**.
2.  Click **Create Instance**.
3.  Configure the instance with the following settings:
    *   **Name**: `insurance-app-vm`
    *   **Region**: Choose a region close to you (e.g., `us-central1`)
    *   **Machine type**: `e2-medium` (2 vCPUs, 4 GB memory) is a good starting point.
    *   **Boot disk**: Select **Ubuntu 22.04 LTS**.
    *   **Firewall**: Check both **Allow HTTP traffic** and **Allow HTTPS traffic**.
4.  Click **Create**.

### b. Reserve a Static IP Address (gcloud CLI)

Instead of using the Cloud Console, you can perform this step with the `gcloud` CLI.

1.  **First, find the ephemeral IP address currently assigned to your VM.**

    Replace `<your-vm-zone>` with the zone of your VM (e.g., `us-central1-c`).

    ```bash
    gcloud compute instances describe insurance-app-vm \
        --zone <your-vm-zone> \
        --format='get(networkInterfaces[0].accessConfigs[0].natIP)'
    ```
    This command will print the IP address. **Copy this IP address** for the next step.

2.  **Now, promote that ephemeral IP to a static IP address.**

    Replace `<PASTE_THE_IP_ADDRESS_HERE>` with the IP you just copied, and `<your-vm-region>` with the region of your VM (e.g., `us-central1`).

    ```bash
    gcloud compute addresses create insurance-app-ip \
        --addresses <PASTE_THE_IP_ADDRESS_HERE> \
        --region <your-vm-region>
    ```

After running this command, the IP address will be reserved for your project and will not change when the VM is stopped or restarted.

### c. Add Firewall Rules for Development Ports

1.  Navigate to **VPC network > Firewall**.
2.  Click **Create Firewall Rule**.
3.  Create a rule for the backend API:
    *   **Name**: `allow-backend-api`
    *   **Targets**: `All instances in the network` (or specify a target tag)
    *   **Source IP ranges**: `0.0.0.0/0`
    *   **Protocols and ports**: Select **TCP** and enter `8000`.
4.  Create another rule for the frontend development server:
    *   **Name**: `allow-frontend-dev`
    *   **Targets**: `All instances in the network`
    *   **Source IP ranges**: `0.0.0.0/0`
    *   **Protocols and ports**: Select **TCP** and enter `3000`.

---

## 2. Configure the Server Environment

### a. SSH into the VM

Connect to your VM using the `gcloud` CLI:

```bash
gcloud compute ssh insurance-app-vm --zone <your-vm-zone>
```

### b. Install Dependencies

Update your package list and install essential software:

```bash
# Update package list
sudo apt update && sudo apt upgrade -y

# Install Git, Python, Nginx, Supervisor, and Node.js
sudo apt install -y git python3-venv nginx supervisor

# Install Node.js (v18.x is recommended for React)
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs
```

### c. Clone Your Project

Clone your application's repository into the VM:

```bash
# Replace with your repository URL
git clone https://github.com/your-username/insurance-application.git
cd insurance-application
```

---

## 3. Deploy the Backend

### a. Set up Virtual Environment

Create and activate a Python virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

### b. Install Python Dependencies

Install the required packages from `requirements.txt`:

```bash
pip install -r requirements.txt
```

### c. Set Environment Variables

You need to set the `GOOGLE_API_KEY`. It's best to set this for the user environment so it persists.

```bash
echo 'export GOOGLE_API_KEY="your-gemini-api-key-here"' >> ~/.profile
source ~/.profile
```

**Important**: Log out and log back into your SSH session for this change to take full effect.

### d. Configure Supervisor to Manage the Backend

Supervisor will ensure your backend service runs continuously and restarts if it fails.

1.  Create a new Supervisor configuration file:

    ```bash
    sudo nano /etc/supervisor/conf.d/insurance-backend.conf
    ```

2.  Add the following configuration. **Replace `<your-username>` with your actual username on the VM**.

    ```ini
    [program:insurance-backend]
    command=/home/<your-username>/insurance-application/venv/bin/uvicorn backend.api:app --host 0.0.0.0 --port 8000
    directory=/home/<your-username>/insurance-application
    user=<your-username>
    autostart=true
    autorestart=true
    stderr_logfile=/var/log/insurance-backend.err.log
    stdout_logfile=/var/log/insurance-backend.out.log
    environment=GOOGLE_API_KEY="your-gemini-api-key-here"
    ```

3.  Load the new configuration and start the service:

    ```bash
    sudo supervisorctl reread
    sudo supervisorctl update
    sudo supervisorctl start insurance-backend
    ```

4.  Verify the backend is running:

    ```bash
    sudo supervisorctl status
    # You should see: insurance-backend RUNNING ...

    # Check the logs for errors
    tail -f /var/log/insurance-backend.out.log
    ```

---

## 4. Deploy the Frontend

### a. Install Node.js Dependencies

Navigate to the `ui` directory and install the required packages:

```bash
cd ui
npm install
```

### b. Build the React App

Create a production-ready build of the frontend:

```bash
npm run build
```

The static files will be generated in the `ui/build` directory.

---

## 5. Configure Nginx as a Reverse Proxy

Nginx will serve your static frontend files and forward all API requests to the backend service.

1.  Create a new Nginx configuration file:

    ```bash
    sudo nano /etc/nginx/sites-available/insurance-app
    ```

2.  Add the following configuration. **Replace `<your-vm-external-ip>` with your VM's static IP address**.

    ```nginx
    server {
        listen 80;
        server_name <your-vm-external-ip>;

        root /home/<your-username>/insurance-application/ui/build;
        index index.html index.htm;

        location / {
            try_files $uri /index.html;
        }

        location /api {
            proxy_pass http://127.0.0.1:8000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }
    }
    ```

3.  Enable the new site by creating a symbolic link:

    ```bash
    sudo ln -s /etc/nginx/sites-available/insurance-app /etc/nginx/sites-enabled/
    ```

4.  Remove the default Nginx configuration:

    ```bash
    sudo rm /etc/nginx/sites-enabled/default
    ```

5.  Test your Nginx configuration and restart the service:

    ```bash
    sudo nginx -t
    # Should report: syntax is ok, test is successful

    sudo systemctl restart nginx
    ```

---

## ✅ You're Live!

Your application is now deployed and accessible at your VM's external IP address.

**URL**: `http://<your-vm-external-ip>`

-   The frontend should load correctly.
-   All API requests will be proxied to the backend.

### Troubleshooting

-   **502 Bad Gateway**: Check the Supervisor logs (`/var/log/insurance-backend.err.log`) to see if the backend service is running correctly.
-   **404 Not Found**: Ensure the Nginx `root` path is correct and the frontend build files exist.
-   **Connection Refused**: Verify the firewall rules are correctly configured for ports 80 and 8000.

---

## 🔒 Securing Your Application (Optional but Recommended)

To enable HTTPS, you can use Let's Encrypt to get a free SSL certificate.

1.  **Point a Domain Name**: Point a domain or subdomain to your VM's static IP address.
2.  **Install Certbot**:
    ```bash
    sudo apt install certbot python3-certbot-nginx
    ```
3.  **Obtain and Install SSL Certificate**:
    ```bash
    sudo certbot --nginx -d your-domain.com
    ```
    Certbot will automatically update your Nginx configuration to use HTTPS.
