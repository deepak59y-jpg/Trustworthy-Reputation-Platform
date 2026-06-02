import os
from datetime import datetime, timezone
from uuid import UUID, uuid4
from typing import Dict, Any

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from neo4j import AsyncGraphDatabase
import numpy as np

from app.schemas import EndorsementCreatePayload, MilestoneCreatePayload
from app.math_engine import compute_eigen_trust, calculate_delivery_velocity

app = FastAPI(title="TrustGraph API Service Engine", version="1.0")

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Neo4j Driver setup
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password123")

# Local in-memory DB for fallback/testing
mock_db = {
    "users": {},         # user_id: {created_at, username}
    "endorsements": [],  # list of dicts: {source_id, target_id, stake_weight, created_at, edge_id}
    "milestones": []     # list of dicts: {client_id, provider_id, title, deadline, status, delivered_at}
}

async def get_neo4j_driver():
    try:
        driver = AsyncGraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        # Simple ping to test connectivity
        await driver.verify_connectivity()
        return driver
    except Exception:
        return None

@app.on_event("startup")
async def startup_event():
    # Pre-populate mock database with some default users for testing
    user1_id = "31bfa98e-473d-4952-b138-164789b7aa12"
    user2_id = "76da89fe-832d-4112-a894-27489bb289cf"
    mock_db["users"][UUID(user1_id)] = {
        "username": "user1",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    mock_db["users"][UUID(user2_id)] = {
        "username": "user2",
        "created_at": datetime.now(timezone.utc).isoformat()
    }

@app.post("/api/v1/endorsements", status_code=status.HTTP_201_CREATED)
async def create_endorsement(payload: EndorsementCreatePayload):
    # Rule 5.1: Cyclical Edge Validation (Self-Endorsement Ban)
    if payload.source_user_id == payload.target_user_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Self-endorsement is strictly prohibited."
        )

    now_utc = datetime.now(timezone.utc).isoformat()
    edge_id = str(uuid4())[:8]

    # Try Neo4j first
    driver = await get_neo4j_driver()
    if driver:
        try:
            async with driver.session() as session:
                query = """
                MERGE (s:User {id: $source_id})
                ON CREATE SET s.username = $source_username, s.created_at = $created_at
                MERGE (t:User {id: $target_id})
                ON CREATE SET t.username = $target_username, t.created_at = $created_at
                MERGE (s)-[r:ENDORSES]->(t)
                SET r.stake_weight = $stake_weight, r.created_at = $created_at, r.edge_id = $edge_id
                RETURN r.edge_id as edge_id
                """
                parameters = {
                    "source_id": str(payload.source_user_id),
                    "source_username": f"user_{str(payload.source_user_id)[:6]}",
                    "target_id": str(payload.target_user_id),
                    "target_username": f"user_{str(payload.target_user_id)[:6]}",
                    "stake_weight": payload.stake_weight,
                    "created_at": now_utc,
                    "edge_id": edge_id
                }
                await session.run(query, parameters)
        except Exception as e:
            # Fallback to Mock on DB writing error
            pass
        finally:
            await driver.close()

    # Fallback/Dual-write to In-Memory DB
    mock_db["endorsements"].append({
        "source_user_id": payload.source_user_id,
        "target_user_id": payload.target_user_id,
        "stake_weight": payload.stake_weight,
        "created_at": now_utc,
        "edge_id": edge_id
    })

    return {
        "status": "success",
        "edge_id": edge_id,
        "applied_at": now_utc
    }

