#!/usr/bin/env python3
"""
Oura Dashboard Sample Data Generator
=====================================
Generates realistic sample Oura Ring data for testing and development.

Usage:
    python generate-sample-data.py --days 30
    python generate-sample-data.py --days 90 --profile athlete
    python generate-sample-data.py --start-date 2024-01-01 --days 60
"""

import argparse
import json
import os
import random
import sys
from datetime import date, datetime, timedelta
from typing import Dict, List, Any

# Try to import psycopg, provide helpful error if missing
try:
    import psycopg
except ImportError:
    print("Error: psycopg not installed.")
    print("Install with: pip install 'psycopg[binary]'")
    sys.exit(1)


# =============================================================================
# Configuration and Constants
# =============================================================================

class Profile:
    """User profile templates with different activity/health patterns."""

    ATHLETE = {
        "name": "Athlete",
        "sleep_base": 480,  # 8 hours
        "sleep_variance": 60,
        "rhr_base": 45,
        "hrv_base": 85,
        "steps_base": 12000,
        "readiness_base": 85,
    }

    AVERAGE = {
        "name": "Average",
        "sleep_base": 420,  # 7 hours
        "sleep_variance": 45,
        "rhr_base": 60,
        "hrv_base": 55,
        "steps_base": 7000,
        "readiness_base": 75,
    }

    RECOVERING = {
        "name": "Recovering",
        "sleep_base": 450,  # 7.5 hours
        "sleep_variance": 90,
        "rhr_base": 70,
        "hrv_base": 40,
        "steps_base": 4000,
        "readiness_base": 65,
    }

    @classmethod
    def get(cls, name: str) -> Dict:
        profiles = {
            "athlete": cls.ATHLETE,
            "average": cls.AVERAGE,
            "recovering": cls.RECOVERING,
        }
        return profiles.get(name.lower(), cls.AVERAGE)


# =============================================================================
# Data Generators
# =============================================================================

def generate_sleep_data(day: date, profile: Dict, trend: float = 0) -> Dict[str, Any]:
    """Generate realistic sleep data for a given day."""

    # Base sleep duration with variance
    base_duration = profile["sleep_base"] + trend
    duration_minutes = max(300, min(600, int(random.gauss(base_duration, profile["sleep_variance"]))))

    # Sleep efficiency (usually 80-95%)
    efficiency = max(70, min(100, int(random.gauss(88, 8))))

    # Sleep latency (time to fall asleep, usually 5-20 minutes)
    latency = max(2, int(random.gauss(12, 8)))

    # Sleep stages distribution (percentages of total sleep)
    rem_pct = random.gauss(0.22, 0.05)  # ~22% REM
    deep_pct = random.gauss(0.15, 0.04)  # ~15% deep
    light_pct = 1 - rem_pct - deep_pct - 0.05  # Rest is light, minus wake

    rem_minutes = int(duration_minutes * rem_pct)
    deep_minutes = int(duration_minutes * deep_pct)
    light_minutes = int(duration_minutes * light_pct)
    awake_minutes = duration_minutes - rem_minutes - deep_minutes - light_minutes

    # Physiological metrics during sleep
    hr_avg = max(40, min(80, random.gauss(profile["rhr_base"] + 5, 5)))
    hr_min = max(35, hr_avg - random.randint(5, 15))
    hrv_avg = max(20, random.gauss(profile["hrv_base"], 15))
    breath_avg = random.gauss(15.5, 1.5)
    temp_deviation = random.gauss(0, 0.3)

    # Calculate sleep score (weighted average)
    duration_score = min(100, (duration_minutes / 480) * 100)
    efficiency_score = efficiency
    score = int((duration_score * 0.35 + efficiency_score * 0.35 +
                 (100 - latency * 2) * 0.15 + random.gauss(0, 5)) * 0.85)
    score = max(50, min(100, score))

    # Bedtime timestamps (assuming sleep starts between 10 PM and 1 AM)
    bedtime_hour = random.randint(22, 25) % 24
    bedtime_start = datetime.combine(day - timedelta(days=1 if bedtime_hour < 12 else 0),
                                     datetime.min.time()).replace(hour=bedtime_hour)
    bedtime_end = bedtime_start + timedelta(minutes=duration_minutes)

    return {
        "day": day.isoformat(),
        "bedtime_start": bedtime_start.isoformat(),
        "bedtime_end": bedtime_end.isoformat(),
        "total_sleep_minutes": duration_minutes,
        "efficiency": efficiency,
        "latency_minutes": latency,
        "rem_minutes": rem_minutes,
        "deep_minutes": deep_minutes,
        "light_minutes": light_minutes,
        "awake_minutes": awake_minutes,
        "hr_avg": round(hr_avg, 1),
        "hr_min": round(hr_min, 1),
        "hrv_avg": round(hrv_avg, 1),
        "breath_avg": round(breath_avg, 1),
        "temp_deviation_c": round(temp_deviation, 2),
        "score": score,
    }


