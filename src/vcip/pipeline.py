from pydantic import BaseModel, model_validator, ConfigDict
from pathlib import Path
import pandas as pd
import sys, os

from .data import DataPipeline 
from .utils.io import load_yaml 
from .utils.functions import set_seed, get_logger
from .utils.exceptions import CustomException
from .utils.types import ( 
    ConfigType
)

from dotenv import load_dotenv
load_dotenv()

# fix seeding
set_seed(42)

# get logger
logger = get_logger("vcip")


class Pipeline(BaseModel): 
    """
    DESCRIPTION: main pipeline of package

    PARAMS:
    - path (Path): path to load .yaml file for below params configuration automatically
    - config (ConfigType | None): pipeline configuration, vcip.utils.types.ConfigType, defaults to None

    Note: either provide \'path\' or \'config\'
   """
    path: Path = Path("config/config.yaml")
    config: ConfigType | None = None 

    # This instructs Py | Nonedantic to allow arbitrary attributes to be attached at runtime
    model_config = ConfigDict(extra='allow')

    @model_validator(mode="after")
    def post_init(self): 
        try:
            logger.info("loading config...")
            if not self.config: 
                if self.path.is_file():
                    try:
                        config = load_yaml(os.getenv("CONFIG_PATH", self.path))
                        self.config = ConfigType(**config)
                        logger.info("config loaded successfully")
                    except Exception as e: 
                        raise CustomException(f"error occured while reading provided path/to/config/file {{{self.path}}}\n\t Error: {str(e)}", sys)
                else: 
                    raise CustomException("either provide arg \'config\' OR \'path\' path/to/.yaml file having key value pairs following .utils.types.ConfigType", sys)

            return self
        except Exception as e: 
            logger.error(e)
            if isinstance(e, CustomException): 
                raise e 
            else: 
                raise CustomException(e, sys)

    def train(self): 
        "runs full pipeline form data ingestion to model evaluation"
        try:
            # get data pipeline config
            self.data_pipeline_config = self.config.data

            # iniitalize data pipeline
            self.data_pipeline = DataPipeline(
                config = self.data_pipeline_config, 
            )

            # run data pipeline
            data_artifact = self.data_pipeline.run()

            return data_artifact
        except Exception as e: 
            logger.error(e)
            if isinstance(e, CustomException): 
                raise e 
            else: 
                raise CustomException(e, sys)
     
    def predict(self, input: pd.DataFrame): 
        "runs pipeline for model prediction"
        ...
