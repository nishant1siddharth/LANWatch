# Deploying LANWatch to IBM Cloud Code Engine

## Overview

| Environment | Mode | ARP Scanning |
|---|---|---|
| Local (admin/root) | Real mode | ✅ Full ARP discovery |
| IBM Cloud Code Engine | Demo mode | ❌ Synthetic devices only |

> **Important:** ARP scanning requires raw socket access, which is not available in containerized
> cloud environments. The IBM Cloud deployment always runs in `DEMO_MODE=true` to showcase all
> dashboard features without real network access.

---

## Prerequisites

```bash
# Install IBM Cloud CLI
curl -fsSL https://clis.cloud.ibm.com/install/linux | sh

# Install Code Engine plugin
ibmcloud plugin install code-engine

# Install container registry plugin  
ibmcloud plugin install container-registry

# Log in
ibmcloud login --sso
# (follow the browser prompts)
```

---

## Step 1 – Target resource group and region

```bash
# List available regions
ibmcloud regions

# Target a region (e.g., us-south)
ibmcloud target -r us-south

# List resource groups
ibmcloud resource groups

# Target your resource group
ibmcloud target -g Default
```

---

## Step 2 – Create a Code Engine project

```bash
ibmcloud ce project create --name lanwatch-project
ibmcloud ce project select --name lanwatch-project
```

---

## Step 3 – Build and push the Docker image

### Option A – Build from source (IBM Cloud Build)

```bash
# Create a build configuration pointing to your GitHub repo
ibmcloud ce build create \
  --name lanwatch-build \
  --source https://github.com/<YOUR_USERNAME>/LANWatch \
  --commit main \
  --strategy dockerfile \
  --size medium \
  --image us.icr.io/<YOUR_NAMESPACE>/lanwatch:latest

# Run the build
ibmcloud ce buildrun submit --build lanwatch-build --name lanwatch-build-run-1

# Check build status
ibmcloud ce buildrun get --name lanwatch-build-run-1
```

### Option B – Local Docker build + push to IBM Container Registry

```bash
# Log in to IBM Container Registry
ibmcloud cr login

# Create a namespace (once)
ibmcloud cr namespace-add <YOUR_NAMESPACE>

# Build and push
docker build -t us.icr.io/<YOUR_NAMESPACE>/lanwatch:latest .
docker push us.icr.io/<YOUR_NAMESPACE>/lanwatch:latest
```

---

## Step 4 – Deploy the application

```bash
ibmcloud ce application create \
  --name lanwatch \
  --image us.icr.io/<YOUR_NAMESPACE>/lanwatch:latest \
  --port 8080 \
  --min-scale 1 \
  --max-scale 2 \
  --cpu 0.25 \
  --memory 0.5G \
  --env LANWATCH_DEMO_MODE=true \
  --env FLASK_ENV=production \
  --env SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
```

---

## Step 5 – Get the public URL

```bash
ibmcloud ce application get --name lanwatch
```

Look for the **URL** field in the output. It will look like:
`https://lanwatch.<random>.us-south.codeengine.appdomain.cloud`

---

## Step 6 – Update environment variables (if needed)

```bash
ibmcloud ce application update \
  --name lanwatch \
  --env SECRET_KEY=<your-new-secret>
```

---

## Step 7 – View logs

```bash
ibmcloud ce application logs --name lanwatch --follow
```

---

## Teardown

```bash
ibmcloud ce application delete --name lanwatch
ibmcloud ce project delete --name lanwatch-project
```

---

## Notes for Students

- The cloud deployment runs in **DEMO MODE** only. The "DEMO MODE" banner in the sidebar
  indicates this. All features (alerts, topology, charts, PDF reports) work with synthetic data.
- For the **real ARP scanning** demo, run LANWatch locally on your authorized LAN as
  administrator/root with `LANWATCH_DEMO_MODE=false`.
- Keep your `SECRET_KEY` secret — never commit it to GitHub. Use IBM Code Engine env vars.
