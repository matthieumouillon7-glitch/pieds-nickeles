from __future__ import annotations

import base64
import io
import time
import zipfile
from urllib.parse import parse_qs, urlparse
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import streamlit as st
from PIL import Image


BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "inventaire_chaussures vf.csv"
MAQUETTE_PATH = BASE_DIR / "maquette_fidele.png"
BANNER_PATH = BASE_DIR / "bannière.png"
NEW_PHOTOS_DIR = BASE_DIR / "nouvelles_photos"


st.set_page_config(
    page_title="ERP Logistique - Retours Chaussures... 3 semaines avant retour, puis délai de mise en rayon ? Même pas en rêve ! Le client photographie, et on remet illico en vente soit via le site, soit via la fripperie digitale. A vous de jouer et d'arbitrer",
    page_icon="👟",
    layout="wide",
)


@st.cache_data
def load_inventory(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)

    for column in ("Date_reception", "Date_vente", "Date_retour"):
        df[column] = pd.to_datetime(df[column], errors="coerce")

    numeric_columns = (
        "Etat",
        "Cout_moyen_achat",
        "Cout_moyen_vente",
        "Prix_vente_avec_decote",
        "Pointure",
    )
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df["Prix_vente_HT"] = df["Cout_moyen_vente"] / 1.20
    df["Marge"] = df["Prix_vente_avec_decote"] - df["Cout_moyen_achat"]
    df["Disponible"] = np.where(df["Date_vente"].isna(), "Oui", "Non")
    df["Reservee"] = np.where(
        df["Date_vente"].notna() & df["Date_retour"].isna(),
        "Oui",
        "Non",
    )
    return df


@st.cache_data
def prepare_display_table(df: pd.DataFrame) -> pd.DataFrame:
    table = pd.DataFrame(
        {
            "Id - produit": df["ID"],
            "Modèle": df["Modele"],
            "Quantité": 1,
            "Disponible": df["Disponible"],
            "Réservée": df["Reservee"],
            "Etat": df["Etat"].astype("Int64"),
            "Prix de vente TTC": df["Cout_moyen_vente"].map(
                lambda value: "" if pd.isna(value) else f"{value:,.2f} €"
            ),
            "Prix de vente HT": df["Prix_vente_HT"].map(
                lambda value: "" if pd.isna(value) else f"{value:,.2f} €"
            ),
            "Prix Décoté": df["Prix_vente_avec_decote"].map(
                lambda value: "" if pd.isna(value) else f"{value:,.2f} €"
            ),
            "Marge": df["Marge"].map(
                lambda value: "" if pd.isna(value) else f"{value:,.2f} €"
            ),
            "Pointure": df["Pointure"].astype("Int64"),
        }
    )
    return table


def format_money(value: float) -> str:
    if pd.isna(value):
        return ""
    return f"{value:,.2f} €".replace(",", " ")


