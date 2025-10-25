# Sample Data Generator

Generate realistic Oura Ring data for testing, demos, and development without needing an actual Oura Ring or API token.

## Quick Start

```bash
# From docker-compose directory
cd docker-compose
make sample-data

# Or with custom settings
make sample-data DAYS=60 PROFILE=athlete
```

## Features

The sample data generator creates realistic health data with:

### Sleep Data
- **Duration**: 5-10 hours (300-600 minutes)
- **Efficiency**: 70-100% (typically 80-95%)
- **Sleep Stages**: Realistic REM, deep, and light sleep distributions
  - REM: ~22% of total sleep
  - Deep: ~15% of total sleep
  - Light: Remaining time
- **Heart Rate**: Varies based on profile (40-80 BPM average)
- **HRV**: Profile-dependent (20-100ms)
- **Temperature Deviation**: ±0.5°C from baseline
- **Sleep Scores**: 50-100 based on quality metrics

### Readiness Data
- **Readiness Score**: 50-100 based on recovery metrics
- **Resting Heart Rate**: Profile-dependent (40-90 BPM)
- **HRV Balance**: Correlated with fitness level
- **Temperature Trends**: Natural daily variations
- **Recovery Index**: 60-100
- **Activity/Sleep Balance**: Realistic balance scores

### Activity Data
- **Steps**: 1,000-20,000 daily (profile-dependent)
- **Calories**: Correlated with activity level (1,800-3,500)
- **Activity Distribution**:
  - ~60-75% low activity
  - ~15-25% medium activity
  - ~5-15% high activity
- **Weekend Variations**: Either very active or very lazy
- **Training Metrics**: Frequency and volume for active days
- **Activity Scores**: 50-100 based on goals and balance

## User Profiles

### Athlete Profile
```bash
make sample-data PROFILE=athlete
```

- **Sleep**: 8 hours average
- **RHR**: 45 BPM
- **HRV**: 85ms average
- **Steps**: 12,000 daily average
- **Readiness**: 85 average score

Ideal for: Testing high-performance scenarios, recovery tracking

### Average Profile (Default)
```bash
make sample-data  # or PROFILE=average
```

- **Sleep**: 7 hours average
- **RHR**: 60 BPM
- **HRV**: 55ms average
- **Steps**: 7,000 daily average
- **Readiness**: 75 average score

Ideal for: General testing, typical user scenarios

### Recovering Profile
```bash
make sample-data PROFILE=recovering
```

- **Sleep**: 7.5 hours average (more variable)
- **RHR**: 70 BPM
- **HRV**: 40ms average
- **Steps**: 4,000 daily average
- **Readiness**: 65 average score

Ideal for: Testing lower readiness scenarios, injury recovery patterns

## Advanced Usage

### Command Line Options

```bash
# Run directly (from project root)
python scripts/generate-sample-data.py [OPTIONS]

Options:
  --days N              Number of days to generate (default: 30)
  --profile PROFILE     User profile: athlete, average, recovering
  --start-date DATE     Start date in YYYY-MM-DD format
  --no-trends           Disable gradual trends
  --dry-run             Generate but don't insert into database
  --db-host HOST        Database host (default: localhost)
  --db-port PORT        Database port (default: 5432)
  --db-name NAME        Database name (default: oura)
  --db-user USER        Database user (default: grafana)
  --db-password PASS    Database password (default: change_me)
```

### Examples

**Generate 90 days for an athlete:**
```bash
python scripts/generate-sample-data.py \
  --days 90 \
  --profile athlete
```

**Specific date range:**
```bash
python scripts/generate-sample-data.py \
  --start-date 2024-01-01 \
  --days 180 \
  --profile average
```

**Preview without inserting:**
```bash
python scripts/generate-sample-data.py \
  --days 30 \
  --dry-run
```

**Flat data (no trends):**
```bash
python scripts/generate-sample-data.py \
  --days 30 \
  --no-trends
```

**Custom database connection:**
```bash
python scripts/generate-sample-data.py \
  --days 30 \
  --db-host my-db-host \
  --db-port 5432 \
  --db-name oura_prod
```

## Data Patterns

### Realistic Trends

By default, the generator adds gradual trends over time:
- Random direction (improvement, stability, or decline)
- Small weekly adjustments
- Bounded changes (realistic limits)

Example trends:
- Athlete improving: HRV increases, RHR decreases, readiness improves
- Overtraining: Activity high but readiness declining, HRV dropping
- Recovery: Activity low but sleep improving, readiness stabilizing

