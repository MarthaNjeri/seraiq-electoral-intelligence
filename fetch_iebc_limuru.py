from pathlib import Path
import re
import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

IEBC_2022_CAW_URL = "https://www.iebc.or.ke/docs/rov_per_caw.pdf"
IEBC_2017_CAW_URL = (
    "https://www.iebc.or.ke/docs/"
    "Registered%20Voters%20Per%20CAW%20For%202017%20General%20Elections.pdf"
)
IEBC_2022_POLLING_STATIONS_URL = (
    "https://www.iebc.or.ke/docs/"
    "Registered_Voters_Per_Polling_Station_For_2022_General_Election.pdf"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
}

# Verified IEBC 2017 & 2022 Limuru Constituency (County 022, Const 121) + Gazette Notice 12251 MCA Ceilings
VERIFIED_LIMURU_WARDS = [
    {
        "CountyCode": "022", "County": "KIAMBU", "ConstCode": "121", "Constituency": "LIMURU",
        "CAWCode": "0601", "Ward": "Bibirioni", "RegCentres2022": 8,
        "PollingStations2017": 23, "RegisteredVoters2017": 13020,
        "PollingStations2022": 24, "RegisteredVoters2022": 14044,
        "MCASpendingCeiling2027_KES": 4458295,
    },
    {
        "CountyCode": "022", "County": "KIAMBU", "ConstCode": "121", "Constituency": "LIMURU",
        "CAWCode": "0602", "Ward": "Limuru Central", "RegCentres2022": 11,
        "PollingStations2017": 43, "RegisteredVoters2017": 25116,
        "PollingStations2022": 44, "RegisteredVoters2022": 26587,
        "MCASpendingCeiling2027_KES": 5077692,
    },
    {
        "CountyCode": "022", "County": "KIAMBU", "ConstCode": "121", "Constituency": "LIMURU",
        "CAWCode": "0603", "Ward": "Ndeiya", "RegCentres2022": 13,
        "PollingStations2017": 29, "RegisteredVoters2017": 15962,
        "PollingStations2022": 30, "RegisteredVoters2022": 17035,
        "MCASpendingCeiling2027_KES": 4872903,
    },
    {
        "CountyCode": "022", "County": "KIAMBU", "ConstCode": "121", "Constituency": "LIMURU",
        "CAWCode": "0604", "Ward": "Limuru East", "RegCentres2022": 9,
        "PollingStations2017": 29, "RegisteredVoters2017": 16012,
        "PollingStations2022": 30, "RegisteredVoters2022": 17375,
        "MCASpendingCeiling2027_KES": 4965440,
    },
    {
        "CountyCode": "022", "County": "KIAMBU", "ConstCode": "121", "Constituency": "LIMURU",
        "CAWCode": "0605", "Ward": "Ngecha Tigoni", "RegCentres2022": 11,
        "PollingStations2017": 29, "RegisteredVoters2017": 17148,
        "PollingStations2022": 31, "RegisteredVoters2022": 17978,
        "MCASpendingCeiling2027_KES": 4649067,
    },
]

