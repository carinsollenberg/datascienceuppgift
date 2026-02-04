# Data Dictionary – GrönaGården (ETL & Analysdata)

========================================================
DATASETBESKRIVNING
========================================================

Datasetet innehåller orderdata från GrönaGårdens e-handel.

SHAPE (rådata):
2399 rader, 17 kolumner

GRAIN:
Orderrad (en produkt i en order)

Varje rad motsvarar:
× antal specifik produkt i en order

## Kolumner i rådatan

 #   Kolumn                  Non-Null Count  Dtype  
---  ------                  --------------  -----  
 0   order_id                2399 non-null   object 
 1   orderrad_id             2399 non-null   object 
 2   orderdatum              2399 non-null   object 
 3   önskat_leveransdatum    2223 non-null   object 
 4   faktiskt_leveransdatum  2399 non-null   object 
 5   produkt_id              2399 non-null   object 
 6   produktnamn             2399 non-null   object 
 7   kategori                2399 non-null   object 
 8   säsong                  2308 non-null   object 
 9   antal                   2399 non-null   object 
 10  pris                    2399 non-null   object 
 11  vikt_gram               2399 non-null   object 
 12  leveranszon             2243 non-null   object 
 13  kund_id                 2399 non-null   object 
 14  recension_text          1038 non-null   object 
 15  recensionsdatum         1038 non-null   object 
 16  betyg                   1038 non-null   float64


========================================================
ÖVERSIKT AV ETL-PIPELINE
========================================================

Pipelinen består av:

1. Extract
   - Läser in rå CSV

2. Transform (Cleaning)
   - Datatyper korrigeras
   - Numeriska värden rensas
   - Kategorier standardiseras
   - Saknade/okända värden hanteras

3. Feature Engineering
   - Nya analyskolumner skapas

4. Load
   - Sparas till SQLite (orders_clean, orders_validation)


========================================================
KOLUMNER – FÖRE / EFTER / TRANSFORMATION
========================================================

-------------------------
ID & nycklar (oförändrade)
-------------------------
order_id (object)
→ oförändrad

orderrad_id (object)
→ oförändrad

produkt_id (object)
→ oförändrad

kund_id (object)
→ oförändrad


-------------------------
DATUMKOLUMNER
(object → datetime64[ns])
-------------------------

orderdatum
önskat_leveransdatum
faktiskt_leveransdatum
recensionsdatum

Transformation:
- pd.to_datetime()
- dayfirst=True
- ogiltiga värden → NaT


-------------------------
NUMERISKA KOLUMNER
(text → numerisk)
-------------------------

pris → float64
antal → Int64 (nullable int)
vikt_gram → float64

Rensning:
- tar bort mellanslag
- decimal-komma → punkt
- tar bort bokstäver/symboler
- tomma strängar → NaN
- konverteras med pd.to_numeric(errors="coerce")


-------------------------
KATEGORISKA KOLUMNER
-------------------------

kategori
- trim whitespace
- lowercase
Ex: "Inomhusväxter " → "inomhusväxter"


säsong
Standardiseras till:
{alla, vår, sommar, höst, vinter, okänd}

Mapping:
- all year, hela året, året runt → alla
- tidig vår, spring, early spring, april-maj, q2, v2024 → vår
- övriga/okända → okänd

Syfte:
Undvika dubbletter och felstavningar


leveranszon
Standardiseras automatiskt via regex till:
{Zon 1, Zon 2, Zon 3, Zon 4, Zon 5, okänd}

Logik:
- extraherar siffran 1–5
- allt annat → okänd
- NaN → okänd

Ex:
z1, zone 1, 1 → Zon 1
Mellansverige → okänd
Storstadsområden → okänd

Eftersom det är omöjligt för mig att fråga någon på Gröna Gården vad de jag satt till "okänd" kan översättas till för zon, tänker jag att man ändå behåller raderna som okänd ifall man ändå vill räkna med dem.


========================================================
SAKNADE VÄRDEN – HANTERING
========================================================

recension_text / recensionsdatum / betyg
→ saknas naturligt om ingen recension

säsong
→ okänd

leveranszon
→ okänd

numeriska fel
→ NaN


========================================================
FEATURE ENGINEERING (NYA KOLUMNER)
========================================================

radintäkt (float)
= pris × antal
→ intäkt per orderrad


år_kvartal (string)
= orderdatum.to_period("Q")
Ex: 2024Q1
→ tidsaggregering

Kvartal visade det sig att jag inte använde direkt för några KPI:er, men man skulle kanske vilja göra det. Det känns rimligt eftersom alla pratar om kvartal. Jämt nästan gör de det. Kvartal kvartal, säger de.

veckodag (string)
= veckodagsnamn från orderdatum
→ veckomönster


leveranstid_dagar (int)
= faktiskt_leveransdatum − orderdatum
→ total leveranstid

leveransförsening_dagar (int)
= faktiskt − önskat leveransdatum
→ försening/early delivery

Kan vara skönt att överblicka och sortera på? Direkt se antal dagars försening för att avgöra mönster.

är_försenad (bool)
= leveransförsening_dagar > 0
→ snabb KPI för sena leveranser

För att snabbt räkna förseningsstatistik. 


har_recension (bool)
= recension_text.notna()
→ filtrering av endast recensioner

Lättare att se mönster gällande typ av ordrar och recensioner.


========================================================
OUTPUT
========================================================

Efter ETL lagras data i SQLite:

orders_clean
orders_validation

All analys, KPI:er och visualisering görs enbart på dessa tabeller
(aldrig direkt på rå CSV).

Slut!



HÄR NERE ÄR MIN KLADD, OM DU VILL PLÅGA DIG MED ATT TITTA MARCUS:



