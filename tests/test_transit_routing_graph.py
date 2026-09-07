"""
FixConnect - Transit Routing Graph & Shortest Path Test Suite
Tests Dijkstra pathfinding across Vijayawada road network nodes,
peak hour congestion multiplier calculations, and distance metrics.
"""

import pytest
from backend.services.transit_routing_graph_service import (
    TransitRoutingGraphService,
    transit_routing_graph_service
)


class TestTransitRoutingGraphService:

    @pytest.fixture
    def service(self):
        return TransitRoutingGraphService()

    def test_find_shortest_path_dijkstra_direct_neighbor(self, service):
        res = service.find_shortest_path_dijkstra("NODE_W01_A", "NODE_W01_B", is_peak_hours=False)
        assert res["success"] is True
        assert res["optimal_path"] == ["NODE_W01_A", "NODE_W01_B"]
        assert res["total_distance_meters"] == 650
        assert res["estimated_duration_seconds"] == 90

    def test_find_shortest_path_dijkstra_multi_hop(self, service):
        # Path from Kanaka Durga Temple (W01) to Governorpet (W07)
        res = service.find_shortest_path_dijkstra("NODE_W01_A", "NODE_W07_A", is_peak_hours=False)
        assert res["success"] is True
        assert len(res["optimal_path"]) >= 3
        assert res["total_distance_km"] > 2.0
        assert res["estimated_duration_minutes"] > 5.0

    def test_peak_hours_congestion_impact(self, service):
        res_offpeak = service.find_shortest_path_dijkstra("NODE_W07_A", "NODE_W14_A", is_peak_hours=False)
        res_peak = service.find_shortest_path_dijkstra("NODE_W07_A", "NODE_W14_A", is_peak_hours=True)

        assert res_peak["success"] is True
        assert res_peak["estimated_duration_seconds"] > res_offpeak["estimated_duration_seconds"]

    def test_invalid_nodes(self, service):
        res = service.find_shortest_path_dijkstra("NODE_INVALID", "NODE_W01_A")
        assert res["success"] is False
        assert "Invalid start" in res["error"]