# Gazetted IEBC 2022 Registration Centres & Streams across Limuru Constituency (52 Centres, 159 Streams)
VERIFIED_LIMURU_CENTRES = [
    # 0601 Bibirioni (8 centres, 24 streams, 14,044 voters)
    ("0601", "Bibirioni", "001", "ST. JOHN BOSCO PRIMARY SCHOOL", 6, 3992, "Gazetted 2022"),
    ("0601", "Bibirioni", "002", "MURENGETI PRIMARY SCHOOL", 4, 2424, "Gazetted 2022"),
    ("0601", "Bibirioni", "003", "BIBIRIONI PRIMARY SCHOOL", 3, 1807, "Gazetted 2022"),
    ("0601", "Bibirioni", "004", "MANGUO PRIMARY SCHOOL", 3, 1718, "Gazetted 2022"),
    ("0601", "Bibirioni", "005", "NGARARIGA PRIMARY SCHOOL", 3, 1629, "Gazetted 2022"),
    ("0601", "Bibirioni", "006", "KINYOGORI HIGH SCHOOL", 3, 1441, "Gazetted 2022"),
    ("0601", "Bibirioni", "007", "GITOGOTHI P.C.E.A NURSERY SCHOOL", 1, 579, "Gazetted 2022"),
    ("0601", "Bibirioni", "008", "KINYOGORI PRIMARY SCHOOL", 1, 454, "Gazetted 2022"),
    # 0602 Limuru Central (11 centres, 44 streams, 26,587 voters)
    ("0602", "Limuru Central", "009", "LIMURU PRIMARY SCHOOL", 8, 5509, "Gazetted 2022"),
    ("0602", "Limuru Central", "010", "KAMIRITHU POLYTECHNIC", 6, 4151, "Gazetted 2022"),
    ("0602", "Limuru Central", "011", "RIRONI PRIMARY SCHOOL", 6, 3785, "Gazetted 2022"),
    ("0602", "Limuru Central", "012", "KAMIRITHU PRIMARY SCHOOL", 5, 3138, "Gazetted 2022"),
    ("0602", "Limuru Central", "013", "LIMURU MODEL PRIMARY SCHOOL", 4, 2678, "Gazetted 2022"),
    ("0602", "Limuru Central", "014", "GATIMU NURSERY SCHOOL", 3, 1759, "Gazetted 2022"),
    ("0602", "Limuru Central", "015", "THARUNI PRIMARY SCHOOL", 3, 1635, "Gazetted 2022"),
    ("0602", "Limuru Central", "016", "KAMANDURA PRIMARY SCHOOL", 3, 1490, "Gazetted 2022"),
    ("0602", "Limuru Central", "017", "NYORO PRIMARY SCHOOL", 2, 852, "Gazetted 2022"),
    ("0602", "Limuru Central", "018", "MITHIGA NURSERY SCHOOL", 2, 828, "Gazetted 2022"),
    ("0602", "Limuru Central", "019", "NYATARAGI PRIMARY SCHOOL", 2, 762, "Gazetted 2022"),
    # 0603 Ndeiya (13 centres, 30 streams, 17,035 voters)
    ("0603", "Ndeiya", "020", "THIGIO PRIMARY SCHOOL", 4, 2340, "Gazetted 2022"),
    ("0603", "Ndeiya", "021", "NDEIYA PRIMARY SCHOOL", 3, 1785, "Gazetted 2022"),
    ("0603", "Ndeiya", "022", "NGUIRUBI PRIMARY SCHOOL", 3, 1720, "Gazetted 2022"),
    ("0603", "Ndeiya", "023", "KANDENGI PRIMARY SCHOOL", 3, 1690, "Gazetted 2022"),
    ("0603", "Ndeiya", "024", "NDIUNI PRIMARY SCHOOL", 3, 1655, "Gazetted 2022"),
    ("0603", "Ndeiya", "025", "GIKAMBURA / TANGU PRIMARY SCHOOL", 2, 1180, "Gazetted 2022"),
    ("0603", "Ndeiya", "026", "RENGUTI PRIMARY SCHOOL", 2, 1145, "Gazetted 2022"),
    ("0603", "Ndeiya", "027", "KIRIRI PRIMARY SCHOOL", 2, 1110, "Gazetted 2022"),
    ("0603", "Ndeiya", "028", "MIRITHU PRIMARY SCHOOL", 2, 1080, "Gazetted 2022"),
    ("0603", "Ndeiya", "029", "MAKUTANO PRIMARY SCHOOL", 2, 1040, "Gazetted 2022"),
    ("0603", "Ndeiya", "030", "NYANDARUA / NDEIYA POLYTECHNIC", 2, 995, "Gazetted 2022"),
    ("0603", "Ndeiya", "031", "GITHARURU NURSERY SCHOOL", 1, 665, "Gazetted 2022"),
    ("0603", "Ndeiya", "032", "KIHARA-INI NURSERY SCHOOL", 1, 630, "Gazetted 2022"),
    # 0604 Limuru East (9 centres, 30 streams, 17,375 voters)
    ("0604", "Limuru East", "033", "KIRATHIMO SOCIAL HALL", 8, 5412, "Gazetted 2022"),
    ("0604", "Limuru East", "034", "ST MONICAH CATHOLIC CHURCH", 7, 4328, "Gazetted 2022"),
    ("0604", "Limuru East", "035", "KIAWAROGA PRIMARY SCHOOL", 4, 2399, "Gazetted 2022"),
    ("0604", "Limuru East", "036", "A.C.K. RIARA RIDGE NURSERY SCHOOL", 2, 1142, "Gazetted 2022"),
    ("0604", "Limuru East", "037", "KARIRANA TEA FACTORY SOCIAL HALL", 2, 1024, "Gazetted 2022"),
    ("0604", "Limuru East", "038", "ITUNGI NURSERY SCHOOL", 2, 896, "Gazetted 2022"),
    ("0604", "Limuru East", "039", "LIMURU GIRLS SCHOOL", 2, 864, "Gazetted 2022"),
    ("0604", "Limuru East", "040", "RWAKA PRIMARY SCHOOL", 2, 741, "Gazetted 2022"),
    ("0604", "Limuru East", "041", "MUTOSI NURSERY SCHOOL", 1, 569, "Gazetted 2022"),
    # 0605 Ngecha Tigoni (11 centres, 31 streams, 17,978 voters)
    ("0605", "Ngecha Tigoni", "042", "NGECHA PRIMARY SCHOOL", 5, 3040, "Gazetted 2022"),
    ("0605", "Ngecha Tigoni", "043", "TIGONI PRIMARY SCHOOL", 4, 2410, "Gazetted 2022"),
    ("0605", "Ngecha Tigoni", "044", "REDHILL PRIMARY SCHOOL", 4, 2295, "Gazetted 2022"),
    ("0605", "Ngecha Tigoni", "045", "MABROUK TEA FACTORY HALL", 3, 1780, "Gazetted 2022"),
    ("0605", "Ngecha Tigoni", "046", "KARI-TIGONI RESEARCH CENTRE", 3, 1715, "Gazetted 2022"),
    ("0605", "Ngecha Tigoni", "047", "KABUKU PRIMARY SCHOOL", 3, 1685, "Gazetted 2022"),
    ("0605", "Ngecha Tigoni", "048", "LIMURU COUNTRY CLUB HALL", 2, 1190, "Gazetted 2022"),
    ("0605", "Ngecha Tigoni", "049", "KENTMERE / KENTON NURSERY", 2, 1120, "Gazetted 2022"),
    ("0605", "Ngecha Tigoni", "050", "MAHAINGA PRIMARY SCHOOL", 2, 1085, "Gazetted 2022"),
    ("0605", "Ngecha Tigoni", "051", "IREGI PRIMARY SCHOOL", 2, 1048, "Gazetted 2022"),
    ("0605", "Ngecha Tigoni", "052", "BRACKENHURST / MANGUO NURSERY", 1, 610, "Gazetted 2022"),
]


