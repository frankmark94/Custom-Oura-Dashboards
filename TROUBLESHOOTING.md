# Troubleshooting Guide

## Database Won't Start

### Error: "container oura-timescaledb is unhealthy"

This is the most common issue. Here's how to fix it:

#### Solution 1: Check if PostgreSQL is already running on your system

```bash
# Check if port 5432 is in use
lsof -i :5432
# or on Windows:
netstat -ano | findstr :5432
```

If something is using port 5432:

**Option A: Stop the existing PostgreSQL**
```bash
# Mac (if installed via Homebrew)
brew services stop postgresql

# Linux
sudo systemctl stop postgresql

# Windows
# Stop PostgreSQL service in Services app
```

**Option B: Change the port in docker-compose.yml**
```yaml
# Edit docker-compose/docker-compose.yml
# Change line:
    ports:
      - "5433:5432"  # Use 5433 instead of 5432
```

Then update `.env`:
```bash
POSTGRES_PORT=5433
```

#### Solution 2: Check Docker resources

Docker might not have enough resources:

1. Open Docker Desktop
2. Go to Settings → Resources
3. Increase Memory to at least 4GB
4. Increase CPUs to at least 2
5. Click "Apply & Restart"

#### Solution 3: Clean start

```bash
cd docker-compose

# Stop everything
make down

# Remove volumes (WARNING: deletes all data!)
docker compose down -v

# Clean Docker cache
docker system prune -a

# Start fresh
make up
```

#### Solution 4: Check logs

```bash
# View database logs
docker logs oura-timescaledb

# Common issues:
# - "port is already allocated" → Port 5432 in use (see Solution 1)
# - "permission denied" → Docker doesn't have permissions (restart Docker)
# - "no space left" → Docker out of disk space (clean up: docker system prune)
```

---

## Grafana Won't Start

### Error: "Bad Gateway" or "Connection Refused"

```bash
# Check if Grafana is running
docker ps | grep grafana

# Check Grafana logs
docker logs oura-grafana

# Restart Grafana
cd docker-compose
docker compose restart grafana
```

---

## Sample Data Generation Fails

### Error: "ModuleNotFoundError: No module named 'psycopg'"

```bash
# Install the required package
pip3 install 'psycopg[binary]'

# Or use pip instead of pip3
pip install 'psycopg[binary]'
```

### Error: "connection refused" when generating sample data

Database isn't running:

```bash
cd docker-compose
make up
make healthcheck  # Wait until healthy
cd ..
python3 scripts/generate-sample-data.py --days 30
```

---

## Services Start But No Data

### Check if collector is running

```bash
cd docker-compose
make logs-collector
```

You should see logs about fetching data from Oura API.

### If using sample data:

```bash
# Verify data exists
make db-query

# If empty, generate again
make sample-data
```

### If using real Oura token:

```bash
# Check token is set
grep OURA_TOKEN ../.env

# Should show: OURA_TOKEN=your_actual_token

# If empty, edit .env and restart
vim ../.env  # Add your token
make restart
make logs-collector  # Check for errors
```

---

## Port Conflicts

### Port 3000 (Grafana)

```bash
# Find what's using port 3000
lsof -i :3000

# Option 1: Stop that service
# Option 2: Change Grafana port in docker-compose.yml
    ports:
      - "3001:3000"  # Use 3001 instead
```

### Port 5432 (PostgreSQL)

See "Database Won't Start" section above.

---

## Docker Issues

### "Docker daemon not running"

1. Open Docker Desktop
2. Wait for it to fully start (whale icon in menu bar/system tray)
3. Try again

### "Cannot connect to Docker daemon"

**Mac:**
```bash
# Restart Docker
killall Docker && open /Applications/Docker.app
```

**Linux:**
```bash
sudo systemctl restart docker
```

**Windows:**
Restart Docker Desktop from system tray

### Out of disk space

