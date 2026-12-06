from app.workflows import invoice_analysis_graph as workflow


def test_successful_invoice_analysis(monkeypatch):
    def mock_load_invoice_context(state, db):
        return {
            "invoice_context": {
                "invoice_id": 100,
                "invoice_number": "TEST-100",
                "current_status": "extracted",
            },
            "validation_context": {
                "required_fields": {
                    "validation_status": "passed"
                }
            },
            "rag_assessment": {
                "status": "demo_evidence_only"
            },
            "analysis_status": "loaded",
            "errors": [],
            **workflow.record_node_execution(
                state,
                "load_invoice_context",
                "completed",
            ),
        }

    monkeypatch.setattr(
        workflow,
        "load_invoice_context",
        mock_load_invoice_context,
    )

    monkeypatch.setattr(
        workflow,
        "analyze_combined_invoice_risk",
        lambda db, invoice_id: {
            "combined_risk_score": 10,
            "risk_level": "low",
            "automatic_decision": False,
        },
    )

    graph = workflow.build_invoice_analysis_graph(db=None)

    result = graph.invoke({
        "invoice_id": 100,
        "analysis_status": "started",
        "errors": [],
    })

    report = result["final_report"]

    assert result["analysis_status"] == "completed"
    assert report["analysis_type"] == "advisory_only"
    assert report["automatic_decision"] is False
    assert report["approval_decision"] is None
    assert report["combined_risk"]["risk_level"] == "low"

    metadata = report["execution_metadata"]

    assert metadata["workflow_status"] == "completed"
    assert metadata["nodes_executed"] == 3
    assert metadata["execution_order"] == [
        "load_invoice_context",
        "analyze_combined_risk",
        "build_advisory_report",
    ]
    assert metadata["failed_nodes"] == []
    assert metadata["node_statuses"] == {
        "load_invoice_context": "completed",
        "analyze_combined_risk": "completed",
        "build_advisory_report": "completed",
    }


def test_missing_invoice(monkeypatch):
    def mock_load_invoice_context(state, db):
        return {
            "analysis_status": "failed",
            "errors": ["Invoice not found."],
            **workflow.record_node_execution(
                state,
                "load_invoice_context",
                "failed",
                "Invoice not found.",
            ),
        }

    monkeypatch.setattr(
        workflow,
        "load_invoice_context",
        mock_load_invoice_context,
    )

    graph = workflow.build_invoice_analysis_graph(db=None)

    result = graph.invoke({
        "invoice_id": 99999,
        "analysis_status": "started",
        "errors": [],
    })

    assert result["analysis_status"] == "failed"
    assert "Invoice not found." in result["errors"]
    assert result["final_report"]["automatic_decision"] is False

    metadata = result["final_report"]["execution_metadata"]

    assert metadata["workflow_status"] == "failed"
    assert metadata["nodes_executed"] == 2

    assert metadata["execution_order"] == [
        "load_invoice_context",
        "build_advisory_report",
    ]

    assert metadata["node_statuses"]["load_invoice_context"] == "failed"
    assert metadata["node_statuses"]["analyze_combined_risk"] == "not_run"
    assert metadata["node_statuses"]["build_advisory_report"] == "completed"

    assert "analyze_combined_risk" not in metadata["execution_order"]
    assert metadata["failed_nodes"] == ["load_invoice_context"]


def test_risk_analysis_failure(monkeypatch):
    def mock_load_invoice_context(state, db):
        return {
            "invoice_context": {
                "invoice_id": 101,
                "invoice_number": "TEST-101",
            },
            "validation_context": {},
            "rag_assessment": {
                "status": "unavailable"
            },
            "analysis_status": "loaded",
            "errors": [],
            **workflow.record_node_execution(
                state,
                "load_invoice_context",
                "completed",
            ),
        }

    def mock_risk_failure(db, invoice_id):
        raise RuntimeError("Simulated risk analysis failure")

    monkeypatch.setattr(
        workflow,
        "load_invoice_context",
        mock_load_invoice_context,
    )

    monkeypatch.setattr(
        workflow,
        "analyze_combined_invoice_risk",
        mock_risk_failure,
    )

    graph = workflow.build_invoice_analysis_graph(db=None)

    result = graph.invoke({
        "invoice_id": 101,
        "analysis_status": "started",
        "errors": [],
    })

    assert result["analysis_status"] == "failed"
    assert "Risk analysis failed: RuntimeError" in result["errors"]
    assert result["final_report"]["automatic_decision"] is False

    metadata = result["final_report"]["execution_metadata"]

    assert metadata["node_statuses"]["load_invoice_context"] == "completed"
    assert metadata["node_statuses"]["analyze_combined_risk"] == "failed"
    assert metadata["node_statuses"]["build_advisory_report"] == "completed"
    assert metadata["failed_nodes"] == ["analyze_combined_risk"]