def inject_css() -> None:
    st.markdown(
        """
        <style>
        :root {
            --sidebar-bg: #000000;
            --title-blue: #2878d0;
            --action-red: #c8102e;
            --table-purple: #a6a6c8;
        }

        [data-testid="stAppViewContainer"] {
            background: #f7f7f9;
        }

        [data-testid="stHeader"] {
            background: rgba(247, 247, 249, 0.0);
        }

        [data-testid="stSidebar"] {
            background: var(--sidebar-bg);
            border-right: 1px solid #111111;
        }

        [data-testid="stSidebar"] * {
            color: #ffffff;
        }

        [data-testid="stSidebar"] [role="radiogroup"] label {
            min-height: 50px;
            display: flex;
            align-items: center;
            border-bottom: 1px dotted #575757;
            padding: 0 12px;
            margin: 0;
            font-size: 12px;
        }

        [data-testid="stSidebar"] [role="radiogroup"] label[data-selected="true"] {
            background: #1c1c1c;
        }

        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
            gap: 0.4rem;
        }

        .block-container {
            max-width: 1450px;
            padding-top: 1.6rem;
            padding-left: 2rem;
            padding-right: 2rem;
        }

        .header-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 12px;
        }

        .welcome {
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .welcome-icon {
            width: 46px;
            height: 46px;
            border-radius: 50%;
            background: #e8f1ff;
            color: #2878d0;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 22px;
        }

        .welcome-title {
            color: #2878d0;
            font-weight: 700;
            font-size: 18px;
            line-height: 1.1;
        }

        .welcome-subtitle {
            color: #4c4c4c;
            font-size: 13px;
        }

        .profile-icon {
            width: 38px;
            height: 38px;
            border-radius: 50%;
            background: #dfe9f3;
            color: #2878d0;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .card {
            background: #ffffff;
            border: 1px solid #e1e1e1;
            border-radius: 7px;
            box-shadow: 0 2px 5px rgba(0, 0, 0, 0.08);
            min-height: 176px;
            height: 176px;
            padding: 18px;
        }

        .kpi-card {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: space-between;
        }

        .kpi-value {
            color: #111111;
            font-size: 64px;
            line-height: 1.15;
            font-weight: 400;
        }

        .photo-strip {
            width: 100%;
            display: grid;
            grid-template-columns: repeat(6, minmax(0, 1fr));
            gap: 4px;
            margin-bottom: 4px;
        }

        .photo-strip img {
            width: 100%;
            aspect-ratio: 1 / 1;
            object-fit: cover;
            border-radius: 3px;
            border: 1px solid #e1e1e1;
        }

        .source-caption {
            color: #2878d0;
            font-size: 9px;
            line-height: 1.2;
            text-align: center;
            margin-top: 4px;
        }

        .blue-caption {
            color: var(--title-blue);
            font-size: 13px;
            text-align: center;
        }

        .state-grid {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            width: 100%;
            gap: 8px;
            align-items: end;
            text-align: center;
            margin-top: 12px;
        }

        .state-item {
            border-top: 1px solid #2878d0;
            color: #2878d0;
            padding-top: 3px;
        }

        .state-number {
            font-size: 32px;
            line-height: 1.2;
        }

        .state-volume {
            color: #111111;
            font-size: 13px;
            padding-top: 10px;
        }

        .section-title {
            color: var(--title-blue);
            margin: 18px 0 10px 0;
            font-size: 14px;
        }

        .evaluation-card {
            background: #ffffff;
            border: 1px solid #e1e1e1;
            border-radius: 7px;
            box-shadow: 0 2px 5px rgba(0, 0, 0, 0.08);
            min-height: 215px;
            padding: 16px;
        }

        .evaluation-header {
            display: grid;
            grid-template-columns: 1fr 90px 280px;
            align-items: center;
            gap: 12px;
            margin-bottom: 10px;
        }

        .evaluation-label {
            color: var(--action-red);
            font-size: 14px;
        }

        .evaluation-status-red {
            color: var(--action-red);
            font-weight: 700;
        }

        .evaluation-status-green {
            color: #149447;
            font-weight: 700;
        }

        .score-table {
            width: 100%;
            border-collapse: collapse;
            border: 1px solid #d0d0d0;
            font-size: 14px;
        }

        .score-table th {
            background: var(--table-purple);
            color: #ffffff;
            font-weight: 400;
            padding: 6px 10px;
            text-align: left;
        }

        .score-table td {
            border-top: 1px solid #e1e1e1;
            padding: 7px 10px;
            color: #555555;
        }

        .score-table th:last-child,
        .score-table td:last-child {
            text-align: right;
        }

        .product-card {
            display: flex;
            align-items: center;
            gap: 10px;
            border: 1px solid #ededed;
            border-radius: 6px;
            padding: 10px;
            min-height: 92px;
        }

        .products-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 8px;
        }

        .shoe-placeholder {
            width: 82px;
            height: 62px;
            border-radius: 6px;
            background: #eef3f8;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 38px;
        }

        .product-title {
            color: #444444;
            font-size: 14px;
            margin-bottom: 8px;
        }

        .year-value {
            color: #777777;
            font-size: 12px;
        }

        .trend-up {
            color: #149447;
            font-weight: 700;
        }

        .trend-down {
            color: #c8102e;
            font-weight: 700;
        }

        [data-testid="stButton"] button {
            border-radius: 5px;
        }

        [data-testid="stButton"] button[kind="primary"] {
            background: var(--action-red);
            border: 1px solid var(--action-red);
            color: #ffffff;
            font-weight: 700;
        }

        [data-testid="stDataFrame"] {
            background: #ffffff;
        }

        [data-testid="stDataFrame"] thead tr th {
            background: var(--table-purple) !important;
            color: #ffffff !important;
        }

        [data-testid="stDataFrame"] tbody tr:nth-child(even) td {
            background: #f0f0f2;
        }

        @media (max-width: 900px) {
            .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
            }
            .kpi-value {
                font-size: 48px;
            }
            .evaluation-header {
                grid-template-columns: 1fr 60px 220px;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header() -> None:
    st.markdown(
        """
        <div class="header-row">
            <div class="welcome">
                <div class="welcome-icon">⌂</div>
                <div>
                    <div class="welcome-title">Bienvenue</div>
                    <div class="welcome-subtitle">Bonjour soyez les bienvenus sur votre interface d'ERP logistique... 3 semaines avant retour, puis délai de mise en rayon ? Même pas en rêve ! Le client photographie, et on remet illico en vente soit via le site, soit via la fripperie digitale. A vous de jouer et d'arbitrer</div>
                </div>
            </div>
            <div class="profile-icon">●</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def get_photo_strip_html(directory: str) -> str:
    photo_paths = sorted(Path(directory).glob("*"))
    photo_paths = [
        path
        for path in photo_paths
        if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    ]

    thumbnails = []
    for path in photo_paths:
        try:
            with Image.open(path) as image:
                image.thumbnail((96, 96), Image.Resampling.LANCZOS)
                canvas = Image.new("RGB", (96, 96), "#f0f1f3")
                canvas.paste(
                    image.convert("RGB"),
                    ((96 - image.width) // 2, (96 - image.height) // 2),
                )
                buffer = io.BytesIO()
                canvas.save(buffer, format="JPEG", quality=75)
                encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
                thumbnails.append(f'<img src="data:image/jpeg;base64,{encoded}" alt="Photo retour">')
        except (OSError, ValueError):
            continue

    if not thumbnails:
        return ""
    return '<div class="photo-strip">' + "".join(thumbnails) + "</div>"


def count_new_photos() -> int:
    return len(
        [
            path
            for path in NEW_PHOTOS_DIR.glob("*")
            if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
        ]
    )


def save_uploaded_photos(uploaded_files) -> int:
    NEW_PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    saved = 0
    for uploaded_file in uploaded_files:
        suffix = Path(uploaded_file.name).suffix.lower()
        if suffix not in {".jpg", ".jpeg", ".png", ".webp"}:
            continue
        destination = NEW_PHOTOS_DIR / uploaded_file.name
        destination.write_bytes(uploaded_file.getbuffer())
        saved += 1
    return saved


def get_drive_download_url(url: str) -> str:
    parsed = urlparse(url)
    if "drive.google.com" not in parsed.netloc:
        return url

    parts = [part for part in parsed.path.split("/") if part]
    if "file" in parts:
        file_index = parts.index("file")
        if file_index + 1 < len(parts) and parts[file_index + 1] == "d":
            if file_index + 2 < len(parts):
                return f"https://drive.google.com/uc?export=download&id={parts[file_index + 2]}"

    query_id = parse_qs(parsed.query).get("id", [""])[0]
    if query_id:
        return f"https://drive.google.com/uc?export=download&id={query_id}"

    return url


def load_photos_from_url(url: str) -> tuple[int, str]:
    url = url.strip()
    if not url:
        return 0, "Veuillez saisir une URL."

    if "drive.google.com/drive/folders/" in url:
        try:
            import gdown

            NEW_PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
            before = count_new_photos()
            gdown.download_folder(url=url, output=str(NEW_PHOTOS_DIR), quiet=False)
            downloaded = count_new_photos() - before
            if downloaded <= 0:
                downloaded = count_new_photos()
                return downloaded, "Photos chargées depuis Google Drive."
            return downloaded, f"{downloaded} nouvelle(s) photo(s) chargée(s) depuis Google Drive."
        except Exception as exc:
            return 0, f"Impossible de charger le dossier Drive : {exc}"

    download_url = get_drive_download_url(url)
    try:
        response = requests.get(download_url, timeout=30)
        response.raise_for_status()
    except requests.RequestException as exc:
        return 0, f"Impossible de télécharger l'URL : {exc}"

    NEW_PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    content_type = response.headers.get("content-type", "").lower()

    if "application/zip" in content_type or download_url.lower().split("?")[0].endswith(".zip"):
        try:
            with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
                saved = 0
                for member in archive.namelist():
                    suffix = Path(member).suffix.lower()
                    if suffix not in {".jpg", ".jpeg", ".png", ".webp"}:
                        continue
                    destination = NEW_PHOTOS_DIR / Path(member).name
                    destination.write_bytes(archive.read(member))
                    saved += 1
                return saved, f"{saved} photo(s) chargée(s) depuis l'archive."
        except zipfile.BadZipFile:
            return 0, "Le fichier téléchargé n'est pas une archive ZIP valide."

    suffix = Path(urlparse(download_url).path).suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp"}:
        if not content_type.startswith("image/"):
            return 0, "L'URL ne pointe pas vers une image, un dossier Drive ou une archive ZIP."
        suffix = ".jpg"

    filename = f"photo_url_{count_new_photos() + 1}{suffix}"
    (NEW_PHOTOS_DIR / filename).write_bytes(response.content)
    return 1, "Photo chargée depuis l'URL."


def get_recent_counts(df: pd.DataFrame) -> tuple[int, int]:
    date_reference = max(
        df["Date_reception"].max(),
        df["Date_retour"].max(),
    )
    if pd.isna(date_reference):
        return 0, 0

    recent_cutoff = date_reference - pd.Timedelta(days=30)
    new_photos = int(
        df["Date_retour"].ge(recent_cutoff).sum()
        if df["Date_retour"].notna().any()
        else 0
    )
    new_arrivals = int(df["Date_reception"].ge(recent_cutoff).sum())
    return new_photos, new_arrivals


def get_sales_comparison(df: pd.DataFrame) -> pd.DataFrame:
    sold = df[df["Date_vente"].notna()].copy()
    if sold.empty:
        return pd.DataFrame(columns=["Modele", "year_n_minus_1", "year_n"])

    sold["Annee_vente"] = sold["Date_vente"].dt.year
    max_year = int(sold["Annee_vente"].max())
    previous_year = max_year - 1

    top_models = (
        sold[sold["Annee_vente"] == max_year]["Modele"]
        .value_counts()
        .head(2)
        .index.tolist()
    )

    if not top_models:
        top_models = sold["Modele"].value_counts().head(2).index.tolist()

    comparison = pd.DataFrame({"Modele": top_models})
    previous = sold[sold["Annee_vente"] == previous_year]["Modele"].value_counts()
    current = sold[sold["Annee_vente"] == max_year]["Modele"].value_counts()
    comparison["year_n_minus_1"] = comparison["Modele"].map(previous).fillna(0).astype(int)
    comparison["year_n"] = comparison["Modele"].map(current).fillna(0).astype(int)
    return comparison


def run_resale_score_placeholder(df: pd.DataFrame) -> pd.DataFrame:
    del df
    return pd.DataFrame(
        [
            {
                "Modèle": "La Sportive",
                "Probabilité de les revendre rapidement": "Forte",
            },
            {
                "Modèle": "La Classique",
                "Probabilité de les revendre rapidement": "Moyenne",
            },
            {
                "Modèle": "La Citadine",
                "Probabilité de les revendre rapidement": "Faible",
            },
        ]
    )


def render_dashboard(df: pd.DataFrame) -> None:
    render_header()

    st.markdown(
        """
        Vous êtes en charge de la relation client. Sur cette page, retrouvez les
        informations sur les retours avant leur arrivée physique.

        - **Page 1 :** visualisez les retours en cours et repérez ceux à mettre en ligne dès maintenant !
        - **Page 2 :** vérifiez les photos adressées par les clients pour une reclassification manuelle.
        - **Page 3 :** vérifiez le fichier des chaussures en cours de transfert.
        """
    )

    search_query = st.text_input(
        "Rechercher",
        placeholder="Rechercher par ID ou modèle",
        label_visibility="collapsed",
    ).strip()

    with st.form("photo_source_form", border=True):
        url_column, upload_column, submit_column = st.columns([1.3, 1.15, 0.65])
        with url_column:
            source_url = st.text_input(
                "URL du bucket ou Google Drive",
                key="new_photos_source_url",
                placeholder="Coller l'URL du dossier Drive, de l'image ou du bucket",
            )
        with upload_column:
            uploaded_files = st.file_uploader(
                "Ou téléverser des photos",
                type=["jpg", "jpeg", "png", "webp"],
                accept_multiple_files=True,
            )
        with submit_column:
            st.markdown("<div style='height: 28px'></div>", unsafe_allow_html=True)
            submit_photos = st.form_submit_button(
                "Charger les photos",
                type="primary",
                use_container_width=True,
            )

    if submit_photos:
        uploaded_count = save_uploaded_photos(uploaded_files or [])
        if source_url.strip():
            loaded_count, message = load_photos_from_url(source_url)
            if loaded_count:
                st.success(message)
            else:
                st.error(message)
        elif uploaded_count:
            st.success(f"{uploaded_count} photo(s) ajoutée(s).")
        else:
            st.warning("Saisissez une URL ou sélectionnez au moins une photo.")
        st.rerun()

    st.markdown(
        "<div class='section-title' style='margin-top: 8px;'>Réception retours</div>",
        unsafe_allow_html=True,
    )

    new_photos, new_arrivals = get_recent_counts(df)
    new_photos = len(
        [
            path
            for path in NEW_PHOTOS_DIR.glob("*")
            if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
        ]
    )
    state_counts = df["Etat"].value_counts().reindex(range(1, 6), fill_value=0)

    columns = st.columns([1, 1, 1.75], gap="medium")
    with columns[0]:
        photo_strip = get_photo_strip_html(str(NEW_PHOTOS_DIR))
        st.markdown(
            f"""
            <div class="card kpi-card">
                {photo_strip}
                <div class="kpi-value">{new_photos}</div>
                <div class="blue-caption">Nouvelles photos reçues</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with columns[1]:
        st.markdown(
            f"""
            <div class="card kpi-card">
                <div class="kpi-value">{new_arrivals}</div>
                <div class="blue-caption">Nouvelle arrivée à l'entrepôt – dépôt camion</div>
                <div class="source-caption">source : ACCÈS À LA BASE DE DONNÉES</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with columns[2]:
        state_html = "".join(
            [
                (
                    f'<div class="state-item"><div class="state-number">{state}</div>'
                    f'<div class="state-volume">{int(state_counts[state])}</div></div>'
                )
                for state in range(1, 6)
            ]
        )
        st.markdown(
            f"""
            <div class="card">
                <div class="blue-caption" style="text-align:left;">Volume des Modèles reçus à classer</div>
                <div class="state-grid">{state_html}</div>
                <div class="blue-caption" style="margin-top:10px;">Volume des Modèles reçus à classer</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        "<div class='section-title'>Evaluation des retours</div>"
        "<div class='blue-caption' style='text-align:left; margin:-8px 0 8px;'>Nouvelle livraison arrivée en magasin</div>",
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.55, 1], gap="medium")
    with left:
        with st.container(border=True):
            evaluation_done = st.session_state.get("evaluation_done", False)
            status_class = "evaluation-status-green" if evaluation_done else "evaluation-status-red"
            status_text = "oui" if evaluation_done else "non"

            header_left, header_status, header_button = st.columns([1, 0.25, 0.75])
            with header_left:
                st.markdown(
                    "<span class='evaluation-label'>Evaluation réalisée</span>",
                    unsafe_allow_html=True,
                )
            with header_status:
                st.markdown(
                    f"<span class='{status_class}'>{status_text}</span>",
                    unsafe_allow_html=True,
                )
            with header_button:
                photo_count = count_new_photos()
                score_clicked = st.button(
                    "SCORER LES NOUVELLES PAIRES",
                    type="primary",
                    use_container_width=True,
                    disabled=photo_count == 0,
                    help="Ajoutez ou téléchargez les nouvelles photos pour activer l'évaluation.",
                )

            if score_clicked:
                with st.spinner("Simulation de l'analyse des retours en cours..."):
                    time.sleep(0.35)
                st.session_state["evaluation_done"] = True
                st.session_state["resale_scores"] = run_resale_score_placeholder(df)
                st.rerun()

            scores = st.session_state.get("resale_scores")
            if scores is None:
                scores = run_resale_score_placeholder(df)

            score_html = (
                "<table class='score-table'><thead><tr>"
                "<th>Modèle</th><th>Probabilité de les revendre rapidement</th>"
                "</tr></thead><tbody>"
            )
            for _, row in scores.iterrows():
                score_html += (
                    f"<tr><td>{row['Modèle']}</td>"
                    f"<td>{row['Probabilité de les revendre rapidement']}</td></tr>"
                )
            score_html += "</tbody></table>"
            st.markdown(score_html, unsafe_allow_html=True)

    with right:
        comparison = get_sales_comparison(df)
        with st.container(border=True):
            st.markdown(
                "<div class='blue-caption' "
                "style='text-align:left; text-decoration:underline; margin-bottom:10px;'>"
                "Information sur les meilleures ventes"
                "</div>",
                unsafe_allow_html=True,
            )
            product_columns = st.columns(2, gap="small")

            for index, (_, row) in enumerate(comparison.iterrows()):
                previous = int(row["year_n_minus_1"])
                current = int(row["year_n"])
                difference = current - previous
                trend_class = "trend-up" if difference >= 0 else "trend-down"
                trend_symbol = "▲" if difference >= 0 else "▼"
                with product_columns[index]:
                    st.markdown(
                        f"""
                        <div class="product-card">
                            <div class="shoe-placeholder">👟</div>
                            <div>
                                <div class="product-title">{row['Modele']}</div>
                                <div class="year-value">Vente n-1 : {previous}</div>
                                <div class="year-value">Vente n : {current}
                                    <span class="{trend_class}">{trend_symbol}</span>
                                </div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    st.markdown(
        "<div class='section-title' "
        "style='text-decoration:underline; margin-top:18px;'>Titre 1</div>",
        unsafe_allow_html=True,
    )

    display_df = prepare_display_table(df)
    if search_query:
        search_mask = (
            display_df["Id - produit"].astype(str).str.contains(search_query, case=False, na=False)
            | display_df["Modèle"].astype(str).str.contains(search_query, case=False, na=False)
        )
        display_df = display_df[search_mask]

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        height=330,
    )


def render_evaluation_placeholder() -> None:
    render_header()
    st.markdown("## Evaluation des photos reçues")
    st.info("Cette vue présente uniquement le flux attendu avant intégration d'un modèle.")

    if BANNER_PATH.exists():
        st.image(str(BANNER_PATH), use_container_width=True)

    st.markdown(
        """
        <div class="card" style="height:auto; min-height:220px;">
            <h4>Préparation du futur scoring</h4>
            <p>Les résultats seront alimentés ultérieurement par un moteur d'évaluation.</p>
            <p>Pour le POC, utilisez le tableau de bord pour simuler l'évaluation des retours.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_database_view(df: pd.DataFrame) -> None:
    render_header()
    st.markdown("## Accès à la base de données")

    search_query = st.text_input(
        "Filtrer l'inventaire",
        placeholder="ID, modèle, genre ou couleur",
    )
    display_df = prepare_display_table(df)

    if search_query:
        columns = display_df.columns
        searchable = display_df[["Id - produit", "Modèle"]].astype(str)
        if "Genre" in df.columns:
            searchable = pd.concat(
                [
                    searchable,
                    df["Genre"].astype(str).rename("Genre"),
                    df["Couleur"].astype(str).rename("Couleur"),
                ],
                axis=1,
            )

        mask = searchable.apply(
            lambda row: search_query.lower() in " ".join(row).lower(),
            axis=1,
        )
        display_df = display_df.loc[mask]

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        height=650,
    )


def main() -> None:
    inject_css()

    if not CSV_PATH.exists():
        st.error(f"Fichier introuvable : {CSV_PATH.name}")
        st.stop()

    df = load_inventory(str(CSV_PATH))

    with st.sidebar:
        st.markdown(
            "<div style='height:18px'></div>",
            unsafe_allow_html=True,
        )
        page = st.radio(
            "Navigation",
            [
                "DASHBOARD",
                "EVALUATION DES PHOTOS REÇUES",
                "ACCÈS À LA BASE DE DONNÉES",
            ],
            label_visibility="collapsed",
        )
        st.markdown(
            "<div style='position:fixed; bottom:24px; left:20px; font-size:13px;'>"
            "⚙️  Paramétrages"
            "</div>",
            unsafe_allow_html=True,
        )

    if page == "DASHBOARD":
        render_dashboard(df)
    elif page == "EVALUATION DES PHOTOS REÇUES":
        render_evaluation_placeholder()
    else:
        render_database_view(df)


if __name__ == "__main__":
    main()
