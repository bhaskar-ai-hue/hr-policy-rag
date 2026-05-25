import copy
import hashlib
import json
import os
import re
import time
from collections import OrderedDict
from typing import Any, Dict

from agents.base_agent import BaseAgent

try:
    import redis
except Exception:
    redis = None


class QueryResponseCache:
    """TTL response cache with optional Redis persistence and memory fallback."""

    def __init__(
        self,
        enabled: bool = True,
        ttl_seconds: int = 300,
        max_entries: int = 256,
        use_redis: bool = False,
        redis_url: str = "redis://localhost:6379/0",
        redis_key_prefix: str = "hr_rag:response:",
    ):
        self.enabled = enabled
        self.ttl_seconds = max(1, int(ttl_seconds))
        self.max_entries = max(1, int(max_entries))
        self._store = OrderedDict()
        self._hits = 0
        self._misses = 0
        self.redis_key_prefix = redis_key_prefix
        self._redis_client = None
        self.backend = "memory"

        if self.enabled and use_redis and redis is not None:
            try:
                client = redis.Redis.from_url(redis_url, decode_responses=True, socket_timeout=1.5)
                client.ping()
                self._redis_client = client
                self.backend = "redis"
            except Exception:
                self._redis_client = None
                self.backend = "memory"

    def make_key(self, query: str, context: Dict[str, Any]) -> str:
        lowered = (query or "").strip().lower()
        # Normalize punctuation and whitespace so semantically same queries map to one key.
        normalized_query = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", lowered)).strip()
        context_json = json.dumps(context or {}, sort_keys=True, separators=(",", ":"), default=str)
        raw_key = f"{normalized_query}::{context_json}"
        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

    def _redis_key(self, key: str) -> str:
        return f"{self.redis_key_prefix}{key}"

    def get(self, key: str):
        if not self.enabled:
            return None

        if self._redis_client is not None:
            try:
                cached = self._redis_client.get(self._redis_key(key))
                if cached:
                    self._hits += 1
                    return json.loads(cached)
            except Exception:
                # Fallback to memory cache if Redis is temporarily unavailable.
                pass

        now = time.time()
        item = self._store.get(key)
        if item is None:
            self._misses += 1
            return None

        if item["expires_at"] <= now:
            del self._store[key]
            self._misses += 1
            return None

        self._store.move_to_end(key)
        self._hits += 1
        return copy.deepcopy(item["value"])

    def set(self, key: str, value: Dict[str, Any]):
        if not self.enabled:
            return

        if self._redis_client is not None:
            try:
                self._redis_client.setex(
                    self._redis_key(key),
                    self.ttl_seconds,
                    json.dumps(value, separators=(",", ":"), default=str),
                )
                return
            except Exception:
                # Fallback to memory cache if Redis is temporarily unavailable.
                pass

        self._store[key] = {
            "value": copy.deepcopy(value),
            "expires_at": time.time() + self.ttl_seconds,
        }
        self._store.move_to_end(key)

        while len(self._store) > self.max_entries:
            self._store.popitem(last=False)

    def clear(self):
        self._store.clear()
        if self._redis_client is not None:
            try:
                cursor = 0
                pattern = f"{self.redis_key_prefix}*"
                while True:
                    cursor, keys = self._redis_client.scan(cursor=cursor, match=pattern, count=200)
                    if keys:
                        self._redis_client.delete(*keys)
                    if cursor == 0:
                        break
            except Exception:
                pass

    def stats(self) -> Dict[str, Any]:
        data = {
            "enabled": self.enabled,
            "backend": self.backend,
            "ttl_seconds": self.ttl_seconds,
            "max_entries": self.max_entries,
            "hits": self._hits,
            "misses": self._misses,
        }
        if self._redis_client is not None:
            data["in_memory_entries"] = len(self._store)
        else:
            data["entries"] = len(self._store)
        return data


