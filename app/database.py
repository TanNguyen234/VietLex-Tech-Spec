from collections import OrderedDict
import logging
import logfire
import re
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import UTC, datetime, timedelta
from typing import Optional, List, Dict, Any
from app.config import get_settings, is_stateless_development
from app.services.evidence_presenter import (
    EphemeralOfficialEvidenceContext,
    evidence_context_provenance,
    present_context,
    restore_evidence_contexts,
)

settings = get_settings()
logger = logging.getLogger(__name__)

client: Optional[AsyncIOMotorClient] = None
db = None
_STATELESS_SESSION_TURNS: OrderedDict[str, List[Dict[str, Any]]] = OrderedDict()
_MAX_STATELESS_SESSIONS = 32
_MAX_STATELESS_TURNS_PER_SESSION = 16


def _record_stateless_turn(document: Dict[str, Any]) -> None:
    session_id = str(document.get("session_id") or "")
    if not session_id:
        return
    turns = _STATELESS_SESSION_TURNS.get(session_id, [])
    turns.append(
        {
            "_id": document.get("_id"),
            "session_id": session_id,
            "client_id": document.get("client_id"),
            "user_id": document.get("user_id"),
            "user_query": document.get("user_query", ""),
            "bot_response": document.get("bot_response", ""),
            "timestamp": document.get("timestamp"),
        }
    )
    _STATELESS_SESSION_TURNS[session_id] = turns[-_MAX_STATELESS_TURNS_PER_SESSION:]
    _STATELESS_SESSION_TURNS.move_to_end(session_id)
    while len(_STATELESS_SESSION_TURNS) > _MAX_STATELESS_SESSIONS:
        _STATELESS_SESSION_TURNS.popitem(last=False)


def _match_stateless_owner(
    entry: Dict[str, Any],
    client_id: Optional[str],
    user_id: Optional[str],
) -> bool:
    if user_id is not None:
        return entry.get("user_id") == user_id
    if client_id is not None:
        return entry.get("client_id") == client_id
    return True


def _utc_now() -> datetime:
    return datetime.now(UTC)


class LocalPersistenceUnavailable(RuntimeError):
    """Mongo-backed application state is intentionally online-only."""


def get_db():
    global client, db
    if is_stateless_development(settings):
        raise LocalPersistenceUnavailable("online_persistence_required")
    if client is None:
        if not settings.MONGO_URL:
            raise ValueError("MONGO_URL is not configured in settings!")
        logfire.info("Connecting to MongoDB...")
        client = AsyncIOMotorClient(
            settings.MONGO_URL,
            serverSelectionTimeoutMS=settings.MONGO_TIMEOUT_MS,
            connectTimeoutMS=settings.MONGO_TIMEOUT_MS,
            socketTimeoutMS=settings.MONGO_TIMEOUT_MS,
        )
        # client.get_default_database() automatically retrieves the DB from the connection string
        # e.g., the part after '/' like 'Legal-RAG'
        db = client.get_default_database()
        logfire.info("Connected to MongoDB database: {db_name}", db_name=db.name)
    return db

async def init_db():
    try:
        database = get_db()
        collection = database.evaluation_logs
        
        # Create descending index on timestamp for fast query listing
        await collection.create_index([("timestamp", -1)])
        # Create index on metrics.evaluated_at for filtering/aggregation
        await collection.create_index([("metrics.evaluated_at", -1)])
        # Create index on feedback.rating
        await collection.create_index([("feedback.rating", 1)])
        # Create index on session_id
        await collection.create_index([("session_id", 1)])
        await collection.create_index(
            [("expires_at", 1)],
            expireAfterSeconds=0,
            name="evaluation_logs_retention_ttl",
        )
        
        # Initialize sessions collection index
        sessions_collection = database.chat_sessions
        await sessions_collection.create_index([("timestamp", -1)])
        await sessions_collection.create_index([("client_id", 1), ("timestamp", -1)])
        await sessions_collection.create_index(
            [("expires_at", 1)],
            expireAfterSeconds=0,
            name="chat_sessions_retention_ttl",
        )
        from app.account_database import init_account_db
        from app.research_database import init_research_db

        await init_account_db()
        await init_research_db()
        await database.demo_usage.create_index("expires_at", expireAfterSeconds=0)
        
        logfire.info("MongoDB database and indexes initialized successfully.")
    except Exception as e:
        logfire.error(
            "Failed to initialize MongoDB database",
            error_kind=type(e).__name__,
        )
        raise e