def generate_readiness_data(day: date, profile: Dict, sleep_score: int, trend: float = 0) -> Dict[str, Any]:
    """Generate realistic readiness data."""

    # Resting heart rate (inversely correlated with fitness)
    rhr = max(40, min(90, random.gauss(profile["rhr_base"], 3)))

    # HRV (higher is better, correlates with recovery)
    hrv_avg = max(20, random.gauss(profile["hrv_base"] + trend, 10))

    # Temperature deviation
    temp_deviation = random.gauss(0, 0.2)

    # Component scores (60-100 range)
    recovery_index = max(60, min(100, int(random.gauss(80, 10))))
    activity_balance = max(60, min(100, int(random.gauss(75, 12))))
    sleep_balance = max(60, min(100, int((sleep_score + random.gauss(0, 5)))))
    previous_night = sleep_score

    # Overall readiness score (weighted combination)
    base_readiness = profile["readiness_base"] + trend
    readiness_score = int(
        (sleep_balance * 0.30 +
         recovery_index * 0.25 +
         activity_balance * 0.20 +
         (100 - abs(temp_deviation * 50)) * 0.15 +
         (hrv_avg / profile["hrv_base"] * 100) * 0.10) * 0.95
    )
    readiness_score = max(50, min(100, readiness_score))

    return {
        "day": day.isoformat(),
        "score": readiness_score,
        "rhr": round(rhr, 1),
        "hrv_avg": round(hrv_avg, 1),
        "temp_deviation_c": round(temp_deviation, 2),
        "recovery_index": recovery_index,
        "activity_balance": activity_balance,
        "sleep_balance": sleep_balance,
        "previous_night_score": previous_night,
        "temperature_trend_deviation": round(temp_deviation, 2),
    }


def generate_activity_data(day: date, profile: Dict, readiness: int, is_weekend: bool = False) -> Dict[str, Any]:
    """Generate realistic activity data."""

    # Base steps with weekend variation
    base_steps = profile["steps_base"]
    if is_weekend:
        # Weekends tend to be either very active or very lazy
        base_steps = int(base_steps * random.choice([0.6, 1.3]))

    # Steps (influenced by readiness)
    readiness_factor = (readiness / 100) * 0.3 + 0.85
    steps = max(1000, int(random.gauss(base_steps * readiness_factor, base_steps * 0.2)))

    # Calories (correlated with steps)
    calories_total = int(1800 + (steps * 0.04) + random.gauss(0, 100))
    calories_active = int(calories_total * random.uniform(0.25, 0.45))

    # Activity time distribution (24 hours = 1440 minutes)
    total_active_minutes = int((steps / 100) * random.uniform(0.8, 1.2))

    # Most time is low activity
    low_pct = random.uniform(0.6, 0.75)
    medium_pct = random.uniform(0.15, 0.25)
    high_pct = 1 - low_pct - medium_pct

    low_activity_minutes = int(total_active_minutes * low_pct)
    medium_activity_minutes = int(total_active_minutes * medium_pct)
    high_activity_minutes = int(total_active_minutes * high_pct)
    inactive_minutes = 1440 - total_active_minutes

    # Distance and MET
    distance_meters = int(steps * random.uniform(0.7, 0.85))
    average_met = random.uniform(1.2, 2.5)

    # Training metrics
    training_frequency = random.uniform(0, 1) if high_activity_minutes > 20 else 0
    training_volume = random.uniform(0, 100) if training_frequency > 0 else 0

    # Activity score (based on meeting goals and balance)
    goal_steps = 10000
    step_score = min(100, (steps / goal_steps) * 100)
    balance_score = 100 - abs(readiness - 75)  # Penalize over-training or under-training

    activity_score = int((step_score * 0.5 + balance_score * 0.3 + random.gauss(0, 10)) * 0.85)
    activity_score = max(50, min(100, activity_score))

    return {
        "day": day.isoformat(),
        "steps": steps,
        "calories_total": calories_total,
        "calories_active": calories_active,
        "inactive_minutes": inactive_minutes,
        "low_activity_minutes": low_activity_minutes,
        "medium_activity_minutes": medium_activity_minutes,
        "high_activity_minutes": high_activity_minutes,
        "equivalent_walking_distance": distance_meters,
        "average_met": round(average_met, 2),
        "training_frequency": round(training_frequency, 2) if training_frequency else None,
        "training_volume": round(training_volume, 1) if training_volume else None,
        "score": activity_score,
        "target_calories": int(calories_total * random.uniform(0.9, 1.1)),
        "target_meters": int(distance_meters * random.uniform(0.9, 1.1)),
    }


