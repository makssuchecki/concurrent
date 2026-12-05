# Serwer UDP gry papier-kamień-nożyce
# Uruchamiany jako pierwszy. Obsługuje jedną parę graczy naraz.
# Komunikaty (tekst): "p" (papier), "k" (kamień), "n" (nożyce), "koniec".
# Odpowiedzi serwera: wybór przeciwnika ("p"/"k"/"n"), "koniec" lub "zajete".

import socket

IP = "127.0.0.1"
PORT = 5001
BUF_SIZE = 1024

NAZWY = {"p": "papier", "k": "kamień", "n": "nożyce"}
KONIEC = "koniec"
BIJE = {"p": "k", "k": "n", "n": "p"}   # klucz bije wartość


def wynik(a, b):
    """1 - wygrywa a, -1 - wygrywa b, 0 - remis"""
    if a == b:
        return 0
    return 1 if BIJE[a] == b else -1


def wyslij(sock, tekst, adres):
    try:
        sock.sendto(tekst.encode(), adres)
    except OSError:
        pass   # klient mógł już zamknąć gniazdo


def pokaz_punkty(gracze, punkty):
    for i, g in enumerate(gracze, 1):
        print(f"   Gracz {i} (port {g[1]}): {punkty[g]} pkt")


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((IP, PORT))
    print(f"Serwer UDP działa na {IP}:{PORT}")
    print("Czekam na dwóch graczy...")

    gracze = []    # adresy (IP, port) graczy w kolejności zgłoszenia
    punkty = {}    # adres -> punkty
    wybory = {}    # adres -> wybór w bieżącej rundzie
    runda = 1

    while True:
        try:
            komB, adres = sock.recvfrom(BUF_SIZE)
        except ConnectionResetError:
            # Windows zgłasza tu błąd, jeśli wcześniej wysłaliśmy coś
            # do klienta, który już zamknął gniazdo - ignorujemy
            continue

        kom = komB.decode(errors="replace").strip().lower()

        if kom not in NAZWY and kom != KONIEC:
            print(f"Nieznany komunikat {kom!r} od {adres} - pomijam")
            continue

        # rejestracja gracza po numerze portu
        if adres not in gracze:
            if len(gracze) == 2:
                print(f"Odrzucam {adres} - trwa gra innej pary")
                wyslij(sock, "zajete", adres)
                continue
            gracze.append(adres)
            punkty[adres] = 0
            print(f"Gracz {len(gracze)} dołączył: {adres}")

        if adres in wybory:
            print(f"Gracz {adres} już wybrał w tej rundzie - pomijam")
            continue

        wybory[adres] = kom
        nr = gracze.index(adres) + 1
        print(f"[runda {runda}] Gracz {nr} wysłał wybór")

        if len(wybory) < 2:
            continue   # czekamy na drugiego gracza

        g1, g2 = gracze
        w1, w2 = wybory[g1], wybory[g2]

        # zakończenie gry - obejmuje wszystkie 3 przypadki:
        # obaj "koniec", najpierw "koniec" potem ruch, najpierw ruch potem "koniec"
        if KONIEC in (w1, w2):
            kto = [i + 1 for i, w in enumerate((w1, w2)) if w == KONIEC]
            print(f"Gracz(e) {kto} zakończył(li) grę. Wynik końcowy:")
            pokaz_punkty(gracze, punkty)
            for g in gracze:
                wyslij(sock, KONIEC, g)
            gracze.clear()
            punkty.clear()
            wybory.clear()
            runda = 1
            print("\nPunktacja wyzerowana. Czekam na nową parę graczy...")
            continue

        r = wynik(w1, w2)
        if r == 1:
            punkty[g1] += 1
            opis = "wygrywa gracz 1"
        elif r == -1:
            punkty[g2] += 1
            opis = "wygrywa gracz 2"
        else:
            opis = "remis"

        # każdy dostaje wybór przeciwnika
        wyslij(sock, w2, g1)
        wyslij(sock, w1, g2)

        print(f"[runda {runda}] {NAZWY[w1]} vs {NAZWY[w2]} -> {opis}")
        pokaz_punkty(gracze, punkty)

        wybory.clear()
        runda += 1


if __name__ == "__main__":
    main()
