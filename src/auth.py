"""Azure authentication manager for AKS clusters."""

import logging
from typing import Dict
from azure.identity import DefaultAzureCredential
from azure.mgmt.containerservice import ContainerServiceClient
from azure.core.exceptions import AzureError

logger = logging.getLogger(__name__)


class AzureAuthManager:
    """Manages Azure authentication and AKS credential retrieval."""
    
    def __init__(self):
        """Initialize Azure authentication using DefaultAzureCredential.
        
        This automatically uses credentials from:
        1. Environment variables
        2. Managed Identity (if running in Azure)
        3. Azure CLI (az login) - most common for local development
        4. Visual Studio Code
        5. Azure PowerShell
        """
        try:
            self.credential = DefaultAzureCredential()
            logger.info("Azure authentication initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Azure credentials: {e}")
            raise
    
    def get_aks_kubeconfig(
        self, 
        subscription_id: str, 
        resource_group: str, 
        cluster_name: str
    ) -> bytes:
        """Fetch kubeconfig credentials for an AKS cluster.
        
        Args:
            subscription_id: Azure subscription ID
            resource_group: Resource group containing the AKS cluster
            cluster_name: Name of the AKS cluster
            
        Returns:
            Kubeconfig content as bytes
            
        Raises:
            AzureError: If authentication or API call fails
        """
        try:
            logger.info(
                f"Fetching kubeconfig for cluster '{cluster_name}' "
                f"in resource group '{resource_group}'"
            )
            
            # Create container service client
            client = ContainerServiceClient(self.credential, subscription_id)
            
            # Get cluster user credentials (non-admin)
            credentials = client.managed_clusters.list_cluster_user_credentials(
                resource_group_name=resource_group,
                resource_name=cluster_name
            )
            
            if not credentials.kubeconfigs or len(credentials.kubeconfigs) == 0:
                raise ValueError(f"No kubeconfig found for cluster '{cluster_name}'")
            
            kubeconfig = credentials.kubeconfigs[0].value
            logger.info(f"Successfully retrieved kubeconfig for '{cluster_name}'")
            
            return kubeconfig
            
        except AzureError as e:
            logger.error(
                f"Azure API error while fetching kubeconfig for '{cluster_name}': {e}"
            )
            raise
        except Exception as e:
            logger.error(
                f"Unexpected error while fetching kubeconfig for '{cluster_name}': {e}"
            )
            raise
    
    def test_authentication(self) -> bool:
        """Test if Azure authentication is working.
        
        Returns:
            True if authentication is valid, False otherwise
        """
        try:
            # Try to get a token to verify credentials work
            token = self.credential.get_token("https://management.azure.com/.default")
            logger.info("Azure authentication test successful")
            return True
        except Exception as e:
            logger.error(f"Azure authentication test failed: {e}")
            return False
