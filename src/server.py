#!/usr/bin/env python3
"""Kubernetes MCP Server - Multi-cluster AKS access via MCP protocol."""

import logging
import sys
from datetime import datetime
from typing import Any, Dict, List

from mcp.server import Server
from mcp.types import Tool, TextContent

from .auth import AzureAuthManager
from .config import ConfigLoader
from .k8s_client import K8sMultiClusterClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize components
try:
    config_loader = ConfigLoader()
    auth_manager = AzureAuthManager()
    k8s_client = K8sMultiClusterClient(auth_manager, config_loader.list_clusters())
    logger.info("K8s MCP Server initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize K8s MCP Server: {e}")
    sys.exit(1)

# Create MCP server
app = Server("kubernetes")


@app.list_tools()
async def list_tools() -> List[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="list_clusters",
            description="List all available AKS clusters",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="get_namespaces",
            description="Get all namespaces in a cluster",
            inputSchema={
                "type": "object",
                "properties": {
                    "cluster": {
                        "type": "string",
                        "description": "Cluster name"
                    }
                },
                "required": ["cluster"]
            }
        ),
        Tool(
            name="get_pods",
            description="List pods in a cluster namespace",
            inputSchema={
                "type": "object",
                "properties": {
                    "cluster": {
                        "type": "string",
                        "description": "Cluster name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace (default: default)",
                        "default": "default"
                    },
                    "label_selector": {
                        "type": "string",
                        "description": "Optional label selector (e.g., 'app=nginx')",
                        "default": ""
                    }
                },
                "required": ["cluster"]
            }
        ),
        Tool(
            name="describe_pod",
            description="Get detailed information about a specific pod",
            inputSchema={
                "type": "object",
                "properties": {
                    "cluster": {
                        "type": "string",
                        "description": "Cluster name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace"
                    },
                    "pod_name": {
                        "type": "string",
                        "description": "Pod name"
                    }
                },
                "required": ["cluster", "namespace", "pod_name"]
            }
        ),
        Tool(
            name="get_logs",
            description="Get logs from a pod",
            inputSchema={
                "type": "object",
                "properties": {
                    "cluster": {
                        "type": "string",
                        "description": "Cluster name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace"
                    },
                    "pod_name": {
                        "type": "string",
                        "description": "Pod name"
                    },
                    "container": {
                        "type": "string",
                        "description": "Container name (for multi-container pods)"
                    },
                    "tail_lines": {
                        "type": "integer",
                        "description": "Number of lines from the end (default: 100)"
                    },
                    "since_seconds": {
                        "type": "integer",
                        "description": "Only logs newer than this many seconds"
                    }
                },
                "required": ["cluster", "namespace", "pod_name"]
            }
        ),
        Tool(
            name="get_deployments",
            description="List deployments in a namespace",
            inputSchema={
                "type": "object",
                "properties": {
                    "cluster": {
                        "type": "string",
                        "description": "Cluster name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace (default: default)",
                        "default": "default"
                    },
                    "label_selector": {
                        "type": "string",
                        "description": "Optional label selector",
                        "default": ""
                    }
                },
                "required": ["cluster"]
            }
        ),
        Tool(
            name="get_services",
            description="List services in a namespace",
            inputSchema={
                "type": "object",
                "properties": {
                    "cluster": {
                        "type": "string",
                        "description": "Cluster name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace (default: default)",
                        "default": "default"
                    },
                    "label_selector": {
                        "type": "string",
                        "description": "Optional label selector",
                        "default": ""
                    }
                },
                "required": ["cluster"]
            }
        ),
        Tool(
            name="get_events",
            description="Get cluster events in a namespace",
            inputSchema={
                "type": "object",
                "properties": {
                    "cluster": {
                        "type": "string",
                        "description": "Cluster name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace (default: default)",
                        "default": "default"
                    }
                },
                "required": ["cluster"]
            }
        ),
        Tool(
            name="get_nodes",
            description="List nodes in a cluster",
            inputSchema={
                "type": "object",
                "properties": {
                    "cluster": {
                        "type": "string",
                        "description": "Cluster name"
                    }
                },
                "required": ["cluster"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> List[TextContent]:
    """Handle tool calls."""
    try:
        if name == "list_clusters":
            clusters = config_loader.list_clusters()
            result = {
                "clusters": [
                    {
                        "name": c.name,
                        "display_name": c.display_name,
                        "resource_group": c.resource_group,
                        "subscription_id": c.subscription_id
                    }
                    for c in clusters
                ]
            }
            return [TextContent(type="text", text=str(result))]
        
        elif name == "get_namespaces":
            cluster = arguments.get("cluster")
            namespaces = k8s_client.list_namespaces(cluster)
            result = {
                "cluster": cluster,
                "namespaces": namespaces
            }
            return [TextContent(type="text", text=str(result))]
        
        elif name == "get_pods":
            cluster = arguments.get("cluster")
            namespace = arguments.get("namespace", "default")
            label_selector = arguments.get("label_selector", "")
            
            pods = k8s_client.list_pods(cluster, namespace, label_selector)
            
            result = {
                "cluster": cluster,
                "namespace": namespace,
                "pods": [
                    {
                        "name": pod.metadata.name,
                        "status": pod.status.phase,
                        "node": pod.spec.node_name,
                        "restarts": sum(
                            c.restart_count 
                            for c in (pod.status.container_statuses or [])
                        ),
                        "age_days": (
                            datetime.now(pod.metadata.creation_timestamp.tzinfo) 
                            - pod.metadata.creation_timestamp
                        ).days,
                        "ip": pod.status.pod_ip
                    }
                    for pod in pods.items
                ]
            }
            return [TextContent(type="text", text=str(result))]
        
        elif name == "describe_pod":
            cluster = arguments.get("cluster")
            namespace = arguments.get("namespace")
            pod_name = arguments.get("pod_name")
            
            pod = k8s_client.get_pod(cluster, namespace, pod_name)
            
            result = {
                "cluster": cluster,
                "namespace": namespace,
                "name": pod.metadata.name,
                "status": pod.status.phase,
                "node": pod.spec.node_name,
                "ip": pod.status.pod_ip,
                "conditions": [
                    {
                        "type": c.type,
                        "status": c.status,
                        "reason": c.reason
                    }
                    for c in (pod.status.conditions or [])
                ],
                "containers": [
                    {
                        "name": c.name,
                        "image": c.image,
                        "ready": cs.ready if cs else False,
                        "restart_count": cs.restart_count if cs else 0
                    }
                    for c, cs in zip(
                        pod.spec.containers,
                        pod.status.container_statuses or []
                    )
                ],
                "labels": pod.metadata.labels or {}
            }
            return [TextContent(type="text", text=str(result))]
        
        elif name == "get_logs":
            cluster = arguments.get("cluster")
            namespace = arguments.get("namespace")
            pod_name = arguments.get("pod_name")
            container = arguments.get("container")
            tail_lines = arguments.get("tail_lines", 100)
            since_seconds = arguments.get("since_seconds")
            
            logs = k8s_client.get_pod_logs(
                cluster, namespace, pod_name, container, tail_lines, since_seconds
            )
            
            result = {
                "cluster": cluster,
                "namespace": namespace,
                "pod": pod_name,
                "logs": logs
            }
            return [TextContent(type="text", text=str(result))]
        
        elif name == "get_deployments":
            cluster = arguments.get("cluster")
            namespace = arguments.get("namespace", "default")
            label_selector = arguments.get("label_selector", "")
            
            deployments = k8s_client.list_deployments(cluster, namespace, label_selector)
            
            result = {
                "cluster": cluster,
                "namespace": namespace,
                "deployments": [
                    {
                        "name": d.metadata.name,
                        "replicas": d.spec.replicas,
                        "ready_replicas": d.status.ready_replicas or 0,
                        "available_replicas": d.status.available_replicas or 0,
                        "image": d.spec.template.spec.containers[0].image if d.spec.template.spec.containers else None
                    }
                    for d in deployments.items
                ]
            }
            return [TextContent(type="text", text=str(result))]
        
        elif name == "get_services":
            cluster = arguments.get("cluster")
            namespace = arguments.get("namespace", "default")
            label_selector = arguments.get("label_selector", "")
            
            services = k8s_client.list_services(cluster, namespace, label_selector)
            
            result = {
                "cluster": cluster,
                "namespace": namespace,
                "services": [
                    {
                        "name": s.metadata.name,
                        "type": s.spec.type,
                        "cluster_ip": s.spec.cluster_ip,
                        "ports": [
                            {"port": p.port, "protocol": p.protocol, "target_port": str(p.target_port)}
                            for p in (s.spec.ports or [])
                        ]
                    }
                    for s in services.items
                ]
            }
            return [TextContent(type="text", text=str(result))]
        
        elif name == "get_events":
            cluster = arguments.get("cluster")
            namespace = arguments.get("namespace", "default")
            
            events = k8s_client.list_events(cluster, namespace)
            
            result = {
                "cluster": cluster,
                "namespace": namespace,
                "events": [
                    {
                        "type": e.type,
                        "reason": e.reason,
                        "message": e.message,
                        "object": f"{e.involved_object.kind}/{e.involved_object.name}",
                        "first_seen": str(e.first_timestamp),
                        "last_seen": str(e.last_timestamp),
                        "count": e.count
                    }
                    for e in sorted(events.items, key=lambda x: x.last_timestamp, reverse=True)[:50]
                ]
            }
            return [TextContent(type="text", text=str(result))]
        
        elif name == "get_nodes":
            cluster = arguments.get("cluster")
            
            nodes = k8s_client.list_nodes(cluster)
            
            result = {
                "cluster": cluster,
                "nodes": [
                    {
                        "name": n.metadata.name,
                        "status": next(
                            (c.type for c in n.status.conditions if c.status == "True"),
                            "Unknown"
                        ),
                        "roles": list(n.metadata.labels.keys()) if n.metadata.labels else [],
                        "version": n.status.node_info.kubelet_version,
                        "os": n.status.node_info.os_image
                    }
                    for n in nodes.items
                ]
            }
            return [TextContent(type="text", text=str(result))]
        
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    
    except Exception as e:
        logger.error(f"Error executing tool '{name}': {e}", exc_info=True)
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def main():
    """Run the MCP server."""
    from mcp.server.stdio import stdio_server
    
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
