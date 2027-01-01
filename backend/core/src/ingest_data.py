import os
import tempfile
import zipfile
import pandas as pd
from abc import ABC, abstractmethod

# Define an abstract class for Data Ingestor
class DataIngestor(ABC):
    @abstractmethod
    def ingest(self, file_path: str) -> pd.DataFrame:
        """Abstract method to ingest data from a given file."""
        pass

# ✅ Excel Ingestor
class ExcelDataIngestor(DataIngestor):
    def ingest(self, file_path: str) -> pd.DataFrame:
        if not file_path.endswith((".xlsx", ".xls")):
            raise ValueError("The provided file is not an Excel file.")
        df = pd.read_excel(file_path)
        print(f"✅ Ingested Excel file: {file_path}")
        return df

# ✅ CSV Ingestor
class CSVDataIngestor(DataIngestor):
    def ingest(self, file_path: str) -> pd.DataFrame:
        if not file_path.endswith(".csv"):
            raise ValueError("The provided file is not a CSV file.")
        df = pd.read_csv(file_path)
        print(f"✅ Ingested CSV file: {file_path}")
        return df

# ✅ ZIP Ingestor (handles multiple CSV/Excel files)
class ZipDataIngestor(DataIngestor):
    def ingest(self, file_path: str) -> pd.DataFrame:
        if not file_path.endswith(".zip"):
            raise ValueError("The provided file is not a .zip file.")

        dfs = []
        # A temporary folder per upload, so files from different uploads never mix
        with tempfile.TemporaryDirectory() as extracted_dir:
            with zipfile.ZipFile(file_path, "r") as zip_ref:
                zip_ref.extractall(extracted_dir)

            for folder, _, files in os.walk(extracted_dir):
                if "__MACOSX" in folder:
                    continue
                for file in sorted(files):
                    ext = os.path.splitext(file)[1].lower()
                    if ext not in (".csv", ".xlsx", ".xls"):
                        continue
                    ingestor = DataIngestorFactory.get_data_ingestor(ext)
                    df = ingestor.ingest(os.path.join(folder, file))
                    df["__source_file__"] = file  # Track which file each row came from
                    dfs.append(df)

        if not dfs:
            raise ValueError("No CSV or Excel files found in the zip archive.")

        # Merge all DataFrames into one
        combined_df = pd.concat(dfs, ignore_index=True)
        print(f"✅ Ingested {len(dfs)} file(s) from ZIP")
        return combined_df

# ✅ Ingestor Factory
class DataIngestorFactory:
    @staticmethod
    def get_data_ingestor(file_extension: str) -> DataIngestor:
        file_extension = file_extension.lower()
        if file_extension == ".zip":
            return ZipDataIngestor()
        elif file_extension == ".csv":
            return CSVDataIngestor()
        elif file_extension in [".xlsx", ".xls"]:
            return ExcelDataIngestor()
        else:
            raise ValueError(f"No ingestor available for file extension: {file_extension}")

