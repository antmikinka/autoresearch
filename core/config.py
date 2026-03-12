"""
Configuration loading and validation for the autoresearch framework.

Supports YAML-based configuration with validation and defaults.
"""

import os
import yaml
from typing import Dict, Any, Optional
from pathlib import Path


class ConfigLoader:
    """Loads and validates workload configurations from YAML files."""

    REQUIRED_FIELDS = {
        'workload': ['type', 'module'],
        'execution': ['time_budget'],
        'evaluation': ['primary_metric', 'optimization']
    }

    @staticmethod
    def load(config_path: str) -> Dict[str, Any]:
        """
        Load configuration from YAML file.

        Args:
            config_path: Path to YAML configuration file

        Returns:
            Validated configuration dictionary

        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If configuration is invalid
        """
        config_path = Path(config_path)
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        if config is None:
            raise ValueError(f"Empty configuration file: {config_path}")

        # Validate required fields
        ConfigLoader._validate(config)

        # Add default values
        config = ConfigLoader._add_defaults(config)

        return config

    @staticmethod
    def _validate(config: Dict[str, Any]) -> None:
        """
        Validate that configuration has all required fields.

        Args:
            config: Configuration dictionary to validate

        Raises:
            ValueError: If required fields are missing
        """
        missing_fields = []

        for section, fields in ConfigLoader.REQUIRED_FIELDS.items():
            if section not in config:
                missing_fields.append(f"Section '{section}' is missing")
                continue

            for field in fields:
                if field not in config[section]:
                    missing_fields.append(f"Field '{section}.{field}' is missing")

        if missing_fields:
            raise ValueError(f"Invalid configuration:\n  " + "\n  ".join(missing_fields))

        # Validate optimization direction
        optimization = config['evaluation']['optimization']
        if optimization not in ['minimize', 'maximize']:
            raise ValueError(
                f"evaluation.optimization must be 'minimize' or 'maximize', "
                f"got '{optimization}'"
            )

    @staticmethod
    def _add_defaults(config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Add default values for optional fields.

        Args:
            config: Configuration dictionary

        Returns:
            Configuration with defaults added
        """
        # Evaluation defaults
        if 'secondary_metrics' not in config['evaluation']:
            config['evaluation']['secondary_metrics'] = []

        if 'constraints' not in config['evaluation']:
            config['evaluation']['constraints'] = {}

        # Execution defaults
        if 'device' not in config['execution']:
            config['execution']['device'] = 'cuda'

        # Workload params defaults
        if 'workload_params' not in config:
            config['workload_params'] = {}

        return config

    @staticmethod
    def save(config: Dict[str, Any], output_path: str) -> None:
        """
        Save configuration to YAML file.

        Args:
            config: Configuration dictionary to save
            output_path: Path where YAML file should be written
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)

    @staticmethod
    def create_template(output_path: str) -> None:
        """
        Create a template configuration file.

        Args:
            output_path: Path where template should be written
        """
        template = {
            'workload': {
                'type': 'your_workload_class_name',
                'module': 'workloads.your_module',
                'description': 'Brief description of what this workload does'
            },
            'execution': {
                'time_budget': 300,  # seconds
                'device': 'cuda',  # or 'cpu', 'mps', etc.
            },
            'evaluation': {
                'primary_metric': 'your_metric_name',
                'optimization': 'minimize',  # or 'maximize'
                'secondary_metrics': ['metric2', 'metric3'],
                'constraints': {
                    'memory_gb': 50.0,  # example constraint
                }
            },
            'workload_params': {
                # Add your workload-specific parameters here
                'param1': 'value1',
                'param2': 42,
            }
        }

        ConfigLoader.save(template, output_path)


def load_config(config_path: str) -> Dict[str, Any]:
    """
    Convenience function to load configuration.

    Args:
        config_path: Path to YAML configuration file

    Returns:
        Validated configuration dictionary
    """
    return ConfigLoader.load(config_path)
