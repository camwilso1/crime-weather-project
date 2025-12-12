import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

def visualize():
    p = Path("merged.csv")
    if not p.exists():
        raise FileNotFoundError("merged.csv not found — run analysis first.")

    df = pd.read_csv(p)
    print("Loaded columns:", df.columns.tolist())

    # ------------------------------------------------
    # 0) Ensure date column is parsed & sorted
    # ------------------------------------------------
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date")

    # ------------------------------------------------
    # 1) BAR CHART (Temp Category → Crime Count)
    # ------------------------------------------------
    if "temp_bin" in df.columns:
        grouped = (
            df.groupby("temp_bin")["crime_count"]
            .sum()
            .reindex(["Cold", "Mild", "Warm", "Hot"], fill_value=0)
        )

        plt.figure(figsize=(7, 4))
        grouped.plot(kind="bar", color="red")
        plt.title("Crime Count by Temperature Category")
        plt.xlabel("Temperature Category")
        plt.ylabel("Crime Count")
        plt.tight_layout()
        plt.savefig("chart_temp_bins.png")
        plt.show()
        print("Saved chart_temp_bins.png")

    # ------------------------------------------------
    # 2) SCATTERPLOT (Temp Category vs Crime Count)
    # ------------------------------------------------
    if "temp_bin" not in df.columns:
        raise ValueError("temp_bin column missing from merged.csv")

    if "crime_count" not in df.columns:
        raise ValueError("crime_count column missing from merged.csv")

    bin_to_num = {"Cold": 1, "Mild": 2, "Warm": 3, "Hot": 4}
    df["temp_numeric"] = df["temp_bin"].map(bin_to_num)

    plt.figure(figsize=(7, 4))
    plt.scatter(df["temp_numeric"], df["crime_count"], c="red")
    plt.title("Crime Count vs Temperature Category (Scatterplot)")
    plt.xlabel("Temperature Category (1=Cold, 4=Hot)")
    plt.ylabel("Crime Count")
    plt.xticks([1, 2, 3, 4], ["Cold", "Mild", "Warm", "Hot"])
    plt.tight_layout()
    plt.savefig("scatterplot_temp_bins_numeric.png")
    plt.show()
    print("Saved scatterplot_temp_bins_numeric.png")

    # ------------------------------------------------
    # 3) Crimes Per Day Line Plot (fixed date labels)
    # ------------------------------------------------
    if "date" in df.columns and "crime_count" in df.columns:

        plt.figure(figsize=(14, 6))
        plt.plot(df["date"], df["crime_count"], marker="o")

        plt.title("Crimes Per Day")
        plt.xlabel("Date")
        plt.ylabel("Number of Crimes")

        import matplotlib.dates as mdates
        ax = plt.gca()

        # Automatically choose the best ticks and formatting
        locator = mdates.AutoDateLocator()
        formatter = mdates.AutoDateFormatter(locator)

        ax.xaxis.set_major_locator(locator)
        ax.xaxis.set_major_formatter(formatter)

        plt.gcf().autofmt_xdate()   # Nicely rotate/format ticks
    
        plt.tight_layout()
        plt.savefig("crimes_per_day.png")
        plt.show()
        print("Saved crimes_per_day.png")


    if __name__ == "__main__":
        visualize()






