"""Example graph questions, each written twice: in GQL for BigQuery Graph and Spanner Graph, and in
plain SQL over the DuckDB graph views (the prototype runs and tests the SQL).
"""

from __future__ import annotations

EXAMPLES = [
    dict(
        name="single_source",
        question="Who supplies the main control board?",
        gql="""GRAPH vera_graph.ekg
MATCH (s:Supplier)-[:SUPPLIES]->(i:Item {name: 'MAIN CONTROL BOARD'})
RETURN s.id, s.name""",
        sql="""SELECT s.id, s.name
FROM graph.supplies e
JOIN graph.supplier s ON s.id = e.source_id
JOIN graph.item i ON i.id = e.target_id
WHERE i.name = 'MAIN CONTROL BOARD'""",
    ),
    dict(
        name="parent_exposure",
        question="Which finished goods depend on parts from suppliers owned by Meridian Industrial Holdings?",
        gql="""GRAPH vera_graph.ekg
MATCH (p:Supplier {name: 'Meridian Industrial Holdings Ltd'})<-[:OWNED_BY]-(t2:Supplier)
      -[f:FEEDS]->(t1:Supplier)-[:SUPPLIES]->(c:Item)-[:COMPONENT_OF]->(fg:Item)
WHERE c.id = f.item_id
RETURN t2.name AS tier2, c.name AS part, COUNT(DISTINCT fg.id) AS finished_goods
GROUP BY tier2, part ORDER BY tier2, part""",
        sql="""SELECT t2.name AS tier2, c.name AS part, count(DISTINCT fg.id) AS finished_goods
FROM graph.supplier p
JOIN graph.supplier_owned_by o ON o.target_id = p.id
JOIN graph.supplier t2 ON t2.id = o.source_id
JOIN graph.feeds f ON f.source_id = t2.id
JOIN graph.supplies s ON s.source_id = f.target_id AND s.target_id = f.item_id
JOIN graph.item c ON c.id = s.target_id
JOIN graph.bom_component b ON b.source_id = c.id
JOIN graph.item fg ON fg.id = b.target_id
WHERE p.name = 'Meridian Industrial Holdings Ltd'
GROUP BY tier2, part ORDER BY tier2, part""",
    ),
    dict(
        name="decision_scope",
        question="What does the air-freight decision DEC-FY26M12-001 affect, by kind of entity?",
        gql="""GRAPH vera_graph.ekg
MATCH (d:Decision {id: 'DEC-FY26M12-001'})-[:AFFECTS]->(x)
RETURN LABELS(x)[OFFSET(0)] AS kind, COUNT(*) AS n
GROUP BY kind ORDER BY kind""",
        sql="""SELECT target_label AS kind, count(*) AS n
FROM graph.edge
WHERE label = 'AFFECTS' AND source_id = 'DEC-FY26M12-001'
GROUP BY kind ORDER BY kind""",
    ),
    dict(
        name="neighborhood",
        question="What is within two hops of the Port of Long Beach, in either direction?",
        gql="""GRAPH vera_graph.ekg
MATCH (p:Site {id: 'SITE-USLGB'})-[e]-{1,2}(x)
RETURN LABELS(x)[OFFSET(0)] AS kind, COUNT(DISTINCT x.id) AS n
GROUP BY kind ORDER BY kind""",
        sql="""WITH RECURSIVE hop(id, depth) AS (
  SELECT 'SITE-USLGB', 0
  UNION
  SELECT CASE WHEN e.source_id = h.id THEN e.target_id ELSE e.source_id END, h.depth + 1
  FROM hop h JOIN graph.edge e ON h.id IN (e.source_id, e.target_id)
  WHERE h.depth < 2
)
SELECT n.label AS kind, count(DISTINCT n.id) AS n
FROM hop h JOIN graph.node n ON n.id = h.id
WHERE h.id <> 'SITE-USLGB'
GROUP BY kind ORDER BY kind""",
    ),
]
