#!/usr/bin/env python3
"""
Zadanie 6 - gra inspirowana grą w trzy karty.
Mechanizmy IPC: pamięć współdzielona (PW1, PW2) + semafory (sysv_ipc).

Jeden program dla obu graczy. Uruchom go w dwóch oknach:
    python3 gra.py
Graczem 1 zostaje proces, który pierwszy utworzy semafor startowy (IPC_CREX).

Po awaryjnym przerwaniu (np. kill -9) pozostałości IPC usuwa:
    python3 gra.py --sprzatnij
"""
import sys
import sysv_ipc

KLUCZ = 6100
TURY = 3
NULL_CHAR = '\0'
LITERY = ('A', 'B', 'C')

# Klucze semaforów
K_START = KLUCZ      # semafor startowy: o jego utworzenie toczy się wyścig
K_ZAP1 = KLUCZ + 1   # "PW1 zapisana"   - G1 podnosi, G2 czeka przed odczytem PW1
K_ZAP2 = KLUCZ + 2   # "PW2 zapisana"   - G2 podnosi, G1 czeka przed odczytem PW2
K_ODC1 = KLUCZ + 3   # "PW1 odczytana"  - G2 podnosi, G1 czeka przed kolejnym zapisem do PW1
K_ODC2 = KLUCZ + 4   # "PW2 odczytana"  - G1 podnosi, G2 czeka przed kolejnym zapisem do PW2
# Klucze pamięci współdzielonych (osobna przestrzeń kluczy niż semafory)
K_PW1 = KLUCZ
K_PW2 = KLUCZ + 1

KLUCZE_SEM = (K_START, K_ZAP1, K_ZAP2, K_ODC1, K_ODC2)
KLUCZE_PW = (K_PW1, K_PW2)


def pisz(mem, s):
    s += NULL_CHAR
    mem.write(s.encode())


def czytaj(mem):
    s = mem.read().decode()
    i = s.find(NULL_CHAR)
    return s[:i] if i != -1 else s


def sprzatnij():
    """Usuwa wszystkie obiekty IPC gry (te, które jeszcze istnieją)."""
    for k in KLUCZE_SEM:
        try:
            sysv_ipc.Semaphore(k).remove()
        except sysv_ipc.ExistentialError:
            pass
    for k in KLUCZE_PW:
        try:
            sysv_ipc.SharedMemory(k).remove()
        except sysv_ipc.ExistentialError:
            pass


def wybierz_litere(tura):
    while True:
        try:
            s = input(f"Tura {tura}/{TURY} - wybierz literę (A/B/C): ")
        except EOFError:
            raise KeyboardInterrupt
        s = s.strip().upper()
        if s in LITERY:
            return s
        print("Niepoprawny wybór, wpisz A, B albo C.")


def main():
    if '--sprzatnij' in sys.argv:
        sprzatnij()
        print("Usunięto pozostałości IPC.")
        return

    # --- Wyścig o bycie Graczem 1 -------------------------------------------
    try:
        start = sysv_ipc.Semaphore(K_START, sysv_ipc.IPC_CREX, 0o600, 0)
        nr = 1
    except sysv_ipc.ExistentialError:
        start = sysv_ipc.Semaphore(K_START)
        nr = 2

    try:
        if nr == 1:
            # Gracz 1 tworzy pozostałe obiekty IPC...
            zap1 = sysv_ipc.Semaphore(K_ZAP1, sysv_ipc.IPC_CREX, 0o600, 0)
            zap2 = sysv_ipc.Semaphore(K_ZAP2, sysv_ipc.IPC_CREX, 0o600, 0)
            odc1 = sysv_ipc.Semaphore(K_ODC1, sysv_ipc.IPC_CREX, 0o600, 1)
            odc2 = sysv_ipc.Semaphore(K_ODC2, sysv_ipc.IPC_CREX, 0o600, 1)
            pw1 = sysv_ipc.SharedMemory(K_PW1, sysv_ipc.IPC_CREX)
            pw2 = sysv_ipc.SharedMemory(K_PW2, sysv_ipc.IPC_CREX)
            # ...i dopiero wtedy wpuszcza Gracza 2 (bez aktywnego czekania).
            start.release()
            print("Jesteś GRACZEM 1 (wygrywasz turę, gdy litery są RÓŻNE).")
        else:
            print("Jesteś GRACZEM 2 (wygrywasz turę, gdy litery są TAKIE SAME).")
            start.acquire()  # czeka, aż Gracz 1 utworzy wszystkie obiekty
            zap1 = sysv_ipc.Semaphore(K_ZAP1)
            zap2 = sysv_ipc.Semaphore(K_ZAP2)
            odc1 = sysv_ipc.Semaphore(K_ODC1)
            odc2 = sysv_ipc.Semaphore(K_ODC2)
            pw1 = sysv_ipc.SharedMemory(K_PW1)
            pw2 = sysv_ipc.SharedMemory(K_PW2)

        # Dzięki temu przypisaniu pętla gry jest identyczna dla obu graczy.
        if nr == 1:
            moja_pw, cudza_pw = pw1, pw2
            moj_zap, cudzy_zap = zap1, zap2
            moj_odc, cudzy_odc = odc1, odc2
        else:
            moja_pw, cudza_pw = pw2, pw1
            moj_zap, cudzy_zap = zap2, zap1
            moj_odc, cudzy_odc = odc2, odc1

        wynik = {1: 0, 2: 0}

        for tura in range(1, TURY + 1):
            # Nie nadpisuję swojej PW, dopóki przeciwnik nie odczytał
            # mojego poprzedniego wyboru (w turze 1 semafor ma wartość 1).
            moj_odc.acquire()
            moja = wybierz_litere(tura)
            pisz(moja_pw, moja)          # punkt 1 / 2: zapis
            moj_zap.release()

            print("Czekam na wybór przeciwnika...")
            cudzy_zap.acquire()          # odczyt dopiero po zapisie przeciwnika
            cudza = czytaj(cudza_pw)     # punkt 3 / 4: odczyt
            cudzy_odc.release()          # przeciwnik może już pisać w nowej turze

            l1, l2 = (moja, cudza) if nr == 1 else (cudza, moja)
            zwyciezca = 2 if l1 == l2 else 1
            wynik[zwyciezca] += 1

            print(f"\n--- Tura {tura} ---")
            print(f"Gracz 1 wybrał: {l1}, Gracz 2 wybrał: {l2}")
            print("WYGRAŁEŚ tę turę!" if zwyciezca == nr else "PRZEGRAŁEŚ tę turę.")
            print(f"Wynik: Gracz 1 {wynik[1]} : {wynik[2]} Gracz 2\n")

        print("=== KONIEC GRY ===")
        if wynik[nr] > wynik[3 - nr]:
            print(f"Wygrałeś całą grę {wynik[nr]}:{wynik[3 - nr]}!")
        else:
            print(f"Przegrałeś całą grę {wynik[nr]}:{wynik[3 - nr]}.")

        pw1.detach()
        pw2.detach()
        if nr == 1:
            # Czekam, aż Gracz 2 odczyta PW1 w ostatniej turze - potem
            # nie wykonuje on już żadnych operacji IPC i można sprzątać.
            moj_odc.acquire()
            sprzatnij()

    except KeyboardInterrupt:
        print("\nGra przerwana.")
        sprzatnij()
    except sysv_ipc.ExistentialError:
        # Przeciwnik przerwał grę i usunął obiekty IPC (np. w trakcie acquire).
        print("\nPrzeciwnik opuścił grę.")
        sprzatnij()


if __name__ == '__main__':
    main()