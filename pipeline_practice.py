import pandas as pd
from pathlib import Path
import psycopg
from getpass import getpass

BASE_DIR = Path(__file__).resolve().parent

def extract():
    return pd.read_csv(BASE_DIR / "try_pipeline_practice.csv")

def transform(raw_df):
    clean_df = raw_df.copy()

    clean_df = clean_df.drop_duplicates(subset=["loan_id"])
    clean_df["client_name"] = clean_df["client_name"].str.strip()
    clean_df["city"] = clean_df["city"].str.strip().str.title()
    clean_df["amount"] = pd.to_numeric(clean_df["amount"], errors="coerce")
    clean_df["credit_rating"] = pd.to_numeric(clean_df["credit_rating"], errors="coerce")
    clean_df["issue_date"] = pd.to_datetime(clean_df["issue_date"], errors="coerce")

    mask = (
            (clean_df["amount"] > 0)
            & (clean_df["credit_rating"] > 0)
            & clean_df["issue_date"].notna()
    )

    valid_df = clean_df.loc[mask].copy()
    review_df = clean_df.loc[~mask].copy()

    return valid_df, review_df


def load(valid_df):
    password = getpass("Пароль: ")

    with psycopg.connect(
        host="localhost",
        port=5432,
        dbname="loans_training",
        user="postgres",
        password=password
    ) as conn:
        print("Підключився! Рядків для запису:", len(valid_df))
        with conn.cursor() as cur:
            for row in valid_df.itertuples(index=False):
                cur.execute(
                    """INSERT INTO public.practice_loans
                       (loan_id, client_name, city, amount, credit_rating, issue_date)
                       VALUES (%s, %s, %s, %s, %s, %s)
                       ON CONFLICT (loan_id) DO NOTHING""",
                    (row.loan_id, row.client_name, row.city,
                     row.amount, row.credit_rating, row.issue_date),
                )

try:
    raw_df = extract()
    valid_df, review_df = transform(raw_df)
    load(valid_df)
    valid_df.to_csv(BASE_DIR / "valid_loans.csv", index=False)
    review_df.to_csv(BASE_DIR / "review_loans.csv", index=False)
except FileNotFoundError:
    print("Файл не знайдено!")
