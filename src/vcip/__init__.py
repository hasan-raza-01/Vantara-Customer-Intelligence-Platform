from .pipeline import Pipeline

def main():
    pipeline = Pipeline()
    output = pipeline.train()

    return output

__all__=["main"]