"""
Oura data ingestion Lambda handler.

Fetches data from Oura API and stores it in PostgreSQL/TimescaleDB.
Supports both AWS Lambda and local execution.
"""

import json
import logging
import os
from datetime import date, timedelta
from typing import Dict, Any, List, Optional

import psycopg

# Initialize logger
logger = logging.getLogger()
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

# Import after logger setup
from .config import config
from .oura_client import OuraClient, OuraAPIError


def get_oura_token() -> str:
    """
    Get Oura API token from environment or SSM Parameter Store.

    Returns:
        Oura access token

    Raises:
        ValueError: If token cannot be retrieved
    """
    # Try direct environment variable first
    if config.OURA_TOKEN:
        logger.debug("Using Oura token from OURA_TOKEN environment variable")
        return config.OURA_TOKEN

    # Try SSM Parameter Store (AWS only)
    if config.OURA_TOKEN_SSM_PATH and config.is_aws_environment():
        try:
            import boto3
            ssm = boto3.client("ssm", region_name=config.AWS_REGION)
            logger.debug(f"Fetching Oura token from SSM: {config.OURA_TOKEN_SSM_PATH}")
            response = ssm.get_parameter(
                Name=config.OURA_TOKEN_SSM_PATH,
                WithDecryption=True
            )
            return response["Parameter"]["Value"]
        except Exception as e:
            logger.error(f"Failed to retrieve token from SSM: {e}")
            raise ValueError(f"Failed to retrieve Oura token from SSM: {e}")

    raise ValueError("No Oura token configured. Set OURA_TOKEN or OURA_TOKEN_SSM_PATH")


def get_db_connection():
    """
    Create PostgreSQL database connection.

    Returns:
        psycopg connection with autocommit enabled
    """
    return psycopg.connect(
        host=config.PGHOST,
        port=config.PGPORT,
        dbname=config.PGDATABASE,
        user=config.PGUSER,
        password=config.PGPASSWORD,
        autocommit=True
    )


def compute_date_window(conn) -> tuple[str, str]:
    """
    Calculate the date range to fetch based on existing data.

    On first run: backfill BACKFILL_DAYS
    On subsequent runs: fetch from last stored day to today

    Args:
        conn: Database connection

    Returns:
        Tuple of (start_date, end_date) in ISO format
    """
    with conn.cursor() as cur:
        # Check the most recent day in readiness table
        cur.execute("SELECT COALESCE(MAX(day), DATE '1970-01-01') FROM oura_readiness")
        last_day = cur.fetchone()[0]

    today = date.today()

    # If we have recent data, start from last day
    if last_day and last_day.year > 1970:
        start = last_day
        logger.info(f"Incremental sync from last stored day: {start}")
    else:
        # First run: backfill configured number of days
        start = today - timedelta(days=config.BACKFILL_DAYS)
        logger.info(f"Initial backfill of {config.BACKFILL_DAYS} days from {start}")

    end = today
    return start.isoformat(), end.isoformat()


# =============================================================================
# Data Normalization Functions
# =============================================================================

