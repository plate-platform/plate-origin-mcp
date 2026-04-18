# Plate MCP Server

A Model Context Protocol (MCP) server for the Plate Infrastructure Platform API. This server enables AI agents to interact with the Plate service for managing Kubernetes platforms.

## Features

The MCP server provides tools for:

- **Health Check**: Verify the Plate service is running
- **Platform Management**: Create, read, update, and delete platforms
- **Platform Status**: Monitor provisioning status and events
- **Cloud Providers**: Get supported cloud providers and their configurations
- **Statistics**: View platform statistics and metrics
- **GitOps Settings**: Configure the GitOps repository settings

## Installation

### Prerequisites

- Python 3.10 or higher
- The Plate service running (default: `http://localhost:8081`)

### Install from source

```bash
cd plate/mcp-servers/plate-mcp
pip install -e .
```

### Using uv (recommended)

```bash
cd plate/mcp-servers/plate-mcp
uv pip install -e .
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PLATE_API_URL` | Base URL for the Plate API | `http://localhost:8081` |

## Usage

### Running the server

```bash
# Using the installed script
plate-mcp

# Or directly with Python
python -m plate_mcp.server
```

### VS Code Configuration

Add the following to your VS Code settings to use with GitHub Copilot:

```json
{
  "github.copilot.chat.mcpServers": {
    "plate": {
      "command": "plate-mcp",
      "env": {
        "PLATE_API_URL": "http://localhost:8081"
      }
    }
  }
}
```

Or if using uv:

```json
{
  "github.copilot.chat.mcpServers": {
    "plate": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/plate/mcp-servers/plate-mcp", "plate-mcp"],
      "env": {
        "PLATE_API_URL": "http://localhost:8081"
      }
    }
  }
}
```

### Claude Desktop Configuration

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "plate": {
      "command": "plate-mcp",
      "env": {
        "PLATE_API_URL": "http://localhost:8081"
      }
    }
  }
}
```

## Available Tools

### Health

| Tool | Description |
|------|-------------|
| `plate_health_check` | Check if the Plate service is healthy |

### Platforms

| Tool | Description |
|------|-------------|
| `plate_list_platforms` | List all platforms |
| `plate_get_platform` | Get details of a specific platform |
| `plate_create_platform` | Create a new infrastructure platform |
| `plate_update_platform` | Update an existing platform |
| `plate_delete_platform` | Delete a platform |

### Platform Status

| Tool | Description |
|------|-------------|
| `plate_list_platform_statuses` | Get status for all platforms |
| `plate_get_platform_status` | Get status by platform ID |
| `plate_get_platform_status_by_name` | Get status by platform name |

### Cloud Providers

| Tool | Description |
|------|-------------|
| `plate_get_cloud_providers` | Get supported cloud providers |

### Statistics

| Tool | Description |
|------|-------------|
| `plate_get_stats` | Get platform statistics |

### GitOps Settings

| Tool | Description |
|------|-------------|
| `plate_get_gitops_settings` | Get GitOps configuration |
| `plate_update_gitops_settings` | Update GitOps configuration |

## Example Interactions

Once configured, you can ask your AI agent questions like:

- "Show me all the platforms"
- "What's the status of platform my-platform?"
- "Create a new EKS platform in us-west-2"
- "Scale up my-cluster to max 10 nodes"
- "What cloud providers are supported?"
- "Show me the platform statistics"

## Development

### Running tests

```bash
pytest
```

### Code formatting

```bash
ruff format src/
ruff check src/ --fix
```

## License

MIT