### Correlations

Data is intelligently correlated:
- **Poor sleep** → Lower readiness score next day
- **High activity** → May impact sleep quality and next-day readiness
- **Low HRV** → Lower readiness score
- **Elevated RHR** → Reduced readiness
- **Weekend patterns** → Different activity levels

### Natural Variations

- **Daily fluctuations**: Realistic day-to-day variability
- **Weekend effect**: Activity patterns change on weekends
- **Sleep consistency**: Some nights better than others
- **Recovery cycles**: Natural ups and downs

## Use Cases

### 🧪 Testing Before Buying Oura Ring
Explore the dashboard and see what insights you'd get before investing in the hardware.

### 📊 Dashboard Development
Build and test custom Grafana dashboards without waiting for real data to accumulate.

### 🎓 Learning SQL and Data Analysis
Practice writing queries against a full dataset:

```sql
-- 7-day rolling average HRV
SELECT
  day,
  hrv_avg,
  AVG(hrv_avg) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) as hrv_7day_avg
FROM oura_readiness
ORDER BY day DESC
LIMIT 30;

-- Correlation between sleep and readiness
SELECT
  s.day,
  s.score as sleep_score,
  s.efficiency,
  r.score as readiness_score,
  r.hrv_avg
FROM oura_sleep s
JOIN oura_readiness r ON s.day = r.day
ORDER BY s.day DESC;
```

### 🚀 Demos and Presentations
Show off the dashboard with convincing data patterns.

### 🔧 CI/CD Testing
Populate test databases with consistent data for automated testing.

### 📈 Experiment with Scenarios

Test different health scenarios:

```bash
# High performer improving over time
make sample-data DAYS=90 PROFILE=athlete

# Average person with natural variations
make sample-data DAYS=60 PROFILE=average

# Recovery from injury or illness
make sample-data DAYS=45 PROFILE=recovering
```

## Regenerating Data

The generator uses `ON CONFLICT` upserts, so you can:
- Run it multiple times safely
- Overwrite existing data
- Fill in missing date ranges

```bash
# Replace all data
make sample-data DAYS=30

# Add more historical data
python scripts/generate-sample-data.py \
  --start-date 2024-01-01 \
  --days 60
```

## Combining with Real Data

You can mix sample and real data:

1. Generate sample historical data:
   ```bash
   python scripts/generate-sample-data.py \
     --start-date 2024-01-01 \
     --days 90
   ```

2. Add your Oura token to `.env`

3. Real data will start flowing for current dates

This lets you have a full historical view while testing real-time collection.

## Troubleshooting

### "psycopg not installed"

```bash
pip install 'psycopg[binary]'
```

### "Connection refused"

Make sure Docker services are running:
```bash
cd docker-compose
make up
make healthcheck
```

### Wrong database credentials

Check your `.env` file or pass credentials explicitly:
```bash
python scripts/generate-sample-data.py \
  --db-host localhost \
  --db-user grafana \
  --db-password your_password
```

### Data not appearing

Verify insertion:
```bash
cd docker-compose
make db-query
```

If no data shown, check for SQL errors in the script output.

## Technical Details

### Data Generation Algorithm

1. **Profile Selection**: Load base metrics for chosen profile
2. **Trend Initialization**: Randomly select improvement/decline direction
3. **Daily Loop**: For each day:
   - Apply accumulated trend
   - Add random variance
   - Generate correlated metrics
   - Enforce realistic bounds
4. **Database Insertion**: Upsert with conflict resolution

### Randomization

Uses Gaussian distributions for natural variations:
- Sleep duration: `mean ± variance`
- Scores: Weighted combination of factors
- HRV/RHR: Profile-dependent ranges
- Activity: Influenced by readiness

### Data Integrity

- All foreign key relationships maintained
- Timestamps in correct sequence
- Scores calculated from component metrics
- Raw JSON stored for compatibility

## See Also

- [Local Setup Guide](LOCAL_SETUP.md) - Complete local development instructions
- [Configuration Guide](CONFIGURATION.md) - Environment variables
- [SQL Examples](../lambda/oura-ingest/sql/schema.sql) - Database schema

## Contributing

Ideas for sample data improvements:
- Additional user profiles (e.g., "shift worker", "parent")
- Seasonal patterns (more sleep in winter)
- Menstrual cycle tracking
- Illness/recovery patterns
- Training periodization
- Jet lag simulation

Submit PRs or issues on GitHub!
