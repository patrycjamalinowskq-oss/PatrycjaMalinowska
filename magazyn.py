from datetime import date, timedelta
import random
import pandas as pd


def _licz_brutto(cena_netto: float, vat_proc: int) -> float:
    """Pomocniczo liczy cenę brutto zaokrągloną do groszy."""
    return round(float(cena_netto) * (1.0 + int(vat_proc) / 100.0), 2)


def _oblicz_zapotrzebowanie_14d(popyt_dzienny: float) -> int:
    """Oblicza prognozowane zapotrzebowanie na 14 dni (2 tygodnie) w górę do pełnych sztuk."""
    import math
    return int(math.ceil(max(0.0, float(popyt_dzienny)) * 14.0))


def generuj_towary(seed: int = 42) -> pd.DataFrame:
    """
    Generuje początkowy stan magazynu towarów spożywczych wraz z:
    - liczbą sztuk,
    - terminem przydatności, datą przyjęcia i datą wydania,
    - ceną netto, stawką VAT oraz ceną brutto,
    - zapotrzebowaniem na 2 tygodnie (14 dni) do przodu.
    """
    rng = random.Random(seed)
    dzisiaj = date.today()

    # Przykładowy asortyment spożywczy: (nazwa, cena_netto, vat_proc, szacowany_popyt_dzienny)
    produkty = [
        ("Mleko UHT 3,2% 1L", 3.20, 5, 2.5),
        ("Mąka pszenna typ 500 1kg", 2.80, 5, 1.2),
        ("Cukier biały kryształ 1kg", 3.60, 5, 1.5),
        ("Olej rzepakowy 1L", 6.90, 5, 1.0),
        ("Makaron świderki 500g", 3.40, 5, 1.4),
        ("Kawa mielona 250g", 14.50, 23, 0.8),
        ("Ryż biały długoziarnisty 1kg", 4.50, 5, 1.1),
    ]

    dane = []
    for nazwa, cena_netto, vat_proc, popyt_dzienny in produkty:
        dni_od_przyjecia = rng.randint(1, 30)
        data_przyjecia = dzisiaj - timedelta(days=dni_od_przyjecia)

        # Celowo mieszamy terminy: część < 7 dni (w tym przeterminowane), część dalsze
        dni_do_waznosci = rng.randint(-3, 90)
        data_przydatnosci = dzisiaj + timedelta(days=dni_do_waznosci)

        if rng.choice([True, False]):
            dni_od_wydania = rng.randint(0, dni_od_przyjecia)
            data_wydania = data_przyjecia + timedelta(days=dni_od_wydania)
        else:
            data_wydania = None

        # Lekkie zróżnicowanie dziennego popytu dla powtarzalnego seeda
        popyt_losowy = round(popyt_dzienny * rng.uniform(0.8, 1.25), 2)
        cena_brutto = _licz_brutto(cena_netto, vat_proc)
        zapotrzebowanie_14d = _oblicz_zapotrzebowanie_14d(popyt_losowy)

        dane.append({
            "nazwa": nazwa,
            "liczba": rng.randint(5, 50),
            "cena_netto": round(float(cena_netto), 2),
            "vat_proc": int(vat_proc),
            "cena_brutto": cena_brutto,
            "zapotrzebowanie_14d": zapotrzebowanie_14d,
            "data_przydatnosci": data_przydatnosci,
            "data_przyjecia": data_przyjecia,
            "data_wydania": data_wydania,
            "_popyt_dzienny": popyt_losowy,
        })

    df = pd.DataFrame(dane)
    df["nazwa"] = df["nazwa"].astype("string")
    df["liczba"] = df["liczba"].astype(int)
    df["cena_netto"] = df["cena_netto"].astype(float)
    df["vat_proc"] = df["vat_proc"].astype(int)
    df["cena_brutto"] = df["cena_brutto"].astype(float)
    df["zapotrzebowanie_14d"] = df["zapotrzebowanie_14d"].astype(int)
    df["data_przydatnosci"] = pd.to_datetime(df["data_przydatnosci"]).dt.date
    df["data_przyjecia"] = pd.to_datetime(df["data_przyjecia"]).dt.date
    df["data_wydania"] = pd.to_datetime(df["data_wydania"]).dt.date
    df["_popyt_dzienny"] = df["_popyt_dzienny"].astype(float)

    return df


