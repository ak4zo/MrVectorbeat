# MrVectorbeat

A music search application built in Python as a university project for
Introduction to Information Retrieval at the School of Computing (RAF),
Union University, Belgrade.

The application supports searching song titles, artists, and lyrics,
comparing retrieval models, and exploring relationships between artists.

**Status:** Part 1 of the two-part project is complete. Features planned
for Part 2 remain as placeholder pages in the application.

## Project background

The project builds on a university-provided template containing the
application structure, navigation, visual components, datasets, and
suggested pipeline interfaces.

The completed work extends that template with data preparation,
text processing, search indexes, retrieval algorithms, evaluation,
web crawling, and their integration into the application.

## Implemented features

### Data preparation
- Filter the song catalog to English-language entries with non-empty lyrics.
- Extract release years and group alternative versions of songs.
- Save the processed catalog in Parquet format.
- Build and persist indexes and retrieval-model statistics separately
  from the interactive application.

### Search and text processing
- Tokenization, stop-word removal, and Porter stemming.
- Trie-based autocomplete and prefix/suffix search.
- Trigram indexing for wildcard queries and spelling suggestions.
- Positional inverted indexing.
- Boolean, phrase, and proximity search.
- Ranked retrieval using TF-IDF, cosine similarity, and BM25.
- Query-likelihood retrieval with Dirichlet smoothing.
- WordNet-based query expansion and feedback-based playlist generation.

### Evaluation
- Compare retrieval models using P@5, MRR, MAP, and nDCG@5.
- Compare BM25 parameter configurations.
- Inspect individual queries and ranked results.
- Group song versions when presenting and evaluating ranked results.

### Wikipedia crawling and graph analysis
- Collect article text and links using Requests and Beautiful Soup.
- Normalize URLs, handle redirects, cache responses, and respect robots.txt.
- Limit request frequency and save progress for subsequent runs.
- Construct a link graph and compute PageRank.
- Compare artists using shared incoming links.

The saved crawl contains 2,000 articles and 37,759 directed links.

## Technologies

Python, pandas, NumPy, NLTK, Streamlit, Requests, Beautiful Soup,
Parquet/PyArrow.

Search and graph algorithms are implemented in the project modules.

## Setup

Use Python 3.12. Run the following commands from the repository root.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m nltk.downloader stopwords wordnet
```

These commands use the virtual environment directly, so activation is
not required.

The requirements file also includes dependencies supplied for Part 2.
The implemented Part 1 features do not require a GPU or Ollama.

## Prepare and run

A saved Wikipedia graph must be available at
`data/crawler/graf.json` before running the full preparation script.

```powershell
.\.venv\Scripts\python.exe -m scripts.pripremi
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Preparation generates files in `artifacts/`, including the processed
catalog, indexes, model statistics, and evaluation results. It may take
some time, particularly during retrieval evaluation.

Run preparation before the first launch and whenever changes to the
data or processing code require rebuilding the artifacts. The
application loads these files and caches them during use.

Search queries and lyrics are processed in English. Interface labels
are currently in Serbian.

## Data

| Path | Purpose |
|---|---|
| `data/spotify_songs.csv` | Song metadata, lyrics, and audio features |
| `data/qrels.csv` | Evaluation queries and relevance judgments |
| `data/music4all_istorija.csv` | Listening history supplied for Part 2 |
| `data/crawler/graf.json` | Saved article link graph |
| `data/crawler/statistika.json` | Crawl statistics |

The initial datasets were supplied with the university template.
Their respective source terms continue to apply.

Generated artifacts, the virtual environment, downloaded HTML cache,
and individual crawled article files are excluded from version control.
The saved graph allows PageRank preparation without repeating the crawl.

## Optional: run the crawler

After preparing the catalog, run:

```powershell
.\.venv\Scripts\python.exe -m scripts.pokreni_crawler
```

The crawler uses the seed URLs defined in the script and targets up to
2,000 saved articles. When local article files are available, it can
resume from them.

A fresh clone contains the saved graph but not the individual article
files or HTML cache. Running the crawler from a fresh clone therefore
collects articles again and rewrites the graph and statistics.

After crawling, rebuild the PageRank artifact:

```powershell
.\.venv\Scripts\python.exe -c "from mrvectorbeat import pipeline; pipeline.napravi_rangove()"
```

## Planned for Part 2

The template includes placeholder pages for:
- Audio-feature similarity search.
- Semantic search.
- A retrieval-augmented AI DJ assistant.
- Hybrid retrieval.
- Clustering.
- Listening-history-based autoplay.

These features are not implemented in the current version.

## Development note

Streamlit file watching is disabled in `.streamlit/config.toml`.
Restart the application after editing its source files.