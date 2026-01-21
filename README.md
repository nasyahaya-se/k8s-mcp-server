# Kubernetes MCP Server

A Python-based [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) server that provides read-only access to multiple Azure Kubernetes Service (AKS) clusters. Enables AI assistants like Cursor to explore, troubleshoot, and analyze Kubernetes resources across your cluster fleet.

## Features

- **Multi-cluster support**: Manage and query multiple AKS clusters from a single MCP server
- **Azure AD authentication**: Uses your existing `az login` credentials
- **Read-only operations**: Safe exploration without risk of modifying cluster state
- **Comprehensive tooling**: Access pods, deployments, services, events, nodes, and logs
- **Smart caching**: Kubernetes clients are cached per cluster for performance

## Architecture

```
Cursor IDE (MCP Client)
    ↓ MCP Protocol
K8s MCP Server
    ↓ Azure CLI Credentials
Azure AKS Clusters (1-N)
```

## Prerequisites

- Python 3.9+
- Azure CLI installed and authenticated (`az login`)
- Access to AKS clusters
- Cursor IDE or another MCP-compatible client

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/k8s-mcp-server.git
cd k8s-mcp-server
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure your clusters

```bash
cp config/clusters.yaml.example config/clusters.yaml
```

Edit `config/clusters.yaml` and add your AKS cluster details:

```yaml
clusters:
  - name: prod-eu-west
    resource_group: rg-aks-prod-eu-west
    subscription_id: "your-subscription-id"
    display_name: "Production EU West"
  
  - name: staging-us-east
    resource_group: rg-aks-staging-us-east
    subscription_id: "your-subscription-id"
    display_name: "Staging US East"
```

### 4. Authenticate with Azure

```bash
az login
```

## Configuration in Cursor

Add the MCP server to your Cursor settings:

**macOS/Linux**: `~/.cursor/mcp_settings.json`  
**Windows**: `%APPDATA%\Cursor\mcp_settings.json`

```json
{
  "mcpServers": {
    "kubernetes": {
      "command": "python",
      "args": [
        "/absolute/path/to/k8s-mcp-server/src/server.py"
      ],
      "env": {
        "PYTHONPATH": "/absolute/path/to/k8s-mcp-server"
      }
    }
  }
}
```

Restart Cursor after adding the configuration.

## Available Tools

### `list_clusters`
List all configured AKS clusters.

```
"Show me all available clusters"
```

### `get_namespaces`
Get all namespaces in a cluster.

```
"List namespaces in prod-eu-west cluster"
```

### `get_pods`
List pods in a namespace with optional label filtering.

```
"Show me all pods in the customer namespace on prod-eu-west"
"Find pods with label app=nginx in staging-us-east"
```

### `describe_pod`
Get detailed information about a specific pod.

```
"Describe the api-gateway-7b8f9d pod in production"
```

### `get_logs`
Fetch logs from a pod.

```
"Get the last 100 lines of logs from api-gateway pod"
"Show logs from the last hour for worker-pod"
```

### `get_deployments`
List deployments in a namespace.

```
"Show all deployments in the default namespace"
```

### `get_services`
List services in a namespace.

```
"What services are running in the customer namespace?"
```

### `get_events`
Get recent cluster events.

```
"Show me recent events in prod-eu-west"
"What events happened in the api namespace?"
```

### `get_nodes`
List cluster nodes with status.

```
"Show me all nodes in prod-eu-west cluster"
"Are all nodes healthy in staging?"
```

## Usage Examples

Once configured in Cursor, you can interact with your clusters naturally:

```
"Show me all failing pods in production"
"Get logs from the database pod in customer namespace on prod-eu-west"
"Which deployments in staging have 0 ready replicas?"
"Show me all events related to pod crashes in the last day"
"How many nodes are in each cluster?"
```

## Security

### Read-Only Operations

This MCP server only implements safe, read-only Kubernetes operations:
- `get`, `list`, `watch`
- No `create`, `update`, `delete`, `patch`, or `exec` operations

### Authentication

- Uses Azure CLI credentials via `DefaultAzureCredential`
- Requires you to be authenticated with `az login`
- No credentials stored in code or configuration files
- Respects your existing Azure RBAC permissions

### Best Practices

- Grant minimal required permissions to AKS clusters
- Use cluster user credentials (not admin)
- Regularly rotate Azure credentials
- Review MCP server logs for suspicious activity

## Troubleshooting

### "Failed to authenticate"

Ensure you're logged in to Azure:
```bash
az login
az account show
```

### "Cluster not found"

Verify your cluster name matches what's in `config/clusters.yaml`:
```bash
az aks list --output table
```

### "Permission denied"

Check your Azure RBAC permissions:
```bash
az aks show --name <cluster-name> --resource-group <rg-name>
```

You need at least `Azure Kubernetes Service Cluster User Role`.

### MCP server not appearing in Cursor

1. Check the absolute path in `mcp_settings.json`
2. Restart Cursor completely
3. Check Cursor logs for errors

## Development

### Project Structure

```
k8s-mcp-server/
├── src/
│   ├── __init__.py
│   ├── server.py          # Main MCP server
│   ├── k8s_client.py      # Kubernetes client wrapper
│   ├── auth.py            # Azure authentication
│   └── config.py          # Configuration loader
├── config/
│   └── clusters.yaml      # Cluster definitions
├── requirements.txt
├── README.md
└── .gitignore
```

### Running tests

```bash
# TODO: Add test suite
python -m pytest tests/
```

### Adding new tools

1. Add tool definition to `list_tools()` in `src/server.py`
2. Implement handler in `call_tool()`
3. Add Kubernetes client method in `src/k8s_client.py` if needed
4. Update README with usage examples

## Roadmap

- [ ] Add support for Helm releases
- [ ] Resource metrics (CPU/memory usage)
- [ ] Multi-namespace queries
- [ ] Cluster state comparison
- [ ] Integration with Azure Monitor
- [ ] Support for non-AKS clusters (EKS, GKE)
- [ ] Configuration validation CLI
- [ ] Automated tests

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

MIT License - See LICENSE file for details

## Related Projects

- [Model Context Protocol](https://modelcontextprotocol.io/)
- [MCP Servers](https://github.com/modelcontextprotocol/servers)
- [Kubernetes Python Client](https://github.com/kubernetes-client/python)
- [Azure SDK for Python](https://github.com/Azure/azure-sdk-for-python)

## Support

For issues and questions:
- Open an issue on GitHub
- Check existing issues for solutions
- Review Cursor MCP documentation
