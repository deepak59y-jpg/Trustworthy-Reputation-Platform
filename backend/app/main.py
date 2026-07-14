import os
import time
from collections import defaultdict
from datetime import datetime, timezone
from uuid import UUID, uuid4
from typing import Dict, Any, List, Optional

import bcrypt
from fastapi import FastAPI, HTTPException, status, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from neo4j import AsyncGraphDatabase
import numpy as np

from app.schemas import (
    EndorsementCreatePayload,
    MilestoneCreatePayload,
    MilestoneUpdateStatusPayload,
    MilestoneResponse,
    MilestoneStatus,
    MILESTONE_TRANSITIONS,
    UserRegisterPayload,
    UserLoginPayload,
    AuthUserResponse,
)
from app.math_engine import (
    compute_eigen_trust,
    calculate_delivery_velocity,
    calculate_ghosting_penalty,
    normalize_trust_score,
    calculate_composite_score,
)

app = FastAPI(title="TrustGraph API Service Engine", version="2.0")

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

# Shared secret trusted only by the Next.js server (never shipped to the browser).
# It authenticates that a milestone-write request is coming from our own frontend
# server, which has already validated the caller's NextAuth session and attaches
# the real session user id via X-User-Id.
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "local-dev-internal-key")

# Two demo accounts pre-seeded so `docker-compose up` gives a working two-user demo
# out of the box (see README / task brief for credentials).
DEMO_USERS = [
    {"id": "31bfa98e-473d-4952-b138-164789b7aa12", "username": "user1", "password": "password123"},
    {"id": "76da89fe-832d-4112-a894-27489bb289cf", "username": "user2", "password": "password123"},
]

# Local in-memory DB for fallback/testing
mock_db = {
    "users": {},         # user_id: {created_at, username, password_hash}
    "endorsements": [],  # list of dicts: {source_id, target_id, stake_weight, created_at, edge_id}
    "milestones": []     # list of dicts: {id, client_id, provider_id, title, deadline, status, submitted_at, on_time}
}

# In-memory sliding-window rate limiter for endorsement creation. Single-process
# only (resets on restart, not shared across replicas) - sufficient to slow down
# a naive coordinated fake-endorsement ring in this local demo; a production
# deployment would move this to a shared store (e.g. Redis).
_endorsement_request_log: Dict[str, list] = defaultdict(list)
ENDORSEMENT_RATE_LIMIT_MAX = 5
ENDORSEMENT_RATE_LIMIT_WINDOW_SECONDS = 60.0


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def check_endorsement_rate_limit(source_user_id: str) -> None:
    now = time.monotonic()
    window_start = now - ENDORSEMENT_RATE_LIMIT_WINDOW_SECONDS
    timestamps = _endorsement_request_log[source_user_id]
    while timestamps and timestamps[0] < window_start:
        timestamps.pop(0)
    if len(timestamps) >= ENDORSEMENT_RATE_LIMIT_MAX:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Endorsement rate limit exceeded. Please slow down."
        )
    timestamps.append(now)


async def verify_internal_actor(
    x_internal_key: str = Header(..., alias="X-Internal-Key"),
    x_user_id: str = Header(..., alias="X-User-Id"),
) -> UUID:
    """
    Trusts the caller's asserted user id only if it was forwarded by our own
    frontend server (proven via the shared X-Internal-Key). The browser never
    sees this key, so it cannot spoof another user's id directly against the API.
    """
    if x_internal_key != INTERNAL_API_KEY:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid internal service credentials.")
    try:
        return UUID(x_user_id)
    except ValueError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Invalid X-User-Id header.")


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
    now_utc = datetime.now(timezone.utc).isoformat()

    # Pre-populate mock database with default users for testing/fallback
    for demo_user in DEMO_USERS:
        mock_db["users"][UUID(demo_user["id"])] = {
            "username": demo_user["username"],
            "created_at": now_utc,
            "password_hash": hash_password(demo_user["password"]),
        }

    # Best-effort: mirror init.cypher's schema constraints and seed the same demo
    # users into Neo4j so the graph store and the in-memory fallback agree.
    driver = await get_neo4j_driver()
    if driver:
        try:
            async with driver.session() as session:
                await session.run(
                    "CREATE CONSTRAINT unique_user_id IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE"
                )
                await session.run(
                    "CREATE CONSTRAINT unique_milestone_id IF NOT EXISTS FOR (m:Milestone) REQUIRE m.id IS UNIQUE"
                )
                for demo_user in DEMO_USERS:
                    await session.run(
                        """
                        MERGE (u:User {id: $id})
                        ON CREATE SET u.username = $username, u.created_at = $created_at, u.password_hash = $password_hash
                        """,
                        {
                            "id": demo_user["id"],
                            "username": demo_user["username"],
                            "created_at": now_utc,
                            "password_hash": mock_db["users"][UUID(demo_user["id"])]["password_hash"],
                        }
                    )
        except Exception:
            pass
        finally:
            await driver.close()