def test_invoice_context_loading_exception(monkeypatch):
    class MockDatabase:
        def query(self, model):
            raise RuntimeError("Simulated database failure")

        def rollback(self):
            self.rollback_called = True

    db = MockDatabase()
    db.rollback_called = False

    result = workflow.load_invoice_context(
        {
            "invoice_id": 102,
            "errors": [],
        },
        db,
    )

    assert result["analysis_status"] == "failed"
    assert "Invoice context loading failed: RuntimeError" in result["errors"]
    assert db.rollback_called is True
    assert result["node_execution"]["load_invoice_context"]["status"] == "failed"
    assert result["execution_order"] == ["load_invoice_context"]
    assert result["failed_nodes"] == ["load_invoice_context"]


def test_existing_errors_are_preserved():
    state = {
        "invoice_id": 103,
        "errors": ["Previous validation warning."],
    }

    errors = workflow.append_error(
        state,
        "New workflow error.",
    )

    assert errors == [
        "Previous validation warning.",
        "New workflow error.",
    ]


def test_successful_report_has_consistent_structure():
    state = {
        "invoice_id": 104,
        "analysis_status": "risk_analysis_completed",
        "invoice_context": {"invoice_id": 104},
        "validation_context": {"status": "passed"},
        "rag_assessment": {"status": "demo_evidence_only"},
        "combined_risk": {"risk_level": "low"},
        "errors": [],
        "node_execution": {
            "load_invoice_context": {"status": "completed"},
            "analyze_combined_risk": {"status": "completed"},
        },
        "execution_order": [
            "load_invoice_context",
            "analyze_combined_risk",
        ],
        "failed_nodes": [],
    }

    result = workflow.build_advisory_report(state)
    report = result["final_report"]

    expected_keys = {
        "invoice_id",
        "analysis_status",
        "invoice",
        "validation",
        "rag_policy_assessment",
        "combined_risk",
        "analysis_type",
        "automatic_decision",
        "approval_decision",
        "errors",
        "execution_metadata",
    }

    assert set(report.keys()) == expected_keys
    assert report["analysis_status"] == "completed"
    assert report["analysis_type"] == "advisory_only"
    assert report["automatic_decision"] is False
    assert report["approval_decision"] is None

    metadata = report["execution_metadata"]

    assert metadata["workflow_status"] == "completed"
    assert metadata["nodes_executed"] == 3
    assert metadata["failed_nodes"] == []
    assert metadata["node_statuses"]["build_advisory_report"] == "completed"


def test_failed_report_has_consistent_structure():
    state = {
        "invoice_id": 105,
        "analysis_status": "failed",
        "errors": ["Invoice context loading failed: RuntimeError"],
        "node_execution": {
            "load_invoice_context": {
                "status": "failed",
                "error": "Invoice context loading failed: RuntimeError",
            }
        },
        "execution_order": ["load_invoice_context"],
        "failed_nodes": ["load_invoice_context"],
    }

    result = workflow.build_advisory_report(state)
    report = result["final_report"]

    expected_keys = {
        "invoice_id",
        "analysis_status",
        "invoice",
        "validation",
        "rag_policy_assessment",
        "combined_risk",
        "analysis_type",
        "automatic_decision",
        "approval_decision",
        "errors",
        "execution_metadata",
    }

    assert set(report.keys()) == expected_keys
    assert report["analysis_status"] == "failed"
    assert report["analysis_type"] == "advisory_only"
    assert report["automatic_decision"] is False
    assert report["approval_decision"] is None
    assert report["errors"] == [
        "Invoice context loading failed: RuntimeError"
    ]

    metadata = report["execution_metadata"]

    assert metadata["workflow_status"] == "failed"
    assert metadata["nodes_executed"] == 2
    assert metadata["failed_nodes"] == ["load_invoice_context"]
    assert metadata["node_statuses"]["load_invoice_context"] == "failed"
    assert metadata["node_statuses"]["analyze_combined_risk"] == "not_run"
    assert metadata["node_statuses"]["build_advisory_report"] == "completed"
