# Ghosts of Parliament: An Analysis of the Least-Speaking Members of the Turkish Grand National Assembly

**BIG DATA 401 - Final Project**  
**Team:** Cagatay (Data Engineering & Spark Pipeline), Zeynep (Web Scraping & Data Collection), Bulent (Dashboard & Report)  
**Term:** TBMM 28th Term - Data Coverage: June 2023 - March 2026

---

## 1. Introduction and Motivation

The fundamental working principle of parliamentary democracy rests on elected representatives speaking, debating, and producing decisions on behalf of the people. However, not every member of parliament participates equally in this process. While some MPs take the floor hundreds of times in the General Assembly of the TBMM, others speak almost never throughout the entire term.

This project centers on **General Assembly silence in the TBMM 28th Term**. Our goal is to identify the MPs who speak the least and appear least in the General Assembly, and to reveal the structural factors (party, geographic distribution, demographic characteristics) behind this silence.

**Research questions** (submitted to and approved by the course instructor):

1. Who are the MPs who speak the least in the General Assembly during the TBMM 28th Term?
2. How do factors such as party, geography, and gender affect in-parliament silence?
3. How is the silence profile completed using written question motion data?

---

## 2. Data Collection

### 2.1 Data Sources

| Source | URL | Data |
|--------|-----|------|
| TBMM General Assembly Minutes | `cdn.tbmm.gov.tr` | 342 sessions, 26,308 speech records |
| TBMM Written Question Motions | `tbmm.gov.tr/denetim/yazili-soru-onergeleri` | 43,376 motions |
| MP List | Wikipedia TBMM 28th Term page (1) | 600 MP records |

(1) *The MP list was compiled from Wikipedia and cross-validated against the official TBMM MP search page (`tbmm.gov.tr/milletvekili-arama`). While Wikipedia's structured table format facilitated data compilation, the potential margin of error arising from this source's editorial nature is addressed as a limitation in Section 7.*

### 2.2 Scraping Process

**Minutes collection (Zeynep):** Session UUIDs for 4 legislative years were collected from the TBMM term list pages (`/Tutanaklar/DoneminTutanakMetinleri?Donem=28&YasamaYili={n}`). For each UUID, a CDN HTML link was obtained, and the full-text HTML was cached locally with `windows-1254` encoding. Written question motions were retrieved by paginating through the TBMM search API using `requests` + `BeautifulSoup`.

**MP list (Zeynep):** Using a `rowspan`-aware HTML table parser on Wikipedia, name, party, electoral district, and gender information were compiled for 600 MPs.

**Data size:**
- Raw HTML cache: ~192 MB (321 files)
- Raw PDF minutes: ~882 MB (17 files)
- `parsed_speeches.csv`: 26,308 rows, ~9.5 MB
- `vekiller.csv`: 600 rows
- `yazili_soru_onergeleri.csv`: 43,376 rows, ~9.5 MB

---

## 3. Data Preprocessing

### 3.1 Speech Parsing

In TBMM minutes, speeches begin in the format `[MP NAME] (Electoral District) -`. Each speech block was extracted from the HTML text via regex; Chair, Clerk, and procedural notes were filtered out; and entries shorter than 5 words were eliminated. Consecutive "Continuing" blocks were merged with the previous speaker.

### 3.2 MP Matching

Raw speech data was matched against the MP list after applying Turkish character normalization (`I->I`, `G->G`, etc.):

- The actual MP name was extracted via regex from 682 group speeches in the format `"ON BEHALF OF THE XYZ GROUP, MP NAME"`.
- 8 known name spelling variations identified in the minutes were corrected via a manual alias dictionary.
- Thanks to these two steps, **1,607 additional speeches were recovered**; the match rate rose from 93.7% to **99.8%**.

### 3.3 Metric Definitions

