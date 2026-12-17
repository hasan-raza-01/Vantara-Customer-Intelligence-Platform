from pydantic import BaseModel, Field, ConfigDict, field_validator
from pathlib import Path
import pandas as pd
import sqlalchemy

# vars 
PandasDtypeName2SqlalchemyType = {
    "object": sqlalchemy.String(), 
    "str": sqlalchemy.String(), 
    "float64": sqlalchemy.Float(),
    "int64": sqlalchemy.BigInteger(), 
    "datetime64[us]": sqlalchemy.DateTime(),
    "datetime64[ns]": sqlalchemy.DateTime()
}

SqlFeaturesSchema = {
    'Invoice': PandasDtypeName2SqlalchemyType["object"],
    'StockCode': PandasDtypeName2SqlalchemyType["object"],
    'Description': PandasDtypeName2SqlalchemyType["object"],
    'Quantity': PandasDtypeName2SqlalchemyType["int64"],
    'InvoiceDate': PandasDtypeName2SqlalchemyType["datetime64[us]"],
    'Price': PandasDtypeName2SqlalchemyType["float64"],
    'Customer ID': PandasDtypeName2SqlalchemyType["float64"],
    'Country': PandasDtypeName2SqlalchemyType["str"]
}

FinalizedDtypesForFeatures = {
    'invoice': 'str',
    'stockcode': 'str',
    'description': 'str',
    'invoicedate': 'datetime64[us]',
    'quantity': 'int64',
    'price': 'float64',
    'customerid': 'float64',
    'country': 'str'
}

class FrozenBaseModel(BaseModel): 
    model_config = ConfigDict(frozen=True)

# config
class DataCollectorConfigType(FrozenBaseModel): 
    """
    configuration for DataCollector
    
    PARAMS: 
    - mongodb_uri (str | None): mongodb uri to fetch data and schema, defaults to None
    - db_mongodb (str): database which stores collection of the data
    - collection_mongodb (str): collection of mongodb database which stores the data
    - schema_collection_mongodb (str): collection of mongodb database which stores the schema
    - raw_data_path (Path): path to save final dataframe as .csv
    - schema_path (Path): path to save json schema 
    - db_name (str): database name to connect with postgreSQL, defaults to vcip 
    - db_host (str): postgreSQL host address, defaults to 127.0.0.1
    - db_port (int): postgreSQL port to connect, defaults to 5432
    - db_user (str | None): database username for postgreSQL to connect, default to none. Note: if None then env var \"DB_USER\" must be available or throws error
    - db_pass (str | None): database password for postgreSQL to connect, default to none. Note: if None then env var \"DB_PASSWORD\" must be available or throws error
    - table_name (str | None): name of table inside the database, defaults to online_retail_ii
    - schema_table_name (str | None): name of table inside the database to store schema for online_retail_ii dataset(unstructured data), defaults to online_retail_ii_schema
    """ 
    mongodb_uri: str | None = None
    db_mongodb: str
    collection_mongodb: str
    schema_collection_mongodb: str
    raw_data_path: Path
    schema_path: Path
    db_name: str = "vcip"
    db_host: str = "127.0.0.1"
    db_port: int = 5432 
    db_user: str | None = None
    db_pass: str | None = None
    table_name: str = "online_retail_ii"
    schema_table_name: str = "online_retail_ii_schema"

class DataCleanerConfigType(FrozenBaseModel): 
    """
    configuration for DataCleaner

    PARAMS: 
        * cleaned_data_path (Path): path to save cleaned data as a csv file
        * schema_path (Path): path to save schema data as a json file
        * min_year (int): minimum value for the year of feature invoice date to validate
        * max_year (int): maximum value for the year of feature invoice date to validate
        * min_month (int): minimum value for the month of feature invoice date to validate
        * max_month (int): maximum value for the month of feature invoice date to validate
        * min_day (int): minimum value for the day of feature invoice date to validate
        * max_day (int): maximum value for the day of feature invoice date to validate
    """
    cleaned_data_path: Path 
    schema_path: Path
    min_year: int = 2009
    max_year: int = 2011
    min_month: int = 1
    max_month: int = 12
    min_day: int = 1
    max_day: int = 31 
    model_config = ConfigDict(
        arbitrary_types_allowed=True
    )

# pipelines
class DataPipelineConfigType(FrozenBaseModel): 
    collector: DataCollectorConfigType
    cleaner: DataCleanerConfigType

class ModelPipelineConfigType(FrozenBaseModel): 
    ...

# global pipeline config
class ConfigType(FrozenBaseModel): 
    data: DataPipelineConfigType
    # model: ModelPipelineConfigType

# artifacts
class DataCollectorArtifacts(FrozenBaseModel): 
    df_: pd.DataFrame | None = None
    schema_: SchemaModel | None = None
    df_path: Path | None = None
    schema_path: Path | None = None
    db_url: str 
    data_table_name: str 
    schema_table_name: str 
    model_config = ConfigDict(
        arbitrary_types_allowed=True
    )

class DataCleanerArtifacts(FrozenBaseModel): 
    df_: pd.DataFrame | None = None
    schema_: SchemaModel | None = None
    df_path: Path 
    schema_path: Path 
    initial_nullrate: dict
    current_nullrate: dict
    model_config = ConfigDict(
        arbitrary_types_allowed=True
    )


# schema model for generated schema 
class BaseSchema(FrozenBaseModel):
    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        populate_by_name=True,
    )

class InvoiceSchema(BaseSchema):
    count: int
    unique: int
    top: int
    freq: int
    type: str

class StockCodeSchema(BaseSchema):
    count: int
    unique: int
    top: str
    freq: int
    type: str

class DescriptionSchema(BaseSchema):
    count: int
    unique: int
    top: str
    freq: int
    type: str

class QuantitySchema(BaseSchema):
    count: float
    mean: float
    std: float
    min: float
    q25: float = Field(alias="25%")
    q50: float = Field(alias="50%")
    q75: float = Field(alias="75%")
    max: float
    type: str

class InvoiceDateSchema(BaseSchema):
    count: int
    min: pd.Timestamp
    q25: pd.Timestamp = Field(alias="25%")
    q50: pd.Timestamp = Field(alias="50%")
    q75: pd.Timestamp = Field(alias="75%")
    max: pd.Timestamp
    type: str

    @field_validator("min", "q25", "q50", "q75", "max", mode="before")
    @classmethod 
    def parse_timestamp(cls, v): 
        if not isinstance(v, pd.Timestamp): 
            return pd.Timestamp(v)
        return v

class PriceSchema(BaseSchema):
    count: float
    mean: float
    std: float
    min: float
    q25: float = Field(alias="25%")
    q50: float = Field(alias="50%")
    q75: float = Field(alias="75%")
    max: float
    type: str

class CustomerIDSchema(BaseSchema):
    count: float
    mean: float
    std: float
    min: float
    q25: float = Field(alias="25%")
    q50: float = Field(alias="50%")
    q75: float = Field(alias="75%")
    max: float
    type: str

class CountrySchema(BaseSchema):
    count: int
    unique: int
    top: str
    freq: int
    type: str

class SchemaModel(BaseSchema):
    invoice: InvoiceSchema
    stockcode: StockCodeSchema
    description: DescriptionSchema
    quantity: QuantitySchema
    invoicedate: InvoiceDateSchema
    price: PriceSchema
    customerid: CustomerIDSchema
    country: CountrySchema

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
    )

