from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
import heapq

app = FastAPI(title="Network Route Optimization API")

nodes = {}
edges = {}
route_history = []

node_id_counter = 1
edge_id_counter = 1
history_id_counter = 1


class NodeCreate(BaseModel):
    name: str


class EdgeCreate(BaseModel):
    source: str
    destination: str
    latency: float


class RouteRequest(BaseModel):
    source: str
    destination: str


@app.post("/nodes", status_code=201)
def add_node(node: NodeCreate):
    global node_id_counter

    name = node.name.strip()

    if not name:
        raise HTTPException(status_code=400, detail="Name is required")

    if name in nodes:
        raise HTTPException(status_code=400, detail="Duplicate node name")

    new_node = {
        "id": node_id_counter,
        "name": name
    }

    nodes[name] = new_node
    node_id_counter += 1

    return new_node


@app.get("/nodes")
def list_nodes():
    return list(nodes.values())


@app.post("/edges", status_code=201)
def add_edge(edge: EdgeCreate):
    global edge_id_counter

    source = edge.source.strip()
    destination = edge.destination.strip()

    if not source or not destination:
        raise HTTPException(status_code=400, detail="Source and destination are required")

    if edge.latency <= 0:
        raise HTTPException(status_code=400, detail="Latency must be greater than 0")

    if source not in nodes or destination not in nodes:
        raise HTTPException(status_code=400, detail="Source or destination node not found")

    for existing in edges.values():
        if existing["source"] == source and existing["destination"] == destination:
            raise HTTPException(status_code=400, detail="Duplicate edge")

    new_edge = {
        "id": edge_id_counter,
        "source": source,
        "destination": destination,
        "latency": edge.latency
    }

    edges[edge_id_counter] = new_edge
    edge_id_counter += 1

    return new_edge


@app.get("/edges")
def list_edges():
    return list(edges.values())


def build_graph():
    graph = {node: [] for node in nodes}

    for edge in edges.values():
        graph[edge["source"]].append(
            (edge["destination"], edge["latency"])
        )

    return graph


def dijkstra(source: str, destination: str):
    graph = build_graph()

    distances = {node: float("inf") for node in nodes}
    previous = {node: None for node in nodes}

    distances[source] = 0
    priority_queue = [(0, source)]

    while priority_queue:
        current_distance, current_node = heapq.heappop(priority_queue)

        if current_node == destination:
            break

        if current_distance > distances[current_node]:
            continue

        for neighbor, latency in graph[current_node]:
            new_distance = current_distance + latency

            if new_distance < distances[neighbor]:
                distances[neighbor] = new_distance
                previous[neighbor] = current_node
                heapq.heappush(priority_queue, (new_distance, neighbor))

    if distances[destination] == float("inf"):
        return None

    path = []
    current = destination

    while current:
        path.append(current)
        current = previous[current]

    path.reverse()

    return {
        "total_latency": round(distances[destination], 2),
        "path": path
    }


@app.post("/routes/shortest")
def get_shortest_route(route: RouteRequest):
    global history_id_counter

    source = route.source.strip()
    destination = route.destination.strip()

    if source not in nodes or destination not in nodes:
        raise HTTPException(status_code=400, detail="Invalid or non-existent nodes")

    result = dijkstra(source, destination)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"No path exists between {source} and {destination}"
        )

    history_record = {
        "id": history_id_counter,
        "source": source,
        "destination": destination,
        "total_latency": result["total_latency"],
        "path": result["path"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    route_history.append(history_record)
    history_id_counter += 1

    return result


@app.get("/routes/history")
def get_route_history(
    source: Optional[str] = None,
    destination: Optional[str] = None,
    limit: Optional[int] = Query(None, gt=0),
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None
):
    results = route_history

    if source:
        results = [r for r in results if r["source"] == source]

    if destination:
        results = [r for r in results if r["destination"] == destination]

    if date_from:
        results = [
            r for r in results
            if datetime.fromisoformat(r["created_at"]) >= date_from
        ]

    if date_to:
        results = [
            r for r in results
            if datetime.fromisoformat(r["created_at"]) <= date_to
        ]

    if limit:
        results = results[:limit]

    return results


@app.delete("/nodes/{node_id}")
def delete_node(node_id: int):
    node_name = None

    for name, node in nodes.items():
        if node["id"] == node_id:
            node_name = name
            break

    if not node_name:
        raise HTTPException(status_code=404, detail="Node not found")

    del nodes[node_name]

    edges_to_delete = [
        edge_id for edge_id, edge in edges.items()
        if edge["source"] == node_name or edge["destination"] == node_name
    ]

    for edge_id in edges_to_delete:
        del edges[edge_id]

    return {"message": "Node deleted successfully"}


@app.delete("/edges/{edge_id}")
def delete_edge(edge_id: int):
    if edge_id not in edges:
        raise HTTPException(status_code=404, detail="Edge not found")

    del edges[edge_id]

    return {"message": "Edge deleted successfully"}