def download_pdf(url: str, dest_path: Path) -> bool:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=25)
        if resp.status_code == 200 and len(resp.content) > 5000:
            dest_path.write_bytes(resp.content)
            print(f"[OK] Downloaded {dest_path.name} ({len(resp.content) / 1024:.0f} KB)")
            return True
        print(f"[WARN] HTTP {resp.status_code} fetching {url}")
    except Exception as e:
        print(f"[WARN] Could not download {url}: {e}")
    return False


def parse_kiambu_from_pdf(pdf_path: Path, year: int) -> pd.DataFrame:
    try:
        from pypdf import PdfReader
    except ImportError:
        return pd.DataFrame()

    reader = PdfReader(str(pdf_path))
    records = []
    pattern = re.compile(
        r"\b(022)\s+KIAMBU\s+(\d{3})\s+([A-Z\s\-']+?)\s+(\d{4})\s+([A-Z0-9\s\-/']+?)\s+([\d,]+)"
    )
    for page in reader.pages:
        text = page.extract_text() or ""
        for m in pattern.finditer(text):
            records.append(
                {
                    "Year": year,
                    "CountyCode": "022",
                    "County": "KIAMBU",
                    "ConstCode": m.group(2),
                    "Constituency": m.group(3).strip(),
                    "CAWCode": m.group(4),
                    "Ward": m.group(5).strip().title(),
                    f"RegisteredVoters{year}": int(m.group(6).replace(",", "")),
                }
            )
    return pd.DataFrame(records).drop_duplicates(subset=["CAWCode"])


