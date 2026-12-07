from sqlalchemy.orm import declarative_base, sessionmaker 
from sqlalchemy import Column, String
from sqlalchemy.dialects.postgresql import JSONB
import pandas as pd 
import numpy as np
from typing import Iterable
import sys

from .exceptions import CustomException
from .types import SchemaModel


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
                if "mean" in schema:
                    schema.pop("mean")
        return SchemaModel(**schema)
    except Exception as e: 
        raise CustomException(e, sys)

def create_document_and_session(engine, table_name:str = "schema") -> tuple: 
    """creates document type with \'table_name\' and session connected with \'table_name\' through \'engine\'
    
    PARAMS: 
    - engine (sqlalchemy.create_engine(url)) : sqlalchemy engine to connect with database
    - table_name (str) : name of the table to create and store data in Document format
    
    RETURNS: 
    - Document: class to create document for insertion 
    - session: session connected with table
    """
    Base = declarative_base()
    class Document(Base):
        __tablename__ = table_name
        dataset = Column(String, primary_key=True)
        schema = Column(JSONB)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)()
    return ( Document, Session )

# calculates nullrate for features of the dataframe
def calculate_null_rate(
        df: pd.DataFrame
    ) -> dict [str, float]: 
    """
    calculates null rate out of 100
    
    PARAMS:
        * df ( pandas.DataFrame ): an object of pandas dataframe 

    RETURNS:
        ( dict[str,float] ) dictionary containing features name as key and null rate as value
    """
    output = {}
    null_counts = df.isnull().sum().to_dict()
    for feature in df.columns:
        v = null_counts[feature]
        output["".join([f.strip().lower() for f in feature.split(" ")])] = float(np.float16(v/df[feature].shape[0])*100)
    return output

# check range function for invoicedate
def check_range(
        iterable: Iterable, 
        min_val: int | float, 
        max_val: int | float
    ) -> bool: 
    """
    checks range of the iterable

    PARAMS:
        * iterable ( Iterable ) : an object for iteration to calculate minimum and maximum value
        * min_val ( int | float ) : asumed minimum value
        * max_val ( int | float ) : asumed maximum value

    RETURNS: 
        (bool) True if iterable falls between min_val and max_val
    """
    min_cal, max_cal = min(iterable), max(iterable)
    if min_cal<min_val and max_cal>max_val: 
        return False
    return True 

# calculates statistical 5 number summary
def five_num_summary(
        feature: Iterable
    ) -> dict[str, float]: 
    """
    calculates satistical five number summary

    PARAMS: 
        * feature ( Iterable ) : feature data in iterable form

    RETURNS: 
        (dict[str, float]) dictionary containing name of statistical summary and value as key and value

    NOTE: statistical summary refers to Q1, Q3, IQR, Lower bound and Higher bound
    """
    Q1, Q3 = np.quantile(feature, [0.25, 0.75])
    IQR = float(Q3 - Q1)
    lower_bound = float(Q1 - (1.5*IQR))
    higher_bound = float(Q3 + (1.5*IQR))
    return {
        "q1": float(Q1), 
        "q3": float(Q3), 
        "iqr": IQR, 
        "lower_bound": lower_bound, 
        "higher_bound": higher_bound
    }

# provides keys don't prev and curr nullrate 
def get_unmatched_nullrate_features(
    initial_nullrate: dict, 
    current_nullrate: dict, 
    ignore: str
) -> list:
    """used to find keys whoose initial and current nullrate aren't matched
    
    PARAMS: 
        * initial_nullrate (dict): initially calculated null rate 
        * current_nullrate (dict): recently calculated null rate 

    RETURNS: 
        list: list of keys where initial_nullrate and current_nullrate aren't same
    """
    output = []
    for feature in initial_nullrate: 
        if feature != ignore:
            if current_nullrate[feature] != initial_nullrate[feature]:
                output.append(feature)
    return output

