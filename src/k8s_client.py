"""Kubernetes client wrapper for multi-cluster operations."""

import logging
import tempfile
from typing import Dict, List, Optional
from pathlib import Path

from kubernetes import client
from kubernetes.client import Configuration
from kubernetes.client.rest import ApiException
from kubernetes.config import load_kube_config_from_dict

from .auth import AzureAuthManager
from .config import ClusterConfig

logger = logging.getLogger(__name__)


class K8sMultiClusterClient:
    """Manages Kubernetes clients for multiple AKS clusters."""
    
    def __init__(self, auth_manager: AzureAuthManager, cluster_configs: List[ClusterConfig]):
        """Initialize multi-cluster client.
        
        Args:
            auth_manager: Azure authentication manager
            cluster_configs: List of cluster configurations
        """
        self.auth_manager = auth_manager
        self.cluster_configs = {config.name: config for config in cluster_configs}
        self.clients: Dict[str, client.ApiClient] = {}
        logger.info(f"Initialized K8s client for {len(cluster_configs)} clusters")
    
    def _get_or_create_client(self, cluster_name: str) -> client.ApiClient:
        """Get or create a Kubernetes API client for the specified cluster.
        
        Args:
            cluster_name: Name of the cluster
            
        Returns:
            Kubernetes API client
            
        Raises:
            ValueError: If cluster name is invalid
        """
        # Return cached client if exists
        if cluster_name in self.clients:
            logger.debug(f"Using cached client for cluster '{cluster_name}'")
            return self.clients[cluster_name]
        
        # Validate cluster name
        if cluster_name not in self.cluster_configs:
            raise ValueError(
                f"Unknown cluster: '{cluster_name}'. "
                f"Available clusters: {list(self.cluster_configs.keys())}"
            )
        
        cluster_config = self.cluster_configs[cluster_name]
        
        try:
            # Fetch kubeconfig from Azure
            logger.info(f"Creating new client for cluster '{cluster_name}'")
            kubeconfig_bytes = self.auth_manager.get_aks_kubeconfig(
                subscription_id=cluster_config.subscription_id,
                resource_group=cluster_config.resource_group,
                cluster_name=cluster_config.name
            )
            
            # Write kubeconfig to temporary file
            with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.yaml') as temp_file:
                temp_file.write(kubeconfig_bytes)
                temp_kubeconfig_path = temp_file.name
            
            # Load kubeconfig and create client
            k8s_config = Configuration()
            load_kube_config_from_dict(
                config_dict=self._load_kubeconfig_dict(temp_kubeconfig_path),
                client_configuration=k8s_config
            )
            
            api_client = client.ApiClient(configuration=k8s_config)
            
            # Cache the client
            self.clients[cluster_name] = api_client
            logger.info(f"Successfully created client for cluster '{cluster_name}'")
            
            # Clean up temp file
            Path(temp_kubeconfig_path).unlink(missing_ok=True)
            
            return api_client
            
        except Exception as e:
            logger.error(f"Failed to create client for cluster '{cluster_name}': {e}")
            raise
    
    def _load_kubeconfig_dict(self, kubeconfig_path: str) -> dict:
        """Load kubeconfig from file as dictionary.
        
        Args:
            kubeconfig_path: Path to kubeconfig file
            
        Returns:
            Kubeconfig as dictionary
        """
        import yaml
        with open(kubeconfig_path, 'r') as f:
            return yaml.safe_load(f)
    
    def list_namespaces(self, cluster_name: str) -> List[str]:
        """List all namespaces in a cluster.
        
        Args:
            cluster_name: Name of the cluster
            
        Returns:
            List of namespace names
        """
        try:
            api_client = self._get_or_create_client(cluster_name)
            v1 = client.CoreV1Api(api_client)
            namespaces = v1.list_namespace()
            return [ns.metadata.name for ns in namespaces.items]
        except ApiException as e:
            logger.error(f"API error listing namespaces in '{cluster_name}': {e}")
            raise
    
    def list_pods(
        self, 
        cluster_name: str, 
        namespace: str = "default",
        label_selector: str = ""
    ) -> client.V1PodList:
        """List pods in a namespace.
        
        Args:
            cluster_name: Name of the cluster
            namespace: Kubernetes namespace
            label_selector: Optional label selector (e.g., 'app=nginx')
            
        Returns:
            V1PodList object
        """
        try:
            api_client = self._get_or_create_client(cluster_name)
            v1 = client.CoreV1Api(api_client)
            
            kwargs = {"namespace": namespace}
            if label_selector:
                kwargs["label_selector"] = label_selector
            
            pods = v1.list_namespaced_pod(**kwargs)
            logger.info(
                f"Listed {len(pods.items)} pods in namespace '{namespace}' "
                f"on cluster '{cluster_name}'"
            )
            return pods
        except ApiException as e:
            logger.error(
                f"API error listing pods in '{namespace}' on '{cluster_name}': {e}"
            )
            raise
    
    def get_pod(self, cluster_name: str, namespace: str, pod_name: str) -> client.V1Pod:
        """Get details of a specific pod.
        
        Args:
            cluster_name: Name of the cluster
            namespace: Kubernetes namespace
            pod_name: Name of the pod
            
        Returns:
            V1Pod object
        """
        try:
            api_client = self._get_or_create_client(cluster_name)
            v1 = client.CoreV1Api(api_client)
            return v1.read_namespaced_pod(name=pod_name, namespace=namespace)
        except ApiException as e:
            logger.error(
                f"API error getting pod '{pod_name}' in '{namespace}' "
                f"on '{cluster_name}': {e}"
            )
            raise
    
    def get_pod_logs(
        self,
        cluster_name: str,
        namespace: str,
        pod_name: str,
        container: Optional[str] = None,
        tail_lines: Optional[int] = None,
        since_seconds: Optional[int] = None
    ) -> str:
        """Get logs from a pod.
        
        Args:
            cluster_name: Name of the cluster
            namespace: Kubernetes namespace
            pod_name: Name of the pod
            container: Optional container name (for multi-container pods)
            tail_lines: Number of lines from the end of the logs
            since_seconds: Only return logs newer than this many seconds
            
        Returns:
            Pod logs as string
        """
        try:
            api_client = self._get_or_create_client(cluster_name)
            v1 = client.CoreV1Api(api_client)
            
            kwargs = {"name": pod_name, "namespace": namespace}
            if container:
                kwargs["container"] = container
            if tail_lines:
                kwargs["tail_lines"] = tail_lines
            if since_seconds:
                kwargs["since_seconds"] = since_seconds
            
            logs = v1.read_namespaced_pod_log(**kwargs)
            logger.info(f"Retrieved logs for pod '{pod_name}' on '{cluster_name}'")
            return logs
        except ApiException as e:
            logger.error(
                f"API error getting logs for pod '{pod_name}' "
                f"in '{namespace}' on '{cluster_name}': {e}"
            )
            raise
    
    def list_deployments(
        self,
        cluster_name: str,
        namespace: str = "default",
        label_selector: str = ""
    ) -> client.V1DeploymentList:
        """List deployments in a namespace.
        
        Args:
            cluster_name: Name of the cluster
            namespace: Kubernetes namespace
            label_selector: Optional label selector
            
        Returns:
            V1DeploymentList object
        """
        try:
            api_client = self._get_or_create_client(cluster_name)
            apps_v1 = client.AppsV1Api(api_client)
            
            kwargs = {"namespace": namespace}
            if label_selector:
                kwargs["label_selector"] = label_selector
            
            deployments = apps_v1.list_namespaced_deployment(**kwargs)
            logger.info(
                f"Listed {len(deployments.items)} deployments in namespace '{namespace}' "
                f"on cluster '{cluster_name}'"
            )
            return deployments
        except ApiException as e:
            logger.error(
                f"API error listing deployments in '{namespace}' on '{cluster_name}': {e}"
            )
            raise
    
    def list_services(
        self,
        cluster_name: str,
        namespace: str = "default",
        label_selector: str = ""
    ) -> client.V1ServiceList:
        """List services in a namespace.
        
        Args:
            cluster_name: Name of the cluster
            namespace: Kubernetes namespace
            label_selector: Optional label selector
            
        Returns:
            V1ServiceList object
        """
        try:
            api_client = self._get_or_create_client(cluster_name)
            v1 = client.CoreV1Api(api_client)
            
            kwargs = {"namespace": namespace}
            if label_selector:
                kwargs["label_selector"] = label_selector
            
            services = v1.list_namespaced_service(**kwargs)
            logger.info(
                f"Listed {len(services.items)} services in namespace '{namespace}' "
                f"on cluster '{cluster_name}'"
            )
            return services
        except ApiException as e:
            logger.error(
                f"API error listing services in '{namespace}' on '{cluster_name}': {e}"
            )
            raise
    
    def list_events(
        self,
        cluster_name: str,
        namespace: str = "default"
    ) -> client.CoreV1EventList:
        """List events in a namespace.
        
        Args:
            cluster_name: Name of the cluster
            namespace: Kubernetes namespace
            
        Returns:
            CoreV1EventList object
        """
        try:
            api_client = self._get_or_create_client(cluster_name)
            v1 = client.CoreV1Api(api_client)
            
            events = v1.list_namespaced_event(namespace=namespace)
            logger.info(
                f"Listed {len(events.items)} events in namespace '{namespace}' "
                f"on cluster '{cluster_name}'"
            )
            return events
        except ApiException as e:
            logger.error(
                f"API error listing events in '{namespace}' on '{cluster_name}': {e}"
            )
            raise
    
    def list_nodes(self, cluster_name: str) -> client.V1NodeList:
        """List nodes in a cluster.
        
        Args:
            cluster_name: Name of the cluster
            
        Returns:
            V1NodeList object
        """
        try:
            api_client = self._get_or_create_client(cluster_name)
            v1 = client.CoreV1Api(api_client)
            
            nodes = v1.list_node()
            logger.info(f"Listed {len(nodes.items)} nodes on cluster '{cluster_name}'")
            return nodes
        except ApiException as e:
            logger.error(f"API error listing nodes on '{cluster_name}': {e}")
            raise
