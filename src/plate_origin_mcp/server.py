"""MCP Server for Plate Origin Platform API."""

import asyncio
import json
import os
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.server.sse import SseServerTransport
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.responses import JSONResponse
from mcp.types import (
    Tool,
    TextContent,
    CallToolResult,
)

from .client import PlateClient, PlateAPIError, _request_token
from .config import settings


# Initialize MCP server
server = Server("plate-mcp")

# Global client instance
_client: PlateClient | None = None


def get_client() -> PlateClient:
    """Get or create the Plate API client."""
    global _client
    if _client is None:
        _client = PlateClient(
            base_url=settings.plate_api_url,
            timeout=settings.request_timeout
        )
    return _client


def format_response(data: Any) -> str:
    """Format response data as JSON string."""
    return json.dumps(data, indent=2, default=str)


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List all available tools for interacting with Plate API."""
    return [
        # Health
        Tool(
            name="plate_health_check",
            description="Check if the Plate service is healthy and running",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        
        # Platforms - List
        Tool(
            name="plate_list_platforms",
            description="Get a list of all platforms with their details including name, type, cloud provider, region, status, and configuration",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        
        # Platforms - Get
        Tool(
            name="plate_get_platform",
            description="Get detailed information about a specific platform by its ID",
            inputSchema={
                "type": "object",
                "properties": {
                    "platform_id": {
                        "type": "string",
                        "description": "The unique identifier of the platform"
                    }
                },
                "required": ["platform_id"]
            }
        ),
        
        # Platforms - Create
        Tool(
            name="plate_create_platform",
            description="Create a new platform. This will push manifests to the GitOps repository for provisioning.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Name of the platform"
                    },
                    "description": {
                        "type": "string",
                        "description": "Description of the platform"
                    },
                    "type": {
                        "type": "string",
                        "description": "Type of platform (e.g., 'eks', 'aks', 'gke')"
                    },
                    "cloud_provider": {
                        "type": "string",
                        "description": "Cloud provider (e.g., 'aws', 'azure', 'gcp')"
                    },
                    "region": {
                        "type": "string",
                        "description": "Cloud region for the platform"
                    },
                    "vpc_id": {
                        "type": "string",
                        "description": "VPC ID for the platform"
                    },
                    "vpc_cidr": {
                        "type": "string",
                        "description": "VPC CIDR block"
                    },
                    "subnets": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string"},
                                "cidr": {"type": "string"},
                                "type": {"type": "string"},
                                "az": {"type": "string"}
                            }
                        },
                        "description": "List of subnets for the platform"
                    },
                    "cluster_name": {
                        "type": "string",
                        "description": "Name of the Kubernetes cluster"
                    },
                    "k8s_version": {
                        "type": "string",
                        "description": "Kubernetes version"
                    },
                    "instance_type": {
                        "type": "string",
                        "description": "Instance type for worker nodes"
                    },
                    "min_nodes": {
                        "type": "integer",
                        "description": "Minimum number of nodes"
                    },
                    "max_nodes": {
                        "type": "integer",
                        "description": "Maximum number of nodes"
                    },
                    "tags": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "key": {"type": "string"},
                                "value": {"type": "string"}
                            }
                        },
                        "description": "Tags to apply to the platform resources"
                    },
                    "envs": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Environment names for the platform"
                    }
                },
                "required": ["name", "description", "type", "cloud_provider", "region", 
                            "vpc_id", "vpc_cidr", "subnets", "cluster_name", "k8s_version",
                            "instance_type", "min_nodes", "max_nodes", "tags", "envs"]
            }
        ),
        
        # Platforms - Update
        Tool(
            name="plate_update_platform",
            description="Update an existing platform configuration (e.g., scaling, Kubernetes version)",
            inputSchema={
                "type": "object",
                "properties": {
                    "platform_id": {
                        "type": "string",
                        "description": "The unique identifier of the platform to update"
                    },
                    "instance_type": {
                        "type": "string",
                        "description": "New instance type for worker nodes"
                    },
                    "k8s_version": {
                        "type": "string",
                        "description": "New Kubernetes version"
                    },
                    "min_nodes": {
                        "type": "integer",
                        "description": "New minimum number of nodes"
                    },
                    "max_nodes": {
                        "type": "integer",
                        "description": "New maximum number of nodes"
                    },
                    "status": {
                        "type": "string",
                        "description": "New status for the platform"
                    }
                },
                "required": ["platform_id"]
            }
        ),
        
        # Platforms - Delete
        Tool(
            name="plate_delete_platform",
            description="Delete a platform and remove its manifests from the GitOps repository",
            inputSchema={
                "type": "object",
                "properties": {
                    "platform_id": {
                        "type": "string",
                        "description": "The unique identifier of the platform to delete"
                    }
                },
                "required": ["platform_id"]
            }
        ),
        
        # Platform Status - List All
        Tool(
            name="plate_list_platform_statuses",
            description="Get status information for all platforms including GitOps sync status, ArgoCD status, Crossplane status, and cluster status",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        
        # Platform Status - Get by ID
        Tool(
            name="plate_get_platform_status",
            description="Get detailed provisioning status and events for a specific platform by ID",
            inputSchema={
                "type": "object",
                "properties": {
                    "platform_id": {
                        "type": "string",
                        "description": "The unique identifier of the platform"
                    }
                },
                "required": ["platform_id"]
            }
        ),
        
        # Platform Status - Get by Name
        Tool(
            name="plate_get_platform_status_by_name",
            description="Get detailed provisioning status and events for a specific platform by name",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "The name of the platform"
                    }
                },
                "required": ["name"]
            }
        ),
        
        # Cloud Providers
        Tool(
            name="plate_get_cloud_providers",
            description="Get the list of supported cloud providers with their platform types, regions, and configuration options",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        
        # Statistics
        Tool(
            name="plate_get_stats",
            description="Get platform statistics including total count, healthy/pending/failed counts, and breakdowns by cloud provider, type, and region",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        
        # GitOps Settings - Get
        Tool(
            name="plate_get_gitops_settings",
            description="Get the global GitOps configuration including repository URL, branch, and base path",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        
        # GitOps Settings - Update
        Tool(
            name="plate_update_gitops_settings",
            description="Update the global GitOps configuration (repository URL, branch, base path)",
            inputSchema={
                "type": "object",
                "properties": {
                    "repo_url": {
                        "type": "string",
                        "description": "Git repository URL for GitOps manifests"
                    },
                    "branch": {
                        "type": "string",
                        "description": "Git branch to use"
                    },
                    "base_path": {
                        "type": "string",
                        "description": "Base path within the repository for manifests"
                    }
                },
                "required": ["repo_url", "branch", "base_path"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> CallToolResult:
    """Handle tool execution requests."""
    client = get_client()

    api_token = arguments.pop('_api_token', None)
    token_ctx = _request_token.set(api_token)

    try:
        result: dict[str, Any] = {}
        
        # Health
        if name == "plate_health_check":
            result = await client.health_check()
        
        # Platforms
        elif name == "plate_list_platforms":
            result = await client.list_platforms()
        
        elif name == "plate_get_platform":
            result = await client.get_platform(arguments["platform_id"])
        
        elif name == "plate_create_platform":
            platform_data = {
                "name": arguments["name"],
                "description": arguments["description"],
                "type": arguments["type"],
                "cloud_provider": arguments["cloud_provider"],
                "region": arguments["region"],
                "vpc_id": arguments["vpc_id"],
                "vpc_cidr": arguments["vpc_cidr"],
                "subnets": arguments.get("subnets", []),
                "cluster_name": arguments["cluster_name"],
                "k8s_version": arguments["k8s_version"],
                "instance_type": arguments["instance_type"],
                "min_nodes": arguments["min_nodes"],
                "max_nodes": arguments["max_nodes"],
                "tags": arguments.get("tags", []),
                "envs": arguments.get("envs", [])
            }
            result = await client.create_platform(platform_data)
        
        elif name == "plate_update_platform":
            platform_id = arguments.pop("platform_id")
            update_data = {k: v for k, v in arguments.items() if v is not None}
            result = await client.update_platform(platform_id, update_data)
        
        elif name == "plate_delete_platform":
            result = await client.delete_platform(arguments["platform_id"])
        
        # Platform Status
        elif name == "plate_list_platform_statuses":
            result = await client.list_platform_statuses()
        
        elif name == "plate_get_platform_status":
            result = await client.get_platform_status(arguments["platform_id"])
        
        elif name == "plate_get_platform_status_by_name":
            result = await client.get_platform_status_by_name(arguments["name"])
        
        # Cloud Providers
        elif name == "plate_get_cloud_providers":
            result = await client.get_cloud_providers()
        
        # Statistics
        elif name == "plate_get_stats":
            result = await client.get_stats()
        
        # GitOps Settings
        elif name == "plate_get_gitops_settings":
            result = await client.get_gitops_settings()
        
        elif name == "plate_update_gitops_settings":
            settings = {
                "repo_url": arguments["repo_url"],
                "branch": arguments["branch"],
                "base_path": arguments["base_path"]
            }
            result = await client.update_gitops_settings(settings)
        
        else:
            return CallToolResult(
                content=[TextContent(type="text", text=f"Unknown tool: {name}")],
                isError=True
            )
        
        return CallToolResult(
            content=[TextContent(type="text", text=format_response(result))]
        )
    
    except PlateAPIError as e:
        return CallToolResult(
            content=[TextContent(
                type="text",
                text=f"API Error ({e.status_code}): {e.title}\n{e.detail}"
            )],
            isError=True
        )

    except Exception as e:
        return CallToolResult(
            content=[TextContent(type="text", text=f"Error: {str(e)}")],
            isError=True
        )

    finally:
        _request_token.reset(token_ctx)


async def run_server():
    """Run the MCP server in stdio mode."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


