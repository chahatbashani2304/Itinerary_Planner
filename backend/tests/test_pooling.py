import networkx as nx

from app.engine.pooling import blossom_match, greedy_match, total_weight


def path_graph():
    g = nx.Graph()
    g.add_edge("a", "b", weight=0.9)
    g.add_edge("b", "c", weight=1.0)  # heaviest edge, but it blocks the other two
    g.add_edge("c", "d", weight=0.9)
    return g


def test_blossom_beats_greedy_on_path():
    g = path_graph()
    assert total_weight(g, greedy_match(g)) == 1.0   # pairs b-c only
    assert total_weight(g, blossom_match(g)) == 1.8  # pairs a-b and c-d


def test_matching_never_reuses_a_rider():
    g = path_graph()
    for pairs in (greedy_match(g), blossom_match(g)):
        riders = [r for pair in pairs for r in pair]
        assert len(riders) == len(set(riders))