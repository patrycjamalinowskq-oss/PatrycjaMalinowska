from datetime import date, timedelta
import random
import pandas as pd


def generuj_towary(seed: int = 42) -> pd.DataFrame:
    """
    Generuje początkowy stan magazynu towarów spożywczych wraz z datami:
    - data_przydatnosci (termin przydatności do spożycia)
    - data_przyjecia (data ostatniej dostawy / przyjęcia PZ)
    - data_wydania (data ostatniego wydania WZ lub None, jeśli nie wydawano)
    """
    rng = random.Random(seed)
    dzisiaj = date.today()

    # 7 przykładowych towarów dla magazynu spożywczego
    produkty = [
        "Mleko UHT 3,2% 1L",
        "Mąka pszenna typ 500 1kg",
        "Cukier biały kryształ 1kg",
        "Olej rzepakowy 1L",
        "Makaron świderki 500g",
        "Kawa mielona 250g",
        "Ryż biały długoziarnisty 1kg",
    ]

    dane = []
    for produkt in produkty:
        # Losowe daty przyjęcia w ostatnich 30 dniach
        dni_od_przyjecia = rng.randint(1, 30)
        data_przyjecia = dzisiaj - timedelta(days=dni_od_przyjecia)

        # Termin przydatności: od -5 dni (np. towar przeterminowany do weryfikacji) do +180 dni
        dni_do_waznosci = rng.randint(-5, 180)
        data_przydatnosci = dzisiaj + timedelta(days=dni_do_waznosci)

        # Część towarów ma już datę wydania, część jeszcze nie była wydawana
        if rng.choice([True, False]):
            dni_od_wydania = rng.randint(0, dni_od_przyjecia)
            data_wydania = data_przyjecia + timedelta(days=dni_od_wydania)
        else:
            data_wydania = None

        dane.append({
            "nazwa": produkt,
            "liczba": rng.randint(5, 50),
            "data_przydatnosci": data_przydatnosci,
            "data_przyjecia": data_przyjecia,
            "data_wydania": data_wydania,
        })

    df = pd.DataFrame(dane)
    df["nazwa"] = df["nazwa"].astype("string")
    df["liczba"] = df["liczba"].astype(int)
    df["data_przydatnosci"] = pd.to_datetime(df["data_przydatnosci"]).dt.date
    df["data_przyjecia"] = pd.to_datetime(df["data_przyjecia"]).dt.date
    # Kolumna daty wydania obsługuje wartości puste (brak wydania)
    df["data_wydania"] = pd.to_datetime(df["data_wydania"]).dt.date

    return df


def przyjecie(
    df: pd.DataFrame,
    nazwa: str,
    n: int,
    data_przydatnosci: date | None = None,
    data_przyjecia: date | None = None,
) -> pd.DataFrame:
    """
    Rejestruje przyjęcie towaru na magazyn (PZ).
    Aktualizuje stan, datę przyjęcia oraz (jeśli podano) datę przydatności.
    """
    nazwa_czysta = nazwa.strip()
    if not nazwa_czysta:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Ilość przyjmowanego towaru musi być większa od zera.")

    data_p = data_przyjecia if data_przyjecia is not None else date.today()
    # Domyślny termin przydatności przy nowej pozycji: +30 dni od daty przyjęcia
    data_w = data_przydatnosci if data_przydatnosci is not None else (data_p + timedelta(days=30))

    nowy_df = df.copy()
    maska = nowy_df["nazwa"].str.lower() == nazwa_czysta.lower()

    if maska.any():
        nowy_df.loc[maska, "liczba"] = nowy_df.loc[maska, "liczba"] + int(n)
        nowy_df.loc[maska, "data_przyjecia"] = data_p
        if data_przydatnosci is not None:
            nowy_df.loc[maska, "data_przydatnosci"] = data_przydatnosci
    else:
        nowy_wiersz = pd.DataFrame({
            "nazwa": pd.Series([nazwa_czysta], dtype="string"),
            "liczba": pd.Series([int(n)], dtype=int),
            "data_przydatnosci": pd.Series([data_w], dtype="object"),
            "data_przyjecia": pd.Series([data_p], dtype="object"),
            "data_wydania": pd.Series([None], dtype="object"),
        })
        nowy_df = pd.concat([nowy_df, nowy_wiersz], ignore_index=True)

    nowy_df["data_przydatnosci"] = pd.to_datetime(nowy_df["data_przydatnosci"]).dt.date
    nowy_df["data_przyjecia"] = pd.to_datetime(nowy_df["data_przyjecia"]).dt.date
    nowy_df["data_wydania"] = pd.to_datetime(nowy_df["data_wydania"]).dt.date

    return nowy_df