| Metric | Formula | Description |
|--------|---------|-------------|
| **Participation Score** | 100 / (speech_count + 1) | Range 0-100; 100 = never spoke |
| **Active Session Ratio** | (active_session_count / 342) x 100 | The share of sessions in which the MP spoke at least once; measures floor participation, not actual physical attendance |
| **Total Words** | sum(word_count) | Total words across all of an MP's speeches; used as an indicator of speech substance |
| **Total Activity** | speech_count + written_question_count | A composite activity indicator combining General Assembly speeches and written question motions; used in the dashboard speech-question scatter plot |

**About the Participation Score:** The formula `100 / (x + 1)` was chosen for three properties: (1) for `x = 0`, the score reaches its maximum value of 100; (2) for `x -> infinity`, the score approaches 0; (3) it keeps the score bounded in the 0-100 range, making it easy to interpret. The formula has a known limitation: the transformation is convex and causes excessive divergence at low speech counts (the score difference between 1 and 2 speeches is 50->33 = 17 points, whereas the difference between 50 and 51 speeches is 1.96->1.92 = 0.04 points). For this reason, the metric is primarily reliable for identifying extreme cases (MPs who speak zero or very few times); its use in mid-segment rankings requires careful consideration.

**Storage formats:** Processed data was saved in CSV/JSON formats as `vekil_skorlari.csv`, `vekil_skorlari_v2.csv` (with written questions integrated), `tum_bulgular.json`, and `bakanlik_ozeti.json`.

---

## 4. Methodology and Big Data Tools

### 4.1 Apache Spark Pipeline

All metric computations were performed with **Apache Spark (PySpark)** (`CAGATAY/src/pipeline.py`). The rationale for choosing Spark:

- **Multi-source join:** Merging 26,308 speech records, 43,376 written question motions, and 600 MP records; preserving zero-speakers via a `vekiller LEFT JOIN speeches` structure is naturally expressed with the Spark DataFrame API.
- **Pipeline architecture:** Step-by-step DataFrame transformations (aggregation -> metric computation -> multi-source join -> null filling) run as a single optimization plan under Spark's lazy evaluation model; this structure allows the addition of 26th-27th term data.

```python
spark = SparkSession.builder.appName("MeclisHayaletleri").getOrCreate()

# Left side vekiller_df - to also preserve MPs who never spoke
ozet_df = speeches_df.groupBy("vekil_adi", "parti", "sehir").agg(
    F.count("*").alias("konusma_sayisi"),
    F.sum("kelime_sayisi").alias("toplam_kelime"),
    F.countDistinct("session_id").alias("aktif_birlesim_sayisi"),
)
final_df = vekiller_df.join(ozet_df, on=["vekil_adi", "parti", "sehir"], how="left")
final_df = final_df.fillna({"konusma_sayisi": 0, "toplam_kelime": 0, "aktif_birlesim_sayisi": 0})
final_df = final_df.withColumn("hayalet_skoru",
    F.when(F.col("konusma_sayisi") == 0, F.lit(100.0))
     .otherwise(F.round(100.0 / (F.col("konusma_sayisi") + 1), 2)))
```

### 4.2 NLP and Text Analysis

Text analyses were performed with `CAGATAY/src/nlp_analysis.py`; a three-stage NLP pipeline was applied over 24,802 valid speech records.

**Preprocessing:** Speech texts were lowercased, punctuation was removed, and a Turkish stop-words list compiled for the project (80+ terms such as `sayin`, `baskan`, `milletvekilleri`) was applied. Records shorter than 4 characters or fewer than 5 words were eliminated.

**TF-IDF (Term Frequency - Inverse Document Frequency):** All speeches of each party were merged into a single corpus document; party-specific distinctive terms were determined using `sklearn.feature_extraction.text.TfidfVectorizer` (`max_features=5000`, `min_df=2`). The TF-IDF method assigns high weight to words that occur frequently in a given document but are rare across the entire collection, thereby revealing the agenda priorities of the parties.

**Type-Token Ratio (TTR):** For each MP, all speeches were merged and the ratio of unique words to total words was computed. TTR is a simple but interpretable indicator of vocabulary richness; low TTR means high repetition, high TTR means more varied discourse. The analysis was applied only to MPs with at least 100 cleaned words (n=418).