```bash
# Clean up Docker
docker system prune -a --volumes

# This removes:
# - All stopped containers
# - Unused networks
# - Dangling images
# - Build cache
```

---

## Grafana Issues

### Can't login

Default credentials:
- Username: `admin`
- Password: `admin`

If changed and forgotten:
```bash
# Reset Grafana
cd docker-compose
docker compose down
docker volume rm docker-compose_grafana_data
make up
```

### Dashboards not showing

```bash
# Check provisioning
docker exec oura-grafana ls /etc/grafana/provisioning/dashboards

# Should show: dashboard.yml

# Restart Grafana
docker compose restart grafana
```

### Data source connection error

```bash
# Test database connection
docker exec oura-grafana nc -zv timescaledb 5432

# Should show: Connection to timescaledb 5432 port [tcp/postgresql] succeeded!

# If not, check network:
docker network inspect docker-compose_oura-network
```

---

## Data Issues

### No recent data showing

```bash
# Check last data update
cd docker-compose
make db-shell

# In psql:
SELECT * FROM get_data_freshness();
\q
```

### Duplicate data

The ingestion uses `ON CONFLICT` so duplicates are automatically handled. If you see real duplicates:

```bash
# Check for actual duplicates
make db-shell

# In psql:
SELECT day, COUNT(*)
FROM oura_readiness
GROUP BY day
HAVING COUNT(*) > 1;
```

Should return no rows. If it does, report a bug!

---

## Performance Issues

### Slow queries

```bash
# Refresh materialized views
make db-shell

# In psql:
SELECT refresh_oura_views();
VACUUM ANALYZE;
\q
```

### High memory usage

```bash
# Check Docker resource usage
docker stats

# Limit container memory in docker-compose.yml
services:
  grafana:
    deploy:
      resources:
        limits:
          memory: 512M
```

---

## Reset Everything

If all else fails:

```bash
cd docker-compose

# Nuclear option: delete everything
make down
docker volume rm docker-compose_timescale_data docker-compose_grafana_data
docker system prune -a

# Start fresh
make up
make sample-data
```

---

## Still Having Issues?

1. **Check Docker Desktop is running and up-to-date**
2. **Check system requirements**:
   - Docker Desktop with 4GB+ RAM allocated
   - 2+ CPU cores allocated
   - 10GB+ free disk space

3. **Collect debug info**:
```bash
# System info
docker version
docker compose version
docker info

# Container status
cd docker-compose
docker compose ps
docker compose logs

# Save logs to file
docker compose logs > debug.log
```

4. **Common fixes that solve 90% of issues**:
   - Restart Docker Desktop
   - Increase Docker Desktop resources (Settings → Resources)
   - Run `docker system prune -a`
   - Check no other services using ports 3000 or 5432

---

## Platform-Specific Issues

### macOS

**M1/M2 Mac compatibility:**
All images support ARM64, should work fine.

**Permission issues:**
```bash
chmod +x scripts/quickstart.sh
```

### Windows

**WSL2 required:**
Docker Desktop on Windows requires WSL2. Enable it in Docker Desktop settings.

**Line ending issues:**
```bash
# Convert scripts to Unix format
dos2unix scripts/quickstart.sh
# or
sed -i 's/\r$//' scripts/quickstart.sh
```

**PowerShell execution:**
```powershell
# Run from Git Bash or WSL instead
# Or: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### Linux

**Permission denied (Docker):**
```bash
sudo usermod -aG docker $USER
newgrp docker
```

**Firewall blocking ports:**
```bash
sudo ufw allow 3000
sudo ufw allow 5432
```

---

## Getting Help

If you've tried everything above:

1. Check existing issues on GitHub
2. Create a new issue with:
   - Operating system and version
   - Docker version (`docker version`)
   - Full error message
   - Output of `docker compose logs`
   - Steps you've already tried

**Before posting, try:**
```bash
cd docker-compose
docker compose down -v
docker system prune -a
make up
make sample-data
```

This solves most issues!
