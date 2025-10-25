"""
Oura API v2 client with retry logic and rate limit handling.
"""

import time
import logging
from typing import List, Dict, Any, Optional
import requests

logger = logging.getLogger(__name__)


class OuraAPIError(Exception):
    """Base exception for Oura API errors."""
    pass


class OuraRateLimitError(OuraAPIError):
    """Raised when rate limit is exceeded."""
    pass


class OuraClient:
    """Client for Oura API v2."""

    def __init__(self, access_token: str, base_url: str = "https://api.ouraring.com/v2/usercollection"):
        self.access_token = access_token
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {access_token}",
            "User-Agent": "OuraDashboard/1.0"
        })

    def _make_request(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        max_retries: int = 5
    ) -> Dict[str, Any]:
        """
        Make HTTP request with retry logic and exponential backoff.

        Args:
            endpoint: API endpoint (without base URL)
            params: Query parameters
            max_retries: Maximum number of retry attempts

        Returns:
            JSON response as dictionary

        Raises:
            OuraAPIError: On API errors
            OuraRateLimitError: On rate limit exceeded (after retries)
        """
        url = f"{self.base_url}/{endpoint}"
        backoff = 1.0

        for attempt in range(max_retries):
            try:
                logger.debug(f"Request to {endpoint} (attempt {attempt + 1}/{max_retries})")
                response = self.session.get(url, params=params, timeout=30)

                # Handle rate limiting
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", "60"))
                    logger.warning(f"Rate limited. Retrying after {retry_after} seconds...")
                    time.sleep(retry_after)
                    continue

                # Handle other errors
                if response.status_code >= 400:
                    logger.error(f"API error {response.status_code}: {response.text}")
                    response.raise_for_status()

                return response.json()

            except requests.exceptions.Timeout:
                logger.warning(f"Request timeout (attempt {attempt + 1}/{max_retries})")
                if attempt == max_retries - 1:
                    raise OuraAPIError("Request timed out after multiple attempts")
                time.sleep(backoff)
                backoff = min(backoff * 2, 32)

            except requests.exceptions.RequestException as e:
                logger.error(f"Request error: {e}")
                if attempt == max_retries - 1:
                    raise OuraAPIError(f"Request failed: {e}")
                time.sleep(backoff)
                backoff = min(backoff * 2, 32)

        raise OuraAPIError("Max retries exceeded")

    def _fetch_paginated(
        self,
        endpoint: str,
        start_date: str,
        end_date: str
    ) -> List[Dict[str, Any]]:
        """
        Fetch all pages from a paginated endpoint.

        Args:
            endpoint: API endpoint name
            start_date: Start date in ISO format (YYYY-MM-DD)
            end_date: End date in ISO format (YYYY-MM-DD)

        Returns:
            List of data items from all pages
        """
        all_data = []
        next_token = None

        while True:
            params = {
                "start_date": start_date,
                "end_date": end_date
            }
            if next_token:
                params["next_token"] = next_token

            logger.info(f"Fetching {endpoint} from {start_date} to {end_date}...")
            response = self._make_request(endpoint, params)

            data = response.get("data", [])
            all_data.extend(data)
            logger.debug(f"Retrieved {len(data)} items (total: {len(all_data)})")

            # Check for next page
            next_token = response.get("next_token")
            if not next_token:
                break

        logger.info(f"Fetched {len(all_data)} total items from {endpoint}")
        return all_data

    def get_daily_sleep(self, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        Fetch daily sleep data.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            List of sleep records
        """
        return self._fetch_paginated("daily_sleep", start_date, end_date)

    def get_daily_readiness(self, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        Fetch daily readiness data.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            List of readiness records
        """
        return self._fetch_paginated("daily_readiness", start_date, end_date)

    def get_daily_activity(self, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        Fetch daily activity data.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            List of activity records
        """
        return self._fetch_paginated("daily_activity", start_date, end_date)

    def get_all_daily_data(
        self,
        start_date: str,
        end_date: str
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Fetch all daily data types (sleep, readiness, activity).

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            Dictionary with keys 'sleep', 'readiness', 'activity'
        """
        logger.info(f"Fetching all daily data from {start_date} to {end_date}")

        return {
            "sleep": self.get_daily_sleep(start_date, end_date),
            "readiness": self.get_daily_readiness(start_date, end_date),
            "activity": self.get_daily_activity(start_date, end_date)
        }