**Cross-group comparison:** By merging with `vekil_skorlari.csv`, low-activity MPs (1-10 speeches, n=95) were compared with high-activity MPs (>50 speeches, n=89); TF-IDF and TTR metrics were computed separately for each group.

### 4.3 Technology Stack

| Component | Tool |
|-----------|------|
| Web scraping | Python `requests`, `BeautifulSoup4` |
| Big data processing | **Apache Spark (PySpark)** |
| NLP | **`scikit-learn` TfidfVectorizer**, Type-Token Ratio |
| Data manipulation | `pandas`, `numpy` |
| Visualization | `plotly` |
| Dashboard | `Streamlit` |
| Data formats | CSV, JSON |

---

## 5. Findings

### 5.1 General Statistics

| Metric | Value |
|--------|-------|
| Total MPs | 600 |
| Analyzed sessions | 324 / 342 (94.7%) (3) |
| Total speech records | 26,308 |
| Total words | 925,283 |
| Average participation score | 58.57 |
| MPs who never spoke in the General Assembly (estimated) | **301-324** (2) (4) |
| Written question motions | 43,376 |

(2) *The "never spoke" count refers to MPs with no speeches in the 324 sessions within the data coverage. Considering MPs who may have spoken in the 18 inaccessible sessions, this number is estimated to be in the 301-324 range.*

(3) *A total of 342 sessions took place in the 28th Term. The scraping pipeline successfully accessed 324 sessions (94.7%). For the remaining 18 sessions, the TBMM site returns a JavaScript-rendered page, so access was not possible with the `requests` library. Additionally, ~8 of these 18 are short sessions that closed without reaching quorum.*

(4) *A numerical coincidence note: the "analyzed sessions" (324) and the upper bound of "MPs who never spoke" (324) in this table show the same number. The first is the number of sessions the pipeline successfully downloaded; the second is the number of MPs with no detected speech in those sessions. The two quantities being equal is coincidental and does not indicate any data dependency.*

This data shows that, in the TBMM 28th Term, the vast majority of the 600 MPs did not use their right to speak in the General Assembly - at least within the records audible in the accessible sessions. The finding points to an extremely unequal distribution of speaking within parliament.

### 5.2 Silent MP Count

The number of MPs with no recorded speech in the 324 analyzed sessions is estimated at **301-324**. Considering the possibility that any of these MPs may have spoken in the 18 out-of-scope sessions, individual ranking is methodologically inappropriate: a single speech in an out-of-scope session is enough to remove an MP from the "silent" category. Therefore, zero-speakers are addressed below at the party level rather than as an individual name list (see Section 5.3).

**Highest-activity MP:** GOKHAN GUNAYDIN (CHP, Istanbul I) - 2,692 speeches, 80,061 words, ghost score 0.04. *Note: 86% of these 2,692 speeches are shorter than 50 words; a significant portion consists of cross-session interjections and heckling (median: 12.5 words). Comparative validation against the raw minutes was performed and no attribution error was found. A single MP accounting for 10.2% of total speeches reflects the methodological limitation arising from the 5-word threshold counting short interjections as speeches.*

### 5.3 Party-Based Analysis

| Party | MPs | Zero-Speakers | Zero Ratio | Avg. Participation Score |
|-------|-----|---------------|------------|--------------------------|
| AK Parti | 268 | 155 | 57.8% | 63.6 |
| CHP | 169 | 85 | 50.3% | 53.6 |
| DEM Parti | 61 | 35 | 57.4% | 60.7 |
| MHP | 50 | 29 | 58.0% | 62.3 |
| IYI Parti | 43 | 15 | 34.9% | 38.3 |
| Yeniden Refah | 5 | 3 | 60.0% | 63.7 |
| TIP | 4 | 2 | 50.0% | 63.0 |

