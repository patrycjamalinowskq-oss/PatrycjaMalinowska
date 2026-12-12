Python
import streamlit as st
from magazyn import generuj_towary, przyjecie, wydanie, podsumowanie_magazynu

# Konfiguracja podstawowa strony
st.set_page_config(page_title="Magazyn Spożywczy", page_icon="📦", layout="centered")

st.title("📦 System Zarządzania Magazynem Spożywczym")
st.caption("Etap 1: Wersja działająca w pamięci operacyjnej sesji (in-memory)")

# Inicjalizacja stanu magazynu tylko raz na początku sesji użytkownika
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

# Sekcja dodatkowej funkcji: Wskaźniki KPI magazynu
statystyki = podsumowanie_magazynu(st.session_state["towary"])
kol1, kol2 = st.columns(2)
kol1.metric("Liczba indeksów (SKU)", f"{statystyki['pozycje']} poz.")
kol2.metric("Łączny stan magazynowy", f"{statystyki['suma_sztuk']} szt.")

if statystyki["niskie_stany"]:
    st.warning(f"⚠️ Niski stan (< 10 szt.) dla: {', '.join(statystyki['niskie_stany'])}")

st.divider()

# Formularz operacji magazynowych (PZ / WZ)
st.subheader("Rejestracja ruchu magazynowego")

with st.form("formularz_magazynowy", clear_on_submit=True):
    towar_input = st.text_input(
        "Towar", 
        placeholder="np. Mleko UHT 3,2% 1L lub nowy produkt"
    )
    ilosc_input = st.number_input(
        "Ilość", 
        min_value=1, 
        step=1, 
        value=1
    )
    operacja_input = st.radio(
        "Typ operacji",
        options=["Przyjęcie", "Wydanie"],
        horizontal=True
    )
    
    zatwierdz = st.form_submit_button("Zatwierdź dokument")

# Obsługa logiki po kliknięciu przycisku w formularzu
if zatwierdz:
    try:
        if operacja_input == "Przyjęcie":
            st.session_state["towary"] = przyjecie(
                st.session_state["towary"], 
                towar_input, 
                int(ilosc_input)
            )
            st.success(f"Zarejestrowano przyjęcie (PZ): {towar_input} (+{ilosc_input} szt.).")
        else:
            st.session_state["towary"] = wydanie(
                st.session_state["towary"], 
                towar_input, 
                int(ilosc_input)
            )
            st.success(f"Zarejestrowano wydanie (WZ): {towar_input} (-{ilosc_input} szt.).")
            
        # Odświeżenie widoku, aby wskaźniki KPI nad formularzem od razu pokazały nowe dane
        st.rerun()
        
    except ValueError as blad:
        # Wyświetlenie komunikatu błędu z logiki biznesowej bez przerywania pracy aplikacji
        st.error(f"Błąd operacji: {blad}")

# Wyświetlenie aktualnej tabeli stanów magazynowych
st.subheader("Aktualny stan magazynu")
st.dataframe(
    st.session_state["towary"],
    use_container_width=True,
    hide_index=True
)
