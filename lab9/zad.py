# Wielowątkowe wyszukiwanie liczb pierwszych z zakresu od l do r.
# Przedział [l, r] dzielimy na tyle podprzedziałów, ile jest wątków,
# każdy wątek obsługuje swój podprzedział.
# Zakończenie obliczeń sygnalizowane barierą (zamiast join()).

import threading

l = 2
r = 100
LICZBA_WATKOW = 4          # ilość tworzonych wątków


def pierwsza(k):
    # sprawdzenie, czy k jest pierwsza (jak w wersji sekwencyjnej)
    for i in range(2, k - 1):
        if i * i > k:
            return True
        if k % i == 0:
            return False
    return True


def podziel(l, r, n):
    # dzieli [l, r] na n możliwie równych, rozłącznych podprzedziałów
    dlugosc = r - l + 1
    n = max(1, min(n, dlugosc))       # nie więcej wątków niż liczb
    krok, reszta = divmod(dlugosc, n)
    przedzialy = []
    a = l
    for i in range(n):
        b = a + krok - 1 + (1 if i < reszta else 0)
        przedzialy.append((a, b))
        a = b + 1
    return przedzialy


pierwsze = []                 # wspólna lista wynikowa
lock = threading.Lock()       # wzajemne wykluczanie przy dostępie do listy


def szukaj(a, b, nazwa, bar):
    lokalne = []
    for k in range(a, b + 1):
        if pierwsza(k):
            lokalne.append(k)
    # sekcja krytyczna - modyfikacja wspólnej zmiennej
    with lock:
        pierwsze.extend(lokalne)
    print(f"koniec pracy {nazwa} [{a}, {b}], znaleziono {len(lokalne)}")
    bar.wait()                # sygnał: wątek skończył obliczenia


przedzialy = podziel(l, r, LICZBA_WATKOW)
bariera = threading.Barrier(len(przedzialy) + 1)   # wątki robocze + główny

watki = []
for i, (a, b) in enumerate(przedzialy):
    t = threading.Thread(target=szukaj, args=(a, b, f"t{i + 1}", bariera))
    watki.append(t)
    t.start()

bariera.wait()                # czekamy, aż wszystkie wątki dojdą do bariery

pierwsze.sort()               # wątki kończą w dowolnej kolejności
print(pierwsze)