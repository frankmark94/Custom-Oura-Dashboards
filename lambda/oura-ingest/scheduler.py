#!/usr/bin/env python3
"""
Scheduler for local development.

Runs the Oura ingestion handler on a configurable schedule.
"""

import os
import sys
import time
import logging
from datetime import datetime

# Add app to path
sys.path.insert(0, os.path.dirname(__file__))

from app.handler import handler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)

logger = logging.getLogger(__name__)


def main():
    """Main scheduler loop."""
    run_mode = os.environ.get("RUN_MODE", "once")
    interval = int(os.environ.get("SCHEDULE_INTERVAL", "3600"))  # Default: 1 hour

    logger.info(f"Starting Oura data collector in {run_mode} mode")

    if run_mode == "once":
        # Run once and exit
        logger.info("Running ingestion once...")
        result = handler()
        logger.info(f"Result: {result}")
        sys.exit(0)

    elif run_mode == "schedule":
        # Run on schedule
        logger.info(f"Running on schedule: every {interval} seconds")

        while True:
            try:
                logger.info("=" * 60)
                logger.info(f"Starting ingestion at {datetime.now().isoformat()}")
                logger.info("=" * 60)

                result = handler()
                logger.info(f"Ingestion completed: {result.get('body', result)}")

                logger.info(f"Sleeping for {interval} seconds until next run...")
                time.sleep(interval)

            except KeyboardInterrupt:
                logger.info("Received interrupt signal. Shutting down...")
                sys.exit(0)

            except Exception as e:
                logger.error(f"Error during ingestion: {e}", exc_info=True)
                logger.info(f"Will retry in {interval} seconds...")
                time.sleep(interval)

    else:
        logger.error(f"Invalid RUN_MODE: {run_mode}. Use 'once' or 'schedule'")
        sys.exit(1)


if __name__ == "__main__":
    main()
