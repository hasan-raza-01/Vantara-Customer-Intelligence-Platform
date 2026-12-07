import sys 


class CustomException(Exception):
    def __init__(self, message: str, sys:sys):

        if not isinstance(message, str): 
                message = str(message)
                
        super().__init__(message)

        _, _, exc_traceback = sys.exc_info()
        file_path = exc_traceback.tb_frame.f_code.co_filename
        line_no = exc_traceback.tb_lineno
        
        self.mssg = f"\n\n\tmessage: {message} \n\tline: {line_no} \n\tpath: {file_path}\n\n"

    def __str__(self) -> str:
        return self.mssg

class ValidationError(Exception): 
    def __init__(self, message: str):
        super().__init__(message)

class NullRateChangedError(Exception): 
    def __init__(self, message: str):
        super().__init__(message)

