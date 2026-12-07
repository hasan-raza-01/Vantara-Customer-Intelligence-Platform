from dotenv import load_dotenv 
load_dotenv()

from etl import main as etl
from vcip import main as vcip

if __name__=="__main__":
    print()
    
    print("Extract Transform Load")
    print("----------------------")
    print(list(etl().model_dump().keys()), "\n\n")

    print("Customer-Intelligence")
    print("---------------------")
    print(list(vcip().model_dump().keys()), "\n\n")