@app.post("/api/v1/auth/register", response_model=AuthUserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(payload: UserRegisterPayload):
    existing_id: Optional[str] = None

    driver = await get_neo4j_driver()
    if driver:
        try:
            async with driver.session() as session:
                res = await session.run(
                    "MATCH (u:User {username: $username}) RETURN u.id as id", {"username": payload.username}
                )
                record = await res.single()
                if record:
                    existing_id = record["id"]
        except Exception:
            pass
        finally:
            await driver.close()

    if not existing_id:
        for uid, u in mock_db["users"].items():
            if u["username"] == payload.username:
                existing_id = str(uid)
                break

    if existing_id:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Username already taken.")

    user_id = str(uuid4())
    now_utc = datetime.now(timezone.utc).isoformat()
    password_hash = hash_password(payload.password)

    driver = await get_neo4j_driver()
    if driver:
        try:
            async with driver.session() as session:
                await session.run(
                    """
                    MERGE (u:User {id: $id})
                    ON CREATE SET u.username = $username, u.created_at = $created_at, u.password_hash = $password_hash
                    """,
                    {"id": user_id, "username": payload.username, "created_at": now_utc, "password_hash": password_hash}
                )
        except Exception:
            pass
        finally:
            await driver.close()

    mock_db["users"][UUID(user_id)] = {
        "username": payload.username,
        "created_at": now_utc,
        "password_hash": password_hash,
    }

    return AuthUserResponse(id=user_id, username=payload.username)


@app.post("/api/v1/auth/login", response_model=AuthUserResponse)
async def login_user(payload: UserLoginPayload):
    record_data: Optional[Dict[str, str]] = None

    driver = await get_neo4j_driver()
    if driver:
        try:
            async with driver.session() as session:
                res = await session.run(
                    "MATCH (u:User {username: $username}) RETURN u.id as id, u.password_hash as password_hash",
                    {"username": payload.username}
                )
                record = await res.single()
                if record and record["password_hash"]:
                    record_data = {"id": record["id"], "password_hash": record["password_hash"]}
        except Exception:
            pass
        finally:
            await driver.close()

    if not record_data:
        for uid, u in mock_db["users"].items():
            if u["username"] == payload.username and u.get("password_hash"):
                record_data = {"id": str(uid), "password_hash": u["password_hash"]}
                break

    if not record_data or not verify_password(payload.password, record_data["password_hash"]):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password.")

    return AuthUserResponse(id=record_data["id"], username=payload.username)


@app.get("/api/v1/users")
async def list_users():
    driver = await get_neo4j_driver()
    if driver:
        try:
            async with driver.session() as session:
                res = await session.run(
                    "MATCH (u:User) RETURN u.id as id, u.username as username ORDER BY u.username"
                )
                users = [{"id": record["id"], "username": record["username"]} async for record in res]
                if users:
                    return users
        except Exception:
            pass
        finally:
            await driver.close()

    return [
        {"id": str(uid), "username": u["username"]}
        for uid, u in mock_db["users"].items()
    ]


@app.post("/api/v1/endorsements", status_code=status.HTTP_201_CREATED)
async def create_endorsement(payload: EndorsementCreatePayload):
    # Rule 5.1: Cyclical Edge Validation (Self-Endorsement Ban), enforced at the API
    # layer (not just the Neo4j uniqueness constraint) so the check runs before any
    # graph write is attempted.
    if payload.source_user_id == payload.target_user_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Self-endorsement is strictly prohibited."
        )

    # Rule 5.2: Basic rate limiting to slow down coordinated fake-endorsement rings.
    check_endorsement_rate_limit(str(payload.source_user_id))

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


