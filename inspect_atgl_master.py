
import pandas as pd

companies = pd.read_excel(
    "data/raw/companies.xlsx",
    header=1
)

documents = pd.read_excel(
    "data/raw/documents.xlsx",
    header=1
)

print("\n========== ATGL COMPANY MASTER ==========")

atgl = companies[
    companies["id"].astype(str).str.strip().str.upper() == "ATGL"
]

print(
    atgl[
        ["id", "company_name", "about_company", "website",
         "nse_profile", "bse_profile"]
    ].to_string(index=False)
)

print("\n========== ATGL ANNUAL REPORT YEARS ==========")

atgl_docs = documents[
    documents["company_id"].astype(str).str.strip().str.upper()
    == "ATGL"
].copy()

atgl_docs["Year"] = pd.to_numeric(
    atgl_docs["Year"], errors="coerce"
)

print(
    atgl_docs[["Year", "Annual_Report"]]
    .sort_values("Year")
    .to_string(index=False)
)

print("\n========== AGTL DOCUMENT CHECK ==========")

agtl_docs = documents[
    documents["company_id"].astype(str).str.strip().str.upper()
    == "AGTL"
]

print("AGTL document records:", len(agtl_docs))
