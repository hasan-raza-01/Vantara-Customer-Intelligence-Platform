from pydantic import BaseModel, ConfigDict
import sys

from ..utils.exceptions import CustomException
from ..utils.functions import get_logger
from ..utils.types import DataPipelineConfigType
from .collector import DataCollector
from .cleaner import DataCleaner


# get logger
logger = get_logger()

# pipeline for data operations
class DataPipeline(BaseModel): 
    """
    DESCRIPTION: Collects data from internet using urllib.request.urlretrieve

    PARAMS: 
    - config (DataPipelineConfigType): configuration for data pipeline, vcip.utils.types.DataPipelineConfigType
    """
    config: DataPipelineConfigType

    # This instructs Pydantic to allow arbitrary attributes to be attached at runtime
    model_config = ConfigDict(extra='allow')
   
    def run(self): 
        "runs full data pipeline"
        try:
            # get config
            self.data_collector_config = self.config.collector
            self.data_cleaner_config = self.config.cleaner

            # initialize data collector
            self.data_collector = DataCollector(
                config=self.data_collector_config
            )
            # run data collection
            collector_arfifacts = self.data_collector.collect()

            # initialize data cleaner
            self.data_cleaner = DataCleaner(
                config=self.data_cleaner_config, 
                data_collector_artifacts=collector_arfifacts
            )
            # run data cleaning
            cleaner_artifacts = self.data_cleaner.clean()

            return cleaner_artifacts
        except Exception as e: 
            logger.error(str(e))
            if not isinstance(e, CustomException):
                e = CustomException(e, sys)
            raise e

