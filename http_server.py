"""
HTTP wrapper for the TradeEngage MCP Server

This allows the MCP tools to be called via standard HTTP POST requests
from n8n or any other automation platform.

Run with: uvicorn http_server:app --host 0.0.0.0 --port 8000
"""

import os
import json
from typing import Any
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Import the MCP server tools
from server import (
    find_referral_partners,
    expand_search_radius,
    trigger_referral_invitation,
    get_routing_analytics
)

app = FastAPI(
    title="TradeEngage MCP HTTP API",
    description="HTTP interface for TradeEngage partner matching and viral growth tools",
    version="1.0.0"
)

# CORS for n8n access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class MCPRequest(BaseModel):
    """Standard MCP-style request format"""
    jsonrpc: str = "2.0"
    method: str = "tools/call"
    params: dict
    id: str = "1"


class FindPartnersRequest(BaseModel):
    """Direct request format for find_referral_partners"""
    company_id: str
    service_types: list[str]
    city: str
    state: str
    zip_code: str = ""
    radius_miles: int = 25
    exclude_services: list[str] = None
    min_rating: float = 3.5
    max_results: int = 10


class ExpandRadiusRequest(BaseModel):
    """Direct request format for expand_search_radius"""
    company_id: str
    original_radius: int
    expanded_radius: int
    city: str
    state: str
    include_adjacent_states: bool = False
    relax_service_match: bool = False


class TriggerInvitesRequest(BaseModel):
    """Direct request format for trigger_referral_invitation"""
    company_id: str
    company_email: str
    service_types: list[str]
    city: str
    state: str
    viral_potential: int
    suggested_invites: int = 3


@app.get("/")
async def root():
    """Health check and API info"""
    return {
        "service": "TradeEngage MCP HTTP API",
        "version": "1.0.0",
        "endpoints": [
            "/tools/find_referral_partners",
            "/tools/expand_search_radius",
            "/tools/trigger_referral_invitation",
            "/tools/get_routing_analytics",
            "/mcp (JSON-RPC style)"
        ]
    }


@app.post("/mcp")
async def mcp_endpoint(request: MCPRequest):
    """
    JSON-RPC 2.0 style MCP endpoint
    Compatible with MCP Client Tool node in n8n
    """
    try:
        tool_name = request.params.get("name", "")
        arguments = request.params.get("arguments", {})

        if tool_name == "find_referral_partners":
            result = find_referral_partners(**arguments)
        elif tool_name == "expand_search_radius":
            result = expand_search_radius(**arguments)
        elif tool_name == "trigger_referral_invitation":
            result = trigger_referral_invitation(**arguments)
        elif tool_name == "get_routing_analytics":
            result = get_routing_analytics(**arguments)
        else:
            raise HTTPException(status_code=400, detail=f"Unknown tool: {tool_name}")

        return {
            "jsonrpc": "2.0",
            "result": result,
            "id": request.id
        }

    except Exception as e:
        return {
            "jsonrpc": "2.0",
            "error": {
                "code": -32000,
                "message": str(e)
            },
            "id": request.id
        }


@app.post("/tools/find_referral_partners")
async def api_find_partners(request: FindPartnersRequest):
    """Direct HTTP endpoint for partner matching"""
    try:
        result = find_referral_partners(
            company_id=request.company_id,
            service_types=request.service_types,
            city=request.city,
            state=request.state,
            zip_code=request.zip_code,
            radius_miles=request.radius_miles,
            exclude_services=request.exclude_services,
            min_rating=request.min_rating,
            max_results=request.max_results
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/expand_search_radius")
async def api_expand_radius(request: ExpandRadiusRequest):
    """Direct HTTP endpoint for radius expansion"""
    try:
        result = expand_search_radius(
            company_id=request.company_id,
            original_radius=request.original_radius,
            expanded_radius=request.expanded_radius,
            city=request.city,
            state=request.state,
            include_adjacent_states=request.include_adjacent_states,
            relax_service_match=request.relax_service_match
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/trigger_referral_invitation")
async def api_trigger_invites(request: TriggerInvitesRequest):
    """Direct HTTP endpoint for triggering invitations"""
    try:
        result = trigger_referral_invitation(
            company_id=request.company_id,
            company_email=request.company_email,
            service_types=request.service_types,
            city=request.city,
            state=request.state,
            viral_potential=request.viral_potential,
            suggested_invites=request.suggested_invites
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tools/get_routing_analytics")
async def api_get_analytics(time_period: str = "30d"):
    """Direct HTTP endpoint for analytics"""
    try:
        result = get_routing_analytics(time_period=time_period)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
