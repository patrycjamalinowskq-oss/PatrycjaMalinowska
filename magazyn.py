Python
import random
import pandas as pd

def generuj_towary(seed: int = 42) -> pd.DataFrame:
    """
    Generuje początkowy stan magazynu towarów spożywczych.
    Używa lokalnego generatora random.Random(seed) dla pełnej powtarzalności wyników.
    """
    rng = random.Random(seed)
    
    # 7 przykładowych towarów dla magazynu spożywczego
    produkty = [
        "Mleko UHT 3,2% 1L",
        "Mąka pszenna typ 500 1kg",
        "Cukier biały kryształ 1kg",
        "Olej rzepakowy 1L",
        "Makaron świderki 500g",
        "Kawa mielona 250g",
        "Ryż biały długoziarnisty 1kg"
    ]
    
    # Losowanie stanów początkowych (od 5 do 50 sztuk)
    dane = [
        {"nazwa": produkt, "liczba": rng.randint(5, 50)}
        for produkt in produkty
    ]
    
    df = pd.DataFrame(dane)
    # Jawne wymuszenie typów danych (szczególnie istotne w pandas 3.x)
    df["nazwa"] = df["nazwa"].astype("string")
    df["liczba"] = df["liczba"].astype(int)
    
    return df


def przyjecie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """
    Rejestruje przyjęcie towaru na magazyn (PZ).
    Zwiększa stan istniejącego towaru lub dopisuje nową pozycję.
    """
    nazwa_czysta = nazwa.strip()
    if not nazwa_czysta:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Ilość przyjmowanego towaru musi być większa od zera.")

    # Praca na kopii, aby nie modyfikować oryginału w miejscu
    nowy_df = df.copy()
    
    # Szukamy towaru bez względu na wielkość liter
    maska = nowy_df["nazwa"].str.lower() == nazwa_czysta.lower()
    
    if maska.any():
        # Bezpieczna aktualizacja w pandas 3.x przy użyciu .loc
        nowy_df.loc[maska, "liczba"] = nowy_df.loc[maska, "liczba"] + int(n)
    else:
        # Dodanie nowego towaru za pomocą pd.concat
        nowy_wiersz = pd.DataFrame({
            "nazwa": pd.Series([nazwa_czysta], dtype="string"),
            "liczba": pd.Series([int(n)], dtype=int)
        })
        nowy_df = pd.concat([nowy_df, nowy_wiersz], ignore_index=True)
        
    return nowy_df


def wydanie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """
    Rejestruje wydanie towaru z magazynu (WZ).
    Zgłasza ValueError, gdy towaru nie ma w bazie lub jego stan jest niewystarczający.
    """
    nazwa_czysta = nazwa.strip()
    if not nazwa_czysta:
        raise ValueError("Podaj nazwę towaru do wydania.")
    if n <= 0:
        raise ValueError("Ilość wydawanego towaru musi być większa od zera.")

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
        
    # Odjęcie wydanej ilości (przy stanie 0 wiersz pozostaje w tabeli)
    nowy_df.loc[maska, "liczba"] = obecny_stan - int(n)
    
    return nowy_df


def podsumowanie_magazynu(df: pd.DataFrame) -> dict:
    """
    Dodatkowa funkcja analityczna: oblicza podstawowe wskaźniki magazynowe
    oraz wykaz towarów wymagających domówienia (stan poniżej 10 szt.).
    """
    calkowita_liczba_sztuk = int(df["liczba"].sum())
    liczba_pozycji = len(df)
    niskie_stany = df[df["liczba"] < 10]["nazwa"].tolist()
    
    return {
        "suma_sztuk": calkowita_liczba_sztuk,
        "pozycje": liczba_pozycji,
        "niskie_stany": niskie_stany
    }
