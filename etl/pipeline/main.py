from ..components import ExtractTransformLoad
from ..config import ETLConfig
 
 
class ETLPipeline:
    def __init__(self): 
        self.etl = ExtractTransformLoad(config=ETLConfig)

    def run(self): 
        return self.etl.main()
