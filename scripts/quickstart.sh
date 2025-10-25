#!/usr/bin/env bash
#
# Oura Dashboard - Complete Quick Start
# ======================================
# Run this ONE script to get everything working!
#

set -euo pipefail

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║                                                        ║"
echo "║          Oura Dashboard - Quick Start                 ║"
echo "║                                                        ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

# =============================================================================
# Step 1: Check Prerequisites
# =============================================================================

echo -e "${BLUE}[1/5]${NC} Checking prerequisites..."
echo ""

if ! command -v docker &> /dev/null; then
    echo -e "${RED}✗ Docker not found${NC}"
    echo ""
    echo "Please install Docker Desktop:"
    echo "  macOS/Windows: https://www.docker.com/products/docker-desktop/"
    echo "  Linux: https://docs.docker.com/engine/install/"
    exit 1
fi

if ! docker info &> /dev/null; then
    echo -e "${RED}✗ Docker is not running${NC}"
    echo ""
    echo "Please start Docker Desktop and try again."
    exit 1
fi

echo -e "${GREEN}✓ Docker is installed and running${NC}"

# Check for docker compose
if ! docker compose version &> /dev/null && ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}✗ Docker Compose not found${NC}"
    echo ""
    echo "Docker Compose should come with Docker Desktop."
    echo "If using Linux, install: apt-get install docker-compose"
    exit 1
fi

echo -e "${GREEN}✓ Docker Compose is available${NC}"

# Check for Python (for sample data)
if ! command -v python3 &> /dev/null; then
    echo -e "${YELLOW}⚠ Python 3 not found - will skip sample data generation${NC}"
    SKIP_SAMPLE_DATA=true
else
    echo -e "${GREEN}✓ Python 3 is available${NC}"
    SKIP_SAMPLE_DATA=false
fi

echo ""
sleep 1

# =============================================================================
# Step 2: Create Environment File
# =============================================================================

echo -e "${BLUE}[2/5]${NC} Setting up configuration..."
echo ""

if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo -e "${GREEN}✓ Created .env file${NC}"
        echo -e "  ${YELLOW}Note: Using sample data mode (no Oura token required)${NC}"
    else
        echo -e "${RED}✗ .env.example not found${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}✓ .env file already exists${NC}"
fi

echo ""
sleep 1

# =============================================================================
# Step 3: Start Docker Services
# =============================================================================

echo -e "${BLUE}[3/5]${NC} Starting services (this may take 1-2 minutes)..."
echo ""

cd docker-compose

# Pull images first (show progress)
echo "Pulling Docker images..."
docker compose pull

echo ""
echo "Starting services..."
docker compose up -d

echo ""
echo -e "${GREEN}✓ Services started${NC}"
echo ""
sleep 2

# =============================================================================
# Step 4: Wait for Services to be Ready
# =============================================================================

echo -e "${BLUE}[4/5]${NC} Waiting for services to be ready..."
echo ""

# Wait for database
echo -n "Waiting for database"
for i in {1..30}; do
    if docker compose exec -T timescaledb pg_isready -U grafana -d oura &> /dev/null; then
        echo ""
        echo -e "${GREEN}✓ Database is ready${NC}"
        break
    fi
    echo -n "."
    sleep 2
done

# Wait for Grafana
echo -n "Waiting for Grafana"
for i in {1..30}; do
    if curl -sf http://localhost:3000/api/health > /dev/null 2>&1; then
        echo ""
        echo -e "${GREEN}✓ Grafana is ready${NC}"
        break
    fi
    echo -n "."
    sleep 2
done

echo ""
sleep 1

# =============================================================================
# Step 5: Generate Sample Data
# =============================================================================

echo -e "${BLUE}[5/5]${NC} Generating sample health data..."
echo ""

if [ "$SKIP_SAMPLE_DATA" = false ]; then
    # Install psycopg if needed
    if ! python3 -c "import psycopg" 2>/dev/null; then
        echo "Installing required Python package..."
        pip3 install 'psycopg[binary]' --quiet
    fi

    # Generate sample data
    cd ..
    python3 scripts/generate-sample-data.py --days 30 --profile average

    echo ""
    echo -e "${GREEN}✓ Generated 30 days of sample data${NC}"
else
    echo -e "${YELLOW}⚠ Skipping sample data (Python 3 not available)${NC}"
    echo "You can add real Oura token to .env and restart services"
fi

# =============================================================================
# Success!
# =============================================================================

echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║                                                        ║"
echo "║              🎉 Setup Complete! 🎉                     ║"
echo "║                                                        ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""
echo -e "${GREEN}Your Oura Dashboard is now running!${NC}"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo -e "${BLUE}📊 Access Grafana:${NC}"
echo -e "   ${GREEN}http://localhost:3000${NC}"
echo ""
echo -e "${BLUE}🔐 Login Credentials:${NC}"
echo "   Username: admin"
echo "   Password: admin"
echo "   (You'll be prompted to change this on first login)"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo -e "${BLUE}📝 What's Available:${NC}"
echo "   • 30 days of sample sleep data"
echo "   • Daily readiness scores"
echo "   • Activity and step tracking"
echo "   • Heart rate and HRV trends"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo -e "${BLUE}🛠️  Useful Commands:${NC}"
echo ""
echo "   From the docker-compose/ directory:"
echo ""
echo "   make logs           # View service logs"
echo "   make db-query       # Check database data"
echo "   make sample-data    # Generate more sample data"
echo "   make down           # Stop all services"
echo "   make up             # Start services again"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo -e "${BLUE}💡 Have a Real Oura Ring?${NC}"
echo ""
echo "   1. Get token: https://cloud.ouraring.com/personal-access-tokens"
echo "   2. Edit .env and set: OURA_TOKEN=your_token"
echo "   3. Run: cd docker-compose && make restart"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo -e "${GREEN}Happy dashboarding! 🚀${NC}"
echo ""
