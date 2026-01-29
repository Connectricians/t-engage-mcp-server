"""
TradeEngage MCP Server - Partner Matching & Viral Growth Engine

This MCP server exposes tools for:
- Finding referral partners based on geography and services
- Expanding search radius for no-route scenarios
- Triggering referral invitations

Deploy to: Railway, Render, Fly.io, or run locally
"""

import os
import json
import math
from datetime import datetime
from typing import Optional
from fastmcp import FastMCP

# Initialize MCP server
mcp = FastMCP("TradeEngage Partner Matching")

# Sample database of home service companies (in production, this would be PostgreSQL)
# This simulates TradeEngage's 750K company records
SAMPLE_COMPANIES = [
    {
        "company_id": "fastflow-plumbing",
        "company_name": "FastFlow Plumbing",
        "services": ["plumbing", "drain_cleaning", "water_heaters", "sewer_repair"],
        "city": "Fort Lauderdale",
        "state": "FL",
        "zip": "33301",
        "lat": 26.1224,
        "lng": -80.1373,
        "google_rating": 4.7,
        "review_count": 289,
        "active": True
    },
    {
        "company_id": "bright-spark-electric",
        "company_name": "Bright Spark Electric",
        "services": ["electrical", "panel_upgrades", "ev_charging", "generators"],
        "city": "Miami",
        "state": "FL",
        "zip": "33125",
        "lat": 25.7617,
        "lng": -80.1918,
        "google_rating": 4.9,
        "review_count": 412,
        "active": True
    },
    {
        "company_id": "sunshine-roofing",
        "company_name": "Sunshine Roofing Co",
        "services": ["roofing", "gutters", "skylights", "roof_repair"],
        "city": "Miami",
        "state": "FL",
        "zip": "33130",
        "lat": 25.7650,
        "lng": -80.1936,
        "google_rating": 4.6,
        "review_count": 198,
        "active": True
    },
    {
        "company_id": "cool-breeze-hvac",
        "company_name": "Cool Breeze HVAC",
        "services": ["hvac", "heating", "cooling", "duct_cleaning"],
        "city": "Coral Gables",
        "state": "FL",
        "zip": "33134",
        "lat": 25.7215,
        "lng": -80.2684,
        "google_rating": 4.8,
        "review_count": 356,
        "active": True
    },
    {
        "company_id": "rapid-response-plumbing",
        "company_name": "Rapid Response Plumbing",
        "services": ["plumbing", "emergency_repair", "leak_detection"],
        "city": "Hollywood",
        "state": "FL",
        "zip": "33020",
        "lat": 26.0112,
        "lng": -80.1495,
        "google_rating": 4.5,
        "review_count": 178,
        "active": True
    },
    {
        "company_id": "powerhouse-electric",
        "company_name": "Powerhouse Electric Inc",
        "services": ["electrical", "commercial_electrical", "lighting"],
        "city": "Hialeah",
        "state": "FL",
        "zip": "33010",
        "lat": 25.8576,
        "lng": -80.2781,
        "google_rating": 4.4,
        "review_count": 145,
        "active": True
    },
    {
        "company_id": "tampa-hvac-pros",
        "company_name": "Tampa HVAC Pros",
        "services": ["hvac", "heating", "cooling", "indoor_air_quality"],
        "city": "Tampa",
        "state": "FL",
        "zip": "33602",
        "lat": 27.9506,
        "lng": -82.4572,
        "google_rating": 4.7,
        "review_count": 423,
        "active": True
    },
    {
        "company_id": "orlando-master-plumbers",
        "company_name": "Orlando Master Plumbers",
        "services": ["plumbing", "water_heaters", "repiping", "drain_cleaning"],
        "city": "Orlando",
        "state": "FL",
        "zip": "32801",
        "lat": 28.5383,
        "lng": -81.3792,
        "google_rating": 4.6,
        "review_count": 267,
        "active": True
    },
    {
        "company_id": "jacksonville-electric",
        "company_name": "Jacksonville Electric Services",
        "services": ["electrical", "panel_upgrades", "whole_home_rewiring"],
        "city": "Jacksonville",
        "state": "FL",
        "zip": "32202",
        "lat": 30.3322,
        "lng": -81.6557,
        "google_rating": 4.5,
        "review_count": 189,
        "active": True
    },
    {
        "company_id": "palm-beach-cooling",
        "company_name": "Palm Beach Cooling & Heating",
        "services": ["hvac", "cooling", "heating", "maintenance"],
        "city": "West Palm Beach",
        "state": "FL",
        "zip": "33401",
        "lat": 26.7153,
        "lng": -80.0534,
        "google_rating": 4.8,
        "review_count": 312,
        "active": True
    }
]

