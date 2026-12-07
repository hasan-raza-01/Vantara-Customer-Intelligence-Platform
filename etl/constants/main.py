from ..utils.io import load_yaml
from dataclasses import dataclass
from pathlib import Path
import os 

config = load_yaml(
    path = os.getenv("ETL_CONFIG_PATH", "config/etl.yaml")
)

@dataclass
class ETLConstants: 
    source_uri: str = config["source_uri"]
    path: Path = config["path"]
    delete: bool = config["delete"]
    db_name: str = config["db_name"]
    db_collection: str = config["db_collection"]
    db_schema_collection: str = config["db_schema_collection"]
