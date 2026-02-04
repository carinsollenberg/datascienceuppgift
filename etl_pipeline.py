import pandas as pd
import sqlite3

# ======================
# EXTRACT
# ======================

def load_data(csv_path: str) -> pd.DataFrame:
    """Läser in rådata från CSV."""
    return pd.read_csv(csv_path)


# ======================
# TRANSFORM – CLEANING
# ======================

def clean_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Konverterar datumkolumner till datetime (robust mot blandade format)."""
    df = df.copy()
    date_cols = [
        "orderdatum",
        "önskat_leveransdatum",
        "faktiskt_leveransdatum",
        "recensionsdatum",
    ]
    for col in date_cols:
        if col in df.columns:
            df[col] = pd.to_datetime(
                df[col],
                dayfirst=True,
                format="mixed",
                errors="coerce",
            )
    return df


def clean_numeric(df: pd.DataFrame) -> pd.DataFrame:
    """Städar och konverterar numeriska kolumner."""
    df = df.copy()
    num_cols = ["pris", "antal", "vikt_gram"]

    for col in num_cols:
        if col in df.columns:
            df[col] = (
                df[col]
                .astype(str)
                .str.replace(r"\s+", "", regex=True)        # ta bort mellanslag
                .str.replace(",", ".", regex=False)         # decimal-komma → punkt
                .str.replace(r"[^\d\.-]", "", regex=True)   # ta bort bokstäver/tecken
                .replace("", pd.NA)
            )
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "antal" in df.columns:
        df["antal"] = df["antal"].astype("Int64")

    return df


def clean_kategori(df: pd.DataFrame) -> pd.DataFrame:
    """Standardiserar kategori (lowercase + trim)."""
    df = df.copy()
    if "kategori" in df.columns:
        df["kategori"] = df["kategori"].astype(str).str.strip().str.lower()
    return df


def clean_sasong(df: pd.DataFrame) -> pd.DataFrame:
    """Standardiserar säsong till huvudkategorier. Okända → 'okänd'."""
    df = df.copy()
    if "säsong" not in df.columns:
        return df

    df["säsong"] = (
        df["säsong"]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    sasong_map = {
        # Alla / året runt
        "alla": "alla",
        "all year": "alla",
        "hela året": "alla",
        "året runt": "alla",

        # Vår
        "vår": "vår",
        "tidig vår": "vår",
        "spring": "vår",
        "early spring": "vår",
        "april-maj": "vår",
        "q2": "vår",
        "v2024": "vår",

        # Sommar
        "sommar": "sommar",
        "summer": "sommar",

        # Höst
        "höst": "höst",
        "autumn": "höst",

        # Vinter
        "vinter": "vinter",
        "winter": "vinter",
    }

    df["säsong"] = df["säsong"].replace(sasong_map)

    allowed = {"alla", "vår", "sommar", "höst", "vinter"}
    df.loc[~df["säsong"].isin(allowed), "säsong"] = "okänd"

    return df



def clean_leveranszon(df: pd.DataFrame) -> pd.DataFrame:
    """Standardiserar leveranszon till Zon 1–5. Övrigt/NaN → 'okänd'."""
    df = df.copy()
    if "leveranszon" not in df.columns:
        return df

    # lowercase + trim
    z = (
        df["leveranszon"]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    # extrahera siffra 1–5
    extracted = z.str.extract(r"([1-5])", expand=False)

    # skapa standardformat
    df["leveranszon"] = extracted.apply(
        lambda x: f"Zon {x}" if pd.notna(x) else "okänd"
    )

    return df



# ======================
# FEATURE ENGINEERING
# ======================

def feature_engineering(df: pd.DataFrame) -> pd.DataFrame:
    """Skapar analyskolumner."""
    df = df.copy()

    # Intäkt per orderrad
    if {"pris", "antal"}.issubset(df.columns):
        df["radintäkt"] = df["pris"] * df["antal"]

    # År + kvartal
    if "orderdatum" in df.columns:
        df["år_kvartal"] = df["orderdatum"].dt.to_period("Q").astype(str)
        df["veckodag"] = df["orderdatum"].dt.day_name()

    # Leveranstider
    if {"faktiskt_leveransdatum", "orderdatum"}.issubset(df.columns):
        df["leveranstid_dagar"] = (
            df["faktiskt_leveransdatum"] - df["orderdatum"]
        ).dt.days

    if {"faktiskt_leveransdatum", "önskat_leveransdatum"}.issubset(df.columns):
        df["leveransförsening_dagar"] = (
            df["faktiskt_leveransdatum"] - df["önskat_leveransdatum"]
        ).dt.days
        df["är_försenad"] = df["leveransförsening_dagar"] > 0

    # Finns recension?
    if "recension_text" in df.columns:
        df["har_recension"] = df["recension_text"].notna()

    return df


# ======================
# PIPELINE
# ======================

def run_pipeline(csv_path: str) -> pd.DataFrame:
    """Kör hela ETL-pipelinen från rådata till färdig analysdata."""
    df = load_data(csv_path)
    df = clean_dates(df)
    df = clean_numeric(df)
    df = clean_kategori(df)
    df = clean_sasong(df)
    df = clean_leveranszon(df)
    df = feature_engineering(df)
    return df


# ======================
# LOAD
# ======================

def load_to_sqlite(
    df: pd.DataFrame,
    table_name: str,
    db_path: str = "gronagarden.db",
    if_exists: str = "replace",
) -> None:
    """Sparar DataFrame till SQLite."""
    conn = sqlite3.connect(db_path)
    df.to_sql(table_name, conn, if_exists=if_exists, index=False)
    conn.close()
# ======================