**Interpretation:** Among the large parties, AK Parti, DEM Parti, and MHP have similar zero-speaker ratios (57-58%), while IYI Parti stands out clearly (34.9%). Caution is needed in interpreting this difference: IYI Parti's relatively small group size (43 MPs) increases statistical fragility. Furthermore, it can be argued that in smaller opposition groups the right to speak cannot be concentrated in fewer MPs, so each MP may be required to speak more often. This structural hypothesis cannot be tested with the current single-term data.

The high zero-speaker ratio in AK Parti is consistent with the backbencher discipline frequently observed in ruling parties: the right to speak in the General Assembly is managed by the party leadership, and important speeches are delivered through ministers and group leaders.

### 5.4 Gender-Based Analysis

| Gender | MP Count | Avg. Participation Score | Avg. Speeches (5) |
|--------|----------|--------------------------|-------------------|
| Female | 126 (21.0%) | 51.52 | 42.6 |
| Male | 474 (79.0%) | 60.45 | 42.0 |

Raw averages show that, in terms of participation score, female MPs (51.52) exhibit a relatively more active profile than male MPs (60.45), while in terms of speech frequency the two groups are nearly equal (42.6 vs. 42.0). Weighted average check: (474 x 60.45 + 126 x 51.52) / 600 = **58.57** (check). Caution is needed in interpreting this finding: party membership is the main confounding variable in the relationship between gender and speech frequency; without controlling for this effect, no causal claim can be made. The finding is presented as exploratory; disentangling the party-gender interaction is left to future work.

(5) *The Avg. Speeches column was computed over the 25,257 of 26,308 speeches matched to one of the 600 MPs. The remaining 1,051 speeches belong to people who appear in the minutes but cannot be matched to the MP list (Speaker of Parliament, Clerk Members, ministers attending the debates, etc.). For this reason, the weighted group average (42.1) and the value of 26,308/600 = 43.85 in the general table are not computed over the same denominator; this is not an inconsistency but the natural result of the two quantities using different data bases.*

### 5.5 Cost Perspective

The total annual fixed cost of MP salary and allowances (2,740,000 TL/MP) is constant; whether or not the MP speaks does not affect this cost. Nevertheless, to illustrate the unequal distribution of General Assembly speech production, the following framework is presented:

| Item | Value |
|------|-------|
| Total annual fixed cost of 600 MPs | ~1.644 billion TL |
| Number of MPs who spoke in the General Assembly (estimated) | ~276-299 |
| Total words produced by these MPs | 925,283 |
| Average word output for the active MP group | ~3,100-3,350 words/MP |
| Highest-output MP (GUNAYDIN) | 80,061 words |

This framework shows that General Assembly speech production is concentrated in a small MP minority. The per-unit cost (TL/word) computation that attributes salary directly to General Assembly speech is methodologically misleading and is therefore not used in this analysis: a large portion of an MP's cost covers committee work, written question motions, and constituency activities, which fall outside this analysis.

### 5.6 NLP Findings

#### 5.6.1 Party-Based TF-IDF

The TF-IDF analysis applied to 24,802 speech records reveals the parties' agenda priorities through distinctive terms:

| Party | Distinctive Terms (TF-IDF top-5) | Interpretation |
|-------|----------------------------------|----------------|
| AK Parti | *niye, genel, hukumet, milletvekili, siralarindan* | Patterns of reaction to opposition rhetoric |
| CHP | *niye, siralarindan, selamliyorum, genel, milletvekilleri* | Criticism and greeting patterns |
| DEM Parti | *sizin, bakan, siralarindan, konu, tablo* | Direct questioning aimed at ministers |
| MHP | *selamliyorum, saygiyla, milliyetci, hareket, partisi* | Identity emphasis and institutional terminology |
| TIP | *anayasa, vergi, para, dogru, egitim* | Rights- and economy-based agenda |
| Yeniden Refah | *iklim, buyuk, yil, yaklasik, milyar* | Climate- and economy-focused discourse |
| IYI Parti | *turk, saygiyla, selamliyorum, parti, burada* | Nationalist emphasis and protocol patterns |

#### 5.6.2 Silent vs. Active MP Discourse Comparison

MPs with 1-10 speeches (silent group, n=95) were compared with MPs with 50+ speeches (active group, n=89):

