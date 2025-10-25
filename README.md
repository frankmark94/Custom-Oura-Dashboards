# Oura Ring Dashboard

A complete, production-ready dashboard for visualizing your Oura Ring data with Grafana. Features automated data ingestion, cloud deployment, and IP-based access control.

![Oura Dashboard](docs/images/dashboard-preview.png)

## Features

- **Automated Data Collection**: Hourly sync from Oura Cloud API v2
- **Rich Visualizations**: Pre-built Grafana dashboards for sleep, readiness, and activity
- **Secure Access**: IP allowlist with automatic home IP updates
- **Dual Deployment**: Run locally with Docker or deploy to AWS
- **Production-Ready**: Includes monitoring, alerts, backups, and HA options

## Architecture

```
┌─────────────────┐
│   Oura Cloud    │
│      API        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐      ┌──────────────────┐
│ Lambda Ingestion│─────▶│  PostgreSQL/     │
│  (Hourly Cron)  │      │  TimescaleDB     │
└─────────────────┘      └────────┬─────────┘
                                  │
                                  ▼
┌─────────────────┐      ┌──────────────────┐      ┌──────────────┐
│ Your Home IP    │─────▶│   AWS WAF with   │─────▶│   Grafana    │
│  (Whitelisted)  │      │   IP Allowlist   │      │ on ECS       │
└─────────────────┘      └──────────────────┘      └──────────────┘
         ▲
         │
┌─────────────────┐
│  IP Updater     │
│  Lambda (10min) │
└─────────────────┘
```

## Quick Start

### Get Running in 2 Minutes

**You only need Docker Desktop installed.**

```bash
# 1. Clone the repository
git clone <your-repo>
cd AuraDash

# 2. Run the quickstart script
./scripts/quickstart.sh

# 3. Open Grafana
open http://localhost:3000
# Login: admin / admin
```

That's it! The script automatically:
- ✅ Checks your system
- ✅ Starts all services
- ✅ Generates 30 days of sample health data
- ✅ Sets up your dashboard

**Don't have an Oura Ring?** No problem! We include realistic sample data so you can explore the dashboard immediately.