async def fetch_milestone(milestone_id: str) -> Optional[Dict[str, Any]]:
    driver = await get_neo4j_driver()
    if driver:
        try:
            async with driver.session() as session:
                res = await session.run(
                    """
                    MATCH (c:User)-[:COMMITTED_TO {role: "Client"}]->(m:Milestone {id: $id})
                    MATCH (p:User)-[:COMMITTED_TO {role: "Provider"}]->(m)
                    OPTIONAL MATCH (p)-[d:DELIVERED]->(m)
                    RETURN m.id as id, m.title as title, m.deadline as deadline, m.status as status,
                           c.id as client_id, p.id as provider_id,
                           d.submitted_at as submitted_at, d.on_time as on_time
                    """,
                    {"id": milestone_id}
                )
                record = await res.single()
                if record:
                    return {
                        "id": record["id"],
                        "title": record["title"],
                        "deadline": datetime.fromisoformat(record["deadline"]),
                        "status": MilestoneStatus(record["status"]),
                        "client_id": UUID(record["client_id"]),
                        "provider_id": UUID(record["provider_id"]),
                        "submitted_at": datetime.fromisoformat(record["submitted_at"]) if record["submitted_at"] else None,
                        "on_time": record["on_time"],
                    }
                return None
        except Exception:
            pass
        finally:
            await driver.close()

    for m in mock_db["milestones"]:
        if m["id"] == milestone_id:
            return m
    return None


