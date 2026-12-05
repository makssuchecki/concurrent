# Klient UDP gry papier-kamień-nożyce
# Port klienta przydziela system (brak bind()) - serwer rozróżnia graczy po porcie.

import socket

SERWER = ("127.0.0.1", 5001)
BUF_SIZE = 1024

NAZWY = {"p": "papier", "k": "kamień", "n": "nożyce"}
KONIEC = "koniec"
BIJE = {"p": "k", "k": "n", "n": "p"}   # klucz bije wartość


def wynik(a, b):
    """1 - wygrywa a, -1 - wygrywa b, 0 - remis"""
    if a == b:
        return 0
    return 1 if BIJE[a] == b else -1


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    # bez bind() - system nada wolny port przy pierwszym sendto()

    moje, jego = 0, 0
    runda = 1
    print("Gra papier-kamień-nożyce. Wybory: p - papier, k - kamień, n - nożyce, koniec")

    while True:
        try:
            wybor = input(f"\n[runda {runda}] Twój wybór: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            wybor = KONIEC

        if wybor not in NAZWY and wybor != KONIEC:
            print("Niepoprawny wybór, wpisz p, k, n albo koniec")
            continue

        sock.sendto(wybor.encode(), SERWER)
        if runda == 1:
            print(f"(mój port: {sock.getsockname()[1]})")

        if wybor == KONIEC:
            print(f"Kończę grę. Twoje punkty: {moje}, przeciwnik: {jego}")
            break

        print("Czekam na wybór przeciwnika...")
        try:
            odpB, _ = sock.recvfrom(BUF_SIZE)
        except ConnectionResetError:   # Windows: serwer nie działa
            print("Serwer nie odpowiada")
            break
        odp = odpB.decode()

        if odp == "zajete":
            print("Serwer jest zajęty grą innej pary, spróbuj później")
            break
        if odp == KONIEC:
            print("Przeciwnik zakończył grę - serwer kończy rozgrywkę")
            print(f"Twoje punkty: {moje}, przeciwnik: {jego}")
            break

        r = wynik(wybor, odp)
        if r == 1:
            moje += 1
            opis = "WYGRANA"
        elif r == -1:
            jego += 1
            opis = "PRZEGRANA"
        else:
            opis = "REMIS"

        print(f"Ty: {NAZWY[wybor]}, przeciwnik: {NAZWY[odp]} -> {opis}")
        print(f"Punkty - ty: {moje}, przeciwnik: {jego}")
        runda += 1

    sock.close()


if __name__ == "__main__":
    main()
