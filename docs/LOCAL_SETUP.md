# Local Development Setup Guide

This guide will help you set up the Oura Dashboard locally using Docker Compose.

## Prerequisites

- Docker Desktop (with Docker Compose)
- Oura Ring with cloud account *(optional - see Sample Data below)*
- Personal Access Token from [Oura Cloud](https://cloud.ouraring.com/personal-access-tokens) *(optional - see Sample Data below)*

## Testing Without an Oura Token

**Don't have an Oura Ring yet?** No problem! You can test the entire dashboard with realistic sample data.

### Generate Sample Data

We provide a Python script that creates realistic Oura Ring data for testing:

```bash
# Install psycopg if not already installed
pip install 'psycopg[binary]'

# Generate 30 days of sample data
python scripts/generate-sample-data.py --days 30

# Or try different profiles and durations
python scripts/generate-sample-data.py --days 90 --profile athlete
python scripts/generate-sample-data.py --days 60 --profile recovering
```

**Available Profiles:**
- `athlete` - High activity, good sleep, low resting heart rate
- `average` - Moderate activity and metrics (default)
- `recovering` - Lower activity, variable sleep, higher resting heart rate

**Sample Data Features:**
- ✅ Realistic sleep patterns (6-9 hours, varying efficiency)
- ✅ Natural readiness variations (50-100 scores)
- ✅ Activity data with weekend patterns
- ✅ Gradual trends (improvement/decline over time)
- ✅ Correlation between metrics (e.g., poor sleep → low readiness)

**Advanced Usage:**

```bash
# Generate specific date range
python scripts/generate-sample-data.py \
  --start-date 2024-01-01 \
  --days 90 \
  --profile athlete

# See what will be generated without inserting
python scripts/generate-sample-data.py --days 30 --dry-run

# Generate flat data without trends
python scripts/generate-sample-data.py --days 30 --no-trends

# Custom database connection
python scripts/generate-sample-data.py \
  --days 30 \
  --db-host localhost \
  --db-port 5432 \
  --db-name oura
```

**When to Use Sample Data:**
- 🧪 Testing the dashboard before buying Oura Ring
- 📊 Learning to create custom Grafana dashboards
- 🎓 Understanding the data schema and queries
- 🚀 Demos and presentations
- 🔧 Development and testing new features

## Quick Start (5 minutes)

### 1. Clone and Configure

```bash
git clone <repository-url>
cd AuraDash
cp .env.example .env
```

### 2. Add Your Oura Token (or use sample data)

**Option A: Use your real Oura token**

Edit `.env` and set your Oura Personal Access Token:

```bash
vim .env
# Set: OURA_TOKEN=your_actual_token_here
```

**Option B: Use sample data for testing**

```bash
# Leave OURA_TOKEN empty in .env
# You'll generate sample data after starting services (step 5)
```

### 3. Start Services

```bash
cd docker-compose
make up
```

Or using Docker Compose directly:

```bash
docker compose up -d
```

### 4. Access Grafana

Open http://localhost:3000 in your browser.

**Default credentials:**
- Username: `admin`
- Password: `admin` (you'll be prompted to change this on first login)

### 5. Add Data

**If using real Oura token:**

```bash
# View collector logs
make logs-collector

# Check database for data (wait a few minutes)
make db-query
```

Data should appear within a few minutes.

**If using sample data:**

```bash
# Quick method using Makefile (recommended)
make sample-data

# Or with custom settings
make sample-data DAYS=60 PROFILE=athlete

# Or run the script directly
cd ..  # Back to project root
pip install 'psycopg[binary]'
python scripts/generate-sample-data.py --days 30 --profile average

# Check the data was inserted
cd docker-compose
make db-query
```

You should immediately see sample data in the database!

## Services Overview

The local stack includes:

| Service | Port | Description |
|---------|------|-------------|
| Grafana | 3000 | Dashboard UI |
| TimescaleDB | 5432 | PostgreSQL database |
| Collector | - | Data ingestion service (background) |
| Nginx | 80 | Reverse proxy (optional) |

## Available Commands

All commands use the Makefile in `docker-compose/`:

### Service Management

```bash
make up                 # Start all services
make down               # Stop all services
make restart            # Restart all services
make ps                 # Show service status
make healthcheck        # Check service health
```

### Logs

```bash
make logs               # Show all logs
make logs-collector     # Collector logs only
make logs-grafana       # Grafana logs only
make logs-db            # Database logs only
```

### Data Management

```bash
make sample-data                # Generate sample data (default: 30 days, average profile)
make sample-data DAYS=60        # Generate 60 days of sample data
make sample-data PROFILE=athlete  # Generate with athlete profile
make db-query                   # Quick query to check data
make db-shell                   # Open PostgreSQL shell
make collector-run              # Manually trigger data collection
make backup-db                  # Create database backup
make restore-db BACKUP_FILE=path/to/backup.sql.gz  # Restore from backup
```

### Development

```bash
make rebuild            # Rebuild collector after code changes
make clean              # Remove stopped containers
make down-volumes       # Stop and delete all data (WARNING!)
```

## Configuration

### Environment Variables

Key variables in `.env`:

```bash
# Required
OURA_TOKEN=your_token_here
BACKFILL_DAYS=35                    # Days to backfill on first run

# Database
POSTGRES_USER=grafana
POSTGRES_PASSWORD=change_me
POSTGRES_DB=oura
POSTGRES_PORT=5432

# Grafana
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=change_me

# Collector
SCHEDULE_INTERVAL=3600              # Seconds between runs (3600 = 1 hour)
RUN_MODE=schedule                   # 'once' or 'schedule'
```

### Collector Modes

**Schedule Mode (default)**:
```bash
RUN_MODE=schedule
SCHEDULE_INTERVAL=3600  # Run every hour
```

**One-time Mode**:
```bash
RUN_MODE=once  # Run once and exit
```

## Accessing the Database

### Using the Shell

```bash
make db-shell
```

Or directly:

```bash
docker compose exec timescaledb psql -U grafana -d oura
```

### Sample Queries

```sql
-- Check recent readiness scores
SELECT day, score, rhr, hrv_avg
FROM oura_readiness
ORDER BY day DESC
LIMIT 7;

-- Check sleep data
SELECT day, total_sleep_minutes, efficiency, score
FROM oura_sleep
ORDER BY day DESC
LIMIT 7;

-- Check activity
SELECT day, steps, calories_total, score
FROM oura_activity
ORDER BY day DESC
LIMIT 7;

-- Data freshness check
SELECT * FROM get_data_freshness();

-- Combined snapshot
SELECT * FROM oura_daily_snapshot
ORDER BY day DESC
LIMIT 14;
```

## Customizing Grafana

### Accessing Grafana Configuration

Grafana configuration is mounted from `grafana/provisioning/`:

```
grafana/
├── provisioning/
│   ├── datasources/
│   │   └── datasource.yml      # Database connection
│   └── dashboards/
│       └── dashboard.yml        # Dashboard auto-loading
└── dashboards/
    ├── overview.json            # Overview dashboard
    ├── sleep.json               # Sleep analysis
    └── activity.json            # Activity tracking
```

### Creating Custom Dashboards

1. Create your dashboard in Grafana UI
2. Export as JSON: Settings → JSON Model
3. Save to `grafana/dashboards/your-dashboard.json`
4. Restart Grafana: `make restart-grafana`

### Example SQL Queries for Panels

**Readiness Score Trend**:
```sql
SELECT
  day as time,
  score
FROM oura_readiness
WHERE $__timeFilter(day)
ORDER BY day
```

**Sleep Duration (Hours)**:
```sql
SELECT
  day as time,
  total_sleep_minutes / 60.0 as hours
FROM oura_sleep
WHERE $__timeFilter(day)
ORDER BY day
```

**Steps Bar Chart**:
```sql
SELECT
  day as time,
  steps
FROM oura_activity
WHERE $__timeFilter(day)
ORDER BY day
```

## Troubleshooting

### Services Won't Start

```bash
# Check Docker is running
docker info

# Check ports are not in use
lsof -i :3000  # Grafana
lsof -i :5432  # PostgreSQL

# View logs for errors
make logs
```

### No Data Appearing

1. **Check Oura token**:
   ```bash
   # Token should be set in .env
   grep OURA_TOKEN .env
   ```

2. **Check collector logs**:
   ```bash
   make logs-collector
   ```

3. **Manually trigger collection**:
   ```bash
   make collector-run
   ```

4. **Verify database connection**:
   ```bash
   make db-query
   ```

### Grafana Can't Connect to Database

1. **Check database is running**:
   ```bash
   make ps
   # timescaledb should show "Up (healthy)"
   ```

2. **Check database logs**:
   ```bash
   make logs-db
   ```

3. **Verify datasource configuration**:
   - Open Grafana → Configuration → Data Sources
   - Click "OuraDB"
   - Click "Test & Save"

### Reset Everything

If you need to start fresh:

```bash
# WARNING: This deletes all data!
make down-volumes
make up
```

## Performance Tips

### Reduce Resource Usage

Edit `docker-compose.yml` to limit resources:

```yaml
services:
  grafana:
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 512M
```

### Optimize Database

```sql
-- Connect to database
make db-shell

-- Vacuum and analyze
VACUUM ANALYZE oura_sleep;
VACUUM ANALYZE oura_readiness;
VACUUM ANALYZE oura_activity;

-- Refresh materialized views
SELECT refresh_oura_views();
```

## Development Workflow

### Making Code Changes

1. **Modify Lambda code**: Edit files in `lambda/oura-ingest/app/`

2. **Rebuild collector**:
   ```bash
   make rebuild
   ```

3. **Test changes**:
   ```bash
   make logs-collector
   make collector-run
   ```

### Adding New Metrics

1. **Update schema**: `lambda/oura-ingest/sql/schema.sql`
2. **Update handler**: `lambda/oura-ingest/app/handler.py`
3. **Rebuild and restart**:
   ```bash
   make down
   make up
   ```

### Testing SQL Queries

```bash
# Open psql shell
make db-shell

# Run queries interactively
SELECT * FROM oura_readiness LIMIT 5;
```

## Backup and Restore

### Create Backup

```bash
make backup-db
# Creates: backups/oura_backup_YYYYMMDD_HHMMSS.sql.gz
```

### Restore from Backup

```bash
make restore-db BACKUP_FILE=backups/oura_backup_20250101_120000.sql.gz
```

### Automated Backups

Add to crontab for daily backups:

```bash
0 2 * * * cd /path/to/AuraDash/docker-compose && make backup-db
```

## Using Nginx (Optional)

To test IP filtering locally:

```bash
# Start with nginx profile
docker compose --profile with-nginx up -d

# Access via nginx on port 80
open http://localhost
```

## Next Steps

- [Dashboard Customization Guide](DASHBOARDS.md)
- [SQL Query Examples](SQL_EXAMPLES.md)
- [Deploying to AWS](AWS_DEPLOYMENT.md)

## Support

If you encounter issues:

1. Check logs: `make logs`
2. Verify configuration: `cat .env`
3. Check service health: `make healthcheck`
4. Review [Troubleshooting Guide](TROUBLESHOOTING.md)
