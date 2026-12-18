"""Phase 2 Task 3: concentration tables outside <body> are kept; no author PDF is read unless a folder is given."""
from pws.lit import fulltext

XML = """<?xml version="1.0"?>
<article xmlns:xlink="http://www.w3.org/1999/xlink">
  <front><article-meta><title-group><article-title>Pesticides in groundwater of Punjab</article-title></title-group>
  <abstract><p>We measured residues.</p></abstract></article-meta></front>
  <body>
    <sec><title>Results</title><p>Residues were found in 12 of 40 wells (Table 2).</p></sec>
    <sec><title>Discussion</title><p>This is discussion text.</p>
      <table-wrap><label>Table 3</label><table><tr><td>endosulfan 0.07</td></tr></table></table-wrap></sec>
  </body>
  <back>
    <ref-list><ref><mixed-citation>Smith 2001 reference text</mixed-citation></ref></ref-list>
    <app-group><app><table-wrap><label>Table S1</label><table><tr><td>lindane 0.03</td></tr></table></table-wrap></app>
    </app-group>
  </back>
  <floats-group>
    <table-wrap><label>Table 2</label><table><tr><td>chlorpyrifos 0.42</td></tr></table></table-wrap>
  </floats-group>
</article>"""


def test_floats_group_tables_kept():
    text = fulltext.sections(XML)
    assert "chlorpyrifos 0.42" in text          # a table in <floats-group>
    assert "endosulfan 0.07" in text            # a table inside a dropped section (unchanged behaviour)
    assert "lindane 0.03" in text               # a table in <back> outside the reference list
    assert "Smith 2001 reference text" not in text
    assert "This is discussion text" not in text


def test_no_floats_group_is_fine():
    xml = XML.split("<floats-group>")[0] + "</article>"
    assert "chlorpyrifos" not in fulltext.sections(xml)


def test_no_author_dir_by_default(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def get(url):
        raise AssertionError("no service should be called for a record with no identifier")

    assert fulltext.fetch({"key": "pmid:1"}, get) == (None, "not_obtained")
    assert list(tmp_path.iterdir()) == []