def normalize_sleep(data: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize sleep data from Oura API to database schema."""
    return {
        "day": data["day"],
        "bedtime_start": data.get("bedtime_start"),
        "bedtime_end": data.get("bedtime_end"),
        "total_sleep_minutes": safe_duration_to_minutes(data.get("total_sleep_duration")),
        "efficiency": data.get("efficiency"),
        "latency_minutes": safe_duration_to_minutes(data.get("latency")),
        "rem_minutes": safe_duration_to_minutes(data.get("rem_sleep_duration")),
        "deep_minutes": safe_duration_to_minutes(data.get("deep_sleep_duration")),
        "light_minutes": safe_duration_to_minutes(data.get("light_sleep_duration")),
        "awake_minutes": safe_duration_to_minutes(data.get("awake_time")),
        "hr_avg": data.get("average_heart_rate"),
        "hr_min": data.get("lowest_heart_rate"),
        "hrv_avg": data.get("average_hrv"),
        "breath_avg": data.get("average_breath"),
        "temp_dev": data.get("temperature_deviation"),
        "score": data.get("score"),
        "raw": json.dumps(data)
    }


def normalize_readiness(data: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize readiness data from Oura API to database schema."""
    contributors = data.get("contributors", {})

    return {
        "day": data["day"],
        "score": data.get("score"),
        "rhr": contributors.get("resting_heart_rate"),
        "hrv_avg": contributors.get("hrv_balance"),
        "temp_dev": contributors.get("temperature_deviation"),
        "recovery_index": contributors.get("recovery_index"),
        "activity_balance": contributors.get("activity_balance"),
        "sleep_balance": contributors.get("sleep_balance"),
        "previous_night_score": contributors.get("previous_night"),
        "temperature_trend_deviation": contributors.get("temperature_trend_deviation"),
        "raw": json.dumps(data)
    }


def normalize_activity(data: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize activity data from Oura API to database schema."""
    contributors = data.get("contributors", {})

    return {
        "day": data["day"],
        "steps": data.get("steps"),
        "calories_total": data.get("total_calories"),
        "calories_active": data.get("active_calories"),
        "inactive_minutes": safe_duration_to_minutes(data.get("inactive_time")),
        "low_activity_minutes": safe_duration_to_minutes(data.get("low_activity_time")),
        "medium_activity_minutes": safe_duration_to_minutes(data.get("medium_activity_time")),
        "high_activity_minutes": safe_duration_to_minutes(data.get("high_activity_time")),
        "equivalent_walking_distance": data.get("equivalent_walking_distance"),
        "average_met": data.get("average_met"),
        "training_frequency": contributors.get("training_frequency"),
        "training_volume": contributors.get("training_volume"),
        "score": data.get("score"),
        "target_calories": data.get("target_calories"),
        "target_meters": data.get("target_meters"),
        "raw": json.dumps(data)
    }


def safe_duration_to_minutes(seconds: Optional[int]) -> Optional[int]:
    """Convert duration in seconds to minutes, handling None."""
    if seconds is None:
        return None
    return int(round(seconds / 60.0))


# =============================================================================
# Database Upsert Functions
# =============================================================================

UPSERT_SLEEP_SQL = """
INSERT INTO oura_sleep (
    day, bedtime_start, bedtime_end, total_sleep_minutes, efficiency, latency_minutes,
    rem_minutes, deep_minutes, light_minutes, awake_minutes,
    hr_avg, hr_min, hrv_avg, breath_avg, temp_deviation_c, score, raw
) VALUES (
    %(day)s, %(bedtime_start)s, %(bedtime_end)s, %(total_sleep_minutes)s, %(efficiency)s, %(latency_minutes)s,
    %(rem_minutes)s, %(deep_minutes)s, %(light_minutes)s, %(awake_minutes)s,
    %(hr_avg)s, %(hr_min)s, %(hrv_avg)s, %(breath_avg)s, %(temp_dev)s, %(score)s, %(raw)s
)
ON CONFLICT (day) DO UPDATE SET
    bedtime_start = EXCLUDED.bedtime_start,
    bedtime_end = EXCLUDED.bedtime_end,
    total_sleep_minutes = EXCLUDED.total_sleep_minutes,
    efficiency = EXCLUDED.efficiency,
    latency_minutes = EXCLUDED.latency_minutes,
    rem_minutes = EXCLUDED.rem_minutes,
    deep_minutes = EXCLUDED.deep_minutes,
    light_minutes = EXCLUDED.light_minutes,
    awake_minutes = EXCLUDED.awake_minutes,
    hr_avg = EXCLUDED.hr_avg,
    hr_min = EXCLUDED.hr_min,
    hrv_avg = EXCLUDED.hrv_avg,
    breath_avg = EXCLUDED.breath_avg,
    temp_deviation_c = EXCLUDED.temp_deviation_c,
    score = EXCLUDED.score,
    raw = EXCLUDED.raw,
    updated_at = NOW()
"""

UPSERT_READINESS_SQL = """
INSERT INTO oura_readiness (
    day, score, rhr, hrv_avg, temp_deviation_c, recovery_index,
    activity_balance, sleep_balance, previous_night_score,
    temperature_trend_deviation, raw
) VALUES (
    %(day)s, %(score)s, %(rhr)s, %(hrv_avg)s, %(temp_dev)s, %(recovery_index)s,
    %(activity_balance)s, %(sleep_balance)s, %(previous_night_score)s,
    %(temperature_trend_deviation)s, %(raw)s
)
ON CONFLICT (day) DO UPDATE SET
    score = EXCLUDED.score,
    rhr = EXCLUDED.rhr,
    hrv_avg = EXCLUDED.hrv_avg,
    temp_deviation_c = EXCLUDED.temp_deviation_c,
    recovery_index = EXCLUDED.recovery_index,
    activity_balance = EXCLUDED.activity_balance,
    sleep_balance = EXCLUDED.sleep_balance,
    previous_night_score = EXCLUDED.previous_night_score,
    temperature_trend_deviation = EXCLUDED.temperature_trend_deviation,
    raw = EXCLUDED.raw,
    updated_at = NOW()
"""

UPSERT_ACTIVITY_SQL = """
INSERT INTO oura_activity (
    day, steps, calories_total, calories_active, inactive_minutes,
    low_activity_minutes, medium_activity_minutes, high_activity_minutes,
    equivalent_walking_distance, average_met, training_frequency, training_volume,
    score, target_calories, target_meters, raw
) VALUES (
    %(day)s, %(steps)s, %(calories_total)s, %(calories_active)s, %(inactive_minutes)s,
    %(low_activity_minutes)s, %(medium_activity_minutes)s, %(high_activity_minutes)s,
    %(equivalent_walking_distance)s, %(average_met)s, %(training_frequency)s, %(training_volume)s,
    %(score)s, %(target_calories)s, %(target_meters)s, %(raw)s
)
ON CONFLICT (day) DO UPDATE SET
    steps = EXCLUDED.steps,
    calories_total = EXCLUDED.calories_total,
    calories_active = EXCLUDED.calories_active,
    inactive_minutes = EXCLUDED.inactive_minutes,
    low_activity_minutes = EXCLUDED.low_activity_minutes,
    medium_activity_minutes = EXCLUDED.medium_activity_minutes,
    high_activity_minutes = EXCLUDED.high_activity_minutes,
    equivalent_walking_distance = EXCLUDED.equivalent_walking_distance,
    average_met = EXCLUDED.average_met,
    training_frequency = EXCLUDED.training_frequency,
    training_volume = EXCLUDED.training_volume,
    score = EXCLUDED.score,
    target_calories = EXCLUDED.target_calories,
    target_meters = EXCLUDED.target_meters,
    raw = EXCLUDED.raw,
    updated_at = NOW()
"""


def upsert_data(
    conn,
    sleep_data: List[Dict],
    readiness_data: List[Dict],
    activity_data: List[Dict]
) -> int:
    """
    Upsert all data into database.

    Args:
        conn: Database connection
        sleep_data: List of sleep records
        readiness_data: List of readiness records
        activity_data: List of activity records

    Returns:
        Total number of rows upserted
    """
    total_rows = 0

    with conn.cursor() as cur:
        # Upsert sleep data
        for record in sleep_data:
            normalized = normalize_sleep(record)
            cur.execute(UPSERT_SLEEP_SQL, normalized)
            total_rows += 1

        logger.info(f"Upserted {len(sleep_data)} sleep records")

        # Upsert readiness data
        for record in readiness_data:
            normalized = normalize_readiness(record)
            cur.execute(UPSERT_READINESS_SQL, normalized)
            total_rows += 1

        logger.info(f"Upserted {len(readiness_data)} readiness records")

        # Upsert activity data
        for record in activity_data:
            normalized = normalize_activity(record)
            cur.execute(UPSERT_ACTIVITY_SQL, normalized)
            total_rows += 1

        logger.info(f"Upserted {len(activity_data)} activity records")

        # Refresh materialized views if they exist
        try:
            cur.execute("SELECT refresh_oura_views()")
            logger.info("Refreshed materialized views")
        except Exception as e:
            logger.warning(f"Could not refresh views (may not exist yet): {e}")

    return total_rows


# =============================================================================
# Main Handler
# =============================================================================

def handler(event=None, context=None):
    """
    Lambda handler function.

    Args:
        event: Lambda event (unused)
        context: Lambda context (unused)

    Returns:
        Response dictionary with status and metrics
    """
    try:
        logger.info("Starting Oura data ingestion")

        # Validate configuration
        config.validate()

        # Get Oura API token
        token = get_oura_token()
        client = OuraClient(token)

        # Connect to database
        logger.info(f"Connecting to database at {config.PGHOST}:{config.PGPORT}/{config.PGDATABASE}")
        with get_db_connection() as conn:
            # Determine date range
            start_date, end_date = compute_date_window(conn)
            logger.info(f"Fetching data from {start_date} to {end_date}")

            # Fetch data from Oura API
            data = client.get_all_daily_data(start_date, end_date)

            # Upsert into database
            total_rows = upsert_data(
                conn,
                data["sleep"],
                data["readiness"],
                data["activity"]
            )

        logger.info(f"✅ Ingestion complete. Upserted {total_rows} total rows")

        return {
            "statusCode": 200,
            "body": json.dumps({
                "status": "success",
                "start_date": start_date,
                "end_date": end_date,
                "rows_upserted": total_rows,
                "sleep_records": len(data["sleep"]),
                "readiness_records": len(data["readiness"]),
                "activity_records": len(data["activity"])
            })
        }

    except OuraAPIError as e:
        logger.error(f"Oura API error: {e}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({"status": "error", "error": f"Oura API error: {str(e)}"})
        }

    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({"status": "error", "error": str(e)})
        }


# For local testing
if __name__ == "__main__":
    result = handler()
    print(json.dumps(result, indent=2))
