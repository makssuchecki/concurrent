"""
Zadanie 10 - bliźniacze liczby pierwsze (p, p+2) w przedziale [l, r]:
  1) sekwencyjnie,
  2) równolegle: multiprocessing.Pool + imap, wyniki przez wartość zwracaną,
  3) równolegle: multiprocessing.Pool + współdzielona pamięć (Array + Value).

Krok 1 (małe liczby pierwsze <= sqrt(r)) jest zawsze sekwencyjny - jest tani.
Zrównoleglany jest krok 2: przedział [l, r] dzielimy na podprzedziały.
Para (p, p+2) może leżeć na granicy dwóch podprzedziałów, dlatego podzadanie
[a, b] sprawdza liczby z [a, b+2] i zwraca tylko te p, dla których a <= p <= b.
"""
import math
import os
import sys
import time
from multiprocessing import Pool, Array, Value, Lock

L = 10_000_000
R = 12_000_000


# ---------------------------------------------------------------- testy pierwszości
def pierwsza(k):
    if k < 2:
        return False
    i = 2
    while i * i <= k:
        if k % i == 0:
            return False
        i += 1
    return True


def pierwsza1(k, mlp):
    # sprawdzenie, czy k jest pierwsza, dzielniki tylko z listy mlp
    # (najpierw p*p > k - w oryginale małe liczby pierwsze z mlp wychodziły złożone)
    if k < 2:
        return False
    for p in mlp:
        if p * p > k:
            return True
        if k % p == 0:
            return False
    return True


def male_pierwsze(r):
    s = math.isqrt(r) + 1
    return [i for i in range(2, s + 1) if pierwsza(i)]


# ---------------------------------------------------------------- rdzeń obliczenia
def blizniacze_w(a, b, r, mlp):
    """Lista p z [a, b] takich, że p i p+2 są pierwsze i p+2 <= r."""
    gora = min(b + 2, r)
    wynik = []
    poprz2 = poprz1 = False          # czy k-2 i k-1 były pierwsze
    for k in range(a, gora + 1):
        jest = pierwsza1(k, mlp)
        if jest and poprz2:
            wynik.append(k - 2)
        poprz2, poprz1 = poprz1, jest
    # dla k = a, a+1 poprz2 = False, więc nie zgłaszamy p < a
    return wynik


def podzial(l, r, n):
    """n możliwie równych podprzedziałów [a, b] pokrywających [l, r]."""
    dl = r - l + 1
    granice = [l + dl * i // n for i in range(n + 1)]
    return [(granice[i], granice[i + 1] - 1) for i in range(n) if granice[i] <= granice[i + 1] - 1]


# ---------------------------------------------------------------- 1. sekwencyjnie
def sekwencyjnie(l, r):
    mlp = male_pierwsze(r)
    return blizniacze_w(l, r, r, mlp)


# ---------------------------------------------------------------- 2. Pool + wartość zwracana
_mlp = None
_r = None


def _init_zwrot(mlp, r):
    global _mlp, _r
    _mlp, _r = mlp, r


def _zadanie_zwrot(przedzial):
    a, b = przedzial
    return blizniacze_w(a, b, _r, _mlp)


def pool_zwrot(l, r, procesy, podzadania):
    mlp = male_pierwsze(r)
    with Pool(procesy, initializer=_init_zwrot, initargs=(mlp, r)) as pool:
        wynik = []
        # imap zachowuje kolejność podzadań -> lista od razu posortowana
        for czesc in pool.imap(_zadanie_zwrot, podzial(l, r, podzadania)):
            wynik.extend(czesc)
    return wynik


# ---------------------------------------------------------------- 3. Pool + Array/Value
_tab = None
_licznik = None


def _init_shared(mlp, r, tab, licznik):
    global _mlp, _r, _tab, _licznik
    _mlp, _r, _tab, _licznik = mlp, r, tab, licznik


def _zadanie_shared(przedzial):
    a, b = przedzial
    lokalnie = blizniacze_w(a, b, _r, _mlp)
    n = len(lokalnie)
    # rezerwacja miejsca w tablicy pod blokadą licznika, zapis już bez blokady
    with _licznik.get_lock():
        start = _licznik.value
        _licznik.value += n
    _tab[start:start + n] = lokalnie
    return n


def pool_shared(l, r, procesy, podzadania):
    mlp = male_pierwsze(r)
    # liczb pierwszych <= x jest nie więcej niż 6/5 * x / ln x,
    # bliźniaczych p jest jeszcze mniej -> bezpieczny rozmiar tablicy
    rozmiar = int(1.2 * r / math.log(r)) + 1
    tab = Array('q', rozmiar, lock=False)   # sloty rozłączne -> blokada zbędna
    licznik = Value('q', 0)                 # Value z własną blokadą
    with Pool(procesy, initializer=_init_shared, initargs=(mlp, r, tab, licznik)) as pool:
        pool.map(_zadanie_shared, podzial(l, r, podzadania))
    # podzadania kończą się w dowolnej kolejności -> sortujemy
    return sorted(tab[:licznik.value])


# ---------------------------------------------------------------- pomiary
def mierz(f, *args):
    t = time.perf_counter()
    w = f(*args)
    return time.perf_counter() - t, w


if __name__ == '__main__':
    l = int(sys.argv[1]) if len(sys.argv) > 1 else L
    r = int(sys.argv[2]) if len(sys.argv) > 2 else R
    rdzenie = os.cpu_count()
    print(f"przedział [{l}, {r}], rdzeni: {rdzenie}")

    t_sek, wzorzec = mierz(sekwencyjnie, l, r)
    print(f"par bliźniaczych: {len(wzorzec)}, pierwsze: {wzorzec[:3]}, ostatnie: {wzorzec[-3:]}")
    print(f"\nsekwencyjnie: {t_sek:.2f} s\n")

    procesy_lista = sorted({1, 2, 4, rdzenie, 2 * rdzenie})
    print(f"{'metoda':<8}{'procesy':>8}{'podzadania':>12}{'czas [s]':>10}{'przysp.':>9}")
    for metoda, f in (("zwrot", pool_zwrot), ("Array", pool_shared)):
        for p in procesy_lista:
            for mnoznik in (1, 4, 16):
                n = p * mnoznik
                t, w = mierz(f, l, r, p, n)
                assert w == wzorzec, (metoda, p, n)
                print(f"{metoda:<8}{p:>8}{n:>12}{t:>10.2f}{t_sek / t:>9.2f}")