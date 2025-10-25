"""
AWS WAF IP Set Updater Lambda

Automatically updates the WAF IP Set with the current public IP address.
Designed to run on a schedule (e.g., every 10 minutes) to handle dynamic home IPs.
"""

import os
import json
import logging
from typing import Dict, Any, Optional

import boto3
import requests

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# AWS clients
wafv2 = boto3.client('wafv2')

# Configuration from environment variables
WAF_SCOPE = os.environ.get('WAF_SCOPE', 'REGIONAL')
IP_SET_NAME = os.environ.get('IP_SET_NAME', 'home-allowlist')
IP_SET_ID = os.environ.get('IP_SET_ID')
CHECK_IP_URL = os.environ.get('CHECK_IP_URL', 'https://checkip.amazonaws.com')
ENABLE_IPV6 = os.environ.get('ENABLE_IPV6', 'false').lower() == 'true'


class IPUpdaterError(Exception):
    """Base exception for IP updater errors."""
    pass


def get_current_public_ip() -> str:
    """
    Get the current public IP address.

    Returns:
        Current public IP in CIDR notation (e.g., "1.2.3.4/32")

    Raises:
        IPUpdaterError: If IP cannot be determined
    """
    try:
        logger.info(f"Fetching current public IP from {CHECK_IP_URL}")
        response = requests.get(CHECK_IP_URL, timeout=10)
        response.raise_for_status()

        ip = response.text.strip()
        cidr_ip = f"{ip}/32"

        logger.info(f"Current public IP: {cidr_ip}")
        return cidr_ip

    except requests.RequestException as e:
        logger.error(f"Failed to get public IP: {e}")
        raise IPUpdaterError(f"Failed to retrieve public IP: {e}")


def get_ip_set() -> Dict[str, Any]:
    """
    Get the current WAF IP Set configuration.

    Returns:
        IP Set details including current addresses and lock token

    Raises:
        IPUpdaterError: If IP Set cannot be retrieved
    """
    try:
        logger.info(f"Fetching IP Set: {IP_SET_NAME} (ID: {IP_SET_ID})")

        response = wafv2.get_ip_set(
            Name=IP_SET_NAME,
            Scope=WAF_SCOPE,
            Id=IP_SET_ID
        )

        ip_set = response['IPSet']
        addresses = ip_set.get('Addresses', [])
        lock_token = response['LockToken']

        logger.info(f"Current IP Set addresses: {addresses}")

        return {
            'addresses': set(addresses),
            'lock_token': lock_token,
            'name': ip_set['Name'],
            'id': ip_set['Id']
        }

    except wafv2.exceptions.WAFNonexistentItemException:
        logger.error(f"IP Set not found: {IP_SET_NAME} (ID: {IP_SET_ID})")
        raise IPUpdaterError(f"IP Set does not exist: {IP_SET_NAME}")

    except Exception as e:
        logger.error(f"Failed to get IP Set: {e}")
        raise IPUpdaterError(f"Failed to retrieve IP Set: {e}")


def update_ip_set(new_address: str, current_addresses: set, lock_token: str) -> bool:
    """
    Update the WAF IP Set with the new address.

    Args:
        new_address: New IP address in CIDR notation
        current_addresses: Current set of addresses in the IP Set
        lock_token: Lock token for optimistic locking

    Returns:
        True if update was performed, False if no update needed

    Raises:
        IPUpdaterError: If update fails
    """
    # Check if update is needed
    if new_address in current_addresses:
        logger.info(f"IP {new_address} is already in the IP Set. No update needed.")
        return False

    # Replace all addresses with just the new one (single IP mode)
    # If you want to maintain multiple IPs, change this to current_addresses.add(new_address)
    new_addresses = {new_address}

    try:
        logger.info(f"Updating IP Set to: {new_addresses}")

        wafv2.update_ip_set(
            Name=IP_SET_NAME,
            Scope=WAF_SCOPE,
            Id=IP_SET_ID,
            Addresses=list(new_addresses),
            LockToken=lock_token
        )

        logger.info("✅ IP Set updated successfully")
        return True

    except wafv2.exceptions.WAFOptimisticLockException:
        logger.warning("Optimistic lock exception. IP Set was modified by another process.")
        raise IPUpdaterError("IP Set was modified concurrently. Retry needed.")

    except Exception as e:
        logger.error(f"Failed to update IP Set: {e}")
        raise IPUpdaterError(f"Failed to update IP Set: {e}")


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler function.

    Args:
        event: Lambda event
        context: Lambda context

    Returns:
        Response dictionary with status and details
    """
    try:
        logger.info("Starting IP Set update check")

        # Validate environment configuration
        if not IP_SET_ID:
            raise IPUpdaterError("IP_SET_ID environment variable is not set")

        # Get current public IP
        current_ip = get_current_public_ip()

        # Get current IP Set configuration
        ip_set = get_ip_set()

        # Update if needed
        updated = update_ip_set(
            current_ip,
            ip_set['addresses'],
            ip_set['lock_token']
        )

        response = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'updated': updated,
                'current_ip': current_ip,
                'previous_ips': list(ip_set['addresses']),
                'ip_set_name': IP_SET_NAME,
                'ip_set_id': IP_SET_ID
            })
        }

        logger.info(f"Execution complete: {response}")
        return response

    except IPUpdaterError as e:
        logger.error(f"IP updater error: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'status': 'error',
                'error': str(e)
            })
        }

    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'status': 'error',
                'error': f"Unexpected error: {str(e)}"
            })
        }


# For local testing
if __name__ == "__main__":
    # Mock event and context for local testing
    test_event = {}
    test_context = None

    result = lambda_handler(test_event, test_context)
    print(json.dumps(result, indent=2))
