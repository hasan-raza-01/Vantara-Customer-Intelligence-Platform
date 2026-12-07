from .types import SchemaModel
from .exceptions import CustomException

from functools import lru_cache
import pandas as pd
import sys, os, logging, datetime

@lru_cache
def get_logger(name: str | None = None):
    filename_format = datetime.datetime.now().strftime("%d_%m_%Y__%H_%M_%S")
    filename = f"{filename_format}.log"
    folder_name = os.path.join(os.getcwd(), "logs")
    os.makedirs(folder_name, exist_ok=True)
    filepath = os.path.join(folder_name, filename)
    logging.basicConfig(
        level=logging.INFO,
        filename=filepath,
        filemode="a",
        format="[%(asctime)s] - %(name)s - %(levelname)s - %(lineno)s - %(message)s - %(pathname)s",
        datefmt="%d/%m/%Y-%H:%M:%S")
    return logging.getLogger(name)

def generate_schema(
    df:pd.DataFrame
) -> SchemaModel:
    """
    generates json schema of dataframe

    PARAMS: 
    - df (pd.DataFrame) : pandas data frame to generate json schema
    
    RETURNS: 
        .utils.types.SchemaModel: unified type of schema generation for dataframe
    """
    try:
        schema={}

        # add dataset shape
        schema["shape"]=df.shape 

        # add feature's stats
        for feature in df.columns: 
            name = "".join([f.strip().lower() for f in feature.split(" ")])
            schema[name] = df[feature].describe().to_dict()
            schema[name]["type"] = df[feature].dtype.name
            if feature=="invoicedate":
                schema.pop("mean")
        return SchemaModel(**schema)
    except Exception as e: 
        raise CustomException(e, sys)