| Group | TF-IDF Top Terms | Avg. TTR |
|-------|------------------|----------|
| Silent MPs (1-10 speeches) | *selamliyorum, saygiyla, almis, kanun, kurulu* | **0.696** |
| Active MPs (>50 speeches) | *parti, burada, niye, siralarindan, sizin* | **0.495** |

**Interpretation:** When silent MPs take the floor, they use more formal and ceremonial language (greetings, statutory references). Active MPs, on the other hand, speak with debate-driven, repetitive patterns (siralarindan, burada, niye). The TTR difference (0.696 vs. 0.495) numerically confirms this distinction: the texts of infrequently speaking MPs are richer in lexical variety. This finding suggests an inverse relationship between speech frequency and discourse richness.

#### 5.6.3 Lexical Diversity (TTR) Ranking

MPs with the highest TTR (min. 100 cleaned words): OGUZ UCUNCU (AK Parti, TTR=0.925), ORHAN KIRCALI (AK Parti, 0.897), SEVAN SIVACIOGLU (AK Parti, 0.888). It is observed that most of these MPs have low speech counts; TTR's upward bias under sparse observation is a methodological limitation.

### 5.7 Written Question Analysis

The analysis of 43,376 written question motions completes the picture of General Assembly silence. It was observed that 152 MPs who never spoke in the General Assembly were active in the written question channel - this finding shows that the concept of "in-parliament silence" cannot be fully captured with a single-dimensional measure.

**Ministries receiving the most questions (whole term, consolidated by ministry):**

| Rank | Ministry | Total Questions |
|------|----------|-----------------|
| 1 | Justice | 6,151 (6) |
| 2 | Interior | 5,589 (6) |
| 3 | Environment, Urbanization and Climate Change | 4,615 (6) |
| 4 | Agriculture and Forestry | 4,592 |
| 5 | Health | 3,536 (6) |
| 6 | National Education | 3,517 |
| 7 | Transport and Infrastructure | 2,690 |
| 8 | Labor and Social Security | 2,164 |
| 9 | Treasury and Finance | 1,726 |
| 10 | Family and Social Services | 1,723 |

(6) *These ministries underwent a change of minister during the term; the total in the table is the sum of all motions directed to the same ministry.*

The MP who submitted the most written questions is OMER FARUK GERGERLIOGLU (DEM Parti, 4,841 questions), who has no recorded speech in the General Assembly; this profile is the most striking example concretizing how a "silent" MP can be active in the written channel.

---

## 6. Dashboard

The dashboard is a **5-page** interactive web application developed with the **Streamlit** framework.

| Page | Content | User Interaction |
|------|---------|------------------|
| **Big Picture** | KPI cards, word-ranking chart of 600 MPs, segment table | Overview |
| **Owners of the Voice** | Seat share vs. floor share comparison, party delta cards, monthly activity trend | Party-based examination |
| **MP Search** | Search by name, individual profile, intra-party position chart, recent speeches | Name search, personal profile |
| **Written Question** | Ministry and party distribution of 43,376 motions, unanswered-question ratios | Ministry filter, activity ranking |
| **NLP Analysis** | Party-based TF-IDF keywords (bar chart), silent/active MP discourse comparison, TTR distribution | Party selection, group filter |

**Running:**
```bash
cd BULENT
streamlit run src/app.py
```

---

## 7. Limitations

The following methodological limitations should be considered when interpreting the findings of this study:

**Session coverage (94.7%):** The scraping pipeline successfully accessed 324 of the 342 sessions in the 28th Term. The remaining 18 sessions were excluded for two reasons: (a) the TBMM site serves a JavaScript-rendered page for these sessions, so the content could not be reached with the `requests` library; (b) some are symbolic sessions that closed without reaching quorum. For this reason, the "never spoke in the General Assembly" count is estimated to be between 301 and 324.

**Speech parsing reliability:** The regex-based parsing process may produce errors on minutes pages with non-standard formatting or special characters. Although the match rate was raised to 99.8%, whether the remaining 0.2% loss creates systematic error for specific MPs has not been evaluated.