# =============================================================================
# Database Operations
# =============================================================================

def get_db_connection(
    host: str = "localhost",
    port: int = 5432,
    dbname: str = "oura",
    user: str = "grafana",
    password: str = "change_me"
):
    """Create database connection."""
    return psycopg.connect(
        host=host,
        port=port,
        dbname=dbname,
        user=user,
        password=password,
        autocommit=True
    )


def insert_sample_data(conn, sleep_data: List[Dict], readiness_data: List[Dict], activity_data: List[Dict]):
    """Insert generated sample data into database."""

    UPSERT_SLEEP = """
    INSERT INTO oura_sleep (
        day, bedtime_start, bedtime_end, total_sleep_minutes, efficiency, latency_minutes,
        rem_minutes, deep_minutes, light_minutes, awake_minutes,
        hr_avg, hr_min, hrv_avg, breath_avg, temp_deviation_c, score, raw
    ) VALUES (
        %(day)s, %(bedtime_start)s, %(bedtime_end)s, %(total_sleep_minutes)s,
        %(efficiency)s, %(latency_minutes)s, %(rem_minutes)s, %(deep_minutes)s,
        %(light_minutes)s, %(awake_minutes)s, %(hr_avg)s, %(hr_min)s, %(hrv_avg)s,
        %(breath_avg)s, %(temp_deviation_c)s, %(score)s, %(raw)s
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

    UPSERT_READINESS = """
    INSERT INTO oura_readiness (
        day, score, rhr, hrv_avg, temp_deviation_c, recovery_index,
        activity_balance, sleep_balance, previous_night_score,
        temperature_trend_deviation, raw
    ) VALUES (
        %(day)s, %(score)s, %(rhr)s, %(hrv_avg)s, %(temp_deviation_c)s,
        %(recovery_index)s, %(activity_balance)s, %(sleep_balance)s,
        %(previous_night_score)s, %(temperature_trend_deviation)s, %(raw)s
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

    UPSERT_ACTIVITY = """
    INSERT INTO oura_activity (
        day, steps, calories_total, calories_active, inactive_minutes,
        low_activity_minutes, medium_activity_minutes, high_activity_minutes,
        equivalent_walking_distance, average_met, training_frequency, training_volume,
        score, target_calories, target_meters, raw
    ) VALUES (
        %(day)s, %(steps)s, %(calories_total)s, %(calories_active)s,
        %(inactive_minutes)s, %(low_activity_minutes)s, %(medium_activity_minutes)s,
        %(high_activity_minutes)s, %(equivalent_walking_distance)s, %(average_met)s,
        %(training_frequency)s, %(training_volume)s, %(score)s, %(target_calories)s,
        %(target_meters)s, %(raw)s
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

    with conn.cursor() as cur:
        # Insert sleep data
        for record in sleep_data:
            record["raw"] = json.dumps(record)
            cur.execute(UPSERT_SLEEP, record)

        # Insert readiness data
        for record in readiness_data:
            record["raw"] = json.dumps(record)
            cur.execute(UPSERT_READINESS, record)

        # Insert activity data
        for record in activity_data:
            record["raw"] = json.dumps(record)
            cur.execute(UPSERT_ACTIVITY, record)

        # Refresh materialized views if they exist
        try:
            cur.execute("SELECT refresh_oura_views()")
        except:
            pass  # Views may not exist yet


# =============================================================================
# Main Generator
# =============================================================================

def generate_data(
    days: int = 30,
    profile_name: str = "average",
    start_date: date = None,
    add_trends: bool = True
) -> tuple[List[Dict], List[Dict], List[Dict]]:
    """
    Generate complete dataset with realistic patterns.

    Args:
        days: Number of days to generate
        profile_name: User profile ("athlete", "average", "recovering")
        start_date: Start date (defaults to today - days)
        add_trends: Add gradual improvement/decline trends

    Returns:
        Tuple of (sleep_data, readiness_data, activity_data)
    """

    profile = Profile.get(profile_name)

    if start_date is None:
        start_date = date.today() - timedelta(days=days)

    print(f"\n🎲 Generating {days} days of sample data...")
    print(f"📊 Profile: {profile['name']}")
    print(f"📅 Date range: {start_date} to {start_date + timedelta(days=days-1)}")

    sleep_data = []
    readiness_data = []
    activity_data = []

    # Generate trend (gradual improvement or decline)
    trend = 0
    trend_direction = random.choice([-1, 0, 1]) if add_trends else 0
    trend_rate = random.uniform(0.1, 0.3)

    for i in range(days):
        current_date = start_date + timedelta(days=i)
        is_weekend = current_date.weekday() >= 5

        # Update trend
        if add_trends and i % 7 == 0:  # Weekly adjustment
            trend += trend_direction * trend_rate * 7
            trend = max(-15, min(15, trend))  # Cap trend

        # Generate data for this day
        sleep = generate_sleep_data(current_date, profile, trend)
        readiness = generate_readiness_data(current_date, profile, sleep["score"], trend)
        activity = generate_activity_data(current_date, profile, readiness["score"], is_weekend)

        sleep_data.append(sleep)
        readiness_data.append(readiness)
        activity_data.append(activity)

        # Progress indicator
        if (i + 1) % 10 == 0 or (i + 1) == days:
            print(f"  ✓ Generated {i + 1}/{days} days")

    print(f"\n✅ Generated {len(sleep_data)} sleep records")
    print(f"✅ Generated {len(readiness_data)} readiness records")
    print(f"✅ Generated {len(activity_data)} activity records")

    return sleep_data, readiness_data, activity_data


# =============================================================================
# CLI
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Generate sample Oura Ring data for testing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --days 30
  %(prog)s --days 90 --profile athlete
  %(prog)s --start-date 2024-01-01 --days 60 --no-trends
  %(prog)s --days 30 --dry-run  # Generate but don't insert

Profiles:
  athlete    - High activity, good sleep, low RHR
  average    - Moderate activity and metrics (default)
  recovering - Lower activity, variable sleep, higher RHR
        """
    )

    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="Number of days to generate (default: 30)"
    )

    parser.add_argument(
        "--profile",
        choices=["athlete", "average", "recovering"],
        default="average",
        help="User profile type (default: average)"
    )

    parser.add_argument(
        "--start-date",
        type=str,
        help="Start date in YYYY-MM-DD format (default: today - days)"
    )

    parser.add_argument(
        "--no-trends",
        action="store_true",
        help="Disable gradual trends in the data"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Generate data but don't insert into database"
    )

    # Database connection options
    parser.add_argument("--db-host", default=os.getenv("PGHOST", "localhost"))
    parser.add_argument("--db-port", type=int, default=int(os.getenv("PGPORT", "5432")))
    parser.add_argument("--db-name", default=os.getenv("PGDATABASE", "oura"))
    parser.add_argument("--db-user", default=os.getenv("PGUSER", "grafana"))
    parser.add_argument("--db-password", default=os.getenv("PGPASSWORD", "change_me"))

    args = parser.parse_args()

    # Parse start date
    start_date = None
    if args.start_date:
        try:
            start_date = datetime.strptime(args.start_date, "%Y-%m-%d").date()
        except ValueError:
            print(f"Error: Invalid date format '{args.start_date}'. Use YYYY-MM-DD")
            sys.exit(1)

    # Generate data
    sleep_data, readiness_data, activity_data = generate_data(
        days=args.days,
        profile_name=args.profile,
        start_date=start_date,
        add_trends=not args.no_trends
    )

    # Show sample
    print("\n📝 Sample data:")
    print(f"  Sleep:     {sleep_data[0]['day']} - {sleep_data[0]['total_sleep_minutes']}min, score {sleep_data[0]['score']}")
    print(f"  Readiness: {readiness_data[0]['day']} - score {readiness_data[0]['score']}, HRV {readiness_data[0]['hrv_avg']}")
    print(f"  Activity:  {activity_data[0]['day']} - {activity_data[0]['steps']} steps, score {activity_data[0]['score']}")

    if args.dry_run:
        print("\n🔍 Dry run mode - data generated but not inserted")
        return

    # Insert into database
    print(f"\n💾 Connecting to database at {args.db_host}:{args.db_port}/{args.db_name}...")

    try:
        conn = get_db_connection(
            host=args.db_host,
            port=args.db_port,
            dbname=args.db_name,
            user=args.db_user,
            password=args.db_password
        )

        print("📥 Inserting data into database...")
        insert_sample_data(conn, sleep_data, readiness_data, activity_data)

        conn.close()

        print("\n🎉 Success! Sample data inserted.")
        print("\nNext steps:")
        print("  1. Open Grafana: http://localhost:3000")
        print("  2. Check data: make db-query")
        print("  3. Create your dashboards!")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure:")
        print("  - Docker Compose is running: cd docker-compose && make up")
        print("  - Database credentials are correct")
        sys.exit(1)


if __name__ == "__main__":
    main()
