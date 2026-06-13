import pytest

import query


def test_supports_at_least_five_intents():
    assert len(query.INTENTS) >= 5


@pytest.mark.parametrize(
    ("intent", "expected_fragments"),
    [
        ("list authors at NeurIPS", ["SELECT DISTINCT ?author", ":publishedIn :NeurIPS"]),
        ("papers per topic", ["SELECT ?topic (COUNT(?paper) AS ?n)", "GROUP BY ?topic"]),
        ("coauthor pairs", ["SELECT DISTINCT ?a ?b", "FILTER (str(?a) < str(?b))"]),
        ("papers with doi", ["OPTIONAL", ":doi ?doi"]),
        ("any prolific author", ["ASK", "HAVING (COUNT(?p) > 10)"]),
        ("papers in 2023 graph", ["CONSTRUCT", ":year 2023"]),
        ("top 5 cited", ["ORDER BY DESC(?cc)", "LIMIT 5"]),
        ("find Hinton", ['"Hinton"', "skos:prefLabel", "skos:altLabel"]),
    ],
)
def test_intent_dispatch_returns_expected_sparql_structure(intent, expected_fragments):
    sparql = query.get_query(intent)

    for fragment in expected_fragments:
        assert fragment in sparql


def test_dispatcher_covers_select_ask_and_construct():
    forms = {query.query_form(query.get_query(intent)) for intent in query.INTENTS}

    assert "SELECT" in forms
    assert "ASK" in forms
    assert "CONSTRUCT" in forms


def test_unknown_intent_exits_nonzero_with_usage_banner(capsys):
    with pytest.raises(SystemExit) as exc:
        query.main(["show me something random"])

    assert exc.value.code != 0

    captured = capsys.readouterr()
    assert "usage:" in captured.err.lower()
    assert "unknown intent" in captured.err
    assert "Supported intents:" in captured.err
    assert "top 5 cited" in captured.err


def test_dry_run_prints_query_without_executing(capsys):
    exit_code = query.main(["top 5 cited", "--dry-run"])

    assert exit_code == 0

    captured = capsys.readouterr()
    assert "SELECT ?paper ?cc" in captured.out
    assert "ORDER BY DESC(?cc)" in captured.out
    assert "LIMIT 5" in captured.out
