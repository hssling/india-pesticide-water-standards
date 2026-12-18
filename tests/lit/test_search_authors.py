"""Phase 2 Task 11 ruling: search records carry author surnames (for the duplicate-population check)."""
from pws.lit.search import dedupe, parse_europepmc, parse_pubmed

XML = """<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>7</PMID><Article><ArticleTitle>Lindane in wells</ArticleTitle>
<AuthorList><Author><LastName>Sharma</LastName><ForeName>A</ForeName></Author><Author><LastName>Singh</LastName></Author>
<Author><CollectiveName>Water Group</CollectiveName></Author></AuthorList></Article></MedlineCitation>
<PubmedData><ReferenceList><Reference><Citation>Other X. Cited</Citation></Reference></ReferenceList></PubmedData>
</PubmedArticle></PubmedArticleSet>"""


def test_pubmed_surnames():
    assert parse_pubmed(XML)[0].authors == "Sharma;Singh"


def test_europepmc_surnames_from_list_or_string():
    listed = {"pmid": "1", "title": "t", "authorList": {"author": [{"lastName": "Rao"}, {"fullName": "Das K"}]}}
    string_only = {"pmid": "2", "title": "u", "authorString": "Kumar R, Patel S."}
    a, b = parse_europepmc({"resultList": {"result": [listed, string_only]}})
    assert a.authors == "Rao;Das" and b.authors == "Kumar;Patel"


def test_dedupe_keeps_authors():
    pm = parse_pubmed(XML)
    ep = parse_europepmc({"resultList": {"result": [{"pmid": "7", "title": "Lindane in wells"}]}})
    assert dedupe(ep + pm)[0].authors == "Sharma;Singh"
