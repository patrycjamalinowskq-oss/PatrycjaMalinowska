from datetime import date, timedelta
import streamlit as st
from magazyn import (
    generuj_towary,
    przyjecie,
    wydanie,
    sortuj_towary,
    towary_ponizej_tygodnia_waznosci,
    podsumowanie_magazynu,
)

st.set_page_config(page_title="Magazyn Spożywczy", page_icon="📦", layout="wide")

st.title("📦 System Zarządzania Magazynem Spożywczym")
st.caption("Etap 1: Ceny netto/brutto, zapotrzebowanie 14-dniowe, kontrola terminu < 7 dni oraz sortowanie")

# Inicjalizacja stanu magazynu oraz komunikatu po operacji tylko raz na sesję
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

if "ostatni_komunikat" not in st.session_state:
    st.session_state["ostatni_komunikat"] = None

# Wyświetlenie jasnego komunikatu po ostatnim przyjęciu lub wydaniu
if st.session_state["ostatni_komunikat"] is not None:
    typ, tresc = st.session_state["ostatni_komunikat"]
    if typ == "sukces":
        st.success(f"✅ {tresc}")
    elif typ == "blad":
        st.error(f"❌ {tresc}")
    st.session_state["ostatni_komunikat"] = None

# Wskaźniki KPI magazynu (ilość, zapotrzebowanie na 14 dni, wartość netto/brutto)
statystyki = podsumowanie_magazynu(st.session_state["towary"])
k1, k2, k3, k4 = st.columns(4)
k1.metric("Pozycje asortymentowe", f"{statystyki['pozycje']} SKU")
k2.metric("Stan łączny", f"{statystyki['suma_sztuk']} szt.")
k3.metric("Zapotrzebowanie (14 dni)", f"{statystyki['zapotrzebowanie_14d']} szt.")
k4.metric(
    "Wartość zapasu (brutto)",
    f"{statystyki['wartosc_brutto']:.2f} zł",
    delta=f"Netto: {statystyki['wartosc_netto']:.2f} zł",
)

st.divider()

# Formularz operacji magazynowych (PZ / WZ)
st.subheader("Rejestracja przyjęcia (PZ) lub wydania (WZ)")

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

    d1, d2, d3 = st.columns(3)
    with d1:
        data_przyjecia_input = st.date_input("Data przyjęcia (PZ)", value=date.today())
    with d2:
        data_przydatnosci_input = st.date_input(
            "Termin przydatności",
            value=date.today() + timedelta(days=30),
        )
    with d3:
        data_wydania_input = st.date_input("Data wydania (WZ)", value=date.today())

    p1, p2 = st.columns(2)
    with p1:
        cena_netto_input = st.number_input(
            "Cena netto (zł) – dla przyjęcia",
            min_value=0.0,
            step=0.10,
            value=4.50,
            format="%.2f",
        )
    with p2:
        vat_input = st.selectbox(
            "Stawka VAT (%) – dla przyjęcia",
            options=[5, 8, 23],
            index=0,
        )

    zatwierdz = st.form_submit_button("Zatwierdź operację")

if zatwierdz:
    try:
        if operacja_input == "Przyjęcie":
            st.session_state["towary"] = przyjecie(
                st.session_state["towary"],
                towar_input,
                int(ilosc_input),
                data_przydatnosci=data_przydatnosci_input,
                data_przyjecia=data_przyjecia_input,
                cena_netto=float(cena_netto_input),
                vat_proc=int(vat_input),
            )
            st.session_state["ostatni_komunikat"] = (
                "sukces",
                f"DODANO (PZ): '{towar_input.strip()}' — +{int(ilosc_input)} szt. "
                f"(data przyjęcia: {data_przyjecia_input}, ważność do: {data_przydatnosci_input}, "
                f"cena netto: {float(cena_netto_input):.2f} zł, VAT: {int(vat_input)}%).",
            )
        else:
            st.session_state["towary"] = wydanie(
                st.session_state["towary"],
                towar_input,
                int(ilosc_input),
                data_wydania=data_wydania_input,
            )
            st.session_state["ostatni_komunikat"] = (
                "sukces",
                f"WYDANO (WZ): '{towar_input.strip()}' — -{int(ilosc_input)} szt. "
                f"(data wydania: {data_wydania_input}).",
            )

        st.rerun()

    except ValueError as blad:
        st.session_state["ostatni_komunikat"] = ("blad", str(blad))
        st.rerun()

st.divider()

# Dodatkowa tabela: towary z terminem przydatności krótszym niż 1 tydzień (< 7 dni)
st.subheader("⏳ Towary z terminem przydatności krótszym niż 1 tydzień (< 7 dni)")
df_pilne = towary_ponizej_tygodnia_waznosci(st.session_state["towary"])

if df_pilne.empty:
    st.info("Brak produktów z terminem przydatności krótszym niż 7 dni.")
else:
    st.dataframe(
        df_pilne,
        use_container_width=True,
        hide_index=True,
        column_config={
            "nazwa": "Nazwa towaru",
            "liczba": st.column_config.NumberColumn("Liczba (szt.)", format="%d"),
            "dni_do_konca": st.column_config.NumberColumn("Dni do terminu", format="%d"),
            "cena_netto": st.column_config.NumberColumn("Cena netto (zł)", format="%.2f"),
            "vat_proc": st.column_config.NumberColumn("VAT (%)", format="%d%%"),
            "cena_brutto": st.column_config.NumberColumn("Cena brutto (zł)", format="%.2f"),
            "zapotrzebowanie_14d": st.column_config.NumberColumn("Zapotrzebowanie 14 dni", format="%d"),
            "data_przydatnosci": st.column_config.DateColumn("Termin przydatności", format="YYYY-MM-DD"),
            "data_przyjecia": st.column_config.DateColumn("Data przyjęcia", format="YYYY-MM-DD"),
            "data_wydania": st.column_config.DateColumn("Data wydania", format="YYYY-MM-DD"),
        },
    )

st.divider()

# Główne zestawienie całego magazynu z sortowaniem
st.subheader("📋 Pełne zestawienie magazynu")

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

df_posortowany = sortuj_towary(
    st.session_state["towary"],
    kryterium=etykiety_sortowania[wybrane_kryterium_etykieta],
    rosnaco=(kierunek_etykieta == "Rosnąco"),
)

st.dataframe(
    df_posortowany,
    use_container_width=True,
    hide_index=True,
    column_config={
        "nazwa": "Nazwa towaru",
        "liczba": st.column_config.NumberColumn("Liczba (szt.)", format="%d"),
        "cena_netto": st.column_config.NumberColumn("Cena netto (zł)", format="%.2f"),
        "vat_proc": st.column_config.NumberColumn("VAT (%)", format="%d%%"),
        "cena_brutto": st.column_config.NumberColumn("Cena brutto (zł)", format="%.2f"),
        "zapotrzebowanie_14d": st.column_config.NumberColumn("Zapotrzebowanie 14 dni", format="%d"),
        "data_przydatnosci": st.column_config.DateColumn("Termin przydatności", format="YYYY-MM-DD"),
        "data_przyjecia": st.column_config.DateColumn("Data przyjęcia", format="YYYY-MM-DD"),
        "data_wydania": st.column_config.DateColumn("Data wydania", format="YYYY-MM-DD"),
    },
)