@app.post("/api/v1/milestones", response_model=MilestoneResponse, status_code=status.HTTP_201_CREATED)
async def create_milestone(
    payload: MilestoneCreatePayload,
    actor_id: UUID = Depends(verify_internal_actor),
):
    if payload.client_id == payload.provider_id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Client and provider must be different users.")
    if actor_id not in (payload.client_id, payload.provider_id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Only a party to the milestone may create it.")

    milestone_id = str(uuid4())
    now_utc_iso = datetime.now(timezone.utc).isoformat()
    deadline_utc = payload.deadline.astimezone(timezone.utc)

    driver = await get_neo4j_driver()
    if driver:
        try:
            async with driver.session() as session:
                await session.run(
                    """
                    MERGE (c:User {id: $client_id})
                    ON CREATE SET c.username = $client_username, c.created_at = $created_at
                    MERGE (p:User {id: $provider_id})
                    ON CREATE SET p.username = $provider_username, p.created_at = $created_at
                    MERGE (m:Milestone {id: $milestone_id})
                    SET m.title = $title, m.deadline = $deadline, m.status = $status, m.created_at = $created_at
                    MERGE (c)-[rc:COMMITTED_TO]->(m)
                    SET rc.role = "Client"
                    MERGE (p)-[rp:COMMITTED_TO]->(m)
                    SET rp.role = "Provider"
                    """,
                    {
                        "client_id": str(payload.client_id),
                        "client_username": f"user_{str(payload.client_id)[:6]}",
                        "provider_id": str(payload.provider_id),
                        "provider_username": f"user_{str(payload.provider_id)[:6]}",
                        "milestone_id": milestone_id,
                        "title": payload.title,
                        "deadline": deadline_utc.isoformat(),
                        "status": MilestoneStatus.PROPOSED.value,
                        "created_at": now_utc_iso,
                    }
                )
        except Exception:
            pass
        finally:
            await driver.close()

    mock_db["milestones"].append({
        "id": milestone_id,
        "client_id": payload.client_id,
        "provider_id": payload.provider_id,
        "title": payload.title,
        "deadline": deadline_utc,
        "status": MilestoneStatus.PROPOSED,
        "submitted_at": None,
        "on_time": None,
    })

    return MilestoneResponse(
        id=milestone_id,
        title=payload.title,
        deadline=deadline_utc,
        status=MilestoneStatus.PROPOSED,
        client_id=payload.client_id,
        provider_id=payload.provider_id,
        role="Client" if actor_id == payload.client_id else "Provider",
    )


@app.patch("/api/v1/milestones/{milestone_id}/status", response_model=MilestoneResponse)
async def update_milestone_status(
    milestone_id: str,
    payload: MilestoneUpdateStatusPayload,
    actor_id: UUID = Depends(verify_internal_actor),
):
    milestone = await fetch_milestone(milestone_id)
    if not milestone:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Milestone not found.")

    if actor_id not in (milestone["client_id"], milestone["provider_id"]):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Only a party to this milestone may update it.")

    current_status: MilestoneStatus = milestone["status"]
    new_status = payload.new_status

    if new_status not in MILESTONE_TRANSITIONS.get(current_status, set()):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail=f"Cannot transition milestone from {current_status.value} to {new_status.value}."
        )

    now = datetime.now(timezone.utc)
    deadline = milestone["deadline"]
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)

    submitted_at: Optional[datetime] = milestone.get("submitted_at")
    on_time: Optional[bool] = milestone.get("on_time")

    if new_status == MilestoneStatus.ACTIVE:
        if actor_id != milestone["provider_id"]:
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Only the provider may accept a proposed milestone.")
    elif new_status == MilestoneStatus.DELIVERED:
        if actor_id != milestone["provider_id"]:
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Only the provider may submit a deliverable.")
        submitted_at = now
        on_time = now <= deadline
    elif new_status == MilestoneStatus.MISSED:
        if now <= deadline:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Milestone deadline has not yet passed.")
    elif new_status == MilestoneStatus.DISPUTED:
        if actor_id != milestone["client_id"]:
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Only the client may raise a dispute.")

    driver = await get_neo4j_driver()
    if driver:
        try:
            async with driver.session() as session:
                await session.run(
                    "MATCH (m:Milestone {id: $id}) SET m.status = $status",
                    {"id": milestone_id, "status": new_status.value}
                )
                if new_status == MilestoneStatus.DELIVERED:
                    await session.run(
                        """
                        MATCH (p:User {id: $provider_id}), (m:Milestone {id: $id})
                        MERGE (p)-[d:DELIVERED]->(m)
                        SET d.submitted_at = $submitted_at, d.on_time = $on_time
                        """,
                        {
                            "provider_id": str(milestone["provider_id"]),
                            "id": milestone_id,
                            "submitted_at": submitted_at.isoformat(),
                            "on_time": on_time,
                        }
                    )
        except Exception:
            pass
        finally:
            await driver.close()

    for m in mock_db["milestones"]:
        if m["id"] == milestone_id:
            m["status"] = new_status
            m["submitted_at"] = submitted_at
            m["on_time"] = on_time
            break

    return MilestoneResponse(
        id=milestone_id,
        title=milestone["title"],
        deadline=deadline,
        status=new_status,
        client_id=milestone["client_id"],
        provider_id=milestone["provider_id"],
        role="Client" if actor_id == milestone["client_id"] else "Provider",
        submitted_at=submitted_at,
        on_time=on_time,
    )


