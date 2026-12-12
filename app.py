from datetime import date, timedelta
import streamlit as st
from magazyn import (
    generuj_towary,
    przyjecie,
    wydanie,
    sortuj_towary,
    podsumowanie_magazynu,
)

st.set_page_config(page_title="Magazyn Spożywczy", page_icon="📦", layout="wide")

st.title("📦 System Zarządzania Magazynem Spożywczym")
st.caption("Etap 1: Wersja w pamięci sesji – daty przydatności, przyjęć, wydań oraz sortowanie")

# Inicjalizacja stanu magazynu tylko raz na sesję
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

# Wskaźniki i alerty magazynowe
statystyki = podsumowanie_magazynu(st.session_state["towary"])
kol1, kol2, kol3 = st.columns(3)
kol1.metric("Liczba indeksów (SKU)", f"{statystyki['pozycje']} poz.")
kol2.metric("Łączny stan magazynowy", f"{statystyki['suma_sztuk']} szt.")
kol3.metric("Przeterminowane", f"{len(statystyki['przeterminowane'])} poz.")

if statystyki["niskie_stany"]:
    st.warning(f"⚠️ Niski stan (< 10 szt.): {', '.join(statystyki['niskie_stany'])}")
if statystyki["przeterminowane"]:
    st.error(f"⛔ Poza terminem przydatności: {', '.join(statystyki['przeterminowane'])}")
if statystyki["wkrotce_waznosc"]:
    st.info(f"⏳ Termin ważności upływa w ciągu 7 dni: {', '.join(statystyki['wkrotce_waznosc'])}")

st.divider()

# Formularz operacji magazynowych (PZ / WZ) z wyborem dat
st.subheader("Rejestracja ruchu magazynowego")

with st.form("formularz_magazynowy", clear_on_submit=True):
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        towar_input = st.text_input(
            "Towar",
            placeholder="np. Mleko UHT 3,2% 1L lub nowy produkt",
        )
    with c2:
        ilosc_input = st.number_input("Ilość", min_value=1, step=1, value=1)
    with c3:
        operacja_input = st.radio(
            "Typ operacji",
            options=["Przyjęcie", "Wydanie"],
            horizontal=True,
        )

    # Pola daty dla przyjęcia i wydania
    d1, d2, d3 = st.columns(3)
    with d1:
        data_przyjecia_input = st.date_input("Data przyjęcia (PZ)", value=date.today())
    with d2:
        data_przydatnosci_input = st.date_input(
            "Termin przydatności do spożycia",
            value=date.today() + timedelta(days=30),
        )
    with d3:
        data_wydania_input = st.date_input("Data wydania (WZ)", value=date.today())

    zatwierdz = st.form_submit_button("Zatwierdź dokument")

if zatwierdz:
    try:
        if operacja_input == "Przyjęcie":
            st.session_state["towary"] = przyjecie(
                st.session_state["towary"],
                towar_input,
                int(ilosc_input),
                data_przydatnosci=data_przydatnosci_input,
                data_przyjecia=data_przyjecia_input,
            )
            st.success(
                f"Przyjęto '{towar_input}' (+{ilosc_input} szt.), "
                f"data przyjęcia: {data_przyjecia_input}, "
                f"termin przydatności: {data_przydatnosci_input}."
            )
        else:
            st.session_state["towary"] = wydanie(
                st.session_state["towary"],
                towar_input,
                int(ilosc_input),
                data_wydania=data_wydania_input,
            )
            st.success(
                f"Wydano '{towar_input}' (-{ilosc_input} szt.), "
                f"data wydania: {data_wydania_input}."
            )

        st.rerun()

    except ValueError as blad:
        st.error(f"Błąd operacji: {blad}")

st.divider()

# Panel sortowania tabeli produktów
st.subheader("Aktualny stan magazynu")

etykiety_sortowania = {
    "Termin przydatności": "termin_przydatnosci",
    "Data przyjęcia": "data_przyjecia",
    "Data wydania": "data_wydania",
    "Alfabet (nazwa)": "alfabet",
}

s1, s2 = st.columns([2, 1])
with s1:
    wybrane_kryterium_etykieta = st.selectbox(
        "Sortuj według",
        options=list(etykiety_sortowania.keys()),
        index=0,
    )
with s2:
    kierunek_etykieta = st.radio(
        "Kierunek sortowania",
        options=["Rosnąco", "Malejąco"],
        horizontal=True,
    )

kryterium_kod = etykiety_sortowania[wybrane_kryterium_etykieta]
rosnaco = kierunek_etykieta == "Rosnąco"

df_posortowany = sortuj_towary(
    st.session_state["towary"],
    kryterium=kryterium_kod,
    rosnaco=rosnaco,
)

st.dataframe(
    df_posortowany,
    use_container_width=True,
    hide_index=True,
    column_config={
        "nazwa": "Nazwa towaru",
        "liczba": st.column_config.NumberColumn("Liczba (szt.)", format="%d"),
        "data_przydatnosci": st.column_config.DateColumn("Termin przydatności", format="YYYY-MM-DD"),
        "data_przyjecia": st.column_config.DateColumn("Data przyjęcia", format="YYYY-MM-DD"),
        "data_wydania": st.column_config.DateColumn("Data wydania", format="YYYY-MM-DD"),
    },
)
