# 👋 START HERE

## Complete Beginner? Follow These Steps:

### ✅ Step 1: Install Docker Desktop

**Download and install Docker Desktop:**
- **Mac**: https://docs.docker.com/desktop/install/mac-install/
- **Windows**: https://docs.docker.com/desktop/install/windows-install/
- **Linux**: https://docs.docker.com/desktop/install/linux-install/

Make sure Docker Desktop is **running** (you'll see a whale icon in your menu bar/system tray).

---

### ✅ Step 2: Download This Project

**Option A: Using Git** (recommended)
```bash
git clone <your-repo-url>
cd AuraDash
```

**Option B: Download ZIP**
1. Click the green "Code" button on GitHub
2. Click "Download ZIP"
3. Extract the ZIP file
4. Open Terminal/Command Prompt
5. Navigate to the extracted folder: `cd path/to/AuraDash`

---

### ✅ Step 3: Run the Setup Script

From your terminal/command prompt, in the AuraDash directory:

**Mac/Linux:**
```bash
./scripts/quickstart.sh
```

**Windows (Git Bash or WSL):**
```bash
bash scripts/quickstart.sh
```

**Windows (PowerShell):**
```powershell
# Coming soon - for now use Git Bash or WSL
```

The script will:
- Check that Docker is running
- Start the database and Grafana
- Create 30 days of sample health data
- Show you where to go next

**This takes about 2-3 minutes.**

---

### ✅ Step 4: Open Grafana

When the script finishes, open your web browser and go to:

**http://localhost:3000**

Login with:
- **Username**: `admin`
- **Password**: `admin`

You'll be asked to change the password on first login (choose any password you like).

---

### ✅ Step 5: Explore Your Dashboard

You'll see:
- **Sleep data**: Duration, quality, sleep stages
- **Readiness scores**: Recovery metrics, HRV, resting heart rate
- **Activity data**: Steps, calories, activity levels

All with 30 days of realistic sample data already loaded!

---

## What Next?

### 🎨 Create Your Own Dashboards
1. Click "Dashboards" → "New" → "New Dashboard"
2. Add panels with SQL queries
3. Save and customize

### 📊 Generate More Sample Data
```bash
cd docker-compose
make sample-data DAYS=90 PROFILE=athlete
```

### 🔗 Connect Your Real Oura Ring
1. Get your Personal Access Token: https://cloud.ouraring.com/personal-access-tokens
2. Edit the `.env` file in the project root
3. Change `OURA_TOKEN=` to your actual token
4. Restart: `cd docker-compose && make restart`

Your real data will start appearing within an hour!

---

## Common Issues

### "Docker is not running"
- Open Docker Desktop application
- Wait for it to fully start (whale icon appears)
- Try the quickstart script again

### "Permission denied"
**Mac/Linux:**
```bash
chmod +x scripts/quickstart.sh
./scripts/quickstart.sh
```

### "Port already in use"
Another application is using port 3000 or 5432. Either:
1. Stop that application, or
2. Edit `docker-compose/docker-compose.yml` to use different ports

### No data showing in Grafana
```bash
cd docker-compose
make db-query
```
This shows if data is in the database. If empty, run `make sample-data` again.

---

## File Structure Quick Reference

```
AuraDash/
├── scripts/quickstart.sh      ← Run this first!
├── docker-compose/             ← Services configuration
│   └── Makefile                ← Helpful commands (make up, make down, etc.)
├── .env.example                ← Configuration template
├── QUICKSTART.md               ← Quick reference guide
├── README.md                   ← Full documentation
└── docs/                       ← Detailed guides
```

---

## Useful Commands

All commands run from the `docker-compose/` directory:

```bash
cd docker-compose

make up              # Start all services
make down            # Stop all services
make logs            # View logs
make db-query        # Check database
make sample-data     # Generate sample data
make healthcheck     # Verify services are healthy
```

---

## Need More Help?

- **Quick Guide**: [QUICKSTART.md](QUICKSTART.md)
- **Full Setup Guide**: [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md)
- **Sample Data Guide**: [docs/SAMPLE_DATA.md](docs/SAMPLE_DATA.md)
- **Complete README**: [README.md](README.md)

---

## Ready to Deploy to the Cloud?

Once you're comfortable with the local setup, you can deploy to AWS:
- See [README.md - Cloud Deployment](README.md#cloud-deployment)
- Run `./scripts/deploy.sh` for automated deployment
- Costs ~$73/month on AWS

---

**You're all set! Enjoy exploring your health data! 🎉**
