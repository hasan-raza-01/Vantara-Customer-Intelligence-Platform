from ..utils import ETLConfigType
from ..constants import ETLConstants

ETLConfig = ETLConfigType(
    source_uri=ETLConstants.source_uri,
    path=ETLConstants.path,
    delete=ETLConstants.delete,
    db_name=ETLConstants.db_name,
    db_collection=ETLConstants.db_collection,
    db_schema_collection=ETLConstants.db_schema_collection
)