**5-word threshold:** Speech entries shorter than 5 words (e.g., just "Thank you" or vote declarations) were filtered out. The effect of this threshold on the results was not analyzed; it is anticipated that removing the threshold would decrease the "never spoke" count.

**MP list source:** MP information was compiled from Wikipedia and cross-validated against the official TBMM site. Wikipedia's guarantee of currency and accuracy falls below academic standards; in particular, mid-term party changes or resignation/appointment situations may have led to misclassifications.

**MP turnover:** The analysis was conducted over a fixed list of 600 people for the entire 28th Term. During the TBMM 28th Term, MP entries and exits occurred due to resignation, death, and by-elections. An MP who left mid-term may appear "silent" in the analysis window despite speeches made during their tenure, or vice versa. This confounding effect should be considered when interpreting the findings in Sections 5.2 and 5.3.

**Out-of-scope activities:** The analysis covers only General Assembly speeches and written question motions. Committee minutes, oral questions, bill signatures, and constituency activities fall outside this study. Therefore, an MP who appears silent in the General Assembly may be active through other channels.

---

## 8. Conclusion and Future Work

This study reveals that participation in General Assembly speeches in the TBMM 28th Term is distributed extremely unevenly among MPs. Within the current scraping coverage, 324 MPs have no recorded speech in any of the 342 sessions; considering the coverage limitation, the true number is estimated to be in the 301-324 range.

The findings indicate that silence is a structural phenomenon. The near-complete absence of speech in the General Assembly by ruling-party backbenchers can be explained by intra-party division of labor and the strategic distribution of speaking rights. The written question data, by showing that some "silent" MPs are active in this channel, reveals the limits of single-dimensional participation measurement.

**Proposed improvements:**
1. **Completing session coverage** - Re-scraping the missing 8% of sessions can yield a more precise zero-speaker count.
2. **Integration of committee minutes** - Adding TBMM committee work would allow MP activity to be measured more comprehensively.
3. **Comparison with previous terms** - Comparative analysis with 26th- and 27th-term data tests whether the observed pattern is term-specific or persistent.
4. **Gender-party interaction control** - Multivariate regression to purge the gender effect of party composition.
5. **Real-time updates** - The Spark pipeline can be triggered automatically when the TBMM publishes a new session.

---

## 9. Team Contributions

| Member | Contribution Area | Delivered |
|--------|-------------------|-----------|
| **Zeynep** | Web scraping, data collection, HTML/PDF minutes download, speech parsing, written question scraping | `parsed_speeches.csv`, `vekiller.csv`, `yazili_soru_onergeleri.csv`, `ZEYNEP/src/` |
| **Cagatay** | Spark pipeline, metric computation, TF-IDF & TTR NLP analysis, written question integration | `vekil_skorlari.csv`, `vekil_skorlari_v2.csv`, `tum_bulgular.json`, `nlp_bulgular.json`, `CAGATAY/src/` |
| **Bulent** | Streamlit dashboard, design and implementation of 5 pages, project report | `BULENT/src/app.py`, 5 dashboard pages, `rapor.md` |

---

## References

- TBMM General Assembly Minutes, 28th Term. https://www.tbmm.gov.tr/Tutanaklar/DoneminTutanakMetinleri?Donem=28
- TBMM Written Question Motions. https://tbmm.gov.tr/denetim/yazili-soru-onergeleri
- TBMM CDN Minutes Archive. https://cdn.tbmm.gov.tr/TbmmWeb/Tutanak/
- TBMM MP Search. https://www.tbmm.gov.tr/milletvekili-arama/form
- Wikipedia. "List of members of the 28th Parliament of Turkey." https://tr.wikipedia.org/wiki/TBMM_28._donem_milletvekilleri_listesi
- Apache Spark Documentation. https://spark.apache.org/docs/latest/
- Streamlit Documentation. https://docs.streamlit.io
- Plotly Python Graphing Library. https://plotly.com/python/
