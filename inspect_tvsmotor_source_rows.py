
import pandas as pd

path = "data/raw/cashflow.xlsx"

df = pd.read_excel(path, header=1)

# Locate TVSMOTOR March 2022
mask = (
    df["company_id"].astype(str).str.strip().str.upper().eq("TVSMOTOR")
    & df["year"].astype(str).str.strip().eq("Mar 2022")
)

matches = df.index[mask].tolist()

if not matches:
    print("TVSMOTOR March 2022 not found.")
else:
    for index in matches:
        print("\nTarget Excel dataframe index:", index)
        print("\nPrevious, target and next records:")
        print(
            df.iloc[max(0, index - 2): index + 3]
            .to_string(index=False)
        )

        print("\nOriginal Excel cell values:")
        raw = pd.read_excel(path, header=None)
        # header=1 means dataframe row 0 starts at Excel row 3
        excel_row = index + 3

        print(
            raw.iloc[excel_row - 1]
            .to_string()
        )
