from typing import Any, Dict

from agents.base_agent import BaseAgent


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
        self._initialize_graph()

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
            return result["final_response"]

        return self._run_classic(state)

    def _route_query(self, state: Dict[str, Any]) -> Dict[str, Any]:
        query = state["query"]
        router_analysis = self.router_agent.analyze_query(query)

        is_hr = router_analysis.get("is_hr", True)
        missing_input = router_analysis.get("missing_input", False)
        category = router_analysis.get("category", "general")
        method = router_analysis.get("method", "Rule-based Router")

        trace = state["trace"]
        trace.append(f"Router Decision: HR Scope = {is_hr} | Category = '{category}' | Method = {method}")

        state.update(
            {
                "router_analysis": router_analysis,
                "is_hr": is_hr,
                "missing_input": missing_input,
                "category": category,
                "method": method,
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
            query = state["query"]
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

            agent = BaseAgent()
            agent.name = spec["name"]
            agent.category = spec["category"]
            agent.source_documents = spec.get("source_documents", [])
            agent.escalation_contact = spec["escalation_contact"]

            answer = agent.run_llm_or_simulator(query, docs)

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
                docs = self.rag_engine.search(query, category=category, top_k=2)
                answer = agent.run_llm_or_simulator(query, docs)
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
