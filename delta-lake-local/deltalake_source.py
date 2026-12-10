import os
from pathlib import Path
from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent

CSV_PATH = PROJECT_ROOT / "Data" / "BronzeData" / "test_csv_data.csv"
DELTA_PATH = str(PROJECT_ROOT / "Data" / "SilverData" / "test_csv_data")


def build_spark():
    builder = (
        SparkSession.builder
        .appName("delta_lake_local")
        .master("local[*]")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog",
                "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    )
    spark = configure_spark_with_delta_pip(builder).getOrCreate()
    # spark.sparkContext.setLogLevel("WARN")
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def main():
    print("Inside File:--> ", os.path.basename(__file__))
    print("Source Path:", CSV_PATH)
    print("Destination Path:", DELTA_PATH)

    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Source CSV not found: {CSV_PATH}")

    spark = build_spark()
    try:
        df = (
            spark.read.format("csv")
            .option("header", "true")
            .option("inferSchema", "true")
            .load(str(CSV_PATH))
        )
        df = df.toDF(*[c.strip().replace(" ", "_") for c in df.columns])

        df.write.format("delta").mode("overwrite").save(DELTA_PATH)
        print("Successfully converted CSV to Delta format!")

        spark.read.format("delta").load(DELTA_PATH).show()
        DeltaTable.forPath(spark, DELTA_PATH).history() \
            .select("version", "operation", "timestamp").show(truncate=False)
        print("Successfully read Delta table!", DELTA_PATH)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()