**Have an Oura Ring?** See [QUICKSTART.md](QUICKSTART.md#what-if-i-have-a-real-oura-ring) to connect real data.

---

### Detailed Setup Options

<details>
<summary><b>Manual Setup (if you prefer step-by-step)</b></summary>

**Prerequisites:**
- Docker & Docker Compose
- Python 3 (for sample data generation)

**Steps:**

```bash
# 1. Clone and configure
cd AuraDash
cp .env.example .env

# 2. Start services
cd docker-compose
make up

# 3. Generate sample data
make sample-data

# 4. Access Grafana
open http://localhost:3000
# Username: admin / Password: admin
```

See [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md) for complete documentation.

</details>

<details>
<summary><b>Requirements for Different Scenarios</b></summary>

**For Testing/Demo (No Oura Ring):**
- Docker Desktop only

**For Real Data Collection:**
- Docker Desktop
- Oura Ring with cloud account
- Personal Access Token from [Oura Cloud](https://cloud.ouraring.com/personal-access-tokens)

**For Cloud Deployment:**
- AWS Account
- Terraform >= 1.5
- AWS CLI configured

</details>

### Cloud Deployment (30 minutes)

Deploy to AWS with one command:

```bash
# 1. Store Oura token in AWS SSM
aws ssm put-parameter \
  --name "/oura/token" \
  --value "YOUR_TOKEN" \
  --type "SecureString"

# 2. Build and push Lambda image
cd lambda/oura-ingest
aws ecr create-repository --repository-name oura-ingest
aws ecr get-login-password | docker login --username AWS --password-stdin <account>.dkr.ecr.us-east-1.amazonaws.com
docker build -t oura-ingest .
docker tag oura-ingest <account>.dkr.ecr.us-east-1.amazonaws.com/oura-ingest:latest
docker push <account>.dkr.ecr.us-east-1.amazonaws.com/oura-ingest:latest

# 3. Configure and deploy
cd ../../terraform/environments/prod
cp terraform.tfvars.example terraform.tfvars
vim terraform.tfvars  # Set your AWS account ID, home IP, image URI

terraform init
terraform plan
terraform apply

# 4. Get your dashboard URL
terraform output grafana_url
```

Your dashboard is now live and accessible only from your home network!

## Documentation

Detailed guides available in the `docs/` directory:

- [Local Development Guide](docs/LOCAL_SETUP.md) - Run everything locally
- [AWS Deployment Guide](docs/AWS_DEPLOYMENT.md) - Complete cloud setup
- [Configuration Reference](docs/CONFIGURATION.md) - All environment variables
- [Terraform Modules](terraform/MODULES_README.md) - Infrastructure components
- [Dashboard Customization](docs/DASHBOARDS.md) - Create custom visualizations
- [Troubleshooting](docs/TROUBLESHOOTING.md) - Common issues and solutions

## Data Model

The dashboard tracks three primary data types from Oura:

### Sleep
- Total sleep duration, efficiency, latency
- Sleep stages (REM, deep, light)
- Heart rate, HRV, respiratory rate
- Temperature deviation
- Sleep score and trends

### Readiness
- Overall readiness score
- Resting heart rate (RHR)
- HRV balance
- Temperature trends
- Recovery index
- Activity/sleep balance

### Activity
- Daily steps and distance
- Calories burned
- Activity intensity distribution
- Training load and frequency
- Activity score

All data is stored in PostgreSQL with TimescaleDB for efficient time-series queries.

## Dashboards

Three pre-built dashboards included:

### 1. Overview Dashboard
- Current readiness, sleep, and activity scores
- 7-day trends
- Key metrics at a glance
- Alerts for concerning patterns

### 2. Sleep Analysis
- Nightly sleep duration and efficiency
- Sleep stage breakdown
- Heart rate and HRV during sleep
- Temperature deviations
- 30-day trends and patterns

### 3. Activity & Recovery
- Daily movement and calories
- Training load balance
- Recovery indicators
- Weekly activity summary
- Correlation with readiness scores

## Security

Multi-layered security approach:

1. **Network Layer**: AWS WAF with IP allowlist (only your home IP)
2. **Automatic IP Management**: Lambda updates allowlist every 10 minutes
3. **Application Layer**: Grafana authentication required
4. **Data Layer**: RDS in private subnet, encrypted at rest
5. **Secrets**: Stored in AWS SSM Parameter Store with encryption

## Cost

Estimated AWS monthly costs (us-east-1):

| Service | Configuration | Monthly Cost |
|---------|--------------|--------------|
| RDS PostgreSQL | db.t4g.micro, 20GB | ~$15 |
| ECS Fargate | 256 CPU, 512 MB RAM | ~$8 |
| ALB | Standard | ~$16 |
| NAT Gateway | Single AZ | ~$32 |
| Lambda & Logs | Minimal usage | ~$2 |
| **Total** | | **~$73/month** |

### Cost Optimization

- Replace NAT Gateway with VPC endpoints (save $32/month)
- Use RDS snapshots and stop instance when not needed
- Scale down to db.t4g.micro (smallest option)
- Use Aurora Serverless v2 for auto-scaling

## Monitoring

Built-in CloudWatch monitoring includes:

- Lambda execution errors and duration
- RDS CPU, memory, storage alerts
- ECS task health and availability
- Data freshness alerts (warns if no new data for 48h)
- WAF block metrics

Optional email alerts via SNS.

## Backup & Recovery

### Local Development
```bash
# Backup database
cd docker-compose
make backup-db

# Restore database
make restore-db BACKUP_FILE=backups/oura_backup_20250101_120000.sql.gz
```

### AWS Production
- RDS automated backups (7-day retention by default)
- Point-in-time recovery enabled
- Grafana dashboards persisted to EFS
- Manual snapshots recommended before major changes

## Development

Project structure:

```
AuraDash/
├── docker-compose/          # Local development environment
│   ├── docker-compose.yml
│   ├── nginx.conf
│   └── Makefile             # Convenience commands
├── lambda/
│   ├── oura-ingest/         # Data collection Lambda
│   │   ├── app/
│   │   ├── sql/
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   └── ip-updater/          # IP allowlist updater
├── terraform/
│   ├── modules/             # Reusable infrastructure modules
│   └── environments/prod/   # Production configuration
├── grafana/
│   ├── provisioning/        # Datasource and dashboard config
│   └── dashboards/          # Dashboard JSON definitions
├── scripts/                 # Helper scripts
└── docs/                    # Documentation
```

### Adding Custom Metrics

1. **Extend the schema**: Add columns to `lambda/oura-ingest/sql/schema.sql`
2. **Update normalization**: Modify `normalize_*` functions in `handler.py`
3. **Create dashboard panels**: Use Grafana query editor
4. **Export and save**: Save dashboard JSON to `grafana/dashboards/`

### Running Tests

```bash
# Local development tests
cd lambda/oura-ingest
python -m pytest tests/

# Integration test
cd docker-compose
make up
make collector-run
make db-query  # Verify data was inserted
```

## Troubleshooting

### Data Not Appearing

1. Check Lambda logs:
   ```bash
   aws logs tail /aws/lambda/oura-ingest-function --follow
   ```

2. Verify Oura token:
   ```bash
   aws ssm get-parameter --name /oura/token --with-decryption
   ```

3. Check database connection:
   ```bash
   # Local
   docker-compose exec timescaledb psql -U grafana -d oura -c "SELECT COUNT(*) FROM oura_readiness;"

   # AWS
   # Connect via bastion or AWS Systems Manager Session Manager
   ```

### Can't Access Grafana

1. Verify your IP is whitelisted:
   ```bash
   curl https://checkip.amazonaws.com
   terraform output waf_ip_set_id
   aws wafv2 get-ip-set --name home-allowlist --scope REGIONAL --id <id>
   ```

2. Manually update IP if needed:
   ```bash
   aws lambda invoke --function-name <ip-updater-function> response.json
   ```

3. Check ALB target health:
   ```bash
   aws elbv2 describe-target-health --target-group-arn <tg-arn>
   ```

See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) for more solutions.

## Contributing

Contributions welcome! Areas for improvement:

- Additional dashboard templates
- Support for workout data and heart rate streams
- Correlation analysis (sleep vs. readiness, activity vs. recovery)
- Mobile-responsive dashboards
- Alerting rules for health trends
- Integration with other health APIs (Apple Health, Google Fit)

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Acknowledgments

- Oura Health for the excellent API
- Grafana Labs for the visualization platform
- TimescaleDB for time-series database capabilities

## Support

- **Issues**: [GitHub Issues](https://github.com/your-repo/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-repo/discussions)
- **Oura API Docs**: [Oura Cloud API v2](https://cloud.ouraring.com/v2/docs)

## Roadmap

- [ ] Mobile app companion
- [ ] Predictive analytics for recovery
- [ ] Multi-user support
- [ ] Integration with training platforms (Strava, TrainingPeaks)
- [ ] Automated weekly/monthly reports
- [ ] Anomaly detection and smart alerts

---

Built with ❤️ for Oura Ring users who want complete control over their health data.
