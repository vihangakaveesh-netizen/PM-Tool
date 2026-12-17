import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agents.extractor import extract_heuristic
from app.models.task import TaskStatus


SAMPLE_TASKS = [
    {
        "id": "t1",
        "code": "TEL-1",
        "title": "REST/SOAP billing gateway endpoint validation",
        "description": "SoapUI and Postman regression checks",
        "assignee_name": "Vihanga",
        "status": "in_progress",
        "actual_progress": 50,
    },
    {
        "id": "t2",
        "code": "TEL-2",
        "title": "Configure GitHub Actions serverless deploy pipeline",
        "description": "Automate staging deployments",
        "assignee_name": "Nimal",
        "status": "in_progress",
        "actual_progress": 70,
    },
    {
        "id": "t3",
        "code": "TEL-3",
        "title": "Micro Focus Dimensions CM webhook bridge",
        "description": "Sync change request approvals",
        "assignee_name": "Kasun",
        "status": "in_progress",
        "actual_progress": 30,
    },
    {
        "id": "t4",
        "code": "TEL-4",
        "title": "Dockerize local QA environment",
        "description": "Eliminate configuration drift",
        "assignee_name": "Amaya",
        "status": "todo",
        "actual_progress": 0,
    },
]


class StandupExtractorTests(unittest.TestCase):
    def test_exact_code_completion_and_percentage(self) -> None:
        transcript = "Vihanga: Completed TEL-1 billing gateway validation today, 100%."
        proposals = extract_heuristic(transcript, SAMPLE_TASKS)
        self.assertEqual(len(proposals), 1)
        self.assertEqual(proposals[0].task_id, "t1")
        self.assertEqual(proposals[0].proposed_status, TaskStatus.DONE)
        self.assertEqual(proposals[0].proposed_progress, 100)

    def test_blocker_extraction(self) -> None:
        transcript = "Kasun: Still stuck on the Dimensions CM webhook bridge, blocked by firewall approval from Ops."
        proposals = extract_heuristic(transcript, SAMPLE_TASKS)
        self.assertEqual(len(proposals), 1)
        self.assertEqual(proposals[0].task_id, "t3")
        self.assertEqual(proposals[0].proposed_status, TaskStatus.BLOCKED)
        self.assertIsNotNone(proposals[0].blocker_note)
        self.assertIn("firewall", proposals[0].blocker_note.lower())

    def test_fuzzy_title_and_explicit_percentage(self) -> None:
        transcript = "Amaya: Started work on Dockerize local QA environment, currently at 55%."
        proposals = extract_heuristic(transcript, SAMPLE_TASKS)
        self.assertEqual(len(proposals), 1)
        self.assertEqual(proposals[0].task_id, "t4")
        self.assertEqual(proposals[0].proposed_status, TaskStatus.IN_PROGRESS)
        self.assertEqual(proposals[0].proposed_progress, 55)

    def test_eval_benchmark_f1(self) -> None:
        transcript = "\n".join(
            [
                "Vihanga: TEL-1 is now 85% and still in progress with Postman checks.",
                "Nimal: Deployed the GitHub Actions serverless deploy pipeline, it is done.",
                "Kasun: TEL-3 is blocked by missing Ops firewall ticket.",
                "Amaya: Working on Dockerize local QA environment at 45%.",
                "Host: Reminder that Friday lunch is at noon.",
            ]
        )
        expected = {
            "t1": TaskStatus.IN_PROGRESS,
            "t2": TaskStatus.DONE,
            "t3": TaskStatus.BLOCKED,
            "t4": TaskStatus.IN_PROGRESS,
        }
        proposals = extract_heuristic(transcript, SAMPLE_TASKS)
        predicted = {p.task_id: p.proposed_status for p in proposals}

        tp = sum(1 for tid, st in expected.items() if predicted.get(tid) == st)
        precision = tp / max(1, len(predicted))
        recall = tp / len(expected)
        f1 = (2 * precision * recall) / max(1e-9, precision + recall)
        self.assertGreaterEqual(f1, 0.85, f"Expected F1 >= 0.85, got {f1:.2f} (predicted={predicted})")


if __name__ == "__main__":
    unittest.main()
