"""Configuration loader for cluster definitions."""

import os
import yaml
from pathlib import Path
from typing import List, Dict, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class ClusterConfig:
    """Represents a single cluster configuration."""
    
    def __init__(self, name: str, resource_group: str, subscription_id: str, display_name: str):
        self.name = name
        self.resource_group = resource_group
        self.subscription_id = subscription_id
        self.display_name = display_name
    
    def __repr__(self):
        return f"ClusterConfig(name='{self.name}', display_name='{self.display_name}')"
    
    def to_dict(self) -> Dict:
        """Convert to dictionary representation."""
        return {
            "name": self.name,
            "resource_group": self.resource_group,
            "subscription_id": self.subscription_id,
            "display_name": self.display_name
        }


class ConfigLoader:
    """Loads and manages cluster configurations."""
    
    def __init__(self, config_path: Optional[str] = None):
        if config_path is None:
            # Default to config/clusters.yaml in project root
            project_root = Path(__file__).parent.parent
            config_path = project_root / "config" / "clusters.yaml"
        
        self.config_path = Path(config_path)
        self.clusters: List[ClusterConfig] = []
        self._load_config()
    
    def _load_config(self):
        """Load cluster configurations from YAML file."""
        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Cluster configuration file not found: {self.config_path}\n"
                f"Please copy config/clusters.yaml.example to config/clusters.yaml "
                f"and fill in your cluster details."
            )
        
        with open(self.config_path, 'r') as f:
            config_data = yaml.safe_load(f)
        
        if not config_data or 'clusters' not in config_data:
            raise ValueError("Invalid configuration file: 'clusters' key not found")
        
        for cluster_data in config_data['clusters']:
            cluster = ClusterConfig(
                name=cluster_data['name'],
                resource_group=cluster_data['resource_group'],
                subscription_id=cluster_data['subscription_id'],
                display_name=cluster_data.get('display_name', cluster_data['name'])
            )
            self.clusters.append(cluster)
    
    def get_cluster(self, name: str) -> Optional[ClusterConfig]:
        """Get cluster configuration by name."""
        for cluster in self.clusters:
            if cluster.name == name:
                return cluster
        return None
    
    def list_clusters(self) -> List[ClusterConfig]:
        """Get all cluster configurations."""
        return self.clusters
    
    def validate_cluster_name(self, name: str) -> bool:
        """Check if cluster name is valid."""
        return any(cluster.name == name for cluster in self.clusters)
