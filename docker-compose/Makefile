.PHONY: help up down logs ps restart clean healthcheck

help: ## Show this help message
	@echo 'Oura Dashboard - Local Development Commands'
	@echo ''
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

up: ## Start all services
	@echo "Starting Oura Dashboard services..."
	docker compose up -d
	@echo ""
	@echo "Services are starting. Access Grafana at: http://localhost:3000"
	@echo "Default credentials: admin / admin (change on first login)"
	@echo ""
	@echo "Run 'make logs' to see service logs"
	@echo "Run 'make healthcheck' to verify all services are healthy"

up-with-nginx: ## Start all services including nginx
	@echo "Starting Oura Dashboard services with nginx..."
	docker compose --profile with-nginx up -d
	@echo ""
	@echo "Services are starting. Access Grafana via nginx at: http://localhost"
	@echo "Direct Grafana access: http://localhost:3000"

down: ## Stop all services
	@echo "Stopping Oura Dashboard services..."
	docker compose down

down-volumes: ## Stop all services and remove volumes (WARNING: deletes all data)
	@echo "WARNING: This will delete all data including database and Grafana dashboards!"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker compose down -v; \
		echo "All services stopped and volumes removed."; \
	else \
		echo "Cancelled."; \
	fi

logs: ## Show logs from all services
	docker compose logs -f

logs-collector: ## Show logs from collector service only
	docker compose logs -f collector

logs-grafana: ## Show logs from Grafana service only
	docker compose logs -f grafana

logs-db: ## Show logs from database service only
	docker compose logs -f timescaledb

ps: ## Show status of all services
	docker compose ps

restart: ## Restart all services
	@echo "Restarting all services..."
	docker compose restart

restart-collector: ## Restart collector service only
	@echo "Restarting collector service..."
	docker compose restart collector

healthcheck: ## Check health status of all services
	@echo "Checking service health..."
	@echo ""
	@echo "Database:"
	@docker compose exec timescaledb pg_isready -U $${POSTGRES_USER:-grafana} -d $${POSTGRES_DB:-oura} || echo "❌ Database not ready"
	@echo ""
	@echo "Grafana:"
	@curl -sf http://localhost:3000/api/health | grep -q "ok" && echo "✅ Grafana healthy" || echo "❌ Grafana not healthy"
	@echo ""
	@echo "Collector:"
	@docker compose ps collector | grep -q "Up" && echo "✅ Collector running" || echo "❌ Collector not running"

clean: ## Remove stopped containers and dangling images
	@echo "Cleaning up..."
	docker compose down --remove-orphans
	docker image prune -f

db-shell: ## Open PostgreSQL shell
	docker compose exec timescaledb psql -U $${POSTGRES_USER:-grafana} -d $${POSTGRES_DB:-oura}

db-query: ## Run a quick query to check data
	@echo "Recent readiness scores:"
	docker compose exec -T timescaledb psql -U $${POSTGRES_USER:-grafana} -d $${POSTGRES_DB:-oura} -c \
		"SELECT day, score, rhr, hrv_avg FROM oura_readiness ORDER BY day DESC LIMIT 7;"

sample-data: ## Generate sample data for testing (DAYS=30, PROFILE=average)
	@echo "Generating sample Oura data..."
	@if ! command -v python3 &> /dev/null; then \
		echo "Error: python3 not found. Install Python 3."; \
		exit 1; \
	fi
	@python3 -c "import psycopg" 2>/dev/null || (echo "Installing psycopg..." && pip install 'psycopg[binary]')
	python3 ../scripts/generate-sample-data.py --days $(or $(DAYS),30) --profile $(or $(PROFILE),average)

collector-run: ## Manually trigger collector to run once
	@echo "Running collector manually..."
	docker compose exec collector python /app/handler.py

rebuild: ## Rebuild collector service (after code changes)
	@echo "Rebuilding collector service..."
	docker compose build collector
	docker compose up -d collector

backup-db: ## Create database backup
	@mkdir -p ../backups
	@echo "Creating database backup..."
	docker compose exec -T timescaledb pg_dump -U $${POSTGRES_USER:-grafana} -d $${POSTGRES_DB:-oura} | gzip > ../backups/oura_backup_$$(date +%Y%m%d_%H%M%S).sql.gz
	@echo "Backup created in backups/ directory"

restore-db: ## Restore database from backup (set BACKUP_FILE=path/to/backup.sql.gz)
	@if [ -z "$(BACKUP_FILE)" ]; then \
		echo "Error: Please specify BACKUP_FILE=path/to/backup.sql.gz"; \
		exit 1; \
	fi
	@echo "Restoring database from $(BACKUP_FILE)..."
	gunzip < $(BACKUP_FILE) | docker compose exec -T timescaledb psql -U $${POSTGRES_USER:-grafana} -d $${POSTGRES_DB:-oura}
	@echo "Database restored successfully"
