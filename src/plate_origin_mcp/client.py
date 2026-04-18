"""HTTP client for Plate Origin API."""

import httpx
import asyncio
from contextvars import ContextVar
from datetime import datetime, timedelta
from typing import Any, Optional
from .config import settings
from pydantic import BaseModel

# Per-request user token — set by call_tool before each tool execution.
_request_token: ContextVar[Optional[str]] = ContextVar('_request_token', default=None)


class PlateAPIError(Exception):
    """Exception raised when Plate API returns an error."""
    
    def __init__(self, status_code: int, detail: str, title: str = "API Error"):
        self.status_code = status_code
        self.detail = detail
        self.title = title
        super().__init__(f"{title}: {detail}")


class PlateClient:
    """Client for interacting with the Plate Origin API."""
    
    def __init__(self, base_url: str = "http://localhost:8081", timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self._access_token = None
        self._token_expires_at = None
        
        # Base headers
        headers = {"Content-Type": "application/json"}
        
        # Add authentication headers if configured
        if settings.auth_enabled:
            if settings.api_key:
                headers["X-API-Key"] = settings.api_key
            elif settings.service_token:
                headers["Authorization"] = f"Bearer {settings.service_token}"
        
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=float(timeout),
            headers=headers
        )
    
    async def _get_oauth_token(self) -> str:
        """Get OAuth access token using client credentials flow."""
        if not settings.oauth_client_id or not settings.oauth_client_secret:
            raise ValueError("OAuth client credentials not configured")
        
        # Check if current token is still valid
        if (self._access_token and self._token_expires_at and 
            datetime.now() < self._token_expires_at - timedelta(minutes=5)):
            return self._access_token
        
        # Request new token
        token_data = {
            "grant_type": "client_credentials",
            "client_id": settings.oauth_client_id,
            "client_secret": settings.oauth_client_secret,
        }
        
        if settings.oauth_scope:
            token_data["scope"] = settings.oauth_scope
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                settings.oauth_token_url,
                data=token_data,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            
            if response.status_code != 200:
                raise PlateAPIError(
                    status_code=response.status_code,
                    detail=f"Failed to get OAuth token: {response.text}",
                    title="OAuth Error"
                )
            
            token_response = response.json()
            self._access_token = token_response["access_token"]
            expires_in = token_response.get("expires_in", 3600)
            self._token_expires_at = datetime.now() + timedelta(seconds=expires_in)
            
            return self._access_token
    
    async def _ensure_auth_header(self):
        """Ensure the Authorization header is set correctly."""
        if not settings.auth_enabled:
            return
            
        if settings.oauth_client_id:
            # Use OAuth client credentials flow
            token = await self._get_oauth_token()
            self._client.headers["Authorization"] = f"Bearer {token}"
    
    async def _request(
        self,
        method: str,
        path: str,
        json: Optional[dict] = None,
        params: Optional[dict] = None
    ) -> dict[str, Any]:
        """Make an HTTP request to the Plate API."""
        # Ensure authentication header is set for OAuth
        await self._ensure_auth_header()

        # Per-request user token overrides the base auth header
        extra_headers = {}
        token = _request_token.get()
        if token:
            extra_headers["Authorization"] = token if token.startswith("Bearer ") else f"Bearer {token}"

        response = await self._client.request(
            method=method,
            url=path,
            json=json,
            params=params,
            headers=extra_headers
        )
        
        if response.status_code >= 400:
            try:
                error_data = response.json()
                raise PlateAPIError(
                    status_code=response.status_code,
                    detail=error_data.get("detail", response.text),
                    title=error_data.get("title", "API Error")
                )
            except (ValueError, KeyError):
                raise PlateAPIError(
                    status_code=response.status_code,
                    detail=response.text
                )
        
        return response.json()
    
    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()
    
    # Health
    async def health_check(self) -> dict[str, Any]:
        """Check if the service is healthy."""
        return await self._request("GET", "/health")
    
    # Platforms
    async def list_platforms(self) -> dict[str, Any]:
        """Get a list of all platforms."""
        return await self._request("GET", "/api/v1/platforms")
    
    async def get_platform(self, platform_id: str) -> dict[str, Any]:
        """Get details of a specific platform by ID."""
        return await self._request("GET", f"/api/v1/platforms/{platform_id}")
    
    async def create_platform(self, platform_data: dict[str, Any]) -> dict[str, Any]:
        """Create a new platform."""
        return await self._request("POST", "/api/v1/platforms", json=platform_data)
    
    async def update_platform(self, platform_id: str, update_data: dict[str, Any]) -> dict[str, Any]:
        """Update an existing platform configuration."""
        return await self._request("PUT", f"/api/v1/platforms/{platform_id}", json=update_data)
    
    async def delete_platform(self, platform_id: str) -> dict[str, Any]:
        """Delete a platform."""
        return await self._request("DELETE", f"/api/v1/platforms/{platform_id}")
    
    # Platform Status
    async def list_platform_statuses(self) -> dict[str, Any]:
        """Get status information for all platforms."""
        return await self._request("GET", "/api/v1/platform-statuses")
    
    async def get_platform_status(self, platform_id: str) -> dict[str, Any]:
        """Get the provisioning status and events for a platform by ID."""
        return await self._request("GET", f"/api/v1/platforms/{platform_id}/status")
    
    async def get_platform_status_by_name(self, name: str) -> dict[str, Any]:
        """Get the provisioning status and events for a platform by name."""
        return await self._request("GET", f"/api/v1/platforms/name/{name}/status")
    
    # Cloud Providers
    async def get_cloud_providers(self) -> dict[str, Any]:
        """Get the list of supported cloud providers."""
        return await self._request("GET", "/api/v1/cloud-providers")
    
    # Statistics
    async def get_stats(self) -> dict[str, Any]:
        """Get platform statistics."""
        return await self._request("GET", "/api/v1/stats")
    
    # GitOps Settings
    async def get_gitops_settings(self) -> dict[str, Any]:
        """Get the global GitOps configuration."""
        return await self._request("GET", "/api/v1/settings/gitops")
    
    async def update_gitops_settings(self, settings: dict[str, Any]) -> dict[str, Any]:
        """Update the global GitOps configuration."""
        return await self._request("PUT", "/api/v1/settings/gitops", json=settings)
