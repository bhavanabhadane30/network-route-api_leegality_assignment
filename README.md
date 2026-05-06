# Network Route Optimization API

A FastAPI-based backend for managing network nodes, edges, and shortest route queries.

## Features

- Add nodes
- Add directed edges with latency
- Find shortest route using Dijkstra's algorithm
- Store route query history
- Filter route history
- List nodes and edges
- Delete nodes and edges

## Setup

```bash
pip install -r requirements.txt



uvicorn main:app --reload