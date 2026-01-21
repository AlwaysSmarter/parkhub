ParkHUB este un produs software al nostru, bazat  pe Odoo si pe aplicatii flutter pentru soferi si pentru controlori prin care o autoritate care are amenajate unul sau mai multe locuri de parcare le ofera contra cost 1hr, 2hr sau cu abonamente de zi. Avem o implementare in Odoo cu aplicatia Parking Management cumparate de la Webkul - https://store.webkul.com/Odoo-Parking-Management.html

Modul de lucru al aplicatiei este impartit in 3 parti mari:

1. Backend 
2. Controlori
3. Clienti

**Backend pentru propritar parcare**

Backend-ul este managementul de unde se pot defini datele de baza pentru utilizarea sistemului de parking.

Astfel avem:


1. Utilizatori - modul de utilizatori care grupeaza utilizatorii in minim 4 tiupuri:
   1.1 SuperAdministrator
   1.2 Administrator parcari
   1.3 Controlor
   1.4 Agent politie backend
   1.5 Client

2. Clienti - lista clienti cu urmatoarele prorietati:
```mysql
    2.1 Nume client
    2.2 Adresa de email
    2.3 Telefon
    2.4 Autovehicole - lista autovehicole pentru client
        2.4.1 Tip vehicol - din nomenclator
        2.4.2 Numar de inmatriculare
```
3. locatii parking - definirea proprietatilor fiecarui parking disponibil. Acestea mai sunt denumite etaje de parcare (floors). 
Acesta are urmatoarele proprietati:


```mysql
    3.1 Denumire
    3.2 Adresa: Strada, Zip, Oras, Stat, Tara
    3.3 Decriere
    3.4 Geo-Localizare - definirea efectiva a poligonului care marcheaza parcarea pe openstreetmaps.org
    3.5 Zone de parcare - lista cu toate zonele existente. Fiecare zona are urmatoarele proprietati, pe langa legatura cu parkingul din care face parte:
        3.5.1 Denumire
        3.5.2 Companie care o detine
        3.5.3 Tip de autovehicol - tipul de autovehicol din nomenclator, care poate parca in aceasta zona
        3.5.4 Capacitate - numar de locuri de parcare posibile
        3.5.5 Descriere
        3.6.6 Geo-Localizare - definirea efectiva a poligonului care marcheaza zona in parking.
        3.5.5 Sloturi de paracare - locurile efective pe care se poate parca. Acestea se genereaza automat la modificarea capacitatii unei zone. Fiecare slot are urmatoarele proprietati, pe langa legatura cu zona din care face parte:
            3.5.5.1 Denumire
            3.5.5.2 Descriere
            3.5.5.3 Geo-Localizare - definirea efectiva a poligonului care marcheaza slotul in zona.
            3.5.5.4 Stare - disponibila, ocupata, blocata
            3.5.5.5 Sistem de rezervari - pentru fiecare slot se poate rezerva de catre un client 
```
4. Modul preturi - modul de preturi care poate seta preturi in functie de
```mysql
   4.1 Durata - pe ora, pe zi si pe luna
   4.2 Tip vehicol - din nomenclator
   4.3 Parcaj (floor)
   4.4 Zona (toate sloturile din zona au acelasi pret)
   4.5 Pret standard
   4.6 Pret aditional (raportat tot la durata - ex pret aditional pe unsa sau mai multe ora, zile sau luni)
   4.7 Descriere
```   
5. Modul programari - modulul acesta este folosit automat de catre aplicatia mobila client scrisa in 
```mysql
   5.1 Client
   5.2 Companie
   5.3 Vehicol
   5.4 Pricing 
   5.5 Checkin (datetime)
   5.6 Checkout (datetime)
   5.7 Total amount
   5.8 Amount paid
   5.9 Balance
   5.10 Fotografie dovada 1 - fotografia in sine insotita de urmatoarele detalii: 
        5.10.1 Data si ora upload
        5.10.2 Uploadata de (ID)
        5.10.3 GIS (lat, long) a locului in care s-a facut poza 
   5.11 Fotografie dovada 2 - fotografia in sine insotita de urmatoarele detalii: 
        5.11.1 Data si ora upload
        5.11.2 Uploadata de (ID)
        5.11.3 GIS (lat, long) a locului in care s-a facut poza 
   5.12 Description 
```   

