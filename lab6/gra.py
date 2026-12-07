import sysv_ipc

klucz = 11
NULL_CHAR = '\0'


def pisz(mem, s):
    s += NULL_CHAR
    s = s.encode()
    mem.write(s)


def czytaj(mem):
    s = mem.read()
    s = s.decode()
    i = s.find(NULL_CHAR)
    if i != -1:
        s = s[:i]
    return s


def wybierz(tura):
    s = ''
    while s not in ('A', 'B', 'C'):
        s = input('Tura ' + str(tura) + ' - wybierz A, B lub C: ').strip().upper()
    return s


try:
    start = sysv_ipc.Semaphore(klucz, sysv_ipc.IPC_CREX, 0o700, 0)
    pierwszy = True
except sysv_ipc.ExistentialError:
    start = sysv_ipc.Semaphore(klucz)
    pierwszy = False

if pierwszy:
    zap1 = sysv_ipc.Semaphore(klucz + 1, sysv_ipc.IPC_CREX, 0o700, 0)
    zap2 = sysv_ipc.Semaphore(klucz + 2, sysv_ipc.IPC_CREX, 0o700, 0)
    odc1 = sysv_ipc.Semaphore(klucz + 3, sysv_ipc.IPC_CREX, 0o700, 1)
    odc2 = sysv_ipc.Semaphore(klucz + 4, sysv_ipc.IPC_CREX, 0o700, 1)
    pw1 = sysv_ipc.SharedMemory(klucz, sysv_ipc.IPC_CREX)
    pw2 = sysv_ipc.SharedMemory(klucz + 1, sysv_ipc.IPC_CREX)
    start.release()  
    nr = 1
else:
    start.acquire()   
    zap1 = sysv_ipc.Semaphore(klucz + 1)
    zap2 = sysv_ipc.Semaphore(klucz + 2)
    odc1 = sysv_ipc.Semaphore(klucz + 3)
    odc2 = sysv_ipc.Semaphore(klucz + 4)
    pw1 = sysv_ipc.SharedMemory(klucz)
    pw2 = sysv_ipc.SharedMemory(klucz + 1)
    nr = 2

print('Jestem Graczem', nr)


if nr == 1:
    moja_pw, cudza_pw = pw1, pw2
    moj_zap, cudzy_zap = zap1, zap2
    moj_odc, cudzy_odc = odc1, odc2
else:
    moja_pw, cudza_pw = pw2, pw1
    moj_zap, cudzy_zap = zap2, zap1
    moj_odc, cudzy_odc = odc2, odc1

wynik1 = 0
wynik2 = 0

for tura in range(1, 4):
    moj_odc.acquire()         
    moja = wybierz(tura)
    pisz(moja_pw, moja)       
    moj_zap.release()

    cudzy_zap.acquire()       
    cudza = czytaj(cudza_pw)  
    cudzy_odc.release()

    if nr == 1:
        l1, l2 = moja, cudza
    else:
        l1, l2 = cudza, moja

    if l1 == l2:
        wynik2 += 1
        zwyciezca = 2
    else:
        wynik1 += 1
        zwyciezca = 1

    print('Gracz 1:', l1, ' Gracz 2:', l2)
    if zwyciezca == nr:
        print('Wygrałeś turę')
    else:
        print('Przegrałeś turę')
    print('Wynik: Gracz 1:', wynik1, ',', 'Gracz 2:', wynik2)

print('Koniec gry')

if nr == 1:
    moj_odc.acquire()         
    pw1.remove()
    pw2.remove()
    start.remove()
    zap1.remove()
    zap2.remove()
    odc1.remove()
    odc2.remove()