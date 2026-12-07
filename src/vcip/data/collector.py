from pydantic import BaseModel, model_validator, ConfigDict
from sqlalchemy import create_engine, text
from sqlalchemy_utils import create_database, database_exists
from pymongo import MongoClient
import pandas as pd
import sys, time, os

from ..utils.data import create_document_and_session
from ..utils.functions import get_logger
from ..utils.exceptions import CustomException
from ..utils.io import dump_json, load_json
from ..utils.types import (
    SchemaModel,
    SqlFeaturesSchema, 
    DataCollectorConfigType, 
    DataCollectorArtifacts
)

# get logger
logger = get_logger("vcip")

# main class for data collection operations
class DataCollector(BaseModel): 
    """
    DESCRIPTION: Collects data from internet using urllib.request.urlretrieve

    PARAMS: 
    - config (DataCollectorConfigType): configuration following .utils.types.DataCollectorConfigType
    """
    
    config: DataCollectorConfigType
    model_config = ConfigDict(extra='allow')

    @model_validator(mode="after")
    def post_init(
            self
    ):
        try: 
            # initialize all required variables
            self.__init_vars()

            # get uri for mongodb if available in environment variables
            self.mongodb_uri = os.getenv("MONGODB_URI", self.mongodb_uri)

            ## recheck for value if still None raise error
            if not self.mongodb_uri:
                raise EnvironmentError("no database uri provided to connect with mongodb, either provide in input param \"mongodb_uri\" or set env var \"MONGODB_URI\"")

            # create mongodb connection
            self.mongodb_client = MongoClient(self.mongodb_uri)

            # collect db user & password 
            if not self.db_user: 
                self.db_user = os.getenv("DB_USER")
            if not self.db_pass:
                self.db_pass = os.getenv("DB_PASSWORD")

            ## recheck for value if still None raise error
            if not self.db_user:
                raise EnvironmentError("no database user provided, either provide in input param \"db_user\" or set env var \"DB_USER\"")
            if not self.db_pass: 
                raise EnvironmentError(f"no password provided for user \"{self.db_user}\", either  provide in input param \"db_pass\" or set env var \"DB_PASSWORD\"")

            self.db_url = f"postgresql+psycopg://{self.db_user}:{self.db_pass}@{self.db_host}:{self.db_port}/{self.db_name}"

            return self
        except Exception as e: 
            logger.error(str(e))
            if not isinstance(e, CustomException):
                e = CustomException(e, sys)
            raise e

    def __init_vars(self): 
        "internal method used to initialize all params from config"
        try:
            # input vars
            self.mongodb_uri = self.config.mongodb_uri
            self.mongodb_database = self.config.db_mongodb
            self.mongodb_collection = self.config.collection_mongodb
            self.mongodb_collection_schema = self.config.schema_collection_mongodb
            self.raw_data_path = self.config.raw_data_path
            self.schema_path = self.config.schema_path
            self.db_name = self.config.db_name
            self.db_host = self.config.db_host
            self.db_port = self.config.db_port
            self.db_user = self.config.db_user
            self.db_pass = self.config.db_pass
            self.table_name = self.config.table_name
            self.schema_table_name = self.config.schema_table_name 

            # instance vars to operate
            self.path = self.raw_data_path.parent 
            self.path.mkdir(parents=True, exist_ok=True)
        except Exception as e: 
            logger.error(str(e))
            if not isinstance(e, CustomException):
                e = CustomException(e, sys)
            raise e

    def __fetch(self):
        "fetch data and schema from database and validate the data against schema"
        try:
            # get collection
            self.collection = self.mongodb_client[ self.mongodb_database ][ self.mongodb_collection ]
            self.schema_collection = self.mongodb_client[ self.mongodb_database ][ self.mongodb_collection_schema ]
            logger.info("recieved collection for mongodb")

            # fetch schema
            print("fetching schema...")
            logger.info("fetching schema...")
            schema = self.schema_collection.find_one()
            schema.pop("_id")

            # get schema
            self.df_schema = SchemaModel(**schema)
            
            # fetch data
            print("fetching records...")
            logger.info("fetching records...")
            records = self.collection.find()

            # get data
            self.df = pd.DataFrame(records)
            self.df.drop("_id", axis=1, inplace=True)
            logger.info(f"dataset have {self.df.shape[0]} rows and {self.df.shape[1]} columns")

            # close mongodb connection
            self.mongodb_client.close()
        except Exception as e: 
            logger.error(str(e))
            if not isinstance(e, CustomException):
                e = CustomException(e, sys)
            raise e

    def __persist_and_ingest(self): 
        "persists data and schema to local directory and ingest it to database"
        try: 
            # persist data to local directory 
            logger.info("persist data...")
            print("persist data...")
            start_time = time.time()
            self.df.to_csv(self.raw_data_path, index=False)
            mssg = f"time taken to persist data to local: {(time.time()-start_time):.2f} sec"
            logger.info(mssg)

            logger.info("persist schema...")
            print("persist schema...")
            dump_json(self.df_schema.model_dump(), self.schema_path)

            # connect with db, ingest data
            engine = create_engine(self.db_url)

            # create database if not exists
            if not database_exists(engine.url):
                create_database(engine.url)
                logger.info("database creation successful")
            else: 
                logger.info("database already exists")

            # insert data to db
            logger.info("inserting records to PostgreSQL...")
            print("inserting records to PostgreSQL...")
            start_time = time.time()
            self.df.to_sql(
                name = self.table_name, 
                con = engine, 
                if_exists = "replace",
                index=False,
                dtype = SqlFeaturesSchema
            )
            mssg = f"time taken to insert records is {(time.time()-start_time):.2f} seconds"
            logger.info(mssg)

            # insert schema to db
            logger.info("inserting schema to PostgreSQL...")
            print("inserting schema to PostgreSQL...")
            Document, session = create_document_and_session(engine, self.schema_table_name)
            schema = load_json(
                s=dump_json(
                    data=self.df_schema.model_dump()
                )
            )
            doc = Document(
                dataset = self.table_name, 
                schema = schema
            )
            session.merge(doc)
            session.commit()

            # close db engine
            engine.dispose()
        except Exception as e: 
            logger.error(str(e)) 
            if not isinstance(e, CustomException):
                e = CustomException(e, sys)
            raise e

    def get_artifacts(self) -> DataCollectorArtifacts: 
        "this method is useful when \"collect\" method or all computation operation of DataCollector are performed to get artifacts returned by DataCollector"
        return DataCollectorArtifacts(
                df_=self.df, 
                schema_=self.df_schema, 
                df_path=self.raw_data_path, 
                schema_path=self.schema_path, 
                db_url=self.db_url,
                data_table_name=self.table_name,
                schema_table_name=self.schema_table_name
            )

    def collect(self) -> DataCollectorArtifacts: 
        """runs full process of DataCollector
        
            RETURNS: vcip.utils.types.DataCollectorArtifacts
        """
        try:
            start_time = time.time()
            self.__fetch()
            self.__persist_and_ingest()
            message = f"time taken by DataCollector: {(time.time() - start_time):.1f} sec"
            logger.info(message)
            return self.get_artifacts()
        except Exception as e: 
            logger.error(str(e))
            if not isinstance(e, CustomException):
                e = CustomException(e, sys)
            raise e