async def run_sse_server(host: str = "0.0.0.0", port: int = 8091):
    """Run the MCP server in SSE mode for Kubernetes deployment."""
    import uvicorn
    
    sse = SseServerTransport("/messages/")
    
    async def handle_sse(request):
        async with sse.connect_sse(
            request.scope, request.receive, request._send
        ) as streams:
            await server.run(
                streams[0], streams[1], server.create_initialization_options()
            )
    
    async def health_check(request):
        return JSONResponse({"status": "healthy", "service": "plate-origin-mcp"})
    
    starlette_app = Starlette(
        debug=settings.debug,
        routes=[
            Route("/health", health_check),
            Route("/sse", handle_sse),
        ],
    )

    async def app(scope, receive, send):
        if scope["type"] == "http" and scope["path"].startswith("/messages"):
            await sse.handle_post_message(scope, receive, send)
        else:
            await starlette_app(scope, receive, send)

    config = uvicorn.Config(app, host=host, port=port, log_level="info")
    server_instance = uvicorn.Server(config)
    await server_instance.serve()


def main():
    """Main entry point."""
    # Check if running in SSE mode (for Kubernetes)
    transport_mode = os.getenv("MCP_TRANSPORT", "stdio")
    
    if transport_mode == "sse":
        host = os.getenv("MCP_HOST", "0.0.0.0")
        port = int(os.getenv("MCP_PORT", "8091"))
        asyncio.run(run_sse_server(host, port))
    else:
        asyncio.run(run_server())


if __name__ == "__main__":
    main()