def przyjecie(
    df: pd.DataFrame,
    nazwa: str,
    n: int,
    data_przydatnosci: date | None = None,
    data_przyjecia: date | None = None,
    cena_netto: float | None = None,
    vat_proc: int | None = None,
) -> pd.DataFrame:
    """
    Rejestruje przyjęcie towaru na magazyn (PZ).
    Aktualizuje stan, daty, ceny (jeśli podano) oraz zapotrzebowanie na 14 dni.
    """
    nazwa_czysta = nazwa.strip()
    if not nazwa_czysta:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Ilość przyjmowanego towaru musi być większa od zera.")
    if cena_netto is not None and cena_netto < 0:
        raise ValueError("Cena netto nie może być ujemna.")

    data_p = data_przyjecia if data_przyjecia is not None else date.today()
    data_w = data_przydatnosci if data_przydatnosci is not None else (data_p + timedelta(days=30))

    nowy_df = df.copy()
    maska = nowy_df["nazwa"].str.lower() == nazwa_czysta.lower()

    if maska.any():
        nowy_df.loc[maska, "liczba"] = nowy_df.loc[maska, "liczba"] + int(n)
        nowy_df.loc[maska, "data_przyjecia"] = data_p
        if data_przydatnosci is not None:
            nowy_df.loc[maska, "data_przydatnosci"] = data_przydatnosci

        aktualny_netto = (
            round(float(cena_netto), 2)
            if cena_netto is not None
            else float(nowy_df.loc[maska, "cena_netto"].iloc[0])
        )
        aktualny_vat = (
            int(vat_proc)
            if vat_proc is not None
            else int(nowy_df.loc[maska, "vat_proc"].iloc[0])
        )
        nowy_df.loc[maska, "cena_netto"] = aktualny_netto
        nowy_df.loc[maska, "vat_proc"] = aktualny_vat
        nowy_df.loc[maska, "cena_brutto"] = _licz_brutto(aktualny_netto, aktualny_vat)

        popyt = float(nowy_df.loc[maska, "_popyt_dzienny"].iloc[0])
        nowy_df.loc[maska, "zapotrzebowanie_14d"] = _oblicz_zapotrzebowanie_14d(popyt)
    else:
        netto_start = round(float(cena_netto), 2) if cena_netto is not None else 5.00
        vat_start = int(vat_proc) if vat_proc is not None else 5
        brutto_start = _licz_brutto(netto_start, vat_start)
        popyt_start = 1.0
        zap_14d_start = _oblicz_zapotrzebowanie_14d(popyt_start)

        nowy_wiersz = pd.DataFrame({
            "nazwa": pd.Series([nazwa_czysta], dtype="string"),
            "liczba": pd.Series([int(n)], dtype=int),
            "cena_netto": pd.Series([netto_start], dtype=float),
            "vat_proc": pd.Series([vat_start], dtype=int),
            "cena_brutto": pd.Series([brutto_start], dtype=float),
            "zapotrzebowanie_14d": pd.Series([zap_14d_start], dtype=int),
            "data_przydatnosci": pd.Series([data_w], dtype="object"),
            "data_przyjecia": pd.Series([data_p], dtype="object"),
            "data_wydania": pd.Series([None], dtype="object"),
            "_popyt_dzienny": pd.Series([popyt_start], dtype=float),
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
    Rejestruje wydanie towaru z magazynu (WZ), aktualizuje datę wydania
    oraz koryguje szacowane zapotrzebowanie na 14 dni.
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

    # Aktualizacja prognozy zapotrzebowania na 14 dni na podstawie bieżącego wydania
    poprzedni_popyt = float(nowy_df.loc[maska, "_popyt_dzienny"].iloc[0])
    nowy_popyt = round(0.7 * poprzedni_popyt + 0.3 * (int(n) / 3.0), 2)
    nowy_df.loc[maska, "_popyt_dzienny"] = nowy_popyt
    nowy_df.loc[maska, "zapotrzebowanie_14d"] = _oblicz_zapotrzebowanie_14d(nowy_popyt)

    return nowy_df


def towary_ponizej_tygodnia_waznosci(df: pd.DataFrame) -> pd.DataFrame:
    """
    Zwraca tabelę towarów, których termin przydatności jest krótszy niż 1 tydzień
    (tj. data_przydatnosci < dzisiaj + 7 dni, w tym już przeterminowane).
    """
    prog_data = date.today() + timedelta(days=7)
    filtrowany = df[df["data_przydatnosci"] < prog_data].copy()

    if filtrowany.empty:
        return filtrowany.drop(columns=["_popyt_dzienny"], errors="ignore")

    dzisiaj = date.today()
    filtrowany["dni_do_konca"] = filtrowany["data_przydatnosci"].apply(
        lambda d: (d - dzisiaj).days
    )
    filtrowany = filtrowany.sort_values(by="data_przydatnosci", ascending=True, ignore_index=True)
    return filtrowany.drop(columns=["_popyt_dzienny"], errors="ignore")


def sortuj_towary(df: pd.DataFrame, kryterium: str, rosnaco: bool = True) -> pd.DataFrame:
    """
    Sortuje tabelę towarów według wybranego kryterium:
    - 'alfabet' -> nazwa
    - 'termin_przydatnosci' -> data_przydatnosci
    - 'data_przyjecia' -> data_przyjecia
    - 'data_wydania' -> data_wydania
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
    czysty_df = df.drop(columns=["_popyt_dzienny"], errors="ignore")

    if kolumna == "data_wydania":
        return czysty_df.sort_values(
            by=kolumna,
            ascending=rosnaco,
            na_position="last",
            ignore_index=True,
        )

    return czysty_df.sort_values(
        by=kolumna,
        ascending=rosnaco,
        ignore_index=True,
    )


def podsumowanie_magazynu(df: pd.DataFrame) -> dict:
    """
    Zwraca podsumowanie ilościowe i wartościowe magazynu (netto / brutto).
    """
    calkowita_liczba_sztuk = int(df["liczba"].sum())
    liczba_pozycji = len(df)
    wartosc_netto = round(float((df["liczba"] * df["cena_netto"]).sum()), 2)
    wartosc_brutto = round(float((df["liczba"] * df["cena_brutto"]).sum()), 2)
    laczne_zapotrzebowanie_14d = int(df["zapotrzebowanie_14d"].sum())

    return {
        "suma_sztuk": calkowita_liczba_sztuk,
        "pozycje": liczba_pozycji,
        "wartosc_netto": wartosc_netto,
        "wartosc_brutto": wartosc_brutto,
        "zapotrzebowanie_14d": laczne_zapotrzebowanie_14d,
    }
