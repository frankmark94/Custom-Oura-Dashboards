# Quick Start - Get Running in 2 Minutes

## Prerequisites

You only need **Docker Desktop** installed. That's it!

- [Download Docker Desktop](https://www.docker.com/products/docker-desktop/)

## Step 1: Start Everything

Open your terminal and run:

```bash
cd AuraDash
./scripts/quickstart.sh
```

That's it! The script will:
1. ✅ Check if Docker is running
2. ✅ Create your `.env` file
3. ✅ Start all services (database, Grafana)
4. ✅ Generate 30 days of sample health data
5. ✅ Show you where to go

## Step 2: Open Grafana

After the script finishes, open your browser:

**URL:** http://localhost:3000

**Login:**
- Username: `admin`
- Password: `admin`

You'll be prompted to change the password on first login.

## Step 3: Explore Your Data

You'll see:
- Sleep data (duration, quality, stages)
- Readiness scores (recovery, HRV, resting HR)
- Activity data (steps, calories, training load)

## That's It!

You now have a working Oura dashboard with 30 days of realistic sample data.

---

## What If I Have a Real Oura Ring?

If you have an Oura Ring and want to use real data:

1. Get your token from: https://cloud.ouraring.com/personal-access-tokens

2. Edit `.env` file:
   ```bash
   nano .env
   # Change: OURA_TOKEN=your_real_token_here
   ```

3. Restart services:
   ```bash
   cd docker-compose
   make restart
   ```

Real data will start flowing within an hour!

---

## Common Commands

From the `docker-compose/` directory:

```bash
make up          # Start services
make down        # Stop services
make logs        # View logs
make db-query    # Check data in database
make sample-data # Generate more sample data
```

---

## Need Help?

**Services not starting?**
- Make sure Docker Desktop is running
- Check: `docker ps`

**No data showing?**
- Run: `cd docker-compose && make db-query`
- Should show recent readiness scores

**Want to reset everything?**
```bash
cd docker-compose
make down-volumes  # WARNING: Deletes all data!
make up
make sample-data
```

---

## Next Steps

- **Customize dashboards**: Click "Dashboards" in Grafana
- **Add more data**: `make sample-data DAYS=90 PROFILE=athlete`
- **Learn more**: See [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md)
- **Deploy to cloud**: See [README.md](README.md#cloud-deployment)
