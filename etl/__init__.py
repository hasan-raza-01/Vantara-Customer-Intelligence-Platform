from .pipeline import ETLPipeline

def main():
    pipeline = ETLPipeline()
    return pipeline.run()

__all__=["main"]