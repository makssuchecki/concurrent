# Zadanie 8 (wariant 2, 10 pkt): wielowątkowe sumowanie listy liczb całkowitych
# Liczba wątków regulowana zmienną LICZBA_WATKOW.
import random
import threading
from timeit import default_timer as timer

N = 1_000_000          # rozmiar listy
LICZBA_WATKOW = 8      # <-- regulowana liczba wątków

lock_suma = threading.Lock()
suma = 0


def sumuj_fragment(A, p, k):
    """Sumuje A[p:k] lokalnie (bez blokady), a pod blokadą dodaje
    do zmiennej wspólnej tylko jeden wynik cząstkowy."""
    global suma
    lokalna = 0
    for i in range(p, k):
        lokalna += A[i]
    with lock_suma:          # sekcja krytyczna: tylko jedno dodawanie
        suma += lokalna


def suma_wielowatkowa(A, liczba_watkow):
    global suma
    suma = 0
    n = len(A)
    liczba_watkow = max(1, min(liczba_watkow, n)) if n else 1
    baza, reszta = divmod(n, liczba_watkow)   # fragmenty różnią się o max 1 element

    watki = []
    p = 0
    for i in range(liczba_watkow):
        k = p + baza + (1 if i < reszta else 0)
        t = threading.Thread(target=sumuj_fragment, args=(A, p, k))
        watki.append(t)
        t.start()
        p = k

    for t in watki:
        t.join()
    return suma


def suma_jednowatkowa(A):
    s = 0
    for x in A:
        s += x
    return s


if __name__ == "__main__":
    A = [random.randint(-1000, 1000) for _ in range(N)]

    start = timer()
    s1 = suma_jednowatkowa(A)
    t1 = timer() - start

    start = timer()
    s2 = suma_wielowatkowa(A, LICZBA_WATKOW)
    t2 = timer() - start

    print(f"jednowątkowo:            suma={s1}, czas={t1:.4f}s")
    print(f"wielowątkowo ({LICZBA_WATKOW} wątków): suma={s2}, czas={t2:.4f}s")
    print("dobrze" if s1 == s2 == sum(A) else "źle")

    # test poprawności dla różnych liczb wątków i krótkich list
    for lw in (1, 2, 3, 7, 16, 100):
        for m in (0, 1, 5, 101):
            B = [random.randint(-50, 50) for _ in range(m)]
            assert suma_wielowatkowa(B, lw) == sum(B), (lw, m)
    print("testy OK")