# 003b curation record

## Sources
Wikidata admin / territorial units with `P36` capitals, English labels, subject ≠ capital. Classes: French departments, German districts, Spanish/Mexican/Danish/Swiss/Finnish municipalities (sparse kept), Irish counties, Romanian communes, Turkish districts, NZ territorial authorities, South African municipalities, Indonesian regencies, Peruvian/Bolivian provinces, Bulgarian municipalities, Vietnamese provinces, Chinese counties, Polish counties (powiat).

Scripts: `scripts/curate_003b_entities.py`, expansion extras applied in-session; overlap: `scripts/003b_overlap_check.py`.

## Exclusion
Blocked against 001 countries, 001b, 002 (+expanded), 003a entities and sealed run endpoints: id, subject (+aliases), answer (+aliases). Self-capitals removed. Subject-deduped.

## Counts
| Item | Value |
|---|---|
| Entities kept | **1735** |
| Dataset sha256 | `8b5d921ac0ade441be168471480001660fdbf806d160f216f80896b18398c817` |
| Overlap hits | **0** |
| Blocked prior IDs / subjects / answers | 27976 / 28016 / 23870 |
| Freeze pair counts | cal 520 / dev 173 / test **173** |
| Map calibration n | 300 (from calibration split) |

## Capacity note
Answer-string disjointness against large prior capital pools severely limits yield (many Wikidata seats share names with prior answers). Test capacity **173 pairs** is far below confirmatory retention power needs (see power_memo.md). Study is prepared as **prospectively exploratory** unless a separately approved expansion closes the gap before sealed test.

## Geographic / dependence
See `dependence_pretest.json`. Multiple region classes present; donor/recipient n_eff ≈ 5–7 on test; shared-answer components mostly small. Interaction cells are not independent analysis units.