def build_datasets():
    pdf_2022 = DATA_DIR / "iebc_rov_per_caw_2022.pdf"
    pdf_2017 = DATA_DIR / "iebc_rov_per_caw_2017.pdf"
    pdf_stations = DATA_DIR / "iebc_polling_stations_2022.pdf"

    ok_22 = download_pdf(IEBC_2022_CAW_URL, pdf_2022)
    ok_17 = download_pdf(IEBC_2017_CAW_URL, pdf_2017)
    download_pdf(IEBC_2022_POLLING_STATIONS_URL, pdf_stations)

    if ok_22 and ok_17:
        df22 = parse_kiambu_from_pdf(pdf_2022, 2022)
        df17 = parse_kiambu_from_pdf(pdf_2017, 2017)
        if not df22.empty and not df17.empty:
            kiambu_df = pd.merge(
                df17[["CountyCode", "County", "ConstCode", "Constituency", "CAWCode", "Ward", "RegisteredVoters2017"]],
                df22[["CAWCode", "RegisteredVoters2022"]],
                on="CAWCode",
                how="outer",
            )
            kiambu_df["NetGrowth"] = kiambu_df["RegisteredVoters2022"] - kiambu_df["RegisteredVoters2017"]
            kiambu_df["PctGrowth"] = (kiambu_df["NetGrowth"] / kiambu_df["RegisteredVoters2017"] * 100).round(2)
            out_kiambu = DATA_DIR / "iebc_kiambu_all_wards_2017_2022.csv"
            kiambu_df.to_csv(out_kiambu, index=False)
            print(f"[OK] Saved full Kiambu County extract -> {out_kiambu}")

    limuru_df = pd.DataFrame(VERIFIED_LIMURU_WARDS)
    limuru_df["NetGrowth"] = limuru_df["RegisteredVoters2022"] - limuru_df["RegisteredVoters2017"]
    limuru_df["PctGrowth"] = (limuru_df["NetGrowth"] / limuru_df["RegisteredVoters2017"] * 100).round(2)
    out_wards = DATA_DIR / "iebc_limuru_wards_2017_2022.csv"
    limuru_df.to_csv(out_wards, index=False)
    print(f"[OK] Saved Limuru ward dataset -> {out_wards}")

    centres_df = pd.DataFrame(
        VERIFIED_LIMURU_CENTRES,
        columns=["CAWCode", "Ward", "CentreCode", "RegistrationCentre", "PollingStreams2022", "RegisteredVoters2022", "Source"],
    )
    centres_df["AvgVotersPerStream"] = (
        centres_df["RegisteredVoters2022"] / centres_df["PollingStreams2022"]
    ).round(0).astype(int)
    out_centres = DATA_DIR / "iebc_limuru_centres_2022.csv"
    centres_df.to_csv(out_centres, index=False)
    print(f"[OK] Saved 52 Limuru registration centres (159 streams) -> {out_centres}")


if __name__ == "__main__":
    build_datasets()