# City coordinates for distance calculation
CITY_COORDS = {
    "miami": (25.7617, -80.1918),
    "fort lauderdale": (26.1224, -80.1373),
    "tampa": (27.9506, -82.4572),
    "orlando": (28.5383, -81.3792),
    "jacksonville": (30.3322, -81.6557),
    "west palm beach": (26.7153, -80.0534),
    "coral gables": (25.7215, -80.2684),
    "hollywood": (26.0112, -80.1495),
    "hialeah": (25.8576, -80.2781),
}


def haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate distance in miles between two coordinates"""
    R = 3959  # Earth's radius in miles

    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lng = math.radians(lng2 - lng1)

    a = math.sin(delta_lat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lng/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

    return R * c


def get_city_coords(city: str, state: str) -> tuple:
    """Get coordinates for a city"""
    city_key = city.lower()
    if city_key in CITY_COORDS:
        return CITY_COORDS[city_key]
    # Default to Miami if city not found
    return CITY_COORDS["miami"]


def calculate_match_score(company: dict, exclude_services: list, distance: float) -> int:
    """Calculate match score based on various factors"""
    score = 100

    # Penalize for distance (max -30 points)
    distance_penalty = min(30, distance * 0.6)
    score -= distance_penalty

    # Bonus for high ratings (+10 max)
    if company["google_rating"] >= 4.5:
        score += (company["google_rating"] - 4.0) * 20

    # Bonus for review count (+10 max)
    if company["review_count"] >= 200:
        score += min(10, company["review_count"] / 50)

    # Check service complementarity
    overlapping = set(company["services"]) & set(exclude_services)
    if overlapping:
        score -= len(overlapping) * 15  # Penalize overlap

    return max(0, min(100, int(score)))


def generate_match_reasons(company: dict, distance: float, exclude_services: list) -> list:
    """Generate human-readable match reasons"""
    reasons = []

    # Service complementarity
    overlapping = set(company["services"]) & set(exclude_services)
    if not overlapping:
        reasons.append("Complementary services (no overlap)")

    # Distance
    if distance < 10:
        reasons.append(f"Very close proximity ({distance:.1f} miles)")
    elif distance < 25:
        reasons.append(f"Nearby location ({distance:.1f} miles)")
    else:
        reasons.append(f"Within expanded radius ({distance:.1f} miles)")

    # Ratings
    if company["google_rating"] >= 4.7:
        reasons.append(f"Excellent reputation ({company['google_rating']} stars)")
    elif company["google_rating"] >= 4.5:
        reasons.append(f"Strong reputation ({company['google_rating']} stars)")

    # Reviews
    if company["review_count"] >= 300:
        reasons.append(f"Well-established ({company['review_count']}+ reviews)")

    return reasons


@mcp.tool()
def find_referral_partners(
    company_id: str,
    service_types: list[str],
    city: str,
    state: str,
    zip_code: str = "",
    radius_miles: int = 25,
    exclude_services: list[str] = None,
    min_rating: float = 3.5,
    max_results: int = 10
) -> dict:
    """
    Find potential referral partners for a company based on location and services.

    This is the core matching algorithm that TradeEngage uses to connect
    home service companies for cross-referrals.

    Args:
        company_id: Unique identifier of the company seeking partners
        service_types: Services offered by the requesting company
        city: City location
        state: State (e.g., "FL")
        zip_code: ZIP code (optional, for more precise matching)
        radius_miles: Search radius in miles (default 25)
        exclude_services: Services to exclude from matches (usually same as service_types)
        min_rating: Minimum Google rating for partners
        max_results: Maximum number of partners to return

    Returns:
        Dictionary with matched partners and routing metrics
    """
    if exclude_services is None:
        exclude_services = service_types

    # Get coordinates for the requesting company's location
    source_lat, source_lng = get_city_coords(city, state)

    partners = []

    for company in SAMPLE_COMPANIES:
        # Skip if same company
        if company["company_id"] == company_id.lower().replace(" ", "-"):
            continue

        # Skip if below rating threshold
        if company["google_rating"] < min_rating:
            continue

        # Skip if not active
        if not company.get("active", True):
            continue

        # Calculate distance
        distance = haversine_distance(
            source_lat, source_lng,
            company["lat"], company["lng"]
        )

        # Skip if outside radius
        if distance > radius_miles:
            continue

        # Skip if all services overlap (no referral value)
        if set(company["services"]).issubset(set(exclude_services)):
            continue

        # Calculate match score
        match_score = calculate_match_score(company, exclude_services, distance)

        # Generate reasons
        reasons = generate_match_reasons(company, distance, exclude_services)

        partners.append({
            "company_id": company["company_id"],
            "company_name": company["company_name"],
            "services": company["services"],
            "city": company["city"],
            "state": company["state"],
            "distance_miles": round(distance, 1),
            "google_rating": company["google_rating"],
            "review_count": company["review_count"],
            "match_score": match_score,
            "match_reasons": reasons
        })

    # Sort by match score (descending)
    partners.sort(key=lambda x: x["match_score"], reverse=True)

    # Limit results
    partners = partners[:max_results]

    # Calculate routing status
    routing_status = "success" if len(partners) >= 2 else "limited" if len(partners) == 1 else "no_route"

    return {
        "partners": partners,
        "total_matches": len(partners),
        "routing_status": routing_status,
        "search_parameters": {
            "radius_miles": radius_miles,
            "excluded_services": exclude_services,
            "min_rating": min_rating,
            "source_location": f"{city}, {state}"
        },
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@mcp.tool()
def expand_search_radius(
    company_id: str,
    original_radius: int,
    expanded_radius: int,
    city: str,
    state: str,
    include_adjacent_states: bool = False,
    relax_service_match: bool = False
) -> dict:
    """
    Expand search radius when initial partner matching yields insufficient results.

    This tool addresses the 31.5% no-route problem by progressively expanding
    the search criteria to find viable referral partners.

    Args:
        company_id: Company that needs expanded matching
        original_radius: Original search radius that yielded no/few results
        expanded_radius: New expanded radius to search
        city: City location
        state: State
        include_adjacent_states: Whether to search neighboring states
        relax_service_match: Whether to allow partial service overlap

    Returns:
        Dictionary with additional partners found in expanded radius
    """
    # Get base coordinates
    source_lat, source_lng = get_city_coords(city, state)

    additional_partners = []

    # Adjacent states for Florida
    adjacent_states = ["GA", "AL"] if state == "FL" and include_adjacent_states else []
    states_to_search = [state] + adjacent_states

    for company in SAMPLE_COMPANIES:
        if company["company_id"] == company_id.lower().replace(" ", "-"):
            continue

        if company["state"] not in states_to_search:
            continue

        distance = haversine_distance(
            source_lat, source_lng,
            company["lat"], company["lng"]
        )

        # Only include companies in the expanded zone (outside original, inside expanded)
        if distance <= original_radius or distance > expanded_radius:
            continue

        match_score = calculate_match_score(company, [], distance)

        additional_partners.append({
            "company_id": company["company_id"],
            "company_name": company["company_name"],
            "services": company["services"],
            "city": company["city"],
            "state": company["state"],
            "distance_miles": round(distance, 1),
            "match_score": match_score,
            "found_in_expansion": True
        })

    additional_partners.sort(key=lambda x: x["match_score"], reverse=True)

    return {
        "expanded": True,
        "original_radius": original_radius,
        "new_radius": expanded_radius,
        "additional_partners": additional_partners,
        "total_in_expanded": len(additional_partners),
        "states_searched": states_to_search,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@mcp.tool()
def trigger_referral_invitation(
    company_id: str,
    company_email: str,
    service_types: list[str],
    city: str,
    state: str,
    viral_potential: int,
    suggested_invites: int = 3
) -> dict:
    """
    Trigger the referral invitation flow to amplify viral growth.

    When a company signs up, this tool initiates the invitation sequence
    that drives TradeEngage's 2:1 viral coefficient.

    Args:
        company_id: Newly signed up company
        company_email: Contact email for the company
        service_types: Services they offer
        city: Location city
        state: Location state
        viral_potential: AI-scored viral potential (0-100)
        suggested_invites: Number of invites to suggest (based on viral potential)

    Returns:
        Dictionary with invitation configuration and tracking
    """
    # Determine invitation tier based on viral potential
    if viral_potential >= 75:
        invitation_tier = "high_touch"
        email_sequence = "personalized_warm"
        incentive_level = "premium"
    elif viral_potential >= 50:
        invitation_tier = "standard"
        email_sequence = "standard_onboarding"
        incentive_level = "standard"
    else:
        invitation_tier = "light_touch"
        email_sequence = "basic_intro"
        incentive_level = "basic"

    # Calculate suggested partner types to invite
    complementary_services = []
    if "hvac" in service_types:
        complementary_services.extend(["plumbing", "electrical", "roofing"])
    if "plumbing" in service_types:
        complementary_services.extend(["hvac", "electrical", "drain_cleaning"])
    if "electrical" in service_types:
        complementary_services.extend(["hvac", "plumbing", "solar"])

    # Remove duplicates and own services
    complementary_services = list(set(complementary_services) - set(service_types))

    return {
        "invitations_triggered": suggested_invites,
        "company_id": company_id,
        "invitation_tier": invitation_tier,
        "email_sequence": email_sequence,
        "incentive_level": incentive_level,
        "complementary_services_to_target": complementary_services[:3],
        "estimated_conversion_rate": 0.15 if viral_potential >= 75 else 0.08,
        "expected_referrals": round(suggested_invites * (0.15 if viral_potential >= 75 else 0.08), 1),
        "scheduled_at": datetime.utcnow().isoformat() + "Z",
        "tracking_id": f"inv_{company_id}_{int(datetime.utcnow().timestamp())}"
    }


@mcp.tool()
def get_routing_analytics(
    time_period: str = "30d"
) -> dict:
    """
    Get analytics on routing performance.

    Useful for monitoring the no-route rate and viral metrics.

    Args:
        time_period: Time period for analytics (7d, 30d, 90d)

    Returns:
        Dictionary with routing and viral analytics
    """
    # Mock analytics (in production, this would query the database)
    return {
        "time_period": time_period,
        "routing_metrics": {
            "total_routing_requests": 1247,
            "successful_routes": 867,
            "no_route_initial": 380,
            "rescued_by_expansion": 298,
            "final_no_route": 82,
            "route_success_rate": 0.934,  # 93.4% after expansion
            "initial_success_rate": 0.695,  # 69.5% before expansion
            "improvement_from_expansion": 0.239  # +23.9%
        },
        "viral_metrics": {
            "total_signups": 156,
            "referral_signups": 89,
            "direct_signups": 67,
            "viral_coefficient": 2.1,
            "avg_referrals_per_company": 1.3,
            "invitation_conversion_rate": 0.12
        },
        "top_performing_regions": [
            {"city": "Miami", "state": "FL", "signups": 45, "viral_coefficient": 2.4},
            {"city": "Tampa", "state": "FL", "signups": 28, "viral_coefficient": 2.1},
            {"city": "Orlando", "state": "FL", "signups": 22, "viral_coefficient": 1.9}
        ],
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


if __name__ == "__main__":
    # Run the MCP server
    mcp.run()
