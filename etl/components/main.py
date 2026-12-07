from dotenv import load_dotenv 
load_dotenv()

# connecting safely
import certifi
ca = certifi.where()

from ..utils import (
    CustomException, 
    get_logger, 
    generate_schema, 
    PandasFeaturesSchema, 
    dump_yaml
)
from ..utils import ETLConfigType 
from ..entity import ETLArtifacts
from pydantic import BaseModel, model_validator, ConfigDict
from urllib.request import urlretrieve
from pymongo import MongoClient
from zipfile import ZipFile
from pathlib import Path
import pandas as pd
import sys, time, os, json

# get logger
logger = get_logger("etl")

# operational class 
class ExtractTransformLoad(BaseModel): 
    """performs ETL operations

    PARAMS: 
    - config (ETLConfig): configuration following .utils.types.ETLConfig
    """
    config: ETLConfigType
    model_config = ConfigDict(extra='allow')

    @model_validator(mode="after")
    def post_init(
            self
    ):
        try: 
            # instance variables
            self.source_uri = self.config.source_uri
            self.path = self.config.path
            self.path.mkdir(parents=True, exist_ok=True)
            
            self.delete = self.config.delete
            self.db_uri = self.config.db_uri
            self.db_name = self.config.db_name
            self.db_collection = self.config.db_collection
            self.db_schema_collection = self.config.db_schema_collection
            self.zip_path = self.path.joinpath(Path(self.source_uri).name)
            extracted_file_path = [self.path.joinpath(p) for p in os.listdir(self.path) if p.endswith(".xlsx")]
            self.extracted_file_path = extracted_file_path[0] if extracted_file_path else None
            self.cleaning_paths = [] 

            # get uri if user provided uri in environment
            self.db_uri = os.getenv("MONGODB_URI", self.db_uri)

            # create client for mongodb
            self.db_client = MongoClient(self.db_uri)

            # test connection
            try:
                self.db_client.admin.command("ping")
                print("Mongodb connection successfull")
            except Exception as e:
                raise Exception(f"Mongodb Connection Error: {str(e)}")

            # get collections
            self.db = self.db_client[self.db_name]
            self.data_collection =  self.db[self.db_collection]
            self.schema_collection = self.db[self.db_schema_collection]

            return self
        except Exception as e: 
            logger.error(str(e)) 
            if not isinstance(e, CustomException):
                e = CustomException(e, sys)
            raise e

    def _print_progress(self, count, block_size, total_size):
        "internal method used by 'download' method for printing download progress"
        downloaded = count * block_size
        percent = downloaded / total_size * 100
        if percent>100: 
            percent=100
        print(f"\rDownloaded: {percent:.2f}%", end='')

    def __extract(self): 
        "internal method used to download and extract .zip file"
        try: 
            logger.info("downloading data...")
            print("downloading data...")
            # downlaods data from source uri and saved to zip file to provided path
            urlretrieve(self.source_uri, self.zip_path, reporthook=self._print_progress)

            logger.info("extracting file...")
            print("\nextracting file...")
            # extract downloaded zip file
            with ZipFile(self.zip_path, "r") as zip_ref:
                zip_ref.extractall(self.path)
            self.cleaning_paths.append(self.zip_path)

            if not self.extracted_file_path:
                self.extracted_file_path = [self.path.joinpath(p) for p in os.listdir(self.path) if p.endswith(".xlsx")][0]
        except Exception as e: 
            logger.error(str(e)) 
            if not isinstance(e, CustomException):
                e = CustomException(e, sys)
            raise e

    def __load_concat_generate(self):
        "internal method used to concatenate all sheets to create a single dataframe and generates schema"
        try: 
            logger.info("loading data...")
            print("loading data...")
            # Extract the regular types and date columns dynamically from your schema dictionary
            regular_dtypes = {col: dt for col, dt in PandasFeaturesSchema.items() if not str(dt).startswith('datetime')}
            date_columns = [col for col, dt in PandasFeaturesSchema.items() if str(dt).startswith('datetime')]
            data = pd.read_excel(
                self.extracted_file_path, 
                sheet_name=None, 
                dtype=regular_dtypes, 
                parse_dates=date_columns
                )
            logger.info("concatenating sheets...")
            print("concatenating sheets...")
            self.df = pd.concat(data.values(), ignore_index=True)

            # persist df to disk
            self.df_path = self.path.joinpath("data.csv")
            self.df.to_csv(self.df_path, index=False)

            logger.info("generating schema...") 
            print("generating schema...") 
            self.df_schema = generate_schema(self.df)

            # persist schema to disk
            self.schema_path = self.path.joinpath("schema.yaml")
            dump_yaml(self.df_schema.model_dump(), self.schema_path)

            # add extracted files to cleaning paths
            self.cleaning_paths.append(self.extracted_file_path)
        except Exception as e: 
            logger.error(str(e)) 
            if not isinstance(e, CustomException):
                e = CustomException(e, sys)
            raise e

    def __ingest(self): 
        "internal method used to ingest data and schema to databases"
        try: 
            logger.info("inserting records...")
            print("inserting records...")
            # insert records 
            # records = list(json.loads(self.df.T.to_json()).values())
            records = self.df.to_dict('records')
            self.data_collection.insert_many(records)
            print(f"inserted {len(records)} to database \'{self.db_name}\'")

            # insert schema
            schema = self.df_schema.model_dump()
            self.schema_collection.insert_one(schema)

            # close db connection
            self.db_client.close()
        except Exception as e: 
            logger.error(str(e)) 
            if not isinstance(e, CustomException):
                e = CustomException(e, sys)
            raise e

    def __clean(self): 
        "used to clean files which are created while download and extract"
        try: 
            # clean the directory
            if self.delete:
                logger.info("cleaning all unwanted files...")

                # clean all unwanted files created through out process 
                for path in set(self.cleaning_paths):
                    path.unlink()

                logger.info("cleaning completed")
                print("cleaning completed")
            else: 
                logger.info("user choosen not to clean, not cleaning directory")
                print("user choosen not to clean, not cleaning directory")
        except Exception as e: 
            logger.error(str(e)) 
            if not isinstance(e, CustomException):
                e = CustomException(e, sys)
            raise e

    def get_artifacts(self) -> ETLArtifacts: 
        "used to get artifacts after all operations are completed"
        return ETLArtifacts(
            df=self.df, 
            df_schema=self.df_schema, 
            df_path=self.df_path, 
            schema_path=self.schema_path
        )

    def main(self): 
        "function which runs whole process of ETL"
        try:
            self.__extract()
            self.__load_concat_generate()
            self.__ingest()
            self.__clean()
            return self.get_artifacts()
        except Exception as e: 
            logger.error(str(e)) 
            if not isinstance(e, CustomException):
                e = CustomException(e, sys)
            raise e

