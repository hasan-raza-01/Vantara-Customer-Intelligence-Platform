from ..utils.functions import get_logger
from ..utils.exceptions import CustomException, NullRateChangedError, ValidationError
from ..utils.io import load_json, dump_json
from ..utils.types import SchemaModel, DataCleanerConfigType, FinalizedDtypesForFeatures, DataCollectorArtifacts, DataCleanerArtifacts
from ..utils.data import generate_schema, calculate_null_rate, get_unmatched_nullrate_features, check_range
from pydantic import BaseModel, ConfigDict
from sqlalchemy import create_engine, text
from copy import deepcopy
import sys, re, calendar
import pandas as pd
import numpy as np


# get the logger
logger = get_logger("vcip")

class DataCleaner(BaseModel): 
    """
    clean and prepare's raw data for data wrangling process 

    PARAMS: 
        * config (vcip.utils.types.DataCleanerConfigType) : configuration to operate DataCleaner
        * DataCollectorArtifacts (vcip.utils.types.DataCollectorArtifacts) : artifacts returned by DataCollector
    """
    config: DataCleanerConfigType
    data_collector_artifacts: DataCollectorArtifacts
    model_config = ConfigDict(extra='allow')

    def __init_vars(self): 
        "internal method used to initalize vars from config"
        try: 
            # collector vars
            self.data_collector_df = self.data_collector_artifacts.df_
            self.data_collector_schema = self.data_collector_artifacts.schema_
            self.data_collector_df_path = self.data_collector_artifacts.df_path
            self.data_collector_schema_path = self.data_collector_artifacts.schema_path
            self.data_collector_db_url = self.data_collector_artifacts.db_url
            self.data_collector_data_table_name = self.data_collector_artifacts.data_table_name
            self.data_collector_schema_table_name = self.data_collector_artifacts.schema_table_name

            # instance vars
            self.cleaned_data_path = self.config.cleaned_data_path
            self.schema_path = self.config.schema_path
            self.path = self.cleaned_data_path.parent
            self.min_year = self.config.min_year
            self.max_year = self.config.max_year
            self.min_month = self.config.min_month
            self.max_month = self.config.max_month
            self.min_day = self.config.min_day
            self.max_day = self.config.max_day
        except Exception as e: 
            logger.error(str(e))
            if not isinstance(e, CustomException): 
                e = CustomException(e, sys)
            raise e

    def __load(self): 
        "loads data collector artifacts if not provided in param"
        try:
            # data
            if self.data_collector_df.empty: 
                mssg = "data not provided in runtime"
                print(mssg)
                logger.info(mssg)

                mssg = "loading data from local path"
                print(mssg)
                logger.info(mssg)
                
                if not self.data_collector_df_path.exists(): 
                    mssg = "data path doesn't exists"
                    print(mssg)
                    logger.warning(mssg)

                    mssg = "loading data from database"
                    print(mssg)
                    logger.info(mssg)

                    # sqlalchemy engine
                    engine = create_engine(self.db_url)

                    # fetch information from database
                    with engine.connect() as conn: 

                        # query to fetch data from database
                        query = f"SELECT * FROM {self.data_collector_data_table_name};"
                        query = text(query)
                        
                        # fetch data
                        data = conn.execute(query).fetchall()

                        # query to fetch feature names from database
                        query = f"SELECT column_name FROM information_schema.columns WHERE table_schema='public' and table_name='{self.data_collector_data_table_name}';"
                        query = text(query)

                        # fetch feature names
                        results = conn.execute(query).fetchall()

                        # extract feature names into a list
                        columns = [i[0] for i in results]

                        # create pandas dataframe from extracted information
                        self.data_collector_df = pd.DataFrame(data, columns=columns)

                    # dispose the engine
                    engine.dispose()
                else: 
                    self.data_collector_df = pd.read_csv(self.data_collector_df_path)

                mssg = "data loaded successfully"
                print(mssg)
                logger.info(mssg)

            # schema
            if not self.data_collector_schema: 
                mssg = "schema not provided in runtime"
                print(mssg)
                logger.info(mssg)

                mssg = "loading schema from local path"
                print(mssg)
                logger.info(mssg)
                
                if not self.data_collector_schema_path.exists(): 
                    mssg = "schema path doesn't exists"
                    print(mssg)
                    logger.warning(mssg)

                    mssg = "loading schema from database"
                    print(mssg)
                    logger.info(mssg)

                    # sqlalchemy engine
                    engine = create_engine(self.db_url)

                    # fetch information from database
                    with engine.connect() as conn: 

                        # query to fetch schema from db
                        query = f"SELECT schema FROM {self.data_collector_schema_table_name} WHERE dataset='{self.data_collector_data_table_name}';"
                        query = text(query)

                        # fetch schema for selected data from database
                        results = conn.execute(query).fetchall()

                        # collect schema from extracted information
                        self.data_collector_schema = SchemaModel(**results[0][0])

                    # dispose the engine
                    engine.dispose()
                else: 
                    self.data_collector_schema = SchemaModel(**load_json(path=self.data_collector_schema_path))
                    
                mssg = "schema loaded successfully"
                print(mssg)
                logger.info(mssg)
        except Exception as e: 
            logger.error(str(e))
            if not isinstance(e, CustomException): 
                e = CustomException(e, sys)
            raise e

    def __validate_schema(self): 
        "validates schema of raw data"
        try: 
            print("validating schema")
            # generate fresh schema for loaded data
            calculated_schema = generate_schema(self.data_collector_df)
            
            # print unmatched schema
            # calculated_schema_dict = calculated_schema.model_dump()
            # df_schema_dict = self.data_collector_schema.model_dump()
            # for key in calculated_schema_dict: 
            #     if calculated_schema_dict[key] != df_schema_dict[key]: 
            #         print(key)
            #         print("-"*len(key))
            #         for k, v in calculated_schema_dict[key].items(): 
            #             if calculated_schema_dict[key][k] != df_schema_dict[key][k]: 
            #                 print(f"{k}, calculated: {v}, expected: {df_schema_dict[key][k]}")
            # del calculated_schema_dict, df_schema_dict

            # validate schmea
            assert self.data_collector_schema == calculated_schema
            logger.info("schema validation successful")
        except: ...

    def __clean(self): 
        "internal method used to clean raw data"
        try: 
            # make a copy DataFrame
            df = self.data_collector_df.copy()
            logger.info("DataFrame successfully copied")

            # remove duplicate records 
            df.drop_duplicates(inplace=True)
            logger.info("Droped duplicate records")

            # calculate null rate of original data
            initial_nullrate = calculate_null_rate(df)
            self.initial_nullrate = deepcopy(initial_nullrate)
            logger.info("calculation of initial null rate for data completed")

            # strip white spaces and lower features names
            df.columns = ["".join([f.strip().lower() for f in feature.split(" ")]) for feature in df.columns]
            logger.info("striped and lowered names of features of data")

            # convert features into suitable dtypes 
            print("casting features into finalized datatypes")
            for key, dtype in FinalizedDtypesForFeatures.items(): 
                try:
                    df[key] = df[key].astype(dtype)
                except Exception as e: 
                    raise e
            logger.info("type casting completed for all features of data")

            # validate null rate after modification
            assert calculate_null_rate(df) == initial_nullrate

            print("cleaning feature named \'invoice\'")
            # strip & lower invoice number
            df.invoice = df.invoice.str.strip().str.lower()

            # validate null rate after modification
            assert calculate_null_rate(df) == initial_nullrate 
            logger.info("cleaning completed for feature \'invoice\'")

            print("cleaning feature named \'stockcode\'")
            # extract pure alphabetic stockcode 
            pat = re.compile(r'(^\s*[a-zA-Z]+(?:\s+[a-zA-Z]+)*\s*$)')
            pure_alphabetic_sc= [code for code in df.stockcode.str.extract(pat)[0].unique() if str(code).strip()!='']
            if np.nan in pure_alphabetic_sc:
                pure_alphabetic_sc.remove(np.nan)

            # total count of non-product entries
            rec_counts = 0
            for code in pure_alphabetic_sc:
                rec_counts += df[df.stockcode==code].shape[0]
            logger.info(f"{rec_counts} records are non-product entries")

            # drop pure alphabetic codes as they are non-product rentries
            for code in pure_alphabetic_sc:
                df.drop(df[df.stockcode==code].index, axis=0, inplace=True) 
            logger.info("dropped non-product entries")

            # strip and lower stockcode
            df.stockcode = df.stockcode.str.strip().str.lower() 
            logger.info("stripped & lowered stockcode")

            # as few records are deleted new nullrate should be calculated
            del initial_nullrate
            initial_nullrate = calculate_null_rate(df)
            logger.info("cleaning completed for feature \'stockcode\'")

            print("cleaning feature named \'description\'")
            # extract only alpha-numeric and coma charachters and skip all special characters from every description
            patt = re.compile(r"([\w\s,]*)")
            df.description = df.description.str.extract(patt)[0].str.strip().str.lower()
            logger.info("cleaned special characters from description")

            # validate null rate
            assert calculate_null_rate(df) == initial_nullrate 

            # get description with maximum frequency of the stockcode as unified description
            mode_desc_for_stockcode = df[["stockcode", "description"]].groupby("stockcode")["description"].agg(lambda s: s.mode().iloc[0] if not s.mode().empty else None).to_dict()
            mode_desc_for_stockcode["10002"]

            # update original description for each stockcode with mode of the description for the stockcode
            df.description = df[["stockcode", "description"]].groupby("stockcode")["description"].transform(lambda s: s.mode().iloc[0] if not s.mode().empty else None)

            # repalce nan value with empty string 
            df.description = df.description.apply(lambda x: '' if x is np.nan else x)

            # validate null rate
            current_nullrate = calculate_null_rate(df)
            unmatched_nullrate_features = get_unmatched_nullrate_features(initial_nullrate, current_nullrate, ignore="description")
            if unmatched_nullrate_features:
                raise NullRateChangedError(f"null rate for changed for features: {unmatched_nullrate_features}")
            del unmatched_nullrate_features

            # as nan values are updated on description updated null rate will be used
            del initial_nullrate
            initial_nullrate = calculate_null_rate(df)
            logger.info("cleaning completed for feature \'description\'")

            # invoicedate
            print("cleaning not required on feature named \'invoicedate\'")
            logger.info("cleaning not required on feature named \'invoicedate\'")

            print("cleaning feature named \'quantity\'")
            # create another feature named returned to solve negative quantity problem
            df.loc[: , 'returned'] = np.nan
            df.returned = df.returned.astype('O')
            logger.info("created another feature named \'returned\' to handled returned(negative quantity) records")

            # validate null rate
            current_nullrate = calculate_null_rate(df)
            current_nullrate.pop('returned')
            assert current_nullrate == initial_nullrate

            # insert value on feature returned
            df.loc[:, 'returned'] = np.where( (df.quantity<=0), 'yes', 'no')
            df.returned = df.returned.astype('str').str.strip().str.lower()
            logger.info('inserted value on feature \'returned\'')

            # validate null rate
            current_nullrate = calculate_null_rate(df)
            current_nullrate.pop('returned')
            assert current_nullrate == initial_nullrate
            assert df.returned.isnull().sum()==0

            # calculate fresh nullrate
            del initial_nullrate
            initial_nullrate = calculate_null_rate(df)

            # taking abs value of negative figures in quantity 
            df.loc[: , 'quantity'] = df.loc[: , 'quantity'].abs()
            logger.info("taken absolute value of feature quantity")

            # validate null rate
            current_nullrate = calculate_null_rate(df)
            unmatched_nullrate_features = get_unmatched_nullrate_features(initial_nullrate, current_nullrate, ignore="quantity")
            if unmatched_nullrate_features:
                raise NullRateChangedError(f"null rate for changed for features: {unmatched_nullrate_features}")
            del unmatched_nullrate_features

            # records with quantity greater than 20000 are mistyped quantity of order by the customer as they have canceled records
            df.drop(df[df.quantity>20000].index, axis=0, inplace=True)

            # as records are dropped from quantity, updated null rate will be used
            del initial_nullrate
            initial_nullrate = calculate_null_rate(df)
            logger.info("cleaning completed for feature \'quantity\'")

            print("cleaning feature named \'price\'")
            # price>500 are actual outliers
            df.drop(df[df.price>500].index, axis=0, inplace=True)

            # drop records as less than zero refers to accounting adjustment entries and equal to zero refers to free samples
            df.drop(df[df.price<=0].index, axis=0, inplace=True)

            # as records are dropped from price, updated null rate will be used
            del initial_nullrate
            initial_nullrate = calculate_null_rate(df)
            logger.info("cleaning completed for feature \'price\'")

            # customerid
            print("cleaning feature named \'customerid\'")
            # flag null values of customerid with 0
            df.customerid = df.customerid.fillna(0)

            # validate null rate
            current_nullrate = calculate_null_rate(df)
            current_nullrate.pop("customerid")
            initial_nullrate.pop("customerid")
            assert current_nullrate == initial_nullrate

            # as null rate changed for customerid, updated null rate will be used
            del initial_nullrate
            initial_nullrate = calculate_null_rate(df)
            logger.info("cleaning completed for feature \'customerid\'")

            print("cleaning feature named \'country\'")
            # strip & lower country
            df.country = df.country.str.strip().str.lower()

            # validate null rate
            assert calculate_null_rate(df) == initial_nullrate
            logger.info("cleaning completed for feature country")

            # create an instance variable for df
            self.df = df.copy()

            # get final nullrate
            self.final_nullrate = calculate_null_rate(self.df)

            end_mssg = f"{(100-((df.shape[0]/self.data_collector_df.shape[0])*100)):.1f}% of data lost during cleaning."
            print(end_mssg)
            logger.info(end_mssg)

        except Exception as e: 
            logger.error(str(e))
            if not isinstance(e, CustomException): 
                e = CustomException(e, sys)
            raise e

    def __validate(self): 
        "internal method used to validate cleaned data"
        try:             
            print("validating feature named \'invoicedate\'")
            # convert invoicedate feature into pandas datetimeindex for easier checking
            invoicedate = pd.DatetimeIndex(self.df.invoicedate)
            logger.info("collected casted DatetimeIndex invoicedate data")

            # unique years in invoicedate
            unique_years = invoicedate.year.unique().to_list()

            # check leap year 
            leap_year = set()
            for year in unique_years: 
                if calendar.isleap(year): 
                    leap_year.add(year)
            if leap_year: 
                logger.warning(f"leap years found in invoicedate: {", ".join(leap_year)}")
            logger.info("checkup completed for leap year")

            check_range_fails = set()
            # check range of year
            min_val, max_val = self.min_year, self.max_year
            status =  check_range(invoicedate.year, min_val, max_val)
            if not status: 
                check_range_fails.add("year")

            # check range of month
            min_val, max_val = self.min_month, self.max_month
            status =  check_range(invoicedate.month, min_val, max_val)
            if not status: 
                check_range_fails.add("month")

            # check range of day
            min_val, max_val = self.min_day, self.max_day
            status =  check_range(invoicedate.day, min_val, max_val)
            if not status: 
                check_range_fails.add("day")

            # stop if validation fails
            if check_range_fails:
                mssg = f"range check failed for {", ".join(check_range_fails)}" 
                logger.info(mssg)
                raise ValidationError(mssg)
            logger.info("validation completed for feature invoice date")

            # generate schema 
            self.df_schema = generate_schema(self.df)
        except Exception as e: 
            logger.error(str(e))
            if not isinstance(e, CustomException): 
                e = CustomException(e, sys)
            raise e

    def __persist(self): 
        "internal method used to persist cleaned data to local directory"
        try: 
            # persist cleaned dataframe to disk
            self.df.to_csv(self.cleaned_data_path)
            logger.info("cleaned data persisted successfully")

            # persist schema 
            dump_json(self.df_schema, self.schema_path)
            logger.info("schema persisted successfully")
        except Exception as e: 
            logger.error(str(e))
            if not isinstance(e, CustomException): 
                e = CustomException(e, sys)
            raise e

    def get_artifacts(self) -> DataCleanerArtifacts: 
        "this method is useful when \"clean\" method or all computation operation of DataCleaner are performed to get artifacts returned by DataCleaner"
        return DataCleanerArtifacts(
            df_=self.df, 
            schema_=self.df_schema, 
            df_path=self.cleaned_data_path, 
            schema_path=self.schema_path, 
            initial_nullrate=self.initial_nullrate, 
            current_nullrate=self.final_nullrate
        )

    def clean(self): 
        "method that performs all operation for data cleaning"
        try:
            self.__init_vars()
            self.path.mkdir(parents=True, exist_ok=True)
            self.__load()
            self.__validate_schema()
            self.__clean()
            self.__validate()
            self.__persist()
            return self.get_artifacts()
        except Exception as e: 
            logger.error(str(e))
            if not isinstance(e, CustomException): 
                e = CustomException(e, sys)
            raise e

