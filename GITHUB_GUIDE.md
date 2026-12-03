# GitHub Guide – LANWatch

## Step 1 – Initialize local repository

```bash
cd LANWatch

# Initialize git
git init

# Verify .gitignore is protecting secrets and DB
cat .gitignore
# Confirm you see: .env, instance/, *.db, venv/, logs/
```

## Step 2 – Check for secrets before first commit

**NEVER commit:**
- `.env` (contains your SECRET_KEY)
- `instance/` (contains the SQLite database)
- `venv/` or `env/`

```bash
# Check what will be committed
git status

# If .env shows as untracked (good – it won't be staged)
# If .env shows as modified in a previous commit – remove it:
git rm --cached .env
```

## Step 3 – Initial commit

```bash
git add .
git commit -m "feat: initial LANWatch implementation

- Flask app with 7 blueprints (auth, scanner, devices, dashboard, alerts, scans, reports)
- ARP scan with Scapy + ping/arp fallback
- Demo mode for cloud environments
- SQLite + SQLAlchemy models
- Bootstrap 5 dashboard with Chart.js and vis-network topology
- CSV and PDF report generation
- pytest test suite (subnet validation, vendor lookup, auth, trust, diff, CSV, demo)
- Dockerfile for IBM Cloud Code Engine deployment"
```

## Step 4 – Create a PUBLIC repository on GitHub

1. Go to https://github.com/new
2. Repository name: `LANWatch`
3. Description: `Local Network Device Discovery System – Flask + Scapy + Bootstrap 5`
4. Set to **Public** ✅
5. Do NOT initialize with README (you already have one)
6. Click **Create repository**

## Step 5 – Push to GitHub

```bash
# Add remote origin (replace with your GitHub username)
git remote add origin https://github.com/<YOUR_USERNAME>/LANWatch.git

# Push
git branch -M main
git push -u origin main
```

## Step 6 – Verify on GitHub

Open `https://github.com/<YOUR_USERNAME>/LANWatch` and confirm:

- [ ] All source files are visible
- [ ] README.md renders correctly with the Mermaid diagram
- [ ] `.env` is **NOT** in the repository
- [ ] `instance/` is **NOT** in the repository
- [ ] `venv/` is **NOT** in the repository
- [ ] `Dockerfile` is present
- [ ] `requirements.txt` is present
- [ ] `tests/` folder is present

## Step 7 – Add a release tag (optional but recommended)

```bash
git tag -a v1.0.0 -m "LANWatch v1.0.0 – initial submission"
git push origin v1.0.0
```

## Final Checklist

- [ ] Repository is **PUBLIC**
- [ ] No secrets committed (no .env, no hardcoded SECRET_KEY)
- [ ] README.md is complete and accurate
- [ ] Dockerfile is present and working
- [ ] All pytest tests pass locally
- [ ] IBM Cloud URL is noted and working
- [ ] Repository URL added to presentation final slide
