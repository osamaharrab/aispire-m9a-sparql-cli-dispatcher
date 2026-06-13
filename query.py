"""
SPARQL CLI Dispatcher for Module 9 Week A Stretch.

This tool maps a fixed-vocabulary natural-language intent to a SPARQL query
and executes it against the publications Fuseki endpoint.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from collections.abc import Callable
from typing import Any


BASE_IRI = "http://aispire.example.org/publications/"
DEFAULT_ENDPOINT = "http://localhost:3030/publications/sparql"

PREFIXES = f"""
PREFIX : <{BASE_IRI}>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
"""


def q1_authors_at_neurips() -> str:
    return PREFIXES + """
SELECT DISTINCT ?author
WHERE {
  ?paper :authoredBy ?author ;
         :publishedIn :NeurIPS .
}
ORDER BY ?author
"""


def q2_papers_per_topic() -> str:
    return PREFIXES + """
SELECT ?topic (COUNT(?paper) AS ?n)
WHERE {
  ?paper :topic ?topic .
}
GROUP BY ?topic
ORDER BY ?topic
"""


def q3_coauthor_pairs() -> str:
    return PREFIXES + """
SELECT DISTINCT ?a ?b
WHERE {
  ?paper :authoredBy ?a ;
         :authoredBy ?b .
  FILTER (str(?a) < str(?b))
}
ORDER BY ?a ?b
"""


def q4_papers_with_optional_doi() -> str:
    return PREFIXES + """
SELECT ?paper ?doi
WHERE {
  ?paper a :Paper .
  OPTIONAL { ?paper :doi ?doi . }
}
ORDER BY ?paper
"""


def q5_any_prolific_author() -> str:
    return PREFIXES + """
ASK {
  {
    SELECT ?author
    WHERE {
      ?p :authoredBy ?author .
    }
    GROUP BY ?author
    HAVING (COUNT(?p) > 10)
  }
}
"""


def q6_papers_2023_graph() -> str:
    return PREFIXES + """
CONSTRUCT {
  ?paper :authoredBy ?author .
}
WHERE {
  ?paper a :Paper ;
         :year 2023 ;
         :authoredBy ?author .
}
"""


def q7_top_5_cited() -> str:
    return PREFIXES + """
SELECT ?paper ?cc
WHERE {
  ?paper :citationCount ?cc .
}
ORDER BY DESC(?cc)
LIMIT 5
"""


def q8_find_hinton() -> str:
    return PREFIXES + """
SELECT ?author
WHERE {
  ?author a :Author .
  ?author ?labelProperty "Hinton" .
  FILTER (?labelProperty = skos:prefLabel || ?labelProperty = skos:altLabel)
}
ORDER BY ?author
"""


INTENTS: dict[str, Callable[[], str]] = {
    "list authors at NeurIPS": q1_authors_at_neurips,
    "papers per topic": q2_papers_per_topic,
    "coauthor pairs": q3_coauthor_pairs,
    "papers with doi": q4_papers_with_optional_doi,
    "any prolific author": q5_any_prolific_author,
    "papers in 2023 graph": q6_papers_2023_graph,
    "top 5 cited": q7_top_5_cited,
    "find Hinton": q8_find_hinton,
}


def supported_intents_text() -> str:
    lines = ["Supported intents:"]
    for intent in INTENTS:
        lines.append(f"  - {intent}")
    return "\n".join(lines)


def get_query(intent: str) -> str:
    """Return the SPARQL query for a supported fixed-vocabulary intent."""
    try:
        return INTENTS[intent]()
    except KeyError as exc:
        raise KeyError(f"Unknown intent: {intent}") from exc


def query_form(sparql_query: str) -> str:
    """Return SELECT, ASK, or CONSTRUCT for a SPARQL query string."""
    match = re.search(r"^\s*(SELECT|ASK|CONSTRUCT)\b", sparql_query, flags=re.I | re.M)
    if not match:
        raise ValueError("Could not detect SPARQL query form.")
    return match.group(1).upper()


def compact_value(value: str) -> str:
    """Display project IRIs as compact :localName values."""
    if value.startswith(BASE_IRI):
        return ":" + value[len(BASE_IRI):]
    return value


def run_query(endpoint: str, sparql_query: str) -> tuple[str, Any]:
    """Execute SPARQL against Fuseki and return (query_form, converted_result)."""
    from SPARQLWrapper import JSON, TURTLE, SPARQLWrapper

    form = query_form(sparql_query)

    sparql = SPARQLWrapper(endpoint)
    sparql.setQuery(sparql_query)

    if form == "CONSTRUCT":
        sparql.setReturnFormat(TURTLE)
    else:
        sparql.setReturnFormat(JSON)

    return form, sparql.query().convert()


def print_result(form: str, result: Any) -> None:
    """Pretty-print SELECT, ASK, and CONSTRUCT results for terminal use."""
    if form == "ASK":
        print("true" if result.get("boolean") else "false")
        return

    if form == "CONSTRUCT":
        if isinstance(result, bytes):
            print(result.decode("utf-8"))
        else:
            print(result)
        return

    variables = result["head"]["vars"]
    bindings = result["results"]["bindings"]

    for row in bindings:
        values = []
        for var in variables:
            if var not in row:
                values.append("-")
            else:
                values.append(compact_value(row[var]["value"]))
        print("\t".join(values))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Dispatch a fixed natural-language intent to a SPARQL query.",
        epilog=supported_intents_text(),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("intent", help="Fixed intent string, for example: 'top 5 cited'")
    parser.add_argument(
        "--endpoint",
        default=os.getenv("SPARQL_ENDPOINT", DEFAULT_ENDPOINT),
        help=f"SPARQL endpoint URL. Default: {DEFAULT_ENDPOINT}",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the SPARQL query without executing it.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        sparql_query = get_query(args.intent)
    except KeyError:
        parser.print_usage(sys.stderr)
        print(f"error: unknown intent: {args.intent!r}", file=sys.stderr)
        print(supported_intents_text(), file=sys.stderr)
        raise SystemExit(2)

    if args.dry_run:
        print(sparql_query.strip())
        return 0

    form, result = run_query(args.endpoint, sparql_query)
    print_result(form, result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