6. Modul de plăți - notificări automate prin webhooks - atunci când o plată este finalizată - în funcție de dată, oră, numărul de inmatriculare și preț (numărul de ore plătite). 
```mysql
   6.1 Card de credit - clientul selectează o mașină (număr de înmatriculare) de parcare, o perioadă de parcare (1 oră, 2 ore, 1 zi, etc.) și apoi cand plata este confirmata se va apela un webhook care va inregistra si in ParkHUB plata 
   6.2 SMS - clientul trimite un SMS la un numar cu un cod de parking, un numar de inmatriculare si un cod de plata pentru perioada de parcare (1 oră, 2 ore, 1 zi, etc.) și apoi cand plata este confirmata se va apela un webhook care va inregistra si in ParkHUB plata
```

7. Urmarire constatari - modul prin care se pot urmari toate constatarile facute de agenti cu aplicatia de controller pentru masinile care sunt gasite parcate pe un slot fara a fi platit parcarea. Demonstratia este facuta cu ajutorul celor 2 imagini - imaginea proof 1 este momentul in care s-a constatat initial faptul ca cineva a parcat si imaginea proof 2 este dovada ca in 15 minute de la parcare nu a platit si astfel se va face un proces verbal de constatatre.
Pentru constatari vom avea urmatoarele proprietati:
```mysql
   7.1  Stare
      7.1.1 Constatata
      7.1.2 Propritar identificat
      7.1.3 Proprietar notificat 
      7.1.4 Proprietar gasit 
      7.1.5 Proprietar negasit
      7.1.6 UAT Proprietar notificat  
      7.1.7 UAT dovada notificare Proprietar
      7.1.8 Amenda trimisa
   7.2 Proprietar identificat
         7.2.1 Nume
         7.2.3 Tip (Persoana fizica/persoana juridica)
         7.2.4 Alte date de identificare (CNP, CUI)
         7.2.4 Adresa
         7.2.4 Telefon 
         7.2.4 Email
         7.2.4 Reprezentant legal
   7.2 Date aditionale pentru proces verbal de amenda
         7.2.1 Agent constatator - preluat automat din  "Fotografie dovada1,2 uploaded by". Va contine urmatoarele proprietati:
                nume  
                functia
                numar legitimatie
         7.2.2 Data si ora comiterii faptei
         7.2.3 Locul exact (parcaj/zona/slot) si eventual date GIS (lat, long) a locului in care s-a facut fotografia doveditoare
         7.2.4 Descrierea faptei (preluata direct din aplicatia de controller ex: - parcare fara plata / parcare pe loc pentru dizabilitati fara dovada insotitoare / parcare pe trotuar, etc.)
         7.2.5 Temeiul legal incalcat (ex. HCL nr. X/20XX, OUG nr. 195/2002 etc.)
         7.2.5 Date despre autovehicol:
                numarul de inmatriculare
                marca, model
                culoarea
        7.2.6 Sanctiune aplicata:
                Cuantumul amenzii 
                Posibil sancțiuni complementare (de exemplu, ridicarea vehiculului)
                Termenul de plata
                
           
```

8. Sabloane tiparibile cu datele proprietarului de urmarire constatari pentru fiecare dintre cele 7 stari posibilie ale acesteia.

9. Tipuri de vehicol - tipurile de vehicole care pot sa parcheze pe sloturile din parcari


**Controller**

Aplicatie mobila pentru utilizatorii de tip controlor. 
Ei se vor putea loga pe telefonul m obil si vor putea scana numere de masini parcate. La scanare aplicatia va iteroga backendul cu numarul masinii si va primi raspunsul daca are parcare achiatata sau nu si pana cand.
Pentru masinile cu parcare neachitata se va informa controlorul daca a mai fost scanata masina pe acel loc sau nu. 
Acest lucru de fapt va interoga modulul de rezervari sa vada daca la aceasta data, ora este un slot rezervat pentru numarul de inmatriculare dat cu starea neachitat sau achitat si in perioada de gratie (ex. la 30 min de la achitare pentru 1 ora). Pentru orice alt raspuns, sistemul va crea automat o rezervare pe slotul dat sau pe urmatorul slot disponibil daca nu s-a specificat un slot si va atasa de aceasta poza doveditoare 1. De asemenea noua rezervare va intra cu starea neachitata.
Daca pentru numarul scanat, exista o rezervare facuta in aceeasi zi, cu minim 15 minute inainte de noua verificare si acea rezervare nu era achitata atunci se va salva fotografia doveditoare 2 si se va crea un proces verbal de constatare.
Procesul verbal de constatare se va printa la imprimanta mobila si controlorul va pune acest proces verbal in parbriz.



**Clienti**

Clientii se vor putea inregistra in sistem cu username si parola.
Clientii vor putea sa isi defineasca masinile in sistem.
Clientii vor putea achita prin card sau SMS parcarea pentru o anumita perioada de timp pentru un numar de inmatriculare propriu pe parcarea gasita pe GPS.

