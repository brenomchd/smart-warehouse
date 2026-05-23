# Smart Warehouse Microservices System

Microservices-based Smart Warehouse system implementing GoF design patterns for inventory management, dynamic product allocation and environmental monitoring.

<p align="center">
  <img src="./docs/modelagem-conceitual.jpeg" width="950"/>
</p>

---

## About

This project implements a Smart Warehouse system based on a distributed microservices architecture using Python, FastAPI and Docker.

The system simulates real warehouse operations including:

- inventory auditing;
- dynamic product allocation;
- environmental monitoring;
- automatic reactions to critical environmental events.

The project was developed following Object-Oriented Design principles and applying GoF design patterns:

- Iterator;
- Strategy;
- Observer.

All data persistence is performed entirely in memory according to the project requirements.

---

## Architecture

The system is divided into two independent microservices:

### Inventory Service

Responsible for:

- warehouse structure;
- products and lots;
- inventory traversal;
- product allocation;
- allocation strategies.

### Operations Service

Responsible for:

- environmental sensors;
- critical alerts;
- brigade dispatch;
- environmental monitoring;
- operational reactions.

Communication between services occurs via REST/HTTP using Docker containers orchestrated through Docker Compose.

---

## GoF Design Patterns

### Iterator

Used to traverse warehouse inventory without exposing the internal storage structure.

The client accesses the inventory exclusively through the iterator interface:

```python
iterator.hasNext()
iterator.next()
```

This guarantees complete encapsulation of the warehouse collections and physical layout.

---

### Strategy

Used to dynamically switch product allocation algorithms during runtime.

Implemented strategies:

- FIFO Allocation
- Environmental Allocation
- Density Optimization

The allocation strategy can be changed dynamically without restarting the containers.

---

### Observer

Used to react automatically to environmental sensor events such as:

- temperature anomalies;
- smoke detection;
- humidity alerts.

When a critical event occurs, observers are automatically notified to:

- block warehouse zones;
- generate alerts;
- dispatch operational brigades.

The project adopts the Push communication model, where the subject sends the complete event state directly to the observers.

---

## Repository Structure

```text
.
├── service_inventario/
│   ├── iterator.py
│   ├── strategies.py
│   ├── models.py
│   ├── main.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── service_operacoes/
│   ├── observer.py
│   ├── models.py
│   ├── main.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── docs/
│   └── modelagem-conceitual.jpeg
│
└── docker-compose.yml
```

---

## Features

- Dynamic inventory traversal
- Runtime strategy switching
- Environmental monitoring
- Automatic alert dispatch
- Brigade notification system
- Dockerized microservices
- In-memory persistence
- REST communication between services

---

## Technologies

- Python
- FastAPI
- Docker
- Docker Compose
- REST APIs
- Object-Oriented Programming

---

## How to Run

Clone the repository:

```bash
git clone https://github.com/brenomchd/smart-warehouse
```

Navigate to the project folder:

```bash
cd smart-warehouse
```

Build and start the containers:

```bash
docker compose up --build
```

The services will be available locally through FastAPI.

---

## Demonstrated Requirements

The project fulfills the requirements proposed in the DTP specification:

### RN01 — Inventory Traversal

The warehouse inventory is traversed through the Iterator pattern without exposing the internal storage structure.

### RN02 — Dynamic Allocation Strategies

Allocation algorithms can be dynamically switched during runtime without restarting containers.

### RN03 — Environmental Event Reaction

Environmental sensors automatically notify observers when critical events occur, triggering operational responses.

---

## Authors

- Breno Machado Barros
- Luan de Paula Mota
- Giordanna Santos e Souza