@app.get("/api/v1/users/{user_id}/milestones", response_model=List[MilestoneResponse])
async def get_user_milestones(user_id: UUID):
    results: List[MilestoneResponse] = []
    used_neo4j = False

    driver = await get_neo4j_driver()
    if driver:
        try:
            async with driver.session() as session:
                res = await session.run(
                    """
                    MATCH (u:User {id: $user_id})-[r:COMMITTED_TO]->(m:Milestone)
                    MATCH (c:User)-[:COMMITTED_TO {role: "Client"}]->(m)
                    MATCH (p:User)-[:COMMITTED_TO {role: "Provider"}]->(m)
                    OPTIONAL MATCH (p)-[d:DELIVERED]->(m)
                    RETURN m.id as id, m.title as title, m.deadline as deadline, m.status as status,
                           c.id as client_id, p.id as provider_id, r.role as role,
                           d.submitted_at as submitted_at, d.on_time as on_time
                    ORDER BY m.deadline DESC
                    """,
                    {"user_id": str(user_id)}
                )
                async for record in res:
                    results.append(MilestoneResponse(
                        id=record["id"],
                        title=record["title"],
                        deadline=datetime.fromisoformat(record["deadline"]),
                        status=MilestoneStatus(record["status"]),
                        client_id=UUID(record["client_id"]),
                        provider_id=UUID(record["provider_id"]),
                        role=record["role"],
                        submitted_at=datetime.fromisoformat(record["submitted_at"]) if record["submitted_at"] else None,
                        on_time=record["on_time"],
                    ))
                used_neo4j = True
        except Exception:
            used_neo4j = False
        finally:
            await driver.close()

    if not used_neo4j:
        results = []
        for m in mock_db["milestones"]:
            if m["client_id"] == user_id or m["provider_id"] == user_id:
                results.append(MilestoneResponse(
                    id=m["id"],
                    title=m["title"],
                    deadline=m["deadline"],
                    status=m["status"],
                    client_id=m["client_id"],
                    provider_id=m["provider_id"],
                    role="Client" if m["client_id"] == user_id else "Provider",
                    submitted_at=m.get("submitted_at"),
                    on_time=m.get("on_time"),
                ))
        results.sort(key=lambda r: r.deadline, reverse=True)

    return results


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

                # Get milestones where the requested user is the Provider (the party
                # whose behavior - on-time delivery vs. ghosting - drives V_u and the
                # ghosting penalty).
                milestone_res = await session.run(
                    """
                    MATCH (u:User {id: $user_id})-[r:COMMITTED_TO {role: "Provider"}]->(m:Milestone)
                    OPTIONAL MATCH (u)-[d:DELIVERED]->(m)
                    RETURN m.status as status, m.deadline as deadline, d.on_time as on_time
                    """,
                    {"user_id": str(user_id)}
                )
                milestones_list = [
                    {
                        "status": record["status"],
                        "deadline": record["deadline"],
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
            {
                "status": m["status"].value if hasattr(m["status"], "value") else m["status"],
                "deadline": m["deadline"],
                "on_time": m.get("on_time") if m.get("on_time") is not None else False,
            }
            for m in mock_db["milestones"]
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

    # Ghosting: elapsed time past deadline on any milestone still Active (i.e. the
    # provider has neither delivered nor been marked Missed/Disputed). We take the
    # worst (longest) silence across concurrent milestones as t_silent.
    now_dt = datetime.now(timezone.utc)
    silent_seconds = 0.0

    for m in milestones_list:
        status_val = m.get("status")
        if status_val in ["Delivered", "Disputed"]:
            completed += 1
            if m.get("on_time"):
                on_time += 1
        if status_val == "Disputed":
            disputed += 1
        if status_val == "Active":
            deadline = m.get("deadline")
            if deadline:
                if isinstance(deadline, str):
                    deadline = datetime.fromisoformat(deadline)
                if deadline.tzinfo is None:
                    deadline = deadline.replace(tzinfo=timezone.utc)
                elapsed = (now_dt - deadline).total_seconds()
                if elapsed > silent_seconds:
                    silent_seconds = elapsed

    delivery_velocity = calculate_delivery_velocity(completed, on_time)
    dispute_rate = disputed / total if total > 0 else 0.0
    ghosting_penalty = calculate_ghosting_penalty(silent_seconds)

    # Rule 4.1: Cold-start check
    # Under cold-start conditions (total milestones == 0), the account must inherit a
    # default base score derived exclusively from the uniform anchor distribution
    # vector p (1/n) without skewing.
    if total == 0:
        user_score = float(pre_trust_p[target_idx, 0])
        delivery_velocity = 0.0
        dispute_rate = 0.0
        ghosting_penalty = 0.0

    trust_component = normalize_trust_score(user_score, n)
    composite_score = calculate_composite_score(trust_component, delivery_velocity, ghosting_penalty)

    return {
        "user_id": str(user_id),
        "metrics": {
            "global_reputation_score": round(user_score, 5),
            "network_percentile": round(percentile, 1),
            "delivery_velocity": round(delivery_velocity, 3),
            "dispute_rate": round(dispute_rate, 3),
            "composite_score": round(composite_score, 5),
            "ghosting_penalty": round(ghosting_penalty, 5),
        },
        "last_updated": datetime.now(timezone.utc).isoformat()
    }
