# Topic 11 spot check: 10 simple + 10 challenging questions from the main set

**What to check:** does BIRD's gold SQL answer the question as asked (with the hint), and do its rows look right? These are BIRD's labels, used in topics 05, 07 and 09; the new held-out set is not shown on purpose.

Fill in **You** with ✓ (agree) or ✗ (disagree) and add a note for every ✗. The key itself is not changed; disagreements go in the README's limitations.

| # | Item | Difficulty | Database | You | Note |
|---|---|---|---|---|---|
| 1 | [q537](#q537) | simple | codebase_community |  |  |
| 2 | [q910](#q910) | simple | formula_1 |  |  |
| 3 | [q915](#q915) | simple | formula_1 |  |  |
| 4 | [q930](#q930) | simple | formula_1 |  |  |
| 5 | [q964](#q964) | simple | formula_1 |  |  |
| 6 | [q1048](#q1048) | simple | european_football_2 |  |  |
| 7 | [q1251](#q1251) | simple | thrombosis_prediction |  |  |
| 8 | [q1484](#q1484) | simple | debit_card_specializing |  |  |
| 9 | [q1500](#q1500) | simple | debit_card_specializing |  |  |
| 10 | [q1515](#q1515) | simple | debit_card_specializing |  |  |
| 11 | [q28](#q28) | challenging | california_schools |  |  |
| 12 | [q598](#q598) | challenging | codebase_community |  |  |
| 13 | [q962](#q962) | challenging | formula_1 |  |  |
| 14 | [q988](#q988) | challenging | formula_1 |  |  |
| 15 | [q1001](#q1001) | challenging | formula_1 |  |  |
| 16 | [q1028](#q1028) | challenging | european_football_2 |  |  |
| 17 | [q1031](#q1031) | challenging | european_football_2 |  |  |
| 18 | [q1257](#q1257) | challenging | thrombosis_prediction |  |  |
| 19 | [q1270](#q1270) | challenging | thrombosis_prediction |  |  |
| 20 | [q1526](#q1526) | challenging | debit_card_specializing |  |  |

---

## q537

**Question:** How many posts does the user csgillespie own?

**Hint:** "csgillespie" is the DisplayName of user

**Gold SQL (BIRD):**

```sql
SELECT COUNT(T1.id) FROM posts AS T1 INNER JOIN users AS T2 ON T1.OwnerUserId = T2.Id WHERE T2.DisplayName = 'csgillespie'
```

**First 5 gold rows:**

| c1 |
|---|
| 121 |

---

## q910

**Question:** What's the location coordinates of Silverstone Circuit?

**Hint:** location coordinates refers to (lat, lng); Silverstone Circuit refers to circuits.name = 'Silverstone Circuit'

**Gold SQL (BIRD):**

```sql
SELECT lat, lng FROM circuits WHERE name = 'Silverstone Circuit'
```

**First 5 gold rows:**

| c1 | c2 |
|---|---|
| 52.0786 | -1.01694 |

---

## q915

**Question:** Which country is the oldest driver from?

**Hint:** date of birth refers to drivers.dob; The larger the birthday value, the younger the person is, and vice versa;

**Gold SQL (BIRD):**

```sql
SELECT nationality FROM drivers WHERE dob IS NOT NULL ORDER BY dob ASC LIMIT 1
```

**First 5 gold rows:**

| c1 |
|---|
| French |

---

## q930

**Question:** In which Formula_1 race did Lewis Hamilton rank the highest?

**Hint:** rank the highest refers to min(rank); Lewis Hamilton refers to the full name of the driver; Full name of the driver refers to drivers.forename and drivers.surname;

**Gold SQL (BIRD):**

```sql
SELECT name FROM races WHERE raceId IN ( SELECT raceId FROM results WHERE rank = 1 AND driverId = ( SELECT driverId FROM drivers WHERE forename = 'Lewis' AND surname = 'Hamilton' ) )
```

**First 5 gold rows:**

| c1 |
|---|
| Chinese Grand Prix |
| Malaysian Grand Prix |
| Japanese Grand Prix |
| Chinese Grand Prix |
| Spanish Grand Prix |

---

## q964

**Question:** List out the code for drivers who have nationality in American.

**Hint:** nationality = 'American'

**Gold SQL (BIRD):**

```sql
SELECT code FROM drivers WHERE Nationality = 'American'
```

**First 5 gold rows:**

| c1 |
|---|
| SPE |
| None |
| None |
| None |
| None |

---

## q1048

**Question:** What is the overall rating of the football player Gabriel Tamas in year 2011?

**Hint:** in year 2011 refers to strftime('%Y', date) = '2011';

**Gold SQL (BIRD):**

```sql
SELECT t2.overall_rating FROM Player AS t1 INNER JOIN Player_Attributes AS t2 ON t1.player_api_id = t2.player_api_id WHERE t1.player_name = 'Gabriel Tamas' AND strftime('%Y', t2.date) = '2011'
```

**First 5 gold rows:**

| c1 |
|---|
| 75 |

---

## q1251

**Question:** How many patients with an Ig G higher than normal?

**Hint:** Ig G higher than normal refers to IGG >= 2000; Should consider DISTINCT in the final result;

**Gold SQL (BIRD):**

```sql
SELECT COUNT(DISTINCT T1.ID) FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID INNER JOIN Examination AS T3 ON T3.ID = T2.ID WHERE T2.IGG >= 2000
```

**First 5 gold rows:**

| c1 |
|---|
| 9 |

---

## q1484

**Question:** How many more "discount" gas stations does the Czech Republic have compared to Slovakia?

**Hint:** Czech Republic can be represented as the Country value in gasstations table is 'CZE'; Slovakia can be represented as the Country value in the gasstations table is 'SVK';  Computation of more "discount" gas stations= Total no. of discount gas stations in Czech Republic - Total no. of discount gas stations in Slovakia

**Gold SQL (BIRD):**

```sql
SELECT SUM(IIF(Country = 'CZE', 1, 0)) - SUM(IIF(Country = 'SVK', 1, 0)) FROM gasstations WHERE Segment = 'Discount'
```

**First 5 gold rows:**

| c1 |
|---|
| 176 |

---

## q1500

**Question:** Please list the product description of the products consumed in September, 2013.

**Hint:** September 2013 refers to 201309; The first 4 strings of the Date values in the yearmonth table can represent year; The 5th and 6th string of the date can refer to month.

**Gold SQL (BIRD):**

```sql
SELECT T3.Description FROM transactions_1k AS T1 INNER JOIN yearmonth AS T2 ON T1.CustomerID = T2.CustomerID INNER JOIN products AS T3 ON T1.ProductID = T3.ProductID WHERE T2.Date = '201309'
```

**First 5 gold rows:**

| c1 |
|---|
| Nafta |
| Nafta |
| Provoz.nápl. |
| Natural |
| Nafta |

---

## q1515

**Question:** What segment did the customer have at 2012/8/23 21:20:00?

**Hint:** '2012/8/23' can be represented by '2012-08-23'

**Gold SQL (BIRD):**

```sql
SELECT T2.Segment FROM transactions_1k AS T1 INNER JOIN customers AS T2 ON T1.CustomerID = T2.CustomerID WHERE T1.date = '2012-08-23' AND T1.time = '21:20:00'
```

**First 5 gold rows:**

| c1 |
|---|
| KAM |

---

## q28

**Question:** Consider the average difference between K-12 enrollment and 15-17 enrollment of schools that are locally funded, list the names and DOC type of schools which has a difference above this average.

**Hint:** Difference between K-12 enrollment and 15-17 enrollment can be computed by `Enrollment (K-12)` - `Enrollment (Ages 5-17)`

**Gold SQL (BIRD):**

```sql
SELECT T2.School, T2.DOC FROM frpm AS T1 INNER JOIN schools AS T2 ON T1.CDSCode = T2.CDSCode WHERE T2.FundingType = 'Locally funded' AND (T1.`Enrollment (K-12)` - T1.`Enrollment (Ages 5-17)`) > (SELECT AVG(T3.`Enrollment (K-12)` - T3.`Enrollment (Ages 5-17)`) FROM frpm AS T3 INNER JOIN schools AS T4 ON T3.CDSCode = T4.CDSCode WHERE T4.FundingType = 'Locally funded')
```

**First 5 gold rows:**

| c1 | c2 |
|---|---|
| Mountain Oaks | 00 |
| Castle Rock | 00 |
| Charter Community School Home Study Academy | 00 |
| Clovis Online Charter | 54 |
| Washington Elementary | 52 |

---

## q598

**Question:** What is the percentage difference of student badges given during 2010 and 2011?

**Hint:** student badges refers to badge's name = 'Student'; during 2010 refers to Year(Date) = 2010; during 2011 refers to Year(Date) = 2011; percentage difference = Subtract (Divide(Count(Name where Year(Date) = 2010), Count (Name)) *100, Divide(Count(Name where Year(Date) = 2011), Count(Name)) * 100)

**Gold SQL (BIRD):**

```sql
SELECT CAST(SUM(IIF(STRFTIME('%Y', Date) = '2010', 1, 0)) AS REAL) * 100 / COUNT(Id) - CAST(SUM(IIF(STRFTIME('%Y', Date) = '2011', 1, 0)) AS REAL) * 100 / COUNT(Id) FROM badges WHERE Name = 'Student'
```

**First 5 gold rows:**

| c1 |
|---|
| -9.544015626052403 |

---

## q962

**Question:** From 2000 to 2005, what percentage of drivers who were born before 1985 and the lap numbers were over 50?

**Hint:** born before 1985 refers to year(dob)<1985; in 2000 to 2005 refers to year between 2000 and 2005; percentage = Divide(COUNT(driverId where year (dob) <1985 and laps >50),COUNT(DriverID where year between 2000 and 2005) *100;

**Gold SQL (BIRD):**

```sql
SELECT CAST(SUM(IIF(STRFTIME('%Y', T3.dob) < '1985' AND T1.laps > 50, 1, 0)) AS REAL) * 100 / COUNT(*) FROM results AS T1 INNER JOIN races AS T2 on T1.raceId = T2.raceId INNER JOIN drivers AS T3 on T1.driverId = T3.driverId WHERE T2.year BETWEEN 2000 AND 2005
```

**First 5 gold rows:**

| c1 |
|---|
| 64.88474742520843 |

---

## q988

**Question:** List down top 3 German drivers who has the shortest average pit stop duration and were born between 1980-1985.

**Hint:** Full name of the driver refers to drivers.forename and drivers.surname; born between 1980-1985 refers to 1980<= year(dob) <=1985; Average pitstop duration refers to Divide(SUM(duration),COUNT(duration)); shortest average refers to Min(avg(duration));

**Gold SQL (BIRD):**

```sql
SELECT T2.forename, T2.surname FROM pitStops AS T1 INNER JOIN drivers AS T2 on T1.driverId = T2.driverId WHERE T2.nationality = 'German' AND STRFTIME('%Y', T2.dob) BETWEEN '1980' AND '1985' GROUP BY T2.forename, T2.surname ORDER BY AVG(T1.duration) LIMIT 3
```

**First 5 gold rows:**

| c1 | c2 |
|---|---|
| Nico | Rosberg |
| Adrian | Sutil |
| Timo | Glock |

---

## q1001

**Question:** What is full name of the racer who ranked 1st in the 3rd qualifying race held in the Marina Bay Street Circuit in 2008?

**Hint:** Ranked 1st in the 3rd qualifying race refer to MIN(q3); 2008 is the year of race; full name of racer = forename, surname

**Gold SQL (BIRD):**

```sql
SELECT T2.forename, T2.surname FROM qualifying AS T1 INNER JOIN drivers AS T2 on T1.driverId = T2.driverId INNER JOIN races AS T3 ON T1.raceid = T3.raceid WHERE q3 IS NOT NULL AND T3.year = 2008 AND T3.circuitId IN ( SELECT circuitId FROM circuits WHERE name = 'Marina Bay Street Circuit' ) ORDER BY CAST(SUBSTR(q3, 1, INSTR(q3, ':') - 1) AS INTEGER) * 60 + CAST(SUBSTR(q3, INSTR(q3, ':') + 1, INSTR(q3, '.') - INSTR(q3, ':') - 1) AS REAL) + CAST(SUBSTR(q3, INSTR(q3, '.') + 1) AS REAL) / 1000 ASC LIMIT 1
```

**First 5 gold rows:**

| c1 | c2 |
|---|---|
| Felipe | Massa |

---

## q1028

**Question:** In Scotland Premier League, which away team won the most during the 2010 season?

**Hint:** Final result should return the Team.team_long_name; Scotland Premier League refers to League.name = 'Scotland Premier League'; away team refers to away_team_api_id; away team that won the most refers to MAX(SUBTRACT(away_team_goal, home_team_goal) > 0); 2010 season refers to season = '2009/2010'; won the most refers to MAX(COUNT(*));

**Gold SQL (BIRD):**

```sql
SELECT teamInfo.team_long_name FROM League AS leagueData INNER JOIN Match AS matchData ON leagueData.id = matchData.league_id INNER JOIN Team AS teamInfo ON matchData.away_team_api_id = teamInfo.team_api_id WHERE leagueData.name = 'Scotland Premier League' AND matchData.season = '2009/2010' AND matchData.away_team_goal - matchData.home_team_goal > 0 GROUP BY matchData.away_team_api_id ORDER BY COUNT(*) DESC LIMIT 1
```

**First 5 gold rows:**

| c1 |
|---|
| Celtic |

---

## q1031

**Question:** At present, calculate for the player's age who have a sprint speed of no less than 97 between 2013 to 2015.

**Hint:** players age at present = SUBTRACT((DATETIME(), birthday)); sprint speed of no less than 97 refers to sprint_speed > = 97; between 2013 to 2015 refers to YEAR(date) > = '2013' AND YEAR(date) < = '2015'; 

**Gold SQL (BIRD):**

```sql
SELECT DISTINCT DATETIME() - T2.birthday age FROM Player_Attributes AS t1 INNER JOIN Player AS t2 ON t1.player_api_id = t2.player_api_id WHERE STRFTIME('%Y',t1.`date`) >= '2013' AND STRFTIME('%Y',t1.`date`) <= '2015' AND t1.sprint_speed >= 97
```

**First 5 gold rows:**

| c1 |
|---|
| 36 |

---

## q1257

**Question:** Among the patients whose creatinine level is abnormal, how many of them aren't 70 yet?

**Hint:** creatinine level is abnormal refers to CRE >= 1.5; aren't 70 yet refers to SUBTRACT((YEAR(CURDATE()), YEAR(Birthday))) < 70; 

**Gold SQL (BIRD):**

```sql
SELECT COUNT(DISTINCT T1.ID) FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID WHERE T2.CRE >= 1.5 AND STRFTIME('%Y', Date('now')) - STRFTIME('%Y', T1.Birthday) < 70
```

**First 5 gold rows:**

| c1 |
|---|
| 4 |

---

## q1270

**Question:** Among the patients who has a normal anti-scl70, how many of them are female and does not have any symptom?

**Hint:** normal anti-scl70 refers to SC170 IN('negative', '0'); female refers to Sex = 'F'; does not have any symptom refers to symptoms IS NULL; Should consider DISTINCT in the final result;

**Gold SQL (BIRD):**

```sql
SELECT COUNT(DISTINCT T1.ID) FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID INNER JOIN Examination AS T3 ON T3.ID = T2.ID WHERE (T2.SC170 = 'negative' OR T2.SC170 = '0') AND T1.SEX = 'F' AND T3.Symptoms IS NULL
```

**First 5 gold rows:**

| c1 |
|---|
| 2 |

---

## q1526

**Question:** For the customer who paid 634.8 in 2012/8/25, what was the consumption decrease rate from Year 2012 to 2013?

**Hint:** '2012/8/24' can be represented by '2012-08-24'; Consumption decrease rate = (consumption_2012 - consumption_2013) / consumption_2012

**Gold SQL (BIRD):**

```sql
SELECT CAST(SUM(IIF(SUBSTRING(Date, 1, 4) = '2012', Consumption, 0)) - SUM(IIF(SUBSTRING(Date, 1, 4) = '2013', Consumption, 0)) AS FLOAT) / SUM(IIF(SUBSTRING(Date, 1, 4) = '2012', Consumption, 0)) FROM yearmonth WHERE CustomerID = ( SELECT T1.CustomerID FROM transactions_1k AS T1 INNER JOIN gasstations AS T2 ON T1.GasStationID = T2.GasStationID WHERE T1.Date = '2012-08-25' AND T1.Price  = 1513.12 )
```

**First 5 gold rows:**

| c1 |
|---|
| None |
