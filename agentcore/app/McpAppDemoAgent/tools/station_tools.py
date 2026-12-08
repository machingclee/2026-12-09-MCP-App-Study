"""Strands Agent tool definitions sharing the exact same domain data as mcp_main.py."""

from __future__ import annotations

from strands import tool

from tools.station_data import search_stations_data


@tool
def search_stations(query: str = "") -> dict:
    """Search HKEV EV charging stations by district, protocol, status, or power.

    Args:
        query: Search keywords such as 'OCPP', 'OCPI', 'Kowloon', 'maintenance', or '' for all.
    """
    return search_stations_data(query)


tools = [search_stations]
