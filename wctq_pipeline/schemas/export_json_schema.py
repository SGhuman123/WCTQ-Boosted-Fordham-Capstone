"""
Write the shared formats as JSON Schema files, for teammates and the CYTA
team who do not use our Python code.

    python -m wctq_pipeline.schemas.export_json_schema
"""
import json
from pathlib import Path

from wctq_pipeline.schemas.change_record import ChangeRecord
from wctq_pipeline.schemas.chunk import Chunk

OUT = Path(__file__).resolve().parent / "json"


def main():
    OUT.mkdir(exist_ok=True)
    for name, model in [("change_record", ChangeRecord), ("chunk", Chunk)]:
        path = OUT / (name + ".schema.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(model.model_json_schema(), f, indent=2)
        print("wrote", path)


if __name__ == "__main__":
    main()