async def log_interaction(
    trace_id: str, 
    user_query: str, 
    bot_response: str, 
    contexts: List[str], 
    cached: bool,
    input_safe: bool | None = True,
    output_safe: bool | None = True,
    rejection_reason: Optional[str] = None,
    session_id: str = "default",
    *,
    client_id: Optional[str] = None,
    request_status: str = "ok",
    latency: Optional[Dict[str, Any]] = None,
    observed_provider: Optional[str] = None,
    observed_model: Optional[str] = None,
    provider_usage: Optional[Dict[str, Any]] = None,
    ragas_mode: str = "off",
    ragas_status: str = "disabled",
    ragas_selected: bool = False,
    ragas_executed: bool = False,
    citation_count: Optional[int] = None,
    context_count: Optional[int] = None,
    no_evidence: bool = False,
    refusal_category: Optional[str] = None,
    technical_error: Optional[Dict[str, Any] | str] = None,
    user_id: Optional[str] = None,
    retrieval_trace: Optional[Dict[str, Any]] = None,
    request_metadata: Optional[Dict[str, Any]] = None,
    guardrail_state: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    ctx_count = context_count if context_count is not None else len(contexts)
    # Public web bodies remain excluded from shared caches. Owner chat snapshots
    # reuse the existing TTL and provenance sidecar, without promoting legal effect.
    from app.services.official_search_plan import DEEP_READING

    retained, excluded = [], []
    snapshot_count = snapshot_words = snapshot_bytes = 0
    for index, context in enumerate(contexts):
        if isinstance(context, EphemeralOfficialEvidenceContext):
            reason = None
            words, size = len(context.split()), len(context.encode("utf-8"))
            if not (client_id or user_id):
                reason = "snapshot_owner_required"
            elif (snapshot_count >= DEEP_READING.evidence_limit
                  or snapshot_words + words > DEEP_READING.context_tokens
                  or snapshot_bytes + size > 256_000):
                reason = "public_snapshot_budget_exceeded"
            elif (evidence_context_provenance(context) is None
                  or not present_context(context).excerpt):
                reason = "invalid_official_provenance"
            if reason:
                excluded.append({"index": index, "reason": reason})
                continue
            snapshot_count += 1
            snapshot_words += words
            snapshot_bytes += size
        retained.append(context)
    contexts = retained
    cit_count = citation_count if citation_count is not None else 0
    from app.services.provider_runtime import current_provider_calls
    from app.services.admin_observability import summarize_usage
    calls = current_provider_calls()
    llm_calls = [call for call in (calls or []) if call.get("call_kind", "llm") == "llm"]
    external_calls = [call for call in (calls or []) if call.get("call_kind", "llm") != "llm"]

    # Structured workspace failures must participate in the same admin error
    # counters as chat failures. Do not relabel refusals or insufficient evidence.
    if technical_error is None:
        for stage in ("full_document_review", "contract_review", "research_report",
                      "claim_verification", "selected_evidence", "comparison",
                      "obligation_matrix"):
            for kind in ("invalid_structured_response", "provider_error"):
                if request_status == f"{stage}_{kind}":
                    technical_error = {"stage": stage, "error_type": kind}

    now = _utc_now()
    document = {
        "_id": trace_id,
        "trace_id": trace_id,
        "session_id": session_id,
        "client_id": client_id,
        "user_id": user_id,
        "timestamp": now,
        "expires_at": now + timedelta(days=settings.DATA_RETENTION_DAYS),
        "user_query": user_query,
        "bot_response": bot_response,
        "contexts": [str(context) for context in contexts],
        "cached": cached,
        "retrieval_trace": retrieval_trace,
        "request_metadata": {key: value for key, value in (request_metadata or {}).items()
                             if key in {'method', 'path', 'nemo_requested', 'guardrail_engine'}},
        "safety_status": {
            "input_safe": input_safe,
            "output_safe": output_safe,
            "rejection_reason": rejection_reason
        },
        "metrics": {
            # Operational status & telemetry
            "request_status": request_status,
            "observed_provider": observed_provider or "unobserved",
            "observed_model": observed_model or "unobserved",
            "provider_usage": provider_usage or {},
            "latency": latency or {},
            "context_count": ctx_count,
            "citation_count": cit_count,
            "no_evidence": no_evidence,
            "refusal_category": refusal_category,
            "technical_error": technical_error,
            # Ragas proxy metadata & execution state
            "ragas_mode": ragas_mode,
            "ragas_status": ragas_status,
            "ragas_selected": ragas_selected,
            "ragas_executed": ragas_executed,
            "ragas_error": None,
            "ragas_proxy_faithfulness": None,
            "ragas_proxy_answer_relevance": None,
            "evaluated_at": None,
        },
        "feedback": {
            "rating": None,
            "updated_at": None
        }
    }
    context_provenance = [
        evidence_context_provenance(context) for context in contexts
    ]
    if any(item is not None for item in context_provenance):
        document["context_provenance"] = context_provenance
    if snapshot_count or excluded:
        document["metrics"]["evidence_persistence"] = {
            "status": "partial" if excluded else "complete",
            "public_snapshot_count": snapshot_count,
            "persisted_context_count": len(contexts),
            "excluded_contexts": excluded,
        }
    if guardrail_state is not None:
        document["guardrail_state"] = guardrail_state

    if calls is not None:
        document['metrics']['llm_calls'] = llm_calls
        document['metrics']['external_calls'] = external_calls
        document['metrics']['token_usage'] = summarize_usage(llm_calls)
        document['metrics']['usage_scope'] = 'reported_llm_results_excludes_embedding_reranker_unreported_attempts'
    from app.services.provider_http_budget import (
        current_provider_http_budget_snapshot,
    )
    provider_http_budget = current_provider_http_budget_snapshot()
    if provider_http_budget is not None:
        document["metrics"]["provider_http_budget"] = provider_http_budget
    if is_stateless_development(settings):
        _record_stateless_turn(document)
        return document
    collection = get_db().evaluation_logs
    try:
        await collection.replace_one({"_id": trace_id}, document, upsert=True)
        logfire.info("Saved interaction to MongoDB: {trace_id}", trace_id=trace_id)
        return document
    except Exception as e:
        logfire.error(
            "Failed to log interaction to MongoDB",
            error_kind=type(e).__name__,
            trace_id=trace_id,
        )
        return {}


async def update_interaction_request_status(trace_id: str, status: str) -> bool:
    """Correct a persisted request outcome without rewriting its evidence ledger."""
    try:
        result = await get_db().evaluation_logs.update_one(
            {"_id": str(trace_id)[:100]},
            {"$set": {"metrics.request_status": str(status)[:100]}},
        )
        return result.matched_count > 0
    except Exception as error:
        logfire.error(
            "Failed to update interaction status",
            error_kind=type(error).__name__,
            trace_id=trace_id,
        )
        return False

async def update_evaluation(
    trace_id: str,
    faithfulness: Optional[float] = None,
    answer_relevance: Optional[float] = None,
    status: str = "ok",
    error: Optional[Dict[str, Any] | str] = None,
    executed: bool = True,
    provider_calls: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    if is_stateless_development(settings):
        return False
    database = get_db()
    collection = database.evaluation_logs

    update_data = {
        "metrics.ragas_proxy_faithfulness": faithfulness,
        "metrics.ragas_proxy_answer_relevance": answer_relevance,
        "metrics.ragas_status": status,
        "metrics.ragas_executed": executed,
        "metrics.ragas_error": error,
        "metrics.evaluated_at": _utc_now(),
    }

    try:
        update = {'$set': update_data}
        if provider_calls is not None:
            from app.services.admin_observability import mongo_usage_summary
            update = [
                {'$set': {**{key: {'$literal': value} for key, value in update_data.items()},
                          'metrics.llm_calls': {'$concatArrays': [{'$cond': [{'$isArray': '$metrics.llm_calls'}, '$metrics.llm_calls', []]}, {'$literal': provider_calls}]}}},
                {'$set': {'metrics.token_usage': mongo_usage_summary()}},
            ]
        result = await collection.update_one(
            {"_id": trace_id},
            update
        )
        if result.modified_count > 0:
            logfire.info("Updated Ragas proxy evaluation metrics for trace: {trace_id}", trace_id=trace_id)
            return True
        else:
            logfire.warning("No interaction found to update evaluation for trace: {trace_id}", trace_id=trace_id)
            return False
    except Exception as e:
        logfire.error(
            "Failed to update evaluation in MongoDB",
            error_kind=type(e).__name__,
            trace_id=trace_id,
        )
        return False



async def update_feedback(
    trace_id: str,
    rating: str,
    client_id: Optional[str] = None,
    *,
    user_id: Optional[str] = None,
) -> bool:
    if is_stateless_development(settings):
        return False
    database = get_db()
    collection = database.evaluation_logs
    
    update_data = {
        "feedback.rating": rating,
        "feedback.updated_at": _utc_now()
    }
    
    try:
        query: Dict[str, Any] = {"_id": trace_id}
        if user_id is not None:
            query["user_id"] = user_id
        elif client_id is not None:
            query["client_id"] = client_id
        result = await collection.update_one(
            query,
            {"$set": update_data}
        )
        if result.modified_count > 0:
            logfire.info("Updated feedback '{rating}' for trace: {trace_id}", rating=rating, trace_id=trace_id)
            return True
        else:
            logfire.warning("No interaction found to update feedback for trace: {trace_id}", trace_id=trace_id)
            return False
    except Exception as e:
        logfire.error(
            "Failed to update feedback in MongoDB",
            error_kind=type(e).__name__,
            trace_id=trace_id,
        )
        return False

async def get_admin_logs(
    limit: int = 50,
    skip: int = 0,
    search_query: Optional[str] = None,
    *,
    request_status: Optional[str] = None,
    provider: Optional[str] = None,
    cache_hit: Optional[bool] = None,
    model: Optional[str] = None,
    ragas_status: Optional[str] = None,
    feedback: Optional[str] = None,
    triage_status: Optional[str] = None,
    start_date=None,
    end_date=None,
    user_id=None,
    session_id=None,
) -> List[Dict[str, Any]]:
    from app.services.admin_observability import admin_query
    query = admin_query(search_query=search_query, request_status=request_status, provider=provider,
                        model=model, cache_hit=cache_hit, ragas_status=ragas_status, feedback=feedback,
                        triage_status=triage_status,
                        start_date=start_date, end_date=end_date, user_id=user_id, session_id=session_id)
        
    try:
        collection = get_db().evaluation_logs
        bounded_limit = min(max(1, limit), 100)
        cursor = collection.find(query).sort("timestamp", -1).skip(max(0, skip)).limit(bounded_limit)
        logs = await cursor.to_list(length=bounded_limit)
        return logs
    except Exception as e:
        from app.services.admin_observability import AdminDataUnavailable
        logfire.error('Admin logs unavailable: {error_kind}', error_kind=type(e).__name__)
        raise AdminDataUnavailable(type(e).__name__) from e


async def get_admin_audit_logs(
    limit: int = 50, *, skip: int = 0, strict: bool = False, action: Optional[str] = None
) -> List[Dict[str, Any]]:
    bounded_limit = min(max(1, limit), 100)
    query: Dict[str, Any] = {"action": str(action)[:64]} if action else {}
    try:
        database = get_db()
        cursor = database.admin_audit_logs.find(query).sort("timestamp", -1)
        if skip:
            cursor = cursor.skip(min(max(0, skip), 100000))
        cursor = cursor.limit(bounded_limit)
        rows = await cursor.to_list(length=bounded_limit)
    except Exception as error:
        logfire.error(
            "Failed to fetch administrative audit logs: {error_kind}",
            error_kind=type(error).__name__,
        )
        if strict:
            from app.services.admin_observability import AdminDataUnavailable

            raise AdminDataUnavailable("audit_unavailable") from None
        return []

    user_ids: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        admin_id = str(row.get("administrator_user_id") or "").strip()
        if admin_id and admin_id != "management-cli":
            user_ids.add(admin_id)
        if str(row.get("target_type") or "").strip() == "user":
            target_id = str(row.get("target_id") or "").strip()
            if target_id:
                user_ids.add(target_id)

    email_by_id: dict[str, str] = {}
    if user_ids:
        try:
            users_coll = getattr(database, "users", None)
            if users_coll is not None:
                user_docs = await users_coll.find(
                    {"_id": {"$in": sorted(user_ids)}},
                    {"_id": 1, "email": 1},
                ).to_list(length=len(user_ids))
                for udoc in user_docs or []:
                    if isinstance(udoc, dict) and udoc.get("_id") and udoc.get("email"):
                        email_by_id[str(udoc["_id"])] = str(udoc["email"])
        except Exception as error:
            logger.warning(
                "admin_audit_user_email_enrichment_failed",
                extra={"error_type": type(error).__name__},
            )
            email_by_id = {}

    enriched: List[Dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        item = dict(row)
        admin_id = str(item.get("administrator_user_id") or "").strip()
        target_id = str(item.get("target_id") or "").strip()
        if admin_id in email_by_id and not item.get("administrator_email"):
            item["administrator_email"] = email_by_id[admin_id]
        if (
            str(item.get("target_type") or "").strip() == "user"
            and target_id in email_by_id
            and not item.get("target_email")
        ):
            item["target_email"] = email_by_id[target_id]
        enriched.append(item)
    return enriched

async def get_admin_stats(*, filters=None) -> Dict[str, Any]:
    
    stats = {
        "total_queries": 0,
        "cache_hit_rate": 0.0,
        "avg_faithfulness": None,
        "avg_relevance": None,
        "avg_ragas_proxy_faithfulness": None,
        "avg_ragas_proxy_relevance": None,
        "positive_feedback_rate": 0.0,
        "technical_error_count": 0,
        "ragas_coverage_rate": 0.0,
        "status": "available",
        "token_usage": {}, "providers": [], "daily": [], "request_statuses": [], "latency": {},
        "judge_statuses": [], "error_stages": [], "llm_usage": [],
    }
    
    try:
        collection = get_db().evaluation_logs
        pipeline = [
            {
                "$facet": {
                    "total": [{"$count": "count"}],
                    "cached": [
                        {"$match": {"cached": True}},
                        {"$count": "count"}
                    ],
                    "avg_faithfulness": [
                        {"$match": {"$or": [{"metrics.ragas_proxy_faithfulness": {"$ne": None}}, {"metrics.faithfulness": {"$ne": None}}]}},
                        {"$group": {
                            "_id": None,
                            "avg": {"$avg": {"$ifNull": ["$metrics.ragas_proxy_faithfulness", "$metrics.faithfulness"]}},
                            "count": {"$sum": {'$cond': [{'$isNumber': {'$ifNull': ['$metrics.ragas_proxy_faithfulness', '$metrics.faithfulness']}}, 1, 0]}}
                        }}
                    ],
                    "avg_relevance": [
                        {"$match": {"$or": [{"metrics.ragas_proxy_answer_relevance": {"$ne": None}}, {"metrics.answer_relevance": {"$ne": None}}]}},
                        {"$group": {
                            "_id": None,
                            "avg": {"$avg": {"$ifNull": ["$metrics.ragas_proxy_answer_relevance", "$metrics.answer_relevance"]}},
                            "count": {"$sum": {'$cond': [{'$isNumber': {'$ifNull': ['$metrics.ragas_proxy_answer_relevance', '$metrics.answer_relevance']}}, 1, 0]}}
                        }}
                    ],
                    "total_feedback": [
                        {"$match": {"feedback.rating": {"$in": ["up", "down"]}}},
                        {"$count": "count"}
                    ],
                    "positive_feedback": [
                        {"$match": {"feedback.rating": "up"}},
                        {"$count": "count"}
                    ],
                    "technical_errors": [
                        {"$match": {'$or': [
                            {'metrics.request_status': {'$in': ['technical_error', 'retrieval_error', 'reranker_error', 'partial_retrieval_error']}},
                            {'metrics.technical_error': {'$ne': None}},
                        ]}},
                        {"$count": "count"}
                    ],
                    "ragas_executed": [
                        {"$match": {"metrics.ragas_executed": True}},
                        {"$count": "count"}
                    ]
                }
            }
        ]
        from app.services.admin_observability import usage_facets
        pipeline[0]['$facet'].update(usage_facets())
        if filters:
            from app.services.admin_observability import admin_query
            query = admin_query(**filters)
            if query:
                pipeline.insert(0, {'$match': query})
        
        cursor = collection.aggregate(pipeline)
        result = await cursor.to_list(length=1)
        
        if result:
            facet = result[0]
            for key in ('providers', 'daily', 'request_statuses', 'judge_statuses', 'error_stages', 'llm_usage', 'latency_buckets', 'user_usage'):
                stats[key] = facet.get(key, [])
            for key in ('no_context', 'no_citation', 'context_measured', 'citation_measured', 'total_feedback', 'positive_feedback', 'ragas_executed'):
                rows = facet.get(key, [])
                stats[key + '_count'] = rows[0]['count'] if rows else 0
            for key in ('avg_faithfulness', 'avg_relevance'):
                rows = facet.get(key, [])
                stats[key + '_count'] = rows[0].get('count', 0) if rows else 0
            for key in ('token_usage', 'latency'):
                rows = facet.get(key, [])
                stats[key] = rows[0] if rows else {}
            total_count = facet["total"][0]["count"] if facet["total"] else 0
            stats["total_queries"] = total_count
            
            if total_count > 0:
                cached_count = facet["cached"][0]["count"] if facet["cached"] else 0
                stats["cache_hit_rate"] = round((cached_count / total_count) * 100, 2)
                ragas_count = facet["ragas_executed"][0]["count"] if facet["ragas_executed"] else 0
                stats["ragas_coverage_rate"] = round((ragas_count / total_count) * 100, 2)

            stats["technical_error_count"] = (
                facet["technical_errors"][0]["count"]
                if facet["technical_errors"]
                else 0
            )
                
            if facet["avg_faithfulness"] and facet["avg_faithfulness"][0]["avg"] is not None:
                val = round(facet["avg_faithfulness"][0]["avg"], 2)
                stats["avg_faithfulness"] = val
                stats["avg_ragas_proxy_faithfulness"] = val
                
            if facet["avg_relevance"] and facet["avg_relevance"][0]["avg"] is not None:
                val = round(facet["avg_relevance"][0]["avg"], 2)
                stats["avg_relevance"] = val
                stats["avg_ragas_proxy_relevance"] = val
                
            total_fb = facet["total_feedback"][0]["count"] if facet["total_feedback"] else 0
            if total_fb > 0:
                pos_fb = facet["positive_feedback"][0]["count"] if facet["positive_feedback"] else 0
                stats["positive_feedback_rate"] = round((pos_fb / total_fb) * 100, 2)
                
    except Exception as e:
        logfire.error('Admin stats unavailable: {error_kind}', error_kind=type(e).__name__)
        stats['status'] = 'unavailable'
        stats['error_kind'] = type(e).__name__

        
    return stats


async def get_admin_inventory() -> dict:
    import asyncio
    now = _utc_now()
    try:
        database = get_db()
        queries = {
            'users': (database.users, {}),
            'active_users': (database.users, {'status': 'active'}),
            'admins': (database.users, {'role': 'admin', 'status': 'active'}),
            'verified_users': (database.users, {'email_verified': True}),
            'active_sessions': (database.auth_sessions, {'expires_at': {'$gt': now}}),
            'conversations': (database.chat_sessions, {}),
            'workspaces': (database.research_workspaces, {}),
        }
        if hasattr(database, 'evaluation_logs'):
            queries['open_negative_feedback'] = (
                database.evaluation_logs,
                {
                    'feedback.rating': 'down',
                    '$or': [
                        {'feedback.triage.status': 'open'},
                        {'feedback.triage.status': {'$exists': False}},
                        {'feedback.triage': {'$exists': False}},
                    ],
                },
            )
        if hasattr(database, 'legal_effect_registry'):
            queries['published_legal_events'] = (
                database.legal_effect_registry,
                {'state': 'published'},
            )
        values = await asyncio.gather(*(collection.count_documents(query) for collection, query in queries.values()))
        return {'status': 'available', **dict(zip(queries, values))}
    except Exception as error:
        logfire.error('Admin inventory unavailable: {error_kind}', error_kind=type(error).__name__)
        return {'status': 'unavailable', 'error_kind': type(error).__name__}

async def get_interaction(trace_id: str, *, strict: bool = False) -> Optional[Dict[str, Any]]:
    if is_stateless_development(settings):
        return None
    try:
        collection = get_db().evaluation_logs
        log = await collection.find_one({"_id": trace_id})
        return log
    except Exception as e:
        logfire.error('Interaction unavailable: {error_kind}', error_kind=type(e).__name__, trace_id=trace_id)
        if strict:
            from app.services.admin_observability import AdminDataUnavailable
            raise AdminDataUnavailable(type(e).__name__) from e
        return None


async def get_owned_interaction(
    trace_id: str, client_id: str, *, user_id: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    if is_stateless_development(settings):
        return None
    database = get_db()
    try:
        owner = {"user_id": user_id} if user_id else {"client_id": client_id}
        interaction = await database.evaluation_logs.find_one(
            {"_id": trace_id, **owner}
        )
        if isinstance(interaction, dict):
            contexts = interaction.get("contexts")
            if isinstance(contexts, list):
                interaction["contexts"] = restore_evidence_contexts(
                    contexts, interaction.get("context_provenance")
                )
            interaction.pop("context_provenance", None)
        return interaction
    except Exception as e:
        logfire.error(
            "Failed to fetch owned interaction",
            error_kind=type(e).__name__,
            trace_id=trace_id,
        )
        return None

async def create_session(
    session_id: str,
    title: str,
    client_id: Optional[str] = None,
    *,
    user_id: Optional[str] = None,
) -> Dict[str, Any]:
    now = _utc_now()
    document = {
        "_id": session_id,
        "session_id": session_id,
        "title": title,
        "client_id": client_id,
        "user_id": user_id,
        "timestamp": now,
        "expires_at": now + timedelta(days=settings.DATA_RETENTION_DAYS),
    }
    if is_stateless_development(settings):
        return document
    collection = get_db().chat_sessions
    try:
        await collection.replace_one({"_id": session_id}, document, upsert=True)
        return document
    except Exception as e:
        logfire.error(
            "Failed to create session",
            error_kind=type(e).__name__,
        )
        return {}

async def get_sessions(
    client_id: Optional[str] = None,
    search_query: Optional[str] = None,
    *,
    user_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    if is_stateless_development(settings):
        return []
    collection = get_db().chat_sessions
    try:
        query: Dict[str, Any] = {}
        if user_id is not None:
            query["user_id"] = user_id
        elif client_id is not None:
            query["client_id"] = client_id
        if search_query:
            query["title"] = {
                "$regex": re.escape(search_query[:100]),
                "$options": "i",
            }
        cursor = collection.find(query).sort("timestamp", -1)
        sessions = await cursor.to_list(length=100)
        return sessions
    except Exception as e:
        logfire.error(
            "Failed to fetch sessions", error_kind=type(e).__name__
        )
        return []

async def get_session_messages(
    session_id: str,
    client_id: Optional[str] = None,
    *,
    user_id: Optional[str] = None,
    recent_limit: int | None = None,
) -> List[Dict[str, Any]]:
    if recent_limit is not None and (type(recent_limit) is not int or not 1 <= recent_limit <= 8):
        raise ValueError("invalid_recent_history_limit")
    if is_stateless_development(settings):
        matched = [
            dict(entry)
            for entry in _STATELESS_SESSION_TURNS.get(session_id, [])
            if _match_stateless_owner(entry, client_id, user_id)
        ]
        if recent_limit is not None:
            matched = matched[-recent_limit:]
        return matched
    collection = get_db().evaluation_logs
    try:
        query: Dict[str, Any] = {"session_id": session_id}
        if user_id is not None:
            query["user_id"] = user_id
        elif client_id is not None:
            query["client_id"] = client_id
        cursor = (collection.find(query, {"user_query": 1, "timestamp": 1}).sort("timestamp", -1)
                  if recent_limit is not None else collection.find(query).sort("timestamp", 1))
        messages = await cursor.to_list(length=recent_limit if recent_limit is not None else 200)
        if recent_limit is not None:
            messages.reverse()
        for message in messages:
            if not isinstance(message, dict):
                continue
            contexts = message.get("contexts")
            if isinstance(contexts, list):
                message["contexts"] = restore_evidence_contexts(
                    contexts, message.get("context_provenance")
                )
            message.pop("context_provenance", None)
        return messages
    except Exception as e:
        logfire.error(
            "Failed to fetch messages for session",
            error_kind=type(e).__name__,
        )
        return []

async def delete_session(
    session_id: str,
    client_id: Optional[str] = None,
    *,
    user_id: Optional[str] = None,
) -> bool:
    if is_stateless_development(settings):
        existing = _STATELESS_SESSION_TURNS.get(session_id)
        if not existing:
            return False
        kept = [e for e in existing if not _match_stateless_owner(e, client_id, user_id)]
        if len(kept) == len(existing):
            return False
        if kept:
            _STATELESS_SESSION_TURNS[session_id] = kept
        else:
            _STATELESS_SESSION_TURNS.pop(session_id, None)
        return True
    database = get_db()
    sessions_coll = database.chat_sessions
    logs_coll = database.evaluation_logs
    try:
        session_query: Dict[str, Any] = {"_id": session_id}
        log_query: Dict[str, Any] = {"session_id": session_id}
        if user_id is not None:
            session_query["user_id"] = user_id
            log_query["user_id"] = user_id
        elif client_id is not None:
            session_query["client_id"] = client_id
            log_query["client_id"] = client_id
        await sessions_coll.delete_one(session_query)
        await logs_coll.delete_many(log_query)
        return True
    except Exception as e:
        logfire.error(
            "Failed to delete session",
            error_kind=type(e).__name__,
        )
        return False

async def rename_session(
    session_id: str,
    title: str,
    client_id: Optional[str] = None,
    *,
    user_id: Optional[str] = None,
) -> bool:
    if is_stateless_development(settings):
        return False
    database = get_db()
    collection = database.chat_sessions
    try:
        query: Dict[str, Any] = {"_id": session_id}
        if user_id is not None:
            query["user_id"] = user_id
        elif client_id is not None:
            query["client_id"] = client_id
        result = await collection.update_one(query, {"$set": {"title": title}})
        return result.modified_count > 0
    except Exception as e:
        logfire.error(
            "Failed to rename session",
            error_kind=type(e).__name__,
        )
        return False
