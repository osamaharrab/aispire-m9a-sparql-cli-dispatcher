# Module 9 Week A Stretch: SPARQL CLI Dispatcher

A small command-line dispatcher that maps fixed natural-language intents to
SPARQL queries over the publications dataset from Integration 9A.

## Intent Mapping

| Intent | SPARQL form | Query behavior |
| --- | --- | --- |
| `list authors at NeurIPS` | `SELECT` | Lists distinct authors for papers published in `:NeurIPS`. |
| `papers per topic` | `SELECT` | Counts papers grouped by topic. |
| `coauthor pairs` | `SELECT` | Returns distinct ordered coauthor pairs that appear on the same paper. |
| `papers with doi` | `SELECT` | Lists papers and includes DOI values when present with `OPTIONAL`. |
| `any prolific author` | `ASK` | Checks whether any author has more than 10 papers. |
| `papers in 2023 graph` | `CONSTRUCT` | Builds a graph of 2023 papers and their authors. |
| `top 5 cited` | `SELECT` | Returns the five papers with the highest citation counts. |
| `find Hinton` | `SELECT` | Finds authors whose `skos:prefLabel` or `skos:altLabel` is `Hinton`. |

## How to Run

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Start Fuseki and load the dataset:

```bash
docker compose up -d
python load_dataset.py
```

Run an intent:

```bash
python query.py "list authors at NeurIPS"
python query.py "papers per topic"
python query.py "top 5 cited"
```

Print the generated SPARQL without contacting Fuseki:

```bash
python query.py "top 5 cited" --dry-run
```

Run tests:

```bash
pytest
```

## Design Notes

The dispatcher intentionally uses a fixed vocabulary. Unknown intents exit
non-zero, print the argparse usage banner, and list the supported intents.

`query.py` keeps each SPARQL query in a small function and stores the intent
mapping in `INTENTS`, so adding another supported phrase is a one-line mapping
after writing the query function. The CLI supports `SPARQL_ENDPOINT` or
`--endpoint` for pointing at a different Fuseki instance.
