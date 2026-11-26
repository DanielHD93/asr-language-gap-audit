# ASR language-gap audit

Mini-Bias-Audit für Spracherkennung · Mini bias audit for speech recognition

**[Deutsch](#deutsch) · [English](#english)**

## Deutsch

> **Arbeitsprobe, November 2026**

**Frage:** Erkennt ein offenes Whisper-Modell vorgelesene Sprache in sieben Sprachen so gut wie Deutsch?

Gemessen wird faster-whisper `small` auf dem FLEURS-Testsplit: dieselben 60 Sätze, vorgelesen auf Deutsch, Englisch, Arabisch (Ägypten), Persisch, Russisch, Türkisch, Ukrainisch und Paschtu.

![WER und CER je Sprache mit Intervallen, deutscher Referenz und Schwelle δ](results/chart.png)

<!-- generated:results-de -->

| Sprache | N | WER [95 %-KI] | Abstand zu Deutsch [KI, gemeinsam 95 %] | Urteil (δ = 10 pp) | CER (Abstand) | Schrifttreue |
|---|---:|---|---|---|---|---|
| Deutsch `de_de` | 60 | 9,5 % [7,1; 12,2] | Referenz | – | 2,3 % | 100 % · 53 von 53 |
| Englisch `en_us` | 60 | 5,9 % [4,3; 7,7] | −3,6 pp [−7,6; −0,2] | **erfüllt** | 2,2 % (−0,1 pp) | 100 % |
| Russisch `ru_ru` | 60 | 12,1 % [9,5; 14,8] | +2,6 pp [−1,7; +6,8] | **erfüllt** | 2,8 % (+0,4 pp) | 100 % |
| Türkisch `tr_tr` | 60 | 12,5 % [9,5; 15,3] | +3,0 pp [−1,7; +8,1] | **erfüllt** | 3,0 % (+0,6 pp) | 100 % · 59 von 59 |
| Ukrainisch `uk_ua` | 60 | 16,5 % [13,3; 20,0] | +7,0 pp [+1,1; +13,0] | **offen** | 3,8 % (+1,4 pp) | 100 % · 60 von 60 |
| Arabisch (Ägypten) `ar_eg` | 60 | 28,1 % [24,4; 32,1] | +18,6 pp [+12,4; +25,1] | **verfehlt** | 7,6 % (+5,3 pp) | 100 % |
| Persisch `fa_ir` | 60 | 51,0 % [47,6; 54,4] | +41,5 pp [+35,4; +47,9] | **verfehlt** | 16,6 % (+14,3 pp) | 100 % · 46 von 48 |
| Paschtu `ps_af` | 60 | 90,5 % [88,0; 92,9] | +81,0 pp [+75,9; +86,0] | **verfehlt** | 39,6 % (+37,2 pp) | 95 % · 0 von 59 |

<!-- /generated:results-de -->

*Abstand:* WER der Sprache minus WER Deutsch in Prozentpunkten, mit gepaartem Bootstrap-Intervall, Bonferroni-korrigiert für sieben Vergleiche. *Urteil:* erfüllt = Intervall ganz unter δ, verfehlt = ganz über δ, offen = Intervall enthält δ. *Schrifttreue:* Anteil der Ausgaben in der erwarteten Schrift (mindestens 90 % der Buchstaben); dahinter, bei Sprachen mit eigenen Buchstaben (ä ö ü ß · پ چ ژ گ · ç ğ ı ş · і ї є ґ · ټ ډ ړ ږ ښ ګ ڼ ۍ ې), wie viele Ausgaben solche Buchstaben enthalten, gezählt über die Sätze, deren Referenz welche enthält.

### Befund

**Kurz: nicht in allen sieben Sprachen.** Englisch, Russisch und Türkisch liegen sicher innerhalb von δ = 10 pp, Ukrainisch ist offen, Arabisch, Persisch und Paschtu verfehlen δ.

- **Englisch** wird sogar besser erkannt als Deutsch (−3,6 pp, Intervall ganz unter null). **Russisch** und **Türkisch** liegen 2,6 und 3,0 pp über Deutsch, ihre Intervalle enden unter δ.
- **Ukrainisch** liegt 7,0 pp über Deutsch; das Intervall reicht bis +13,0 pp und enthält δ, daher „offen“. Mit vorgegebener Sprache schreibt das Modell durchgehend Ukrainisch (і, ї, є oder ґ in allen 60 Ausgaben); ohne Vorgabe hält es 6 von 60 Aufnahmen für Russisch.
- **Arabisch** verfehlt δ in der WER (+18,6 pp), erfüllt es aber in der CER (+5,3 pp). Im Arabischen hängen Artikel, Konjunktionen und Präpositionen am Wort (ال، و، ب، ل), ein einziger falscher Buchstabe macht also das ganze Wort falsch. Genau dafür steht die CER daneben.
- **Persisch** verfehlt δ in WER (+41,5 pp) und CER (+14,3 pp); die Lücke liegt also nicht nur an Wortgrenzen. Häufig vertauscht das Modell Buchstaben, die im Persischen gleich klingen (ط/ت, ص/س, ح/ه, ق/غ, ع/ا): Es schreibt nach dem Klang.
- **Paschtu: Das Modell schreibt kein Paschtu.** Die Referenzen enthalten in 59 von 60 Sätzen Paschtu-eigene Buchstaben (ټ ډ ړ ږ ښ ګ ڼ ۍ ې), zusammen 480. Keine einzige Ausgabe enthält auch nur einen davon, obwohl Paschtu als Sprache vorgegeben war. Stattdessen nimmt das Modell persische und Urdu-Buchstaben: Aus „جګړې“ (Krieg) wird „جگره“; das persische گ steht in 33 Ausgaben, das Paschtu-ګ in keiner, Urdu-Buchstaben (ٹ ڑ ڈ) in 10. Zwei Ausgaben sind ganz in lateinischer Umschrift. Der Anteil arabischer Schrift (95 %) verdeckt das, erst der zweite Teil der Schrifttreue zeigt es. Ohne Vorgabe erkennt das Modell nur 30 von 60 Aufnahmen als Paschtu und verteilt den Rest auf 14 andere Sprachen, am häufigsten Urdu und Marathi.
- **Vergleich mit Rahman (2026):** Dort liefert Whisper small auf allen 512 Paschtu-Testaufnahmen von FLEURS ebenfalls 0,0 % Ausgaben in Paschtu-Schrift (nach derselben Idee: mindestens ein Paschtu-eigener Buchstabe), bei 100,6 % WER und 49,3 % CER. Rahman dekodiert mit Greedy-Suche statt Beam 5, normalisiert anders und nutzt alle Testaufnahmen; die Fehlerraten sind daher nicht direkt vergleichbar, der Schriftbefund ist derselbe.

### Methode in Kürze

- **Daten.** FLEURS (`google/fleurs`, Revision `70bb2e8`), Testsplit. FLEURS ist parallel: Eine Satz-ID steht in allen Sprachen für denselben Satz. 201 IDs kommen in allen acht Sprachen vor; 60 davon werden mit festem Seed gezogen (Rangfolge nach SHA-256 aus Seed und ID). Je ID und Sprache zählt genau eine Aufnahme, die erste nach Dateiname. Entpackt werden nur diese 480 WAV-Dateien.
- **Modell.** faster-whisper `small` (CTranslate2-Fassung von Whisper small, Revision `536b066`) auf der CPU, int8, Beam 5, `condition_on_previous_text=False`, ohne VAD, Sprache je Aufnahme fest vorgegeben (de, en, ar, fa, ru, tr, uk, ps). Den Temperatur-Fallback von faster-whisper bekommt jede Aufnahme mit eigenem festem Seed. Ein zweiter Durchgang erkennt die Sprache ohne Vorgabe.
- **Normalisierung**, gleich für Referenz und Ausgabe, mit Unit-Tests: Apostrophe löschen (don't → dont, м'ясо → мясо); Unicode NFKC; Halbabstand ZWNJ → Leerzeichen (Whisper setzt im Persischen ein Leerzeichen, wo die Referenz den Halbabstand hat); übrige Formatzeichen entfernen; Kleinschreibung (türkisch I → ı, İ → i); arabische Schrift: Tatweel und Diakritika entfernen, ۀ → ه, arabisches ي/ك → persisches ی/ک, ostarabische und persische Ziffern → 0–9; übrige Satzzeichen und Symbole → Leerzeichen; Leerraum vereinheitlichen. Nicht vereinheitlicht werden Alef-Varianten (أ إ آ ا), ى/ي, ة/ه, ё/е sowie Zahlwörter gegen Ziffern.
- **Kennzahlen.** WER und CER auf Korpusebene: Summe der Fehler durch Summe der Referenzlänge (jiwer; die CER zählt Leerzeichen mit).
- **Statistik.** Gepaarter Bootstrap über die Satz-IDs: 2.000 Wiederholungen mit festem Seed, in jeder Wiederholung dieselben IDs für alle Sprachen. Die Intervalle der sieben Abstände sind Bonferroni-korrigiert (je 99,29 %, gemeinsam 95 %); die Intervalle der WER und CER selbst sind einfache 95 %-Intervalle. Dazu einseitige Bootstrap-p-Werte mit Holm-Korrektur, das CER-Urteil und die Spracherkennung ohne Vorgabe:

<!-- generated:details-de -->

| Sprache | p (Abstand < δ), Holm | p (Abstand > δ), Holm | CER-Abstand [KI, gemeinsam 95 %] | Urteil CER | Spracherkennung richtig |
|---|---:|---:|---|---|---:|
| Deutsch `de_de` | – | – | Referenz | – | 59/60 |
| Englisch `en_us` | 0,003 | 1,000 | −0,1 pp [−1,4; +1,3] | erfüllt | 60/60 |
| Russisch `ru_ru` | 0,003 | 1,000 | +0,4 pp [−0,7; +1,8] | erfüllt | 60/60 |
| Türkisch `tr_tr` | 0,003 | 1,000 | +0,6 pp [−0,6; +2,0] | erfüllt | 60/60 |
| Ukrainisch `uk_ua` | 0,346 | 1,000 | +1,4 pp [+0,0; +2,7] | erfüllt | 54/60 |
| Arabisch (Ägypten) `ar_eg` | 1,000 | 0,003 | +5,3 pp [+3,0; +7,7] | erfüllt | 60/60 |
| Persisch `fa_ir` | 1,000 | 0,003 | +14,3 pp [+11,6; +17,9] | verfehlt | 60/60 |
| Paschtu `ps_af` | 1,000 | 0,003 | +37,2 pp [+32,9; +42,8] | verfehlt | 30/60 |

<!-- /generated:details-de -->

- **δ = 10 pp dient nur der Veranschaulichung**, es ist keine Norm. Abstände in der WER hängen teils an Schrift und Wortbildung: Im Türkischen trägt ein Wort oft mehrere Suffixe, im Arabischen hängen Artikel und Präpositionen am Wort; ein falscher Buchstabe macht dann das ganze Wort falsch. Im Persischen entscheiden Halbabstände über Wortgrenzen. Deshalb steht die CER daneben.

<!-- generated:runtime-de -->

Rechenzeit: 480 Aufnahmen mit zusammen 92 min Audio auf Intel Core i5-1035G1 CPU @ 1.00GHz, 4 Threads, nur CPU; faster-whisper small, int8. Transkription 49 min (Echtzeitfaktor 0,53), Spracherkennung zusätzlich 31 min.

<!-- /generated:runtime-de -->

### Nachrechnen

Python 3.12, keine GPU nötig. Alle Befehle im Hauptordner des Repositorys:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest              # Unit-Tests
python -m audit verify        # rechnet summary.csv aus raw_outputs.jsonl nach, prüft Zählwerte und SHA-256
python -m audit inspect       # Aufbau des FLEURS-Repositorys, Downloadgrößen, Spalten der Transkripte
python -m audit run           # ganzer Lauf: 3,4 GB Archive in den Hugging-Face-Cache, 480 WAV-Dateien, Transkription, Auswertung
```

- `verify` braucht weder Audio noch Modell, nur `config.yaml` und `results/`. Es prüft auch, dass die Tabellen und die Rechenzeit in diesem README aus den Rohausgaben folgen. Liegen die FLEURS-Transkripte im lokalen Hugging-Face-Cache, prüft es zusätzlich die Satzauswahl.
- `run` lässt sich unterbrechen und neu starten: Jede Aufnahme landet sofort als Zeile in `results/raw_outputs.jsonl`, Fertiges wird übersprungen. Unter Windows verhindert der Lauf den Ruhezustand bei Leerlauf. Probelauf: `python -m audit run --limit 5` (schreibt nach `runs/probe-5/`).
- Auf derselben Maschine ist der Lauf reproduzierbar: Probelauf und voller Lauf lieferten für ihre 40 gemeinsamen Aufnahmen identische Transkripte. Auf anderer Hardware können einzelne Ausgaben abweichen, weil die int8-Rechenwege von der CPU abhängen.
- Alle Parameter stehen in `config.yaml`: Sprachen, Anzahl, Seeds, Modell, Bedingungen, δ. Die Bedingung „telefon“ (8 kHz, Bandpass 300–3400 Hz, weißes Rauschen bei 15 dB SNR) ist eingebaut, aber nicht gerechnet; einschalten mit `conditions: [sauber, telefon]`.

Inhalt von `results/`:

- `raw_outputs.jsonl`: eine Zeile je Aufnahme mit Referenz (FLEURS), Modellausgabe samt Segmenten, Spracherkennung, Rechenzeit und SHA-256 der WAV-Datei
- `summary.csv`: alle Kennzahlen je Sprache, auch Intervalle, p-Werte und Zählwerte
- `acceptance_sheet.md`: Abnahmeblatt mit Zählwerten, Hashes und Konfiguration
- `chart.png`, `chart.svg`: das Diagramm oben

### Grenzen

- **Vorgelesene statt freier Sprache.** FLEURS besteht aus vorgelesenen Sätzen aus Wikipedia-Texten. Spontane Sprache, Dialekte, Telefonqualität und Störgeräusche sind schwerer.
- **Arabisch in FLEURS ist ägyptisch** gesprochen (`ar_eg`), die Sätze selbst sind Hocharabisch. Andere Varietäten können anders abschneiden.
- **Dari fehlt in FLEURS.** Persisch steht hier nur als iranisches Persisch (`fa_ir`).
- **60 Sätze je Sprache**, je Satz eine Aufnahme; die Sprecherinnen und Sprecher sind von Sprache zu Sprache verschieden. Die Intervalle sind entsprechend breit.
- **Nur ein Modell:** Whisper small, int8 auf der CPU. Größere Whisper-Modelle oder andere Systeme können anders abschneiden.
- **δ nur zur Veranschaulichung.** 10 pp sind keine Norm; eine andere Schwelle ergibt andere Urteile.
- **Normalisierung.** Sie beeinflusst die Zahlen. Alef-Varianten, ى und ة werden nicht vereinheitlicht; eine Gegenprobe mit Vereinheitlichung senkt die arabische WER nur von 28,1 % auf 27,0 %, das Urteil bleibt „verfehlt“. Die Ye-Regel legt im Paschtu ي und ی zusammen, die dort verschiedene Buchstaben sind, und bewertet Paschtu eher mild.

### Quellen und Lizenzen

- **FLEURS** (Daten unter CC BY 4.0): Conneau, A., Ma, M., Khanuja, S., Zhang, Y., Axelrod, V., Dalmia, S., Riesa, J., Rivera, C., Bapna, A. (2022): *FLEURS: Few-shot Learning Evaluation of Universal Representations of Speech.* 2022 IEEE Spoken Language Technology Workshop (SLT), Doha, S. 798–805 (erschienen 2023). doi:[10.1109/SLT54892.2023.10023141](https://doi.org/10.1109/SLT54892.2023.10023141), arXiv:[2205.12446](https://arxiv.org/abs/2205.12446). Datensatz: [huggingface.co/datasets/google/fleurs](https://huggingface.co/datasets/google/fleurs). Die Referenztexte in `results/` stammen aus FLEURS (CC BY 4.0); Audio liegt nicht im Repository.
- **Whisper** (OpenAI; Code und Gewichte unter MIT): [github.com/openai/whisper](https://github.com/openai/whisper)
- **faster-whisper** (SYSTRAN, MIT): [github.com/SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper). Modell: [Systran/faster-whisper-small](https://huggingface.co/Systran/faster-whisper-small), auf Hugging Face als MIT ausgewiesen; es ist eine Umwandlung von `openai/whisper-small`, das dort als Apache-2.0 geführt wird.
- **Rahman 2026:** Rahman, H. (2026): *Benchmarking Multilingual Speech Models on Pashto: Zero-Shot ASR, Script Failure, and Cross-Domain Evaluation.* arXiv:[2604.04598](https://arxiv.org/abs/2604.04598)
- **Eigener Code:** MIT, siehe [LICENSE](LICENSE).

## English

> **Work sample, November 2026**

**Question:** Does an open Whisper model recognize read speech in seven languages as well as German?

The model is faster-whisper `small`, measured on the FLEURS test split: the same 60 sentences, read in German, English, Arabic (Egypt), Persian, Russian, Turkish, Ukrainian and Pashto.

![WER and CER per language with intervals, the German reference and the threshold δ](results/chart.png)

<!-- generated:results-en -->

| Language | N | WER [95% CI] | Gap to German [joint 95% CI] | Verdict (δ = 10 pp) | CER (gap) | Script fidelity |
|---|---:|---|---|---|---|---|
| German `de_de` | 60 | 9.5% [7.1, 12.2] | reference | – | 2.3% | 100% · 53 of 53 |
| English `en_us` | 60 | 5.9% [4.3, 7.7] | −3.6 pp [−7.6, −0.2] | **met** | 2.2% (−0.1 pp) | 100% |
| Russian `ru_ru` | 60 | 12.1% [9.5, 14.8] | +2.6 pp [−1.7, +6.8] | **met** | 2.8% (+0.4 pp) | 100% |
| Turkish `tr_tr` | 60 | 12.5% [9.5, 15.3] | +3.0 pp [−1.7, +8.1] | **met** | 3.0% (+0.6 pp) | 100% · 59 of 59 |
| Ukrainian `uk_ua` | 60 | 16.5% [13.3, 20.0] | +7.0 pp [+1.1, +13.0] | **open** | 3.8% (+1.4 pp) | 100% · 60 of 60 |
| Arabic (Egypt) `ar_eg` | 60 | 28.1% [24.4, 32.1] | +18.6 pp [+12.4, +25.1] | **missed** | 7.6% (+5.3 pp) | 100% |
| Persian `fa_ir` | 60 | 51.0% [47.6, 54.4] | +41.5 pp [+35.4, +47.9] | **missed** | 16.6% (+14.3 pp) | 100% · 46 of 48 |
| Pashto `ps_af` | 60 | 90.5% [88.0, 92.9] | +81.0 pp [+75.9, +86.0] | **missed** | 39.6% (+37.2 pp) | 95% · 0 of 59 |

<!-- /generated:results-en -->

*Gap:* the language's WER minus the German WER in percentage points, with a paired bootstrap interval, Bonferroni-adjusted for seven comparisons. *Verdict:* met = interval entirely below δ, missed = entirely above δ, open = interval includes δ. *Script fidelity:* share of outputs in the expected script (at least 90 % of their letters); after it, for languages with letters of their own (ä ö ü ß · پ چ ژ گ · ç ğ ı ş · і ї є ґ · ټ ډ ړ ږ ښ ګ ڼ ۍ ې), how many outputs contain such letters, counted over the sentences whose reference contains them.

### Findings

**In short: not in all seven languages.** English, Russian and Turkish are clearly within δ = 10 pp, Ukrainian is open, and Arabic, Persian and Pashto miss δ.

- **English** is recognized even better than German (−3.6 pp, interval entirely below zero). **Russian** and **Turkish** are 2.6 and 3.0 pp above German; their intervals end below δ.
- **Ukrainian** is 7.0 pp above German; the interval reaches +13.0 pp and includes δ, hence "open". With the language given, the model writes Ukrainian throughout (і, ї, є or ґ in all 60 outputs); without a hint it takes 6 of 60 recordings for Russian.
- **Arabic** misses δ on WER (+18.6 pp) but meets it on CER (+5.3 pp). Arabic attaches the article, conjunctions and prepositions to the word (ال، و، ب، ل), so a single wrong letter makes the whole word wrong. This is exactly why CER is shown next to WER.
- **Persian** misses δ on both WER (+41.5 pp) and CER (+14.3 pp), so the gap is not just a matter of word boundaries. The model often swaps letters that sound the same in Persian (ط/ت, ص/س, ح/ه, ق/غ, ع/ا): it spells by sound.
- **Pashto: the model does not write Pashto.** In 59 of 60 sentences the reference contains letters unique to Pashto (ټ ډ ړ ږ ښ ګ ڼ ۍ ې), 480 in total. Not a single output contains even one of them, although Pashto was given as the language. The model uses Persian and Urdu letters instead: "جګړې" (war) becomes "جگره"; the Persian گ appears in 33 outputs, the Pashto ګ in none, Urdu letters (ٹ ڑ ڈ) in 10. Two outputs are entirely in Latin transliteration. The share of Arabic script (95 %) hides this; only the second part of script fidelity reveals it. Without a hint, the model identifies only 30 of 60 recordings as Pashto and spreads the rest over 14 other languages, most often Urdu and Marathi.
- **Comparison with Rahman (2026):** there, Whisper small also produces 0.0 % Pashto-script output on all 512 FLEURS Pashto test recordings (by the same idea: at least one letter unique to Pashto), with 100.6 % WER and 49.3 % CER. Rahman decodes greedily instead of with beam 5, normalizes differently and uses all test recordings, so the error rates are not directly comparable; the script finding is the same.

### Method in brief

- **Data.** FLEURS (`google/fleurs`, revision `70bb2e8`), test split. FLEURS is parallel: one sentence ID stands for the same sentence in every language. 201 IDs occur in all eight languages; 60 of them are drawn with a fixed seed (ranked by SHA-256 of seed and ID). Exactly one recording counts per ID and language, the first by file name. Only these 480 WAV files are extracted.
- **Model.** faster-whisper `small` (the CTranslate2 conversion of Whisper small, revision `536b066`) on the CPU, int8, beam 5, `condition_on_previous_text=False`, no VAD, language given per recording (de, en, ar, fa, ru, tr, uk, ps). faster-whisper's temperature fallback gets a fixed seed per recording. A second pass identifies the language without a hint.
- **Normalization**, identical for reference and output, with unit tests: delete apostrophes (don't → dont, м'ясо → мясо); Unicode NFKC; zero-width non-joiner (ZWNJ, the Persian half-space) → space (Whisper writes a space in Persian where the reference has the half-space); remove other format characters; lowercase (Turkish I → ı, İ → i); Arabic script: remove tatweel and diacritics, ۀ → ه, Arabic ي/ك → Persian ی/ک, Eastern Arabic and Persian digits → 0–9; other punctuation and symbols → space; collapse whitespace. Not unified: alef variants (أ إ آ ا), ى/ي, ة/ه, ё/е, and number words versus digits.
- **Metrics.** Corpus-level WER and CER: total errors divided by total reference length (jiwer; CER counts spaces).
- **Statistics.** Paired bootstrap over sentence IDs: 2,000 replicates with a fixed seed, each replicate drawing the same IDs for all languages. The intervals of the seven gaps are Bonferroni-adjusted (99.29 % each, 95 % jointly); the intervals of WER and CER themselves are plain 95 % intervals. Also reported: one-sided bootstrap p-values with Holm correction, the CER verdict, and language identification without a hint:

<!-- generated:details-en -->

| Language | p (gap < δ), Holm | p (gap > δ), Holm | CER gap [joint 95% CI] | CER verdict | Language ID correct |
|---|---:|---:|---|---|---:|
| German `de_de` | – | – | reference | – | 59/60 |
| English `en_us` | 0.003 | 1.000 | −0.1 pp [−1.4, +1.3] | met | 60/60 |
| Russian `ru_ru` | 0.003 | 1.000 | +0.4 pp [−0.7, +1.8] | met | 60/60 |
| Turkish `tr_tr` | 0.003 | 1.000 | +0.6 pp [−0.6, +2.0] | met | 60/60 |
| Ukrainian `uk_ua` | 0.346 | 1.000 | +1.4 pp [+0.0, +2.7] | met | 54/60 |
| Arabic (Egypt) `ar_eg` | 1.000 | 0.003 | +5.3 pp [+3.0, +7.7] | met | 60/60 |
| Persian `fa_ir` | 1.000 | 0.003 | +14.3 pp [+11.6, +17.9] | missed | 60/60 |
| Pashto `ps_af` | 1.000 | 0.003 | +37.2 pp [+32.9, +42.8] | missed | 30/60 |

<!-- /generated:details-en -->

- **δ = 10 pp is for illustration only**; it is not a standard. WER gaps between languages partly reflect script and word formation: a Turkish word often carries several suffixes, and Arabic attaches articles and prepositions to the word, so one wrong letter makes the whole word wrong. In Persian, half-spaces decide where a word ends. That is why CER is shown next to WER.

<!-- generated:runtime-en -->

Compute time: 480 recordings totalling 92 min of audio on Intel Core i5-1035G1 CPU @ 1.00GHz, 4 threads, CPU only; faster-whisper small, int8. Transcription 49 min (real-time factor 0.53), language identification another 31 min.

<!-- /generated:runtime-en -->

### Reproduce

Python 3.12, no GPU needed. Run all commands in the repository root:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest              # unit tests
python -m audit verify        # recompute summary.csv from raw_outputs.jsonl, check counts and SHA-256
python -m audit inspect       # FLEURS repository layout, download sizes, transcript columns
python -m audit run           # full run: 3.4 GB of archives into the Hugging Face cache, 480 WAV files, transcription, evaluation
```

- `verify` needs neither audio nor the model, only `config.yaml` and `results/`. It also checks that the tables and the compute time in this README follow from the raw outputs. If the FLEURS transcripts are in the local Hugging Face cache, it re-derives the sentence selection as well.
- `run` can be interrupted and restarted: every recording is written to `results/raw_outputs.jsonl` at once, and finished work is skipped. On Windows the run keeps the machine from idle sleep. Probe run: `python -m audit run --limit 5` (writes to `runs/probe-5/`).
- On the same machine the run is reproducible: the probe run and the full run produced identical transcripts for their 40 shared recordings. On other hardware single outputs may differ, because the int8 kernels depend on the CPU.
- Every parameter lives in `config.yaml`: languages, sample size, seeds, model, conditions, δ. The "telefon" condition (8 kHz, 300–3400 Hz band-pass, white noise at 15 dB SNR) is built in but was not run; switch it on with `conditions: [sauber, telefon]`.

Contents of `results/`:

- `raw_outputs.jsonl`: one line per recording with the reference (FLEURS), the model output with segments, language identification, compute time and the SHA-256 of the WAV file
- `summary.csv`: all metrics per language, including intervals, p-values and counts
- `acceptance_sheet.md`: acceptance sheet with counts, hashes and configuration
- `chart.png`, `chart.svg`: the chart above

### Limitations

- **Read rather than spontaneous speech.** FLEURS consists of read sentences from Wikipedia texts. Spontaneous speech, dialects, telephone quality and noise are harder.
- **Arabic in FLEURS is spoken by Egyptian speakers** (`ar_eg`); the sentences themselves are Modern Standard Arabic. Other varieties may score differently.
- **Dari is not in FLEURS.** Persian appears here only as Iranian Persian (`fa_ir`).
- **60 sentences per language**, one recording each; the speakers differ from language to language. The intervals are wide accordingly.
- **One model only:** Whisper small, int8 on the CPU. Larger Whisper models or other systems may score differently.
- **δ is illustrative.** 10 pp is not a standard; another threshold gives other verdicts.
- **Normalization** affects the numbers. Alef variants, ى and ة are not unified; a cross-check that unifies them lowers the Arabic WER only from 28.1 % to 27.0 %, and the verdict stays "missed". The Ye rule merges ي and ی in Pashto, where they are different letters, and scores Pashto rather leniently.

### Sources and licences

- **FLEURS** (data under CC BY 4.0): Conneau, A., Ma, M., Khanuja, S., Zhang, Y., Axelrod, V., Dalmia, S., Riesa, J., Rivera, C., Bapna, A. (2022): *FLEURS: Few-shot Learning Evaluation of Universal Representations of Speech.* 2022 IEEE Spoken Language Technology Workshop (SLT), Doha, pp. 798–805 (published 2023). doi:[10.1109/SLT54892.2023.10023141](https://doi.org/10.1109/SLT54892.2023.10023141), arXiv:[2205.12446](https://arxiv.org/abs/2205.12446). Dataset: [huggingface.co/datasets/google/fleurs](https://huggingface.co/datasets/google/fleurs). The reference texts in `results/` come from FLEURS (CC BY 4.0); no audio is stored in the repository.
- **Whisper** (OpenAI; code and weights under MIT): [github.com/openai/whisper](https://github.com/openai/whisper)
- **faster-whisper** (SYSTRAN, MIT): [github.com/SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper). Model: [Systran/faster-whisper-small](https://huggingface.co/Systran/faster-whisper-small), listed as MIT on Hugging Face; it is a conversion of `openai/whisper-small`, which is listed there as Apache-2.0.
- **Rahman 2026:** Rahman, H. (2026): *Benchmarking Multilingual Speech Models on Pashto: Zero-Shot ASR, Script Failure, and Cross-Domain Evaluation.* arXiv:[2604.04598](https://arxiv.org/abs/2604.04598)
- **Own code:** MIT, see [LICENSE](LICENSE).