@app.get("/api/v1/reputation/{user_id}")
async def get_reputation(user_id: UUID):
    # Fetch all data to compute EigenTrust
    users_list = []
    endorsements_list = []
    milestones_list = []

    driver = await get_neo4j_driver()
    if driver:
        try:
            async with driver.session() as session:
                # Get all users
                user_res = await session.run("MATCH (u:User) RETURN u.id as id")
                users_list = [UUID(record["id"]) async for record in user_res]

                # Get all endorsements
                endorsement_res = await session.run(
                    "MATCH (s:User)-[r:ENDORSES]->(t:User) RETURN s.id as source_id, t.id as target_id, r.stake_weight as stake_weight"
                )
                endorsements_list = [
                    {
                        "source_user_id": UUID(record["source_id"]),
                        "target_user_id": UUID(record["target_id"]),
                        "stake_weight": record["stake_weight"]
                    }
                    async for record in endorsement_res
                ]

                # Get milestones for requested user
                milestone_res = await session.run(
                    """
                    MATCH (u:User {id: $user_id})-[r:COMMITTED_TO]->(m:Milestone)
                    OPTIONAL MATCH (u)-[d:DELIVERED]->(m)
                    RETURN m.id as id, m.status as status, d.on_time as on_time
                    """,
                    {"user_id": str(user_id)}
                )
                milestones_list = [
                    {
                        "status": record["status"],
                        "on_time": record["on_time"] if record["on_time"] is not None else False
                    }
                    async for record in milestone_res
                ]
        except Exception:
            driver = None
        finally:
            if driver:
                await driver.close()

    # Fallback to mock DB if Neo4j is not connected or returned empty
    if not driver or not users_list:
        users_list = list(mock_db["users"].keys())
        if user_id not in users_list:
            users_list.append(user_id)
        endorsements_list = mock_db["endorsements"]
        milestones_list = [
            m for m in mock_db["milestones"]
            if m["provider_id"] == user_id
        ]

    # Run EigenTrust
    n = len(users_list)
    user_to_idx = {uid: idx for idx, uid in enumerate(users_list)}

    # Local trust matrix N x N
    matrix_c = np.zeros((n, n))
    for end in endorsements_list:
        s_id = end["source_user_id"]
        t_id = end["target_user_id"]
        if s_id in user_to_idx and t_id in user_to_idx:
            matrix_c[user_to_idx[s_id], user_to_idx[t_id]] = end["stake_weight"]

    # Normalize matrix C (rows sum to 1.0)
    for i in range(n):
        row_sum = np.sum(matrix_c[i])
        if row_sum > 0:
            matrix_c[i] = matrix_c[i] / row_sum

    # Uniform pre-trust baseline anchor vector
    pre_trust_p = np.ones((n, 1)) / n

    # Compute trust vector
    trust_vector = compute_eigen_trust(matrix_c, pre_trust_p)
    global_scores = trust_vector.flatten()

    target_idx = user_to_idx[user_id]
    user_score = float(global_scores[target_idx])

    # Calculate percentile
    sorted_scores = sorted(global_scores)
    rank = sorted_scores.index(user_score)
    percentile = (rank / n) * 100.0 if n > 1 else 100.0

    # Calculate performance metrics (delivery velocity, dispute rate)
    completed = 0
    on_time = 0
    disputed = 0
    total = len(milestones_list)

    for m in milestones_list:
        status_val = m.get("status")
        if status_val in ["Delivered", "Disputed"]:
            completed += 1
            if m.get("on_time"):
                on_time += 1
        if status_val == "Disputed":
            disputed += 1

    delivery_velocity = calculate_delivery_velocity(completed, on_time)
    dispute_rate = disputed / total if total > 0 else 0.0

    # Rule 4.1: Cold-start check
    # Under cold-start conditions (total milestones == 0), the account must inherit a default base score
    # derived exclusively from the uniform anchor distribution vector p (1/n) without skewing.
    if total == 0:
        user_score = float(pre_trust_p[target_idx, 0])
        delivery_velocity = 0.0
        dispute_rate = 0.0

    return {
        "user_id": str(user_id),
        "metrics": {
            "global_reputation_score": round(user_score, 5),
            "network_percentile": round(percentile, 1),
            "delivery_velocity": round(delivery_velocity, 3),
            "dispute_rate": round(dispute_rate, 3)
        },
        "last_updated": datetime.now(timezone.utc).isoformat()
    }