class ChatOrchestrator:
    """Coordinates router and specialist execution via LangGraph when available,
    with a deterministic fallback path to preserve current behavior.
    """

    def __init__(self, router_agent, agent_specs, rag_engine):
        self.router_agent = router_agent
        self.agent_specs = {spec["category"]: spec for spec in agent_specs}
        self.rag_engine = rag_engine
        self._compiled_graph = None
        self._langgraph_enabled = False
        self._category_to_node = {}
        self._specialist_subgraphs = {}
        self.response_cache = QueryResponseCache(
            enabled=self._env_bool("ENABLE_RESPONSE_CACHE", True),
            ttl_seconds=self._env_int("RESPONSE_CACHE_TTL_SECONDS", 300),
            max_entries=self._env_int("RESPONSE_CACHE_MAX_ENTRIES", 256),
            use_redis=self._env_bool("ENABLE_REDIS_CACHE", False),
            redis_url=os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
            redis_key_prefix=os.environ.get("REDIS_KEY_PREFIX", "hr_rag:response:"),
        )
        self._initialize_graph()

    def _env_bool(self, key: str, default: bool) -> bool:
        val = os.environ.get(key)
        if val is None:
            return default
        return val.strip().lower() not in {"0", "false", "no", "off"}

    def _env_int(self, key: str, default: int) -> int:
        val = os.environ.get(key)
        if val is None:
            return default
        try:
            return int(val)
        except ValueError:
            return default

    def _extract_conversation_context(self, context: Dict[str, Any]) -> str:
        history = context.get("history", []) if isinstance(context, dict) else []
        if not isinstance(history, list):
            return ""

        lines = []
        for turn in history[-8:]:
            if not isinstance(turn, dict):
                continue
            role = str(turn.get("role", "user")).strip().lower()
            text = str(turn.get("text", "")).strip()
            if not text:
                continue
            label = "User" if role == "user" else "Assistant"
            lines.append(f"{label}: {text}")

        return "\n".join(lines)

    def _is_follow_up_query(self, query: str) -> bool:
        q = (query or "").strip().lower()
        if not q:
            return False
        followup_markers = [
            "that", "this", "it", "those", "these", "above", "earlier", "previous",
            "what about", "and", "also", "same", "then", "after that", "more details",
        ]
        return len(q.split()) <= 10 or any(marker in q for marker in followup_markers)

    def _build_effective_query(self, query: str, context: Dict[str, Any]):
        conversation_context = self._extract_conversation_context(context)
        if not conversation_context:
            return query, ""

        if self._is_follow_up_query(query):
            effective_query = f"{query}\n\nRecent conversation context:\n{conversation_context}"
            return effective_query, conversation_context

        return query, conversation_context

    def _initialize_graph(self):
        try:
            from langgraph.graph import StateGraph, START, END
        except Exception:
            self._langgraph_enabled = False
            self._compiled_graph = None
            return

        workflow = StateGraph(dict)
        workflow.add_node("route_query", self._route_query)
        workflow.add_node("guardrail_or_clarify", self._guardrail_or_clarify)

        # Create one LangGraph subgraph per specialist and one routing node per category.
        self._category_to_node = {}
        self._specialist_subgraphs = {}
        for category, spec in self.agent_specs.items():
            node_name = f"agent_{category}"
            self._category_to_node[category] = node_name
            self._specialist_subgraphs[category] = self._build_specialist_subgraph(
                spec, StateGraph, START, END
            )
            workflow.add_node(node_name, self._make_agent_node(spec))

        workflow.add_edge(START, "route_query")
        workflow.add_conditional_edges(
            "route_query",
            self._next_step,
            {
                "guardrail_or_clarify": "guardrail_or_clarify",
                **{cat: node for cat, node in self._category_to_node.items()},
            },
        )
        workflow.add_edge("guardrail_or_clarify", END)
        for node_name in self._category_to_node.values():
            workflow.add_edge(node_name, END)

        self._compiled_graph = workflow.compile()
        self._langgraph_enabled = True

    def handle_chat(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        cache_key = self.response_cache.make_key(query, context)
        cached_response = self.response_cache.get(cache_key)
        if cached_response is not None:
            trace_logs = cached_response.get("trace_logs", [])
            cached_response["trace_logs"] = [
                f"Cache hit: Served from {self.response_cache.backend} response cache (LLM call skipped).",
                *trace_logs,
            ]
            cached_response["cache"] = {
                "hit": True,
                "ttl_seconds": self.response_cache.ttl_seconds,
                "backend": self.response_cache.backend,
            }
            return cached_response

        state = {
            "query": query,
            "context": context,
            "trace": [
                "User Query received at Input Validation Layer.",
                "Routing Agent analyzing scope, intent, and parameter completeness...",
            ],
        }

        if self._langgraph_enabled and self._compiled_graph is not None:
            result = self._compiled_graph.invoke(state)
            final_response = result["final_response"]
            final_response["cache"] = {
                "hit": False,
                "ttl_seconds": self.response_cache.ttl_seconds,
                "backend": self.response_cache.backend,
            }
            self.response_cache.set(cache_key, final_response)
            return final_response

        final_response = self._run_classic(state)
        final_response["cache"] = {
            "hit": False,
            "ttl_seconds": self.response_cache.ttl_seconds,
            "backend": self.response_cache.backend,
        }
        self.response_cache.set(cache_key, final_response)
        return final_response

    def _route_query(self, state: Dict[str, Any]) -> Dict[str, Any]:
        query = state["query"]
        context = state.get("context", {})
        effective_query, conversation_context = self._build_effective_query(query, context)
        router_analysis = self.router_agent.analyze_query(effective_query)

        is_hr = router_analysis.get("is_hr", True)
        missing_input = router_analysis.get("missing_input", False)
        category = router_analysis.get("category", "general")
        method = router_analysis.get("method", "Rule-based Router")

        trace = state["trace"]
        if effective_query != query:
            trace.append("Follow-up context detected and applied from recent turns.")
        trace.append(f"Router Decision: HR Scope = {is_hr} | Category = '{category}' | Method = {method}")

        state.update(
            {
                "router_analysis": router_analysis,
                "is_hr": is_hr,
                "missing_input": missing_input,
                "category": category,
                "method": method,
                "effective_query": effective_query,
                "conversation_context": conversation_context,
                "trace": trace,
            }
        )
        return state

    def _next_step(self, state: Dict[str, Any]) -> str:
        if not state.get("is_hr", True) or state.get("missing_input", False):
            return "guardrail_or_clarify"
        category = state.get("category", "general")
        if category not in self._category_to_node:
            category = "general"
        return category

    def _build_specialist_subgraph(self, spec: Dict[str, Any], state_graph_cls, start_const, end_const):
        graph = state_graph_cls(dict)
        graph.add_node("retrieve_docs", self._make_retrieve_node(spec))
        graph.add_node("generate_answer", self._make_generate_node(spec))

        graph.add_edge(start_const, "retrieve_docs")
        graph.add_edge("retrieve_docs", "generate_answer")
        graph.add_edge("generate_answer", end_const)
        return graph.compile()

    def _make_retrieve_node(self, spec: Dict[str, Any]):
        def _retrieve_docs(state: Dict[str, Any]) -> Dict[str, Any]:
            query = state.get("effective_query", state["query"])
            category = spec["category"]
            agent_name = spec["name"]
            docs = self.rag_engine.search(query, category=category, top_k=2)
            retrieved_docs_meta = [
                {"file_name": doc["file_name"], "title": doc["title"]} for doc in docs
            ]

            agent_trace = [
                f"Agent {agent_name} invoked.",
                f"Retrieved {len(docs)} documents under category '{category}': "
                f"{', '.join([d['file_name'] for d in docs]) if docs else 'None'}",
            ]

            state.update({
                "docs": docs,
                "documents_consulted": retrieved_docs_meta,
                "agent_trace": agent_trace,
            })
            return state

        return _retrieve_docs

    def _make_generate_node(self, spec: Dict[str, Any]):
        def _generate_answer(state: Dict[str, Any]) -> Dict[str, Any]:
            query = state["query"]
            docs = state.get("docs", [])
            conversation_context = state.get("conversation_context", "")

            agent = BaseAgent()
            agent.name = spec["name"]
            agent.category = spec["category"]
            agent.source_documents = spec.get("source_documents", [])
            agent.escalation_contact = spec["escalation_contact"]

            answer = agent.run_llm_or_simulator(query, docs, conversation_context=conversation_context)

            agent_trace = state.get("agent_trace", [])
            agent_trace.append("Generated response based on policy matches.")

            state.update({
                "answer": answer,
                "agent_trace": agent_trace,
            })
            return state

        return _generate_answer

    def _make_agent_node(self, spec: Dict[str, Any]):
        def _agent_node(state: Dict[str, Any]) -> Dict[str, Any]:
            trace = state["trace"]
            query = state["query"]
            router_analysis = state["router_analysis"]
            category = spec["category"]
            agent_name = spec["name"]
            escalation_contact = spec["escalation_contact"]

            trace.append(f"Routing task to specialist: '{agent_name}'.")

            subgraph = self._specialist_subgraphs.get(category)
            if subgraph is not None:
                subgraph_result = subgraph.invoke({
                    "query": query,
                    "context": state.get("context", {}),
                    "effective_query": state.get("effective_query", query),
                    "conversation_context": state.get("conversation_context", ""),
                })
                answer = subgraph_result.get("answer", "")
                documents_consulted = subgraph_result.get("documents_consulted", [])
                trace.extend(subgraph_result.get("agent_trace", []))
            else:
                # Safety fallback if a category subgraph is unexpectedly unavailable.
                agent = BaseAgent()
                agent.name = agent_name
                agent.category = category
                agent.source_documents = spec.get("source_documents", [])
                agent.escalation_contact = escalation_contact
                effective_query = state.get("effective_query", query)
                conversation_context = state.get("conversation_context", "")
                docs = self.rag_engine.search(effective_query, category=category, top_k=2)
                answer = agent.run_llm_or_simulator(query, docs, conversation_context=conversation_context)
                documents_consulted = [
                    {"file_name": doc["file_name"], "title": doc["title"]} for doc in docs
                ]
                trace.append(f"Agent {agent_name} invoked.")
                trace.append(
                    f"Retrieved {len(docs)} documents under category '{category}': "
                    f"{', '.join([d['file_name'] for d in docs]) if docs else 'None'}"
                )
                trace.append("Generated response based on policy matches.")

            trace.append("Response compiled successfully.")

            state["final_response"] = {
                "answer": answer,
                "agent": agent_name,
                "category": category,
                "documents_consulted": documents_consulted,
                "escalation_path": escalation_contact,
                "trace_logs": trace,
                "router_metrics": router_analysis,
            }
            return state

        return _agent_node

    def _guardrail_or_clarify(self, state: Dict[str, Any]) -> Dict[str, Any]:
        trace = state["trace"]
        router_analysis = state["router_analysis"]

        if not state.get("is_hr", True):
            rejection_message = (
                "I can assist only with HR-related policies, employee procedures, insurance, compliance, "
                "career framework, recruitment, travel, and company HR guidelines.\n\n"
                "Please ask a valid HR-related question."
            )
            trace.append("Detected non-HR/irrelevant query. Rejecting request.")
            state["final_response"] = {
                "answer": rejection_message,
                "agent": "Router Agent (Safety Layer)",
                "category": "out_of_scope",
                "documents_consulted": [],
                "escalation_path": "HR General Desk (hr.india@abc company.com)",
                "trace_logs": trace,
                "router_metrics": router_analysis,
            }
            return state

        clarification_message = (
            "Please provide additional details:\n\n"
            "1. **Insurance query type** (e.g., Cashless, Reimbursement, Maternity)\n"
            "2. **Hospital name** (if applicable)\n"
            "3. **Claim or benefit information needed**"
        )
        trace.append("Detected missing critical parameters for insurance query. Requesting clarifications.")
        state["final_response"] = {
            "answer": clarification_message,
            "agent": "Router Agent (Validation)",
            "category": "insurance_incomplete",
            "documents_consulted": [],
            "escalation_path": "HR Benefits Desk (benefits.india@abc company.com)",
            "trace_logs": trace,
            "router_metrics": router_analysis,
        }
        return state

    def _run_classic(self, state: Dict[str, Any]) -> Dict[str, Any]:
        state = self._route_query(state)
        if self._next_step(state) == "guardrail_or_clarify":
            state = self._guardrail_or_clarify(state)
        else:
            category = state.get("category", "general")
            if category not in self.agent_specs:
                category = "general"
            state = self._make_agent_node(self.agent_specs[category])(state)
        return state["final_response"]
