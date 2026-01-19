import os
import logging
import requests
from typing import Optional, Dict, Any
from functools import lru_cache

logger = logging.getLogger(__name__)

IPGEOLOCATION_API_URL = "https://api.ipgeolocation.io/ipgeo"
IPGEOLOCATION_API_KEY = os.getenv("IPGEOLOCATION_API_KEY")


@lru_cache(maxsize=100)
def get_ip_geolocation(ip_address: str) -> Optional[Dict[str, Any]]:
    """
    Fetch geolocation data for a given IP address using ipgeolocation.io API.
    
    Args:
        ip_address: The IP address to lookup
        
    Returns:
        Dictionary containing geolocation data or None if the request fails
    """
    if not IPGEOLOCATION_API_KEY:
        logger.error("IPGEOLOCATION_API_KEY environment variable is not set")
        return None
    
    # Skip private/local IPs
    if ip_address.startswith(('127.', '192.168.', '10.', '172.')):
        logger.info(f"Skipping private IP address: {ip_address}")
        return None
    
    try:
        params = {
            "apiKey": IPGEOLOCATION_API_KEY,
            "ip": ip_address,
            "fields": "geo,time_zone,isp,security"
        }
        
        response = requests.get(IPGEOLOCATION_API_URL, params=params, timeout=5)
        response.raise_for_status()
        
        data = response.json()
        logger.info(f"Successfully fetched geolocation data for IP: {ip_address}")
        
        return data
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching geolocation data for IP {ip_address}: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error in get_ip_geolocation: {e}")
        return None


def enrich_ip_data(ip_address: str) -> Dict[str, Any]:
    """
    Enrich IP data with geolocation information and return in a structured format.
    
    Args:
        ip_address: The IP address to enrich
        
    Returns:
        Dictionary with enriched IP data
    """
    geo_data = get_ip_geolocation(ip_address)
    
    if not geo_data:
        # Return minimal data if geolocation fails
        return {
            "ip": ip_address,
            "city": "Unknown",
            "state": "Unknown",
            "country": "Unknown",
            "country_code": "XX",
            "continent": "Unknown",
            "latitude": 0.0,
            "longitude": 0.0,
            "isp": "Unknown",
            "organization": "Unknown",
            "timezone": "UTC",
            "is_proxy": False,
            "is_vpn": False,
            "is_tor": False,
            "is_datacenter": False
        }
    
    # Extract security/privacy information
    security = geo_data.get("security", {})
    
    return {
        "ip": ip_address,
        "city": geo_data.get("city", "Unknown"),
        "state": geo_data.get("state_prov", "Unknown"),
        "country": geo_data.get("country_name", "Unknown"),
        "country_code": geo_data.get("country_code2", "XX"),
        "continent": geo_data.get("continent_name", "Unknown"),
        "latitude": float(geo_data.get("latitude", 0.0)),
        "longitude": float(geo_data.get("longitude", 0.0)),
        "isp": geo_data.get("isp", "Unknown"),
        "organization": geo_data.get("organization", geo_data.get("isp", "Unknown")),
        "timezone": geo_data.get("time_zone", {}).get("name", "UTC"),
        "is_proxy": security.get("is_proxy", False),
        "is_vpn": security.get("is_vpn", False),
        "is_tor": security.get("is_tor", False),
        "is_datacenter": security.get("is_hosting", False)
    }