def wydanie(
    df: pd.DataFrame,
    nazwa: str,
    n: int,
    data_wydania: date | None = None,
) -> pd.DataFrame:
    """
    Rejestruje wydanie towaru z magazynu (WZ) oraz aktualizuje datę wydania.
    Zgłasza ValueError, gdy towaru nie ma lub jego stan jest niewystarczający.
    """
    nazwa_czysta = nazwa.strip()
    if not nazwa_czysta:
        raise ValueError("Podaj nazwę towaru do wydania.")
    if n <= 0:
        raise ValueError("Ilość wydawanego towaru musi być większa od zera.")

    data_w_operacji = data_wydania if data_wydania is not None else date.today()

    nowy_df = df.copy()
    maska = nowy_df["nazwa"].str.lower() == nazwa_czysta.lower()

    if not maska.any():
        raise ValueError(f"Brak towaru '{nazwa_czysta}' na stanie magazynu.")

    obecny_stan = int(nowy_df.loc[maska, "liczba"].iloc[0])

    if obecny_stan < n:
        raise ValueError(
            f"Niewystarczająca ilość towaru '{nazwa_czysta}'. "
            f"Dostępne: {obecny_stan} szt., próba wydania: {n} szt."
        )

    nowy_df.loc[maska, "liczba"] = obecny_stan - int(n)
    nowy_df.loc[maska, "data_wydania"] = data_w_operacji

    return nowy_df


def sortuj_towary(df: pd.DataFrame, kryterium: str, rosnaco: bool = True) -> pd.DataFrame:
    """
    Sortuje tabelę towarów według wybranego kryterium:
    - 'alfabet' -> nazwa (A-Z / Z-A)
    - 'termin_przydatnosci' -> data_przydatnosci
    - 'data_przyjecia' -> data_przyjecia
    - 'data_wydania' -> data_wydania (wartości brakujące NaT/None na końcu)
    """
    mapa_kolumn = {
        "alfabet": "nazwa",
        "termin_przydatnosci": "data_przydatnosci",
        "data_przyjecia": "data_przyjecia",
        "data_wydania": "data_wydania",
    }

    if kryterium not in mapa_kolumn:
        raise ValueError(f"Nieznane kryterium sortowania: {kryterium}")

    kolumna = mapa_kolumn[kryterium]

    # Dla daty wydania ustawiamy na_position='last', aby pozycje bez wydania trafiały na koniec
    if kolumna == "data_wydania":
        return df.sort_values(
            by=kolumna,
            ascending=rosnaco,
            na_position="last",
            ignore_index=True,
        )

    return df.sort_values(
        by=kolumna,
        ascending=rosnaco,
        ignore_index=True,
    )


def podsumowanie_magazynu(df: pd.DataFrame) -> dict:
    """
    Dodatkowa funkcja analityczna: oblicza sumę sztuk, liczbę pozycji,
    niskie stany (< 10 szt.) oraz produkty przeterminowane lub kończące ważność w 7 dni.
    """
    dzisiaj = date.today()
    prog_waznosci = dzisiaj + timedelta(days=7)

    calkowita_liczba_sztuk = int(df["liczba"].sum())
    liczba_pozycji = len(df)
    niskie_stany = df[df["liczba"] < 10]["nazwa"].tolist()

    przeterminowane = df[df["data_przydatnosci"] < dzisiaj]["nazwa"].tolist()
    wkrotce_waznosc = df[
        (df["data_przydatnosci"] >= dzisiaj) & (df["data_przydatnosci"] <= prog_waznosci)
    ]["nazwa"].tolist()

    return {
        "suma_sztuk": calkowita_liczba_sztuk,
        "pozycje": liczba_pozycji,
        "niskie_stany": niskie_stany,
        "przeterminowane": przeterminowane,
        "wkrotce_waznosc": wkrotce_waznosc,
    }
