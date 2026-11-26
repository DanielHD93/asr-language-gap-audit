# Abnahmeblatt · Acceptance sheet

faster-whisper `small` on FLEURS `test` · 60 sentences per language · conditions: sauber · written 2026-11-26 19:32 UTC

## Zählwerte · Counts

| Bedingung · condition | Sprache · language | Aufnahmen · recordings | leere Ausgaben · empty | Temperatur-Fallback · fallback | LID richtig · correct |
|---|---|---:|---:|---:|---:|
| sauber | de_de | 60 | 0 | 0 | 59/60 |
| sauber | en_us | 60 | 0 | 0 | 60/60 |
| sauber | ar_eg | 60 | 0 | 0 | 60/60 |
| sauber | fa_ir | 60 | 0 | 0 | 60/60 |
| sauber | ru_ru | 60 | 0 | 0 | 60/60 |
| sauber | tr_tr | 60 | 0 | 0 | 60/60 |
| sauber | uk_ua | 60 | 0 | 0 | 54/60 |
| sauber | ps_af | 60 | 0 | 2 | 30/60 |

Records: **480** of 480 expected · duplicates: 0 · same sentence IDs in every language: yes · FLEURS sentence IDs shared by all 8 languages: 201

## Hashes (SHA-256)

| Datei · file | SHA-256 |
|---|---|
| `config.yaml` | `44d7f335414508aa5660cb92ee77862f9b8b97397d7b31cb0affec1e3520f158` |
| `raw_outputs.jsonl` | `46219aee00f952355fa6d1fd170e55964ba1f7c793bb5401589cd365e583d741` |
| `summary.csv` | `97132295715f7ee60e0e965fd401f93af6f205af73363e7728f32ed1813e7764` |

Source: `google/fleurs` @ `70bb2e84b976b7e960aa89f1c648e09c59f894dd`; model: `Systran/faster-whisper-small` @ `536b0662742c02347bc0e980a01041f333bce120`.

| Sprache · language | `test.tsv` | `audio/test.tar.gz` (LFS) |
|---|---|---|
| de_de | `82fab72c58a347345675c238f2492bb997105a4ab45d69e2a2b34ed29082fa97` | `e86b42dfcdef749926cd92135045f87c25966c09e50d01c401adb04ee7d8628f` |
| en_us | `74c046239374deeb60fa63f258f907388093a32bcaa3140965f70ef05c79f7ca` | `d9c2e37b41aacd41bc283554a0a82b5476b36887049774ecb2819dcaaa55a356` |
| ar_eg | `af9b9aa3f99c39f90e7f8417f10f2f45a7f783441c6a27abfc2c1bededed4af1` | `787dc348725c0924ff58c8e379d4ef41a7e488dc2ab2990a0eba4a063856edb1` |
| fa_ir | `2f96b4df444a63964e689db45ce9445c9759b41578d010a5f758dbd29b004579` | `f787ae225da693ed28c734c18aac1932c0f271473c3fb49a98db5e9b222fa11d` |
| ru_ru | `cd54f261220f49afbb4c128633a737eca4a22f6c0a8233d3cc891478d06676e6` | `8a0d6a0d23c3421f50c575bcf65d875cd19dadae2f7cabb415024f81b65178b1` |
| tr_tr | `52adb452a258976a2428da88fe7ac4d9bce27d4c10f9358ba3acf48a9b59577a` | `a7db7a681e4460d2922626bf2037ddc1a9146efba27d78bfc9543250eabc3a09` |
| uk_ua | `afabf1e7e138632dd65781a768257b9d86c591175ae08e8ca201d00081815d49` | `1c2a1bc5afafc576a68902f8dcc5f2c2313e454742674cfedc3a053be7418114` |
| ps_af | `ee800117094cdac587e1dc3ce6e746d27ac6883287608a8f45e321d2e5ae529b` | `153dc026a7790539d71aeead7933d0f092b318ade0f327cd4355b8de5473795e` |

## Konfiguration · Configuration

- Model: `Systran/faster-whisper-small`, cpu, int8, 4 threads, beam 5, condition_on_previous_text=False, VAD=False, language given per recording, faster-whisper default temperature fallback (seed 7); language-ID pass: True
- Selection: 60 sentence IDs shared by all languages, ranked by SHA-256("20261126:<id>"); one recording per ID and language (first by file name)
- Normalization: NFKC, lowercase (Turkish I/İ), apostrophes deleted, other punctuation/symbols to space, Arabic tatweel/diacritics removed, Ye/Kaf unified, Arabic-Indic/Persian digits to 0-9, ZWNJ → space
- Script fidelity: output counts as in the expected script if ≥ 90 % of its letters are
- Statistics: paired bootstrap over sentence IDs, 2000 replicates, seed 12345; gap intervals at 99.29 % each (Bonferroni, joint 95 %); one-sided bootstrap p-values with Holm; δ = 10 pp (illustrative)

## Rechenzeit · Compute

- Intel(R) Core(TM) i5-1035G1 CPU @ 1.00GHz, 4 threads; faster-whisper 1.2.1, ctranslate2 4.9.1 (480 recordings)
- Audio 91.8 min; transcription 48.6 min (real-time factor 0.53); language ID 31.0 min
