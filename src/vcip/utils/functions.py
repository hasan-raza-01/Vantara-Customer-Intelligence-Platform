import random
import numpy as np
import torch
from functools import lru_cache
import os, logging, datetime

def set_seed(seed:int):
    """
    set seeding to a fixed number

    PARAMS: 
        - seed (int) : integer to fix seeding
    """
    random.seed(seed)  # Set seed for Python's random
    np.random.seed(seed)  # Set seed for NumPy
    torch.manual_seed(seed)  # Set seed for PyTorch (CPU)
    torch.cuda.manual_seed(seed)  # Set seed for PyTorch (GPU)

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