## EDA
 Smutsiga upptäckter att städa:

 #Fel datatyper
 
 Kolumner som bör vara datum: 
 - Datum är i fel datatyp (object) samt i olika format. 

 2   orderdatum              2399 non-null   object Ska vara Datetime
 3   önskat_leveransdatum    2223 non-null   object Ska vara Datetime
 4   faktiskt_leveransdatum  2399 non-null   object Ska vara Datetime
 15  recensionsdatum         1038 non-null   object Ska vara Datetime

 -> Städa och konvertera till Datetime

 Kolumner som bör vara float:
   pris                    2399 non-null   object Ska vara float
   vikt_gram               2399 non-null   object Ska vara float

 Pris, vikt_gram till float -> ta bort skräp och Konvertera endast numren i strängarna till float. 

  Kolumner som bör vara int:
   antal                   2399 non-null   object Ska vara int

 Antal: -> ta bort skräp och Konvertera till int

 #Saknade värden som bör hanteras:

   önskat_leveransdatum    2223 non-null   176 saknade
   säsong                  2308 non-null   91 saknade
   leveranszon             2243 non-null   156 saknade 
   recension_text          1038 non-null   1361 saknade
   recensionsdatum         1038 non-null   1361 saknade
   betyg                   1038 non-null   1361 saknade

  ##Saknade värden som är förväntade och hänger ihop (lika många):

   recension_text          Om recension ej lämnad 
   recensionsdatum         Om recension ej lämnad
   betyg                   Om betyg ej lämnat

 ##Saknade värden som måste ses över:
 önskat_leveransdatum      176 Bör kunna fyllas i med orderdatum?
 leveranszon               156 Ändras till "okänd", för ev korr senare 
 säsong                     91 Ändras till "okänd"?
 dtype: int64


 önskat_leveransdatum beror förmodligen på att kunden inte valt leveransdatum. Fyller i med orderdatum för att ev analys av leveranstid etc ska kunna göras även på de raderna.


 #Kategoriska kolumner som behöver standardiseras/normaliseras:

    kategori                2399 non-null   object 
    säsong                  2308 non-null   object 
    leveranszon             2243 non-null   object 

 #Övriga upptäckter

 Logiska fel i leveransdatum:
 Finns exempel på ordrar där leverans enligt data skett före orderdatum. Vilket måste vara nåt slags fel. Dessa ska ändrats till NaT.
 Logiska regler:
- faktiskt_leveransdatum >= orderdatum
 Det fanns 31 värden som inte uppfyllde detta, 
- faktiskt_leveransdatum >= önskat_leveransdatum (om angivet)
 
 ------------------------------------------------------

 #Efter transformation:
- Alla datumkolumner i datetime-format
- Numeriska kolumner i korrekt numerisk typ
- Inga null-värden i kritiska affärskolumner
- Kategoriska värden standardiserade

##FÖRE/EFTER 

###Ändringar i säsong:

säsong	säsong_std
NaN:	okänd
All year:	alla
Året runt:	alla
143	V2024	okänd
236	Hela året:	alla
290	April-Maj:	okänd (jag inser att den borde blivit vår)

###Ändringar i leveranszon

leveranszon	leveranszon_std
Z1:	zon 1
3:	zon 3
Z5:	zon 5
Norrlands inland:	okänd
1:	zon 1
NaN:	okänd
Z2:	zon 2
Storstadsområden:	okänd
2:	zon 2

#Efter att pipeline kört igenom valideringsdatasetet: 
Vissa NaN. Inga nya värden. Några kritiska rader dock:
En rad saknar pris.
Fyra rader saknar antal.

De kan man flagga för att kika på, men det är ingenting som gör att jag vill korrigera min pipeline. Jag är nöjd med tvätt. 


------------------------------------------------------
TRANSFORMATIONER SOM GJORTS I PIPELINEN
------------------------------------------------------

=====================
DATATYPER & CLEANING
=====================

Datumkolumner (object → datetime):
- orderdatum
- önskat_leveransdatum
- faktiskt_leveransdatum
- recensionsdatum

Åtgärd:
→ pd.to_datetime (robust mot blandade format, ogiltiga värden → NaT)


Numeriska kolumner (text → numerisk):
- pris → float
- antal → Int64 (nullable int)
- vikt_gram → float

Rensning som görs:
- tar bort mellanslag
- decimal-komma → punkt
- tar bort bokstäver/symboler
- tomma värden → NaN
- konverteras till numerisk typ


=====================
KATEGORISKA KOLUMNER
=====================

kategori:
- trim whitespace
- lowercase
Ex: "Inomhusväxter " → "inomhusväxter"


säsong:
Standardiseras till:
{alla, vår, sommar, höst, vinter, okänd}

Mappning:
- All year, hela året, året runt → alla
- Tidig vår, spring, early spring, april-maj, q2 → vår
- okända/övriga värden → okänd


leveranszon:
Standardiseras till:
{Zon 1–5, okänd}

Mappning:
- z1, 1, zone 1 → Zon 1
- okända värden → okänd


=====================
FEATURE ENGINEERING
=====================

Nya kolumner skapas för analys:

radintäkt (float)
→ pris * antal

år_kvartal (string)
→ t.ex. 2024Q1

veckodag (string)
→ veckodagsnamn från orderdatum

leveranstid_dagar (int)
→ faktiskt_leveransdatum − orderdatum

leveransförsening_dagar (int)
→ faktiskt − önskat leveransdatum

är_försenad (bool)
→ True om leveransförsening_dagar > 0

har_recension (bool)
→ True om recension_text finns


=====================
OUTPUT
=====================

Efter ETL sparas städad data i SQLite:

- orders_clean (huvuddata)
- orders_validation (valideringsdata)

All analys och KPI-beräkning görs på dessa tabeller.
