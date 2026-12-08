"""Shared EV charger station data and app-only tool logic used by BOTH main.py and mcp_main.py."""

from __future__ import annotations

from typing import Any

APP_URI = "ui://hkev-demo/station-explorer.html"
APP_MIME_TYPE = "text/html;profile=mcp-app"

STATIONS: list[dict[str, Any]] = [
    {
        "station_id": "HKEV-KLN-001",
        "name": "Kowloon Bay SuperHub Bay A",
        "district": "Kowloon Bay",
        "protocol": "OCPP 2.0.1",
        "power_kw": 180,
        "status": "ONLINE",
        "tags": ["DC-Fast", "OCPP-2.0.1", "CCS2", "Public"],
        "doc_url": "https://openchargealliance.org/protocols/open-charge-point-protocol/",
        "summary": "Dual-gun 180 kW CCS2 DC fast charger running OCPP 2.0.1 with ISO 15118 Plug and Charge enabled.",
        "detail_markdown": (
            "# Kowloon Bay SuperHub Bay A (HKEV-KLN-001)\n\n"
            "- Hardware: 180 kW Split DC Rectifier Cabinet\n"
            "- Firmware: v4.12.3-ocpp201\n"
            "- Connectors: 2x CCS2 (Liquid Cooled)\n"
            "- Security Profile: TLS 1.3 Mutual Auth (Profile 3)\n"
            "- Meter Values Interval: 30s (Energy.Active.Import.Register, Power.Active.Import, SoC)\n\n"
            "## Diagnostic Notes\n"
            "Heartbeat latency averaged 14 ms over the last 24 hours. Dynamic load balancing is capped at 160 kW during peak tariff windows."
        ),
    },
    {
        "station_id": "HKEV-HKI-014",
        "name": "Admiralty Tower B2 Fast Charge",
        "district": "Admiralty",
        "protocol": "OCPP 1.6J",
        "power_kw": 60,
        "status": "CHARGING",
        "tags": ["DC-Fast", "OCPP-1.6J", "CCS2", "Commercial"],
        "doc_url": "https://openchargealliance.org/protocols/open-charge-point-protocol/",
        "summary": "60 kW commercial garage DC unit with active session monitoring and OCPI 2.2.1 roaming tariff sync.",
        "detail_markdown": (
            "# Admiralty Tower B2 Fast Charge (HKEV-HKI-014)\n\n"
            "- Hardware: 60 kW Wall-Mounted DC Box\n"
            "- Firmware: v2.8.1-ocpp16j\n"
            "- Connectors: 1x CCS2, 1x CHAdeMO\n"
            "- Roaming: OCPI 2.2.1 CDR push enabled\n\n"
            "## Diagnostic Notes\n"
            "Active transaction #88412 drawing 48.2 kW at 67% vehicle SoC. Smart charging profile limits ramp rate to 10 A/s."
        ),
    },
    {
        "station_id": "HKEV-NTW-007",
        "name": "Tsuen Wan Depot AC Cluster",
        "district": "Tsuen Wan",
        "protocol": "OCPI 2.2.1",
        "power_kw": 22,
        "status": "ONLINE",
        "tags": ["AC-Wallbox", "OCPI-2.2.1", "Type2", "Fleet"],
        "doc_url": "https://evroaming.org/ocpi-background/",
        "summary": "22 kW three-phase Type 2 AC fleet wallbox cluster integrated with OCPI 2.2.1 session and tariff modules.",
        "detail_markdown": (
            "# Tsuen Wan Depot AC Cluster (HKEV-NTW-007)\n\n"
            "- Hardware: 22 kW Three-Phase AC Wallbox (8 units)\n"
            "- Protocol Bridge: OCPP 2.0.1 to OCPI 2.2.1 EMSP Hub\n"
            "- Connectors: 8x Type 2 Socket\n"
            "- Tariff: Off-peak HKD 2.10/kWh (23:00-07:00)\n\n"
            "## Diagnostic Notes\n"
            "All 8 EVSE bays report Available. Local controller enforces a 120 A depot breaker ceiling."
        ),
    },
    {
        "station_id": "HKEV-STN-022",
        "name": "Sha Tin Science Park Bay C",
        "district": "Sha Tin",
        "protocol": "OCPP 2.0.1",
        "power_kw": 120,
        "status": "MAINTENANCE",
        "tags": ["DC-Fast", "OCPP-2.0.1", "CCS2", "Diagnostics"],
        "doc_url": "https://openchargealliance.org/protocols/open-charge-point-protocol/",
        "summary": "120 kW dual CCS2 station currently in scheduled firmware rollout and connector temperature sensor check.",
        "detail_markdown": (
            "# Sha Tin Science Park Bay C (HKEV-STN-022)\n\n"
            "- Hardware: 120 kW Integrated DC Dispenser\n"
            "- Firmware: Updating v4.11.0 -> v4.12.3-ocpp201\n"
            "- Connectors: 2x CCS2\n"
            "- Maintenance Ticket: OPS-2026-441\n\n"
            "## Diagnostic Notes\n"
            "Connector 2 thermal sensor drifted +4C under sustained 110 kW load. Scheduled replacement window ends at 18:00."
        ),
    },
]

BOOKMARKED_IDS: set[str] = set()


def search_stations_data(query: str = "") -> dict[str, Any]:
    """Return structured station summaries matching query."""
    needle = query.strip().lower()
    if not needle or needle in {"all", "*", "stations", "ev", "charger", "chargers"}:
        matched = list(STATIONS)
    else:
        tokens = [t for t in needle.replace(",", " ").split() if t]
        matched = []
        for station in STATIONS:
            haystack = " ".join(
                [
                    station["station_id"],
                    station["name"],
                    station["district"],
                    station["protocol"],
                    station["status"],
                    station["summary"],
                    " ".join(station["tags"]),
                ]
            ).lower()
            if any(tok in haystack for tok in tokens):
                matched.append(station)
        if not matched:
            matched = list(STATIONS)

    summaries = [
        {
            **{k: v for k, v in s.items() if k != "detail_markdown"},
            "bookmarked": s["station_id"] in BOOKMARKED_IDS,
        }
        for s in matched
    ]
    return {
        "query": query,
        "total_found": len(summaries),
        "stations": summaries,
    }


def get_station_detail_data(station_id: str) -> tuple[dict[str, Any], bool]:
    """Return full diagnostic markdown for one station (app-only tool payload)."""
    station = next((s for s in STATIONS if s["station_id"] == station_id), None)
    if not station:
        return {"station_id": station_id, "detail_markdown": "Station not found."}, True
    return {"station_id": station_id, "detail_markdown": station["detail_markdown"]}, False


def toggle_station_bookmark_data(station_id: str) -> dict[str, Any]:
    """Toggle server-side bookmark state for one station."""
    if station_id in BOOKMARKED_IDS:
        BOOKMARKED_IDS.remove(station_id)
        bookmarked = False
    else:
        BOOKMARKED_IDS.add(station_id)
        bookmarked = True
    return {"station_id": station_id, "bookmarked": bookmarked}
