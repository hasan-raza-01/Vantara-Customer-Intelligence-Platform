from pydantic import BaseModel, ConfigDict
from pathlib import Path 
import pandas as pd
from ..utils import SchemaModel

class ETLArtifacts(BaseModel): 
    df: pd.DataFrame 
    df_schema: SchemaModel 
    df_path: Path 
    schema_path: Path 
    model_config = ConfigDict(
        arbitrary_types_allowed=True, 
        frozen=True
    )
