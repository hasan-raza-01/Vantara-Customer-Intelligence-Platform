from pydantic import BaseModel, ConfigDict, Field, field_validator
from pathlib import Path
import numpy as np 
import pandas as pd


PandasDtypeName2Class = {
    "object": np.object_, 
    "str": pd.StringDtype(storage='python', na_value=np.nan), 
    "float64": np.float64,
    "int64": np.int64, 
    "datetime64[us]": np.dtype("datetime64[us]"),
    "datetime64[ns]": np.dtype("datetime64[ns]")
}

PandasFeaturesSchema = {
    'Invoice': PandasDtypeName2Class["object"],
    'StockCode': PandasDtypeName2Class["object"],
    'Description': PandasDtypeName2Class["object"],
    'Quantity': PandasDtypeName2Class["int64"],
    'InvoiceDate': PandasDtypeName2Class["datetime64[us]"],
    'Price': PandasDtypeName2Class["float64"],
    'Customer ID': PandasDtypeName2Class["float64"],
    'Country': PandasDtypeName2Class["str"]
}

# schema model for generated schema 
class BaseSchema(BaseModel):
    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        populate_by_name=True,
        frozen=True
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

class ETLConfigType(BaseModel): 
    """Configuration for ExtractTransformLoad

    PARAMS: 
    * source_uri (str) : source uri to get data file
    * path (Path) : path to save and extract file, defaults to dataset
    * delete (bool) : cleans file downloaded and extracted files if set to True, defaults to True
    * db_uri (str) : remote mongodb cluster uri to connect, defaults to localhost:27017
    * db_name (str) : database name available at cluster, defaults to vcip
    * db_collection (str) : collection name to save data, defaults to online_retail_ii
    * db_schema_collection (str) : collection name to save schema of the data, defaults to schema
    """
    source_uri: str 
    path: Path  = "dataset"
    delete: bool = True
    db_uri: str = "localhost:27017"
    db_name: str = "vcip"
    db_collection: str = "online_retail_ii"
    db_schema_collection: str = "schema"
    model_config = ConfigDict(
        arbitrary_types_allowed=